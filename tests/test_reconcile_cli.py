"""End-to-end CLI, subprocess, sidecar rendering, immutability, and isolation tests
for ``pubrun status --reconcile`` and default adapter registration.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

import pubrun.reconcile as reconcile_pkg
from pubrun import roots as roots_mod
from pubrun.capture.liveness import get_hostname
from pubrun.reconcile import (
    LocalReconciliationAdapter,
    LsfReconciliationAdapter,
    PbsReconciliationAdapter,
    SgeReconciliationAdapter,
    SlurmReconciliationAdapter,
    get_default_registry,
)
from pubrun.reconcile.lsf import LsfReconciliationAdapter as DirectLsfAdapter
from pubrun.reconcile.pbs import PbsReconciliationAdapter as DirectPbsAdapter
from pubrun.reconcile.sge import SgeReconciliationAdapter as DirectSgeAdapter
from pubrun.status import (
    STATUS_COMPLETED,
    STATUS_CRASHED,
    STATUS_FAILED,
    STATUS_RUNNING,
    RunInfo,
    can_safely_auto_close_crashed_run,
    close_out_crashed_run,
    render_inspect,
    render_verbose_list,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = str(REPO_ROOT / "src")
SCHEMA_PATH = REPO_ROOT / "schemas" / "reconciliation.schema.json"


def _load_reconciliation_schema() -> Dict[str, Any]:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _clean_cli_env(
    tmp_path: Path,
    *,
    extra_path: Optional[Path] = None,
    override_path: Optional[str] = None,
    state_dir: Optional[Path] = None,
    force_color: bool = False,
) -> Dict[str, str]:
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("PUBRUN_") or key in (
            "PYTEST_CURRENT_TEST",
            "XDG_STATE_HOME",
            "LOCALAPPDATA",
            "FORCE_COLOR",
            "NO_COLOR",
        ):
            env.pop(key, None)

    cfg_dir = tmp_path / "_xdg_config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    env["XDG_CONFIG_HOME"] = str(cfg_dir)
    env["APPDATA"] = str(cfg_dir)

    resolved_state = state_dir if state_dir is not None else (tmp_path / "_state")
    resolved_state.mkdir(parents=True, exist_ok=True)
    env["PUBRUN_STATE_DIR"] = str(resolved_state)

    if force_color:
        env["FORCE_COLOR"] = "1"
    else:
        env["NO_COLOR"] = "1"

    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else SRC_DIR

    if override_path is not None:
        env["PATH"] = override_path
    elif extra_path is not None:
        existing_path = env.get("PATH", "")
        env["PATH"] = (
            f"{extra_path}{os.pathsep}{existing_path}"
            if existing_path
            else str(extra_path)
        )
    return env


def _run_cli(
    args: List[str],
    *,
    cwd: Path,
    env: Dict[str, str],
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "pubrun", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _install_fake_bin(bin_dir: Path, name: str, py_body: str) -> Path:
    """Install a cross-platform executable Python shim named ``name`` inside ``bin_dir``."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        # Use a native PE launcher (.exe) via distlib so cmd.exe never parses
        # pipe (`|`) or percent (`%`) characters in Slurm --delimiter/--format args.
        src_dir = bin_dir / "_src"
        src_dir.mkdir(parents=True, exist_ok=True)
        py_src = src_dir / f"{name}.py"
        py_src.write_text(f"#!python\n{py_body}", encoding="utf-8")
        try:
            from distlib.scripts import ScriptMaker
        except ImportError:
            from pip._vendor.distlib.scripts import ScriptMaker  # type: ignore[no-redef]
        maker = ScriptMaker(str(src_dir), str(bin_dir))
        maker.executable = sys.executable
        maker.variants = {""}
        maker.clobber = True
        maker.make(f"{name}.py")
        return bin_dir / f"{name}.exe"
    script_path = bin_dir / name
    script_path.write_text(f"#!{sys.executable}\n{py_body}", encoding="utf-8")
    script_path.chmod(script_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return script_path


def _make_lock_run(
    root: Path,
    run_id: str,
    *,
    script: str = "train.py",
    pid: int = 99999991,
    hostname: Optional[str] = None,
    started_at_utc: Optional[float] = None,
    scheduler: Optional[Dict[str, Any]] = None,
    with_running_manifest: bool = False,
) -> Path:
    started = time.time() - 120.0 if started_at_utc is None else started_at_utc
    host = get_hostname() if hostname is None else hostname
    ts_str = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started))
    run_dir = root / f"pubrun-{Path(script).stem}-{ts_str}-{pid}-{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    lock_payload: Dict[str, Any] = {
        "pid": pid,
        "started_at_utc": started,
        "script": script,
        "argv": [],
        "sys_argv": [script],
        "run_id": run_id,
        "hostname": host,
    }
    if scheduler is not None:
        lock_payload["scheduler"] = scheduler
    _write_json(run_dir / ".pubrun.lock", lock_payload)

    if with_running_manifest:
        manifest: Dict[str, Any] = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "run": {"run_id": run_id, "script_name": Path(script).stem},
            "status": {"outcome": "running", "capture_state": {"status": "partial"}},
            "timing": {
                "started_at_utc": started,
                "ended_at_utc": None,
                "elapsed_seconds": None,
            },
            "process": {"pid": pid},
            "host": {"hostname": host},
            "invocation": {
                "argv": [script],
                "script": {"basename": script},
            },
            "signals": {"exit_code": None, "signals_received": []},
        }
        if scheduler is not None:
            manifest["scheduler"] = dict(scheduler)
        _write_json(run_dir / "manifest.json", manifest)

    return run_dir


def _make_valid_sidecar_dict(
    *,
    run_id: str = "abc12345",
    adapter: str = "slurm",
    status: str = STATUS_CRASHED,
    reason: str = "oom_killed",
    confidence: str = "high",
    detail: str = "Killed by Slurm OOM killer",
    exit_code: Optional[int] = 137,
    ended_at_utc: Optional[float] = None,
    elapsed_seconds: Optional[float] = 60.0,
    reconciled_at_utc: Optional[float] = None,
) -> Dict[str, Any]:
    now = time.time() if reconciled_at_utc is None else reconciled_at_utc
    return {
        "schema_version": "1.0",
        "record_type": "pubrun-reconciliation",
        "run_id": run_id,
        "reconciled_at_utc": now,
        "adapter": adapter,
        "status": status,
        "reason": reason,
        "confidence": confidence,
        "final": True,
        "detail": detail,
        "exit_code": exit_code,
        "signal": 9 if exit_code == 137 else None,
        "signal_name": "SIGKILL" if exit_code == 137 else None,
        "started_at_utc": now - 120.0,
        "ended_at_utc": ended_at_utc,
        "elapsed_seconds": elapsed_seconds,
        "evidence": {"source": "test"},
    }


# ---------------------------------------------------------------------------
# 1. Default adapter registry wiring and re-exports (E-01)
# ---------------------------------------------------------------------------


class TestDefaultAdapterWiring:
    def test_reconcile_package_reexports_builtin_adapters(self) -> None:
        assert "SlurmReconciliationAdapter" in reconcile_pkg.__all__
        assert "PbsReconciliationAdapter" in reconcile_pkg.__all__
        assert "LsfReconciliationAdapter" in reconcile_pkg.__all__
        assert "SgeReconciliationAdapter" in reconcile_pkg.__all__
        assert "LocalReconciliationAdapter" in reconcile_pkg.__all__
        assert reconcile_pkg.SlurmReconciliationAdapter is SlurmReconciliationAdapter
        assert reconcile_pkg.PbsReconciliationAdapter is DirectPbsAdapter
        assert reconcile_pkg.PbsReconciliationAdapter is PbsReconciliationAdapter
        assert reconcile_pkg.LsfReconciliationAdapter is DirectLsfAdapter
        assert reconcile_pkg.LsfReconciliationAdapter is LsfReconciliationAdapter
        assert reconcile_pkg.SgeReconciliationAdapter is DirectSgeAdapter
        assert reconcile_pkg.SgeReconciliationAdapter is SgeReconciliationAdapter
        assert reconcile_pkg.LocalReconciliationAdapter is LocalReconciliationAdapter
        assert SlurmReconciliationAdapter().name == "slurm"
        assert SlurmReconciliationAdapter().priority == 10
        assert PbsReconciliationAdapter().name == "pbs"
        assert PbsReconciliationAdapter().priority == 11
        assert LsfReconciliationAdapter().name == "lsf"
        assert LsfReconciliationAdapter().priority == 12
        assert SgeReconciliationAdapter().name == "sge"
        assert SgeReconciliationAdapter().priority == 13
        assert LocalReconciliationAdapter().name == "local"
        assert LocalReconciliationAdapter().priority == 20

    def test_default_registry_order_unregister_persistence_and_override(
        self, tmp_path: Path
    ) -> None:
        """Verify in a fresh subprocess so global registry state stays isolated."""
        code = """
import pubrun.reconcile as r

reg = r.get_default_registry(include_entry_points=False)
adapters = reg.list_adapters()
names = [(a.name, a.priority) for a in adapters]
assert names[:5] == [
    ("slurm", 10),
    ("pbs", 11),
    ("lsf", 12),
    ("sge", 13),
    ("local", 20),
], f"unexpected order: {names}"

# Explicit unregister must persist across subsequent get_default_registry() calls.
assert reg.unregister("slurm") is True
reg2 = r.get_default_registry(include_entry_points=False)
assert reg2 is reg
names_after = [a.name for a in reg2.list_adapters()]
assert "slurm" not in names_after, f"slurm re-registered unexpectedly: {names_after}"
assert "local" in names_after
print("OK_ORDER_AND_UNREGISTER")
"""
        env = _clean_cli_env(tmp_path)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "OK_ORDER_AND_UNREGISTER" in proc.stdout

    def test_custom_override_registered_before_first_get_default_registry_preserved(
        self, tmp_path: Path
    ) -> None:
        code = """
import pubrun.reconcile as r

class CustomSlurm:
    name = "slurm"
    priority = 5
    def can_handle(self, candidate):
        return False
    def reconcile_batch(self, candidates):
        return r.AdapterBatchResult()

custom = CustomSlurm()
r.register_adapter(custom)
reg = r.get_default_registry(include_entry_points=False)
assert reg.get("slurm") is custom
assert reg.get("local") is not None
assert [(a.name, a.priority) for a in reg.list_adapters()][:5] == [
    ("slurm", 5),
    ("pbs", 11),
    ("lsf", 12),
    ("sge", 13),
    ("local", 20),
]
print("OK_CUSTOM_OVERRIDE")
"""
        env = _clean_cli_env(tmp_path)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "OK_CUSTOM_OVERRIDE" in proc.stdout

    def test_scheduler_adapters_skip_path_lookup_without_candidates(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _make_lock_run(
            runs_dir,
            "loconly1",
            script="local_only.py",
            pid=99999998,
        )
        code = f"""
import shutil
from pathlib import Path

import pubrun.noauto
import pubrun.reconcile as r

which_calls = []

def _fail_which(*args, **kwargs):
    which_calls.append((args, kwargs))
    raise AssertionError(f"Unexpected shutil.which call: {{args!r}} {{kwargs!r}}")

shutil.which = _fail_which
reg = r.get_default_registry(include_entry_points=False)
summary = r.reconcile_runs([Path({str(run_dir)!r})], registry=reg)
assert which_calls == [], f"shutil.which was called: {{which_calls!r}}"
assert summary.warnings == (), f"unexpected warnings: {{summary.warnings!r}}"
assert summary.reconciled == 1, f"expected reconciled=1, got {{summary.reconciled}}"
assert summary.adapters_used == ("local",), f"unexpected adapters: {{summary.adapters_used!r}}"
print("OK_NO_PATH_LOOKUP")
"""
        env = _clean_cli_env(tmp_path)
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "OK_NO_PATH_LOOKUP" in proc.stdout


# ---------------------------------------------------------------------------
# 2. RunInfo read-only sidecar validation, timing semantics, rendering, and auto-close guard (E-02)
# ---------------------------------------------------------------------------


class TestRunInfoReconciliationSidecar:
    def test_rejects_non_terminal_and_symlinked_sidecars_without_raising(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"

        # Case A: non-terminal status: "running" must be rejected
        run_non_term = _make_lock_run(
            runs_dir,
            "nonterm1",
            hostname="remote-node-01",
            started_at_utc=time.time() - 60.0,
        )
        bad_rec = _make_valid_sidecar_dict(run_id="nonterm1", status=STATUS_RUNNING)
        _write_json(run_non_term / "reconciliation.json", bad_rec)
        info_non_term = RunInfo(run_non_term, keep_manifest=False)
        assert info_non_term.reconciled is False
        assert info_non_term.reconciliation is None
        assert info_non_term.status == STATUS_RUNNING

        # Case B: final=False must be rejected
        run_not_final = _make_lock_run(
            runs_dir,
            "notfin01",
            hostname="remote-node-01",
            started_at_utc=time.time() - 60.0,
        )
        bad_final = _make_valid_sidecar_dict(run_id="notfin01")
        bad_final["final"] = False
        _write_json(run_not_final / "reconciliation.json", bad_final)
        info_not_final = RunInfo(run_not_final, keep_manifest=False)
        assert info_not_final.reconciled is False

        # Case C: symlinked reconciliation.json must be rejected
        run_sym = _make_lock_run(
            runs_dir,
            "symlink1",
            hostname="remote-node-01",
            started_at_utc=time.time() - 60.0,
        )
        target_file = tmp_path / "external_sidecar.json"
        _write_json(target_file, _make_valid_sidecar_dict(run_id="symlink1"))
        try:
            (run_sym / "reconciliation.json").symlink_to(target_file)
        except OSError:
            pytest.skip("Platform does not permit creating symlinks")
        info_sym = RunInfo(run_sym, keep_manifest=False)
        assert info_sym.reconciled is False
        assert info_sym.reconciliation is None
        assert info_sym.status == STATUS_RUNNING

    def test_remote_lock_reconciled_timing_semantics_populated_and_cleared(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        now = time.time()

        # Case 1: remote lock (<48h old -> initially STATUS_RUNNING), reconciled with elapsed_seconds=60.0
        run_with_elapsed = _make_lock_run(
            runs_dir,
            "remelap1",
            hostname="compute-node-42",
            started_at_utc=now - 300.0,
        )
        _write_json(
            run_with_elapsed / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="remelap1",
                status=STATUS_CRASHED,
                reason="oom_killed",
                exit_code=137,
                ended_at_utc=now - 240.0,
                elapsed_seconds=60.0,
                reconciled_at_utc=now,
            ),
        )
        info_elap = RunInfo(run_with_elapsed, keep_manifest=False)
        assert info_elap.reconciled is True
        assert info_elap.status == STATUS_CRASHED
        assert info_elap.exit_code == 137
        assert info_elap.elapsed == 60.0
        assert info_elap.rss_bytes is None
        assert info_elap.cpu_percent is None
        assert info_elap.timing_semantics["is_incomplete"] is False

        rendered = render_inspect(info_elap)
        assert "Elapsed (running, wall-clock estimate)" not in rendered
        assert "60.0s" in rendered
        assert "00:01:00" in rendered
        assert "unknown" not in rendered.lower().split("reconciliation:")[0]

        # Case 2: remote lock (<48h old -> initially STATUS_RUNNING), reconciled with elapsed_seconds=None
        run_no_elapsed = _make_lock_run(
            runs_dir,
            "remnoel1",
            hostname="compute-node-43",
            started_at_utc=now - 300.0,
        )
        _write_json(
            run_no_elapsed / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="remnoel1",
                status=STATUS_CRASHED,
                reason="node_fail",
                exit_code=None,
                ended_at_utc=None,
                elapsed_seconds=None,
                reconciled_at_utc=now,
            ),
        )
        info_no_elap = RunInfo(run_no_elapsed, keep_manifest=False)
        assert info_no_elap.reconciled is True
        assert info_no_elap.status == STATUS_CRASHED
        assert info_no_elap.elapsed is None
        assert info_no_elap.timing_semantics["is_incomplete"] is True

        rendered_no_elap = render_inspect(info_no_elap)
        assert "Elapsed (running, wall-clock estimate)" not in rendered_no_elap
        assert "unknown" in rendered_no_elap

    def test_ansi_stripping_and_zero_dim_in_verbose_and_inspect(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _make_lock_run(runs_dir, "ansi0001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="ansi0001",
                adapter="slurm\x1b[31m_evil\x1b[0m",
                reason="oom\x1b[2m_killed\x1b[0m",
                detail="Job\x1b[31m killed\x07 by OOM\x1b[0m",
            ),
        )
        info = RunInfo(run_dir, keep_manifest=False)
        assert info.reconciled is True

        # Check both with ANSI color forced ON and with NO_COLOR=1
        for color_env in ({"FORCE_COLOR": "1"}, {"NO_COLOR": "1"}):
            monkeypatch.delenv("FORCE_COLOR", raising=False)
            monkeypatch.delenv("NO_COLOR", raising=False)
            for k, v in color_env.items():
                monkeypatch.setenv(k, v)

            verbose_out = render_verbose_list([info], all_runs=[info])
            inspect_out = render_inspect(info)

            assert "\033[2m" not in verbose_out
            assert "\033[2m" not in inspect_out
            assert "\x07" not in inspect_out
            assert "oom_killed" in verbose_out
            assert "slurm_evil" in verbose_out
            assert "Reconciled:" in verbose_out
            assert "Reconciliation:" in inspect_out
            assert "Adapter:" in inspect_out
            assert "Reason:" in inspect_out
            assert "Confidence:" in inspect_out
            assert "Reconciled At:" in inspect_out
            assert "Detail:" in inspect_out
            assert "Job killed by OOM" in inspect_out
            assert "Sidecar:" in inspect_out
            assert "reconciliation.json" in inspect_out

        # Blank detail must be omitted from render_inspect
        blank_dir = _make_lock_run(runs_dir, "blankdt1")
        _write_json(
            blank_dir / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="blankdt1", detail="   "),
        )
        blank_inspect = render_inspect(RunInfo(blank_dir, keep_manifest=False))
        assert "Reconciliation:" in blank_inspect
        assert "Detail:" not in blank_inspect

    def test_auto_close_helpers_refuse_reconciled_runs(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _make_lock_run(
            runs_dir,
            "guard001",
            pid=99999992,
            with_running_manifest=True,
        )
        manifest_path = run_dir / "manifest.json"
        lock_path = run_dir / ".pubrun.lock"
        manifest_before = manifest_path.read_bytes()
        lock_before = lock_path.read_bytes()

        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="guard001"),
        )
        lock_data = json.loads(lock_before.decode("utf-8"))

        assert can_safely_auto_close_crashed_run(run_dir, lock_data) is False
        close_out_crashed_run(run_dir, lock_data)

        assert manifest_path.read_bytes() == manifest_before
        assert lock_path.exists()
        assert lock_path.read_bytes() == lock_before

    def test_inband_finalized_manifest_wins_over_sidecar(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = runs_dir / "pubrun-done-20261128T000000Z-100-done0001"
        run_dir.mkdir(parents=True)
        _write_json(
            run_dir / "manifest.json",
            {
                "schema_version": "1.0",
                "manifest_type": "pubrun-manifest",
                "run": {"run_id": "done0001"},
                "status": {"outcome": "completed"},
                "timing": {"started_at_utc": time.time() - 50.0, "elapsed_seconds": 5.0},
                "invocation": {"argv": ["done.py"], "script": {"basename": "done.py"}},
                "signals": {"exit_code": 0, "signals_received": []},
            },
        )
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="done0001", status=STATUS_FAILED),
        )
        info = RunInfo(run_dir, keep_manifest=False)
        assert info.status == STATUS_COMPLETED
        assert info.reconciled is False


# ---------------------------------------------------------------------------
# 3. CLI help, plain status isolation, and fail-closed filter validation (E-03)
# ---------------------------------------------------------------------------


class TestCliHelpIsolationAndFailClosed:
    def test_status_help_lists_reconcile_flag(self, tmp_path: Path) -> None:
        env = _clean_cli_env(tmp_path)
        proc = _run_cli(["status", "--help"], cwd=tmp_path, env=env)
        assert proc.returncode == 0, proc.stderr
        assert "--reconcile" in proc.stdout

    def test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _make_lock_run(
            runs_dir,
            "plain001",
            hostname="remote-hpc-01",
            started_at_utc=time.time() - 60.0,
            scheduler={"kind": "slurm", "job_id": "555001"},
        )
        marker = tmp_path / "slurm_invoked.marker"
        fake_bin = tmp_path / "fake_bin"
        sentinel_body = f"""
import pathlib, sys
pathlib.Path({str(marker)!r}).write_text("CALLED\\n", encoding="utf-8")
sys.stderr.write("SENTINEL SLURM BINARY MUST NOT BE CALLED\\n")
sys.exit(99)
"""
        _install_fake_bin(fake_bin, "squeue", sentinel_body)
        _install_fake_bin(fake_bin, "sacct", sentinel_body)

        env = _clean_cli_env(tmp_path, extra_path=fake_bin)
        # Run plain pubrun status via Python wrapper in fresh subprocess to also assert sys.modules
        check_code = f"""
import sys
from pubrun.__main__ import main
main(["pubrun", "status", "--dir", {str(runs_dir)!r}])
assert "pubrun.reconcile" not in sys.modules, "plain status imported pubrun.reconcile"
print("PLAIN_ISOLATION_OK")
"""
        proc = subprocess.run(
            [sys.executable, "-c", check_code],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "PLAIN_ISOLATION_OK" in proc.stdout
        assert not (run_dir / "reconciliation.json").exists()
        assert not marker.exists()

    def test_invalid_cli_filter_fails_closed_before_writing_sidecars(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _make_lock_run(runs_dir, "failcls1", pid=99999993)
        marker = tmp_path / "slurm_called.marker"
        fake_bin = tmp_path / "fake_bin"
        sentinel_body = f"""
import pathlib, sys
pathlib.Path({str(marker)!r}).write_text("CALLED\\n", encoding="utf-8")
sys.exit(99)
"""
        _install_fake_bin(fake_bin, "squeue", sentinel_body)
        _install_fake_bin(fake_bin, "sacct", sentinel_body)

        env = _clean_cli_env(tmp_path, extra_path=fake_bin)
        for bad_args in (
            ["status", "--reconcile", "-s", "bogus_status", "--dir", str(runs_dir)],
            ["status", "--reconcile", "--limit", "-1", "--dir", str(runs_dir)],
            ["status", "--reconcile", "--older-than", "notanage", "--dir", str(runs_dir)],
            ["status", "--reconcile", "--job", "", "-s", "bogus_status", "--dir", str(runs_dir)],
        ):
            proc = _run_cli(bad_args, cwd=tmp_path, env=env)
            assert proc.returncode != 0, f"Expected non-zero exit for {bad_args}"
            assert not (run_dir / "reconciliation.json").exists()
            assert not marker.exists()

    def test_host_path_isolation_import_pubrun_and_stop_never_imports_reconcile(
        self, tmp_path: Path
    ) -> None:
        env = _clean_cli_env(tmp_path)
        code = """
import sys
import pubrun
assert "pubrun.reconcile" not in sys.modules, "import pubrun loaded pubrun.reconcile"
pubrun.stop()
assert "pubrun.reconcile" not in sys.modules, "pubrun.stop() loaded pubrun.reconcile"
print("HOST_ISOLATION_OK")
"""
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "HOST_ISOLATION_OK" in proc.stdout


# ---------------------------------------------------------------------------
# 4. Local dead runs E2E, immutability, idempotency, and plain status rendering
# ---------------------------------------------------------------------------


class TestLocalReconcileEndToEnd:
    def test_local_dead_lock_and_running_manifest_reconcile_immutably_and_idempotently(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        lock_only_dir = _make_lock_run(
            runs_dir,
            "loclock1",
            script="train_lock.py",
            pid=99999994,
            with_running_manifest=False,
        )
        running_man_dir = _make_lock_run(
            runs_dir,
            "locman01",
            script="train_man.py",
            pid=99999995,
            with_running_manifest=True,
        )
        manifest_path = running_man_dir / "manifest.json"
        manifest_sha_before = _sha256_bytes(manifest_path)
        manifest_bytes_before = manifest_path.read_bytes()

        env = _clean_cli_env(tmp_path)

        # First --reconcile run in text mode
        proc1 = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir)],
            cwd=tmp_path,
            env=env,
        )
        assert proc1.returncode == 0, f"STDOUT:\n{proc1.stdout}\nSTDERR:\n{proc1.stderr}"
        assert "Reconciliation:" in proc1.stdout
        assert "2 reconciled" in proc1.stdout

        # Both sidecars exist and conform to schemas/reconciliation.schema.json
        schema = _load_reconciliation_schema()
        for rdir in (lock_only_dir, running_man_dir):
            sidecar_path = rdir / "reconciliation.json"
            assert sidecar_path.is_file()
            rec = json.loads(sidecar_path.read_text(encoding="utf-8"))
            jsonschema.validate(instance=rec, schema=schema)
            assert isinstance(rec["reconciled_at_utc"], float)
            assert rec["adapter"] == "local"
            assert rec["status"] == STATUS_CRASHED

        # manifest.json bytes and SHA-256 unchanged; lock-only run still has no manifest.json
        assert _sha256_bytes(manifest_path) == manifest_sha_before
        assert manifest_path.read_bytes() == manifest_bytes_before
        assert not (lock_only_dir / "manifest.json").exists()

        lock_sidecar_bytes = (lock_only_dir / "reconciliation.json").read_bytes()
        man_sidecar_bytes = (running_man_dir / "reconciliation.json").read_bytes()

        # Re-running --reconcile --json must be idempotent
        proc2 = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc2.returncode == 0, f"STDOUT:\n{proc2.stdout}\nSTDERR:\n{proc2.stderr}"
        payload = json.loads(proc2.stdout)
        summary = payload["reconciliation_summary"]
        assert summary["already_reconciled"] == 2
        assert summary["reconciled"] == 0
        assert (lock_only_dir / "reconciliation.json").read_bytes() == lock_sidecar_bytes
        assert (running_man_dir / "reconciliation.json").read_bytes() == man_sidecar_bytes
        assert _sha256_bytes(manifest_path) == manifest_sha_before

        # Plain pubrun status -v and single-run inspect display reconciliation without mutating manifest.json
        proc_v = _run_cli(
            ["status", "--dir", str(runs_dir), "-v"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_v.returncode == 0, proc_v.stderr
        assert "Reconciled:" in proc_v.stdout
        assert "via local" in proc_v.stdout

        proc_single = _run_cli(
            ["status", "--dir", str(runs_dir), "locman01"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_single.returncode == 0, proc_single.stderr
        assert "Reconciliation:" in proc_single.stdout
        assert "Sidecar:" in proc_single.stdout
        assert "reconciliation.json" in proc_single.stdout
        assert _sha256_bytes(manifest_path) == manifest_sha_before
        assert not (lock_only_dir / "manifest.json").exists()


# ---------------------------------------------------------------------------
# 5. Slurm batched reconciliation E2E (--job, --group, missing binaries)
# ---------------------------------------------------------------------------


class TestSlurmReconcileEndToEnd:
    def test_slurm_job_filter_oom_reconcile_and_grouped_rollup(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        now = time.time()

        # Job 98765 array tasks: task 0 (OOM killed), task 1 (still running)
        task0_dir = _make_lock_run(
            runs_dir,
            "slrm9870",
            script="sweep.py",
            pid=40100,
            hostname="compute-node-10",
            started_at_utc=now - 200.0,
            scheduler={
                "kind": "slurm",
                "job_id": "987650",
                "array_job_id": "98765",
                "array_task_id": "0",
                "job_name": "hyperparam",
            },
            with_running_manifest=True,
        )
        task1_dir = _make_lock_run(
            runs_dir,
            "slrm9871",
            script="sweep.py",
            pid=40101,
            hostname="compute-node-11",
            started_at_utc=now - 190.0,
            scheduler={
                "kind": "slurm",
                "job_id": "987651",
                "array_job_id": "98765",
                "array_task_id": "1",
                "job_name": "hyperparam",
            },
            with_running_manifest=True,
        )
        # Unrelated Slurm job 77777 that MUST NOT be queried under --job 98765
        other_dir = _make_lock_run(
            runs_dir,
            "slrm7770",
            script="other.py",
            pid=40200,
            hostname="compute-node-12",
            started_at_utc=now - 180.0,
            scheduler={
                "kind": "slurm",
                "job_id": "77777",
                "job_name": "otherjob",
            },
        )

        task0_manifest_sha = _sha256_bytes(task0_dir / "manifest.json")
        task1_manifest_sha = _sha256_bytes(task1_dir / "manifest.json")

        call_log = tmp_path / "slurm_calls.jsonl"
        fake_bin = tmp_path / "fake_slurm_bin"

        squeue_py = f"""
import json, pathlib, sys
args = sys.argv[1:]
jobs_csv = ""
if "--jobs" in args:
    idx = args.index("--jobs")
    if idx + 1 < len(args):
        jobs_csv = args[idx + 1]
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "squeue", "jobs": jobs_csv}}) + "\\n")
job_ids = [j for j in jobs_csv.split(",") if j]
for jid in job_ids:
    if jid in ("98765_1", "987651"):
        print(f"{{jid}}|RUNNING|None|2026-11-28T20:00:00")
"""
        sacct_py = f"""
import json, pathlib, sys
args = sys.argv[1:]
jobs_csv = ""
if "--jobs" in args:
    idx = args.index("--jobs")
    if idx + 1 < len(args):
        jobs_csv = args[idx + 1]
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "sacct", "jobs": jobs_csv}}) + "\\n")
job_ids = [j for j in jobs_csv.split(",") if j]
for jid in job_ids:
    if jid in ("98765_0", "987650"):
        print(f"{{jid}}|987650|OUT_OF_MEMORY|0:9|0:0|2026-11-28T20:00:00|2026-11-28T20:01:00|60|4G|OutOfMemory")
"""
        _install_fake_bin(fake_bin, "squeue", squeue_py)
        _install_fake_bin(fake_bin, "sacct", sacct_py)

        env = _clean_cli_env(tmp_path, extra_path=fake_bin)

        # 1. --job 98765 -s crashed --reconcile --json
        proc = _run_cli(
            [
                "status",
                "--reconcile",
                "--job",
                "98765",
                "-s",
                "crashed",
                "--dir",
                str(runs_dir),
                "--json",
            ],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        payload = json.loads(proc.stdout)

        # Only job 98765 tasks were queried (never 77777)
        calls = [json.loads(line) for line in call_log.read_text(encoding="utf-8").splitlines()]
        queried_all = ",".join(c["jobs"] for c in calls)
        assert "77777" not in queried_all
        assert not (other_dir / "reconciliation.json").exists()
        assert not (task1_dir / "reconciliation.json").exists()

        # Task 0 sidecar written with oom_killed, exit_code=137, float UTC timestamps
        sidecar_path = task0_dir / "reconciliation.json"
        assert sidecar_path.is_file()
        rec = json.loads(sidecar_path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=rec, schema=_load_reconciliation_schema())
        assert rec["adapter"] == "slurm"
        assert rec["status"] == STATUS_CRASHED
        assert rec["reason"] == "oom_killed"
        assert rec["exit_code"] == 137
        assert isinstance(rec["reconciled_at_utc"], float)
        assert isinstance(rec["ended_at_utc"], float)

        # -s crashed matched the newly discovered crashed task
        assert payload["matched_runs"] == 1
        assert len(payload["runs"]) == 1
        matched_run = payload["runs"][0]
        assert matched_run["run_id"] == "slrm9870"
        assert matched_run["status"] == STATUS_CRASHED
        assert matched_run["exit_code"] == 137
        assert matched_run["reconciliation"]["reason"] == "oom_killed"
        assert matched_run["reconciliation"]["sidecar"] == "reconciliation.json"
        assert payload["reconciliation_summary"]["reconciled"] == 1
        assert payload["reconciliation_summary"]["still_running"] == 1

        # manifest.json untouched
        assert _sha256_bytes(task0_dir / "manifest.json") == task0_manifest_sha
        assert _sha256_bytes(task1_dir / "manifest.json") == task1_manifest_sha

        # 2. Grouped array mode (--group) in text and JSON
        proc_grp_txt = _run_cli(
            ["status", "--reconcile", "--group", "--dir", str(runs_dir)],
            cwd=tmp_path,
            env=env,
        )
        assert proc_grp_txt.returncode == 0, proc_grp_txt.stderr
        assert "Reconciliation:" in proc_grp_txt.stdout
        assert "98765" in proc_grp_txt.stdout

        proc_grp_json = _run_cli(
            ["status", "--reconcile", "--group", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_grp_json.returncode == 0, proc_grp_json.stderr
        grp_payload = json.loads(proc_grp_json.stdout)
        assert "reconciliation_summary" in grp_payload
        assert "array_groups" in grp_payload
        arr_98765 = next(
            g for g in grp_payload["array_groups"] if g["array_job_id"] == "98765"
        )
        assert arr_98765["statuses"].get(STATUS_CRASHED) == 1
        assert arr_98765["statuses"].get(STATUS_RUNNING) == 1

    def test_missing_slurm_binaries_routes_warning_to_stderr_and_keeps_stdout_valid_json(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        _make_lock_run(
            runs_dir,
            "noslrm01",
            hostname="remote-hpc-node",
            started_at_utc=time.time() - 60.0,
            scheduler={"kind": "slurm", "job_id": "123456"},
        )
        empty_bin = tmp_path / "empty_bin"
        empty_bin.mkdir()
        env = _clean_cli_env(tmp_path, override_path=str(empty_bin))

        proc = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        # stdout MUST be strict valid JSON with zero warning text mixed in
        payload = json.loads(proc.stdout)
        assert payload["reconciliation_summary"]["unresolved"] == 1
        assert len(payload["reconciliation_summary"]["warnings"]) >= 1
        # Warning routed to stderr
        assert "squeue" in proc.stderr.lower() or "slurm" in proc.stderr.lower()


# ---------------------------------------------------------------------------
# 6. Cross-root (--all-roots), suppressed empty-local fallback, and single-run mode
# ---------------------------------------------------------------------------


class TestAllRootsFallbackAndSingleRun:
    def test_all_roots_batches_across_roots_and_empty_local_does_not_fallback(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        state_dir = tmp_path / "state"
        root_a = tmp_path / "proj_a" / "runs"
        root_b = tmp_path / "proj_b" / "runs"
        empty_work = tmp_path / "empty_work"
        empty_work.mkdir()

        now = time.time()
        run_a = _make_lock_run(
            root_a,
            "roota001",
            script="job_a.py",
            pid=51001,
            hostname="hpc-node-a",
            started_at_utc=now - 100.0,
            scheduler={"kind": "slurm", "job_id": "31001"},
        )
        run_b = _make_lock_run(
            root_b,
            "rootb001",
            script="job_b.py",
            pid=51002,
            hostname="hpc-node-b",
            started_at_utc=now - 90.0,
            scheduler={"kind": "slurm", "job_id": "31002"},
        )

        # Register both roots in the isolated state directory
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.setattr(roots_mod, "is_ephemeral_root", lambda _p: False)
        assert roots_mod.register_root(root_a, source="manual") is True
        assert roots_mod.register_root(root_b, source="manual") is True

        call_log = tmp_path / "all_roots_slurm.jsonl"
        fake_bin = tmp_path / "fake_slurm_all"
        squeue_py = f"""
import json, sys
args = sys.argv[1:]
jobs_csv = args[args.index("--jobs") + 1] if "--jobs" in args else ""
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "squeue", "jobs": jobs_csv}}) + "\\n")
"""
        sacct_py = f"""
import json, sys
args = sys.argv[1:]
jobs_csv = args[args.index("--jobs") + 1] if "--jobs" in args else ""
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "sacct", "jobs": jobs_csv}}) + "\\n")
for jid in [j for j in jobs_csv.split(",") if j]:
    print(f"{{jid}}|{{jid}}|TIMEOUT|0:15|0:0|2026-11-28T19:00:00|2026-11-28T19:05:00|300|1G|TimeLimit")
"""
        _install_fake_bin(fake_bin, "squeue", squeue_py)
        _install_fake_bin(fake_bin, "sacct", sacct_py)

        env = _clean_cli_env(tmp_path, extra_path=fake_bin, state_dir=state_dir)

        # 1. Bare `pubrun status --reconcile` in an empty local directory MUST NOT
        #    implicitly fall back to registered roots or write sidecars there.
        proc_empty = _run_cli(["status", "--reconcile"], cwd=empty_work, env=env)
        assert proc_empty.returncode == 0, f"STDOUT:\n{proc_empty.stdout}\nSTDERR:\n{proc_empty.stderr}"
        assert "0 inspected" in proc_empty.stdout
        assert not (run_a / "reconciliation.json").exists()
        assert not (run_b / "reconciliation.json").exists()
        assert not call_log.exists()

        # 2. Explicit `pubrun status --reconcile --all-roots --json` reconciles BOTH roots
        #    in ONE batched squeue/sacct pass.
        proc_all = _run_cli(
            ["status", "--reconcile", "--all-roots", "--json"],
            cwd=empty_work,
            env=env,
        )
        assert proc_all.returncode == 0, f"STDOUT:\n{proc_all.stdout}\nSTDERR:\n{proc_all.stderr}"
        payload = json.loads(proc_all.stdout)
        assert payload["reconciliation_summary"]["inspected"] == 2
        assert payload["reconciliation_summary"]["reconciled"] == 2
        assert (run_a / "reconciliation.json").is_file()
        assert (run_b / "reconciliation.json").is_file()

        calls = [json.loads(line) for line in call_log.read_text(encoding="utf-8").splitlines()]
        squeue_calls = [c for c in calls if c["tool"] == "squeue"]
        sacct_calls = [c for c in calls if c["tool"] == "sacct"]
        assert len(squeue_calls) == 1
        assert len(sacct_calls) == 1
        assert set(squeue_calls[0]["jobs"].split(",")) == {"31001", "31002"}
        assert set(sacct_calls[0]["jobs"].split(",")) == {"31001", "31002"}

        by_id = {r["run_id"]: r for r in payload["runs"]}
        assert by_id["roota001"]["reconciliation"]["reason"] == "timeout"
        assert by_id["rootb001"]["reconciliation"]["reason"] == "timeout"

        # 3. Text mode --all-roots --reconcile prints the summary line
        proc_all_txt = _run_cli(
            ["status", "--reconcile", "--all-roots"],
            cwd=empty_work,
            env=env,
        )
        assert proc_all_txt.returncode == 0, proc_all_txt.stderr
        assert "Reconciliation: 2 inspected, 0 reconciled, 2 already reconciled" in proc_all_txt.stdout

    def test_single_run_reconcile_touches_only_target_run(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        target_dir = _make_lock_run(
            runs_dir,
            "singtgt1",
            script="target.py",
            pid=99999996,
            with_running_manifest=True,
        )
        sibling_dir = _make_lock_run(
            runs_dir,
            "singsib1",
            script="sibling.py",
            pid=99999997,
            with_running_manifest=True,
        )
        target_manifest_sha = _sha256_bytes(target_dir / "manifest.json")
        sibling_manifest_sha = _sha256_bytes(sibling_dir / "manifest.json")

        env = _clean_cli_env(tmp_path)

        # Single-run text mode
        proc_txt = _run_cli(
            ["status", "singtgt1", "--reconcile", "--dir", str(runs_dir)],
            cwd=tmp_path,
            env=env,
        )
        assert proc_txt.returncode == 0, f"STDOUT:\n{proc_txt.stdout}\nSTDERR:\n{proc_txt.stderr}"
        assert "Reconciliation:" in proc_txt.stdout
        assert "1 inspected, 1 reconciled" in proc_txt.stdout
        assert (target_dir / "reconciliation.json").is_file()
        assert not (sibling_dir / "reconciliation.json").exists()
        assert _sha256_bytes(target_dir / "manifest.json") == target_manifest_sha
        assert _sha256_bytes(sibling_dir / "manifest.json") == sibling_manifest_sha

        # Single-run --json mode
        proc_json = _run_cli(
            ["status", "singtgt1", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_json.returncode == 0, f"STDOUT:\n{proc_json.stdout}\nSTDERR:\n{proc_json.stderr}"
        payload = json.loads(proc_json.stdout)
        assert payload["run"]["run_id"] == "singtgt1"
        assert payload["run"]["status"] == STATUS_CRASHED
        assert payload["run"]["reconciliation"]["adapter"] == "local"
        assert payload["run"]["reconciliation"]["sidecar"] == "reconciliation.json"
        assert payload["reconciliation_summary"]["already_reconciled"] == 1
        assert not (sibling_dir / "reconciliation.json").exists()


# ---------------------------------------------------------------------------
# 7. PBS, LSF, and SGE command-line end-to-end reconciliation tests
# ---------------------------------------------------------------------------

_UTC_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_UTC_MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def _format_utc_ctime(ts: float) -> str:
    """Format a POSIX epoch float as a locale-independent UTC ctime string."""
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return (
        f"{_UTC_WEEKDAYS[dt.weekday()]} {_UTC_MONTHS[dt.month - 1]} "
        f"{dt.day:2d} {dt.hour:02d}:{dt.minute:02d}:{dt.second:02d} {dt.year:04d}"
    )


def _format_utc_lsf(ts: float) -> str:
    """Format a POSIX epoch float as an LSF UTC timestamp with year."""
    dt = datetime.fromtimestamp(ts, tz=timezone.utc)
    return (
        f"{_UTC_MONTHS[dt.month - 1]} {dt.day:2d} "
        f"{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d} {dt.year:04d}"
    )


def _install_pbs_memory_kill_fixture(
    tmp_path: Path,
    *,
    started_at_utc: float,
    job_id: str = "5001.pbs",
) -> Tuple[Path, Path, Path, Path]:
    """Create a remote PBS run and fake ``qstat`` reporting a memory-limit kill."""
    runs_dir = tmp_path / "runs"
    run_dir = _make_lock_run(
        runs_dir,
        "pbs05001",
        script="train.py",
        pid=41001,
        hostname="pbs-node-01",
        started_at_utc=started_at_utc,
        scheduler={"kind": "pbs", "job_id": job_id},
        with_running_manifest=True,
    )
    stime = _format_utc_ctime(started_at_utc)
    obittime = _format_utc_ctime(started_at_utc + 60.0)
    payload_obj = {
        "timestamp": int(started_at_utc + 90.0),
        "pbs_version": "23.06.06",
        "pbs_server": "pbs",
        "Jobs": {
            job_id: {
                "job_state": "F",
                "Exit_status": -27,
                "stime": stime,
                "obittime": obittime,
                "resources_used": {
                    "walltime": "00:01:00",
                    "mem": "1048576kb",
                },
            }
        },
    }
    call_log = tmp_path / "pbs_calls.jsonl"
    fake_bin = tmp_path / "fake_pbs_bin"
    qstat_py = f"""
import json, sys
args = sys.argv[1:]
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "qstat", "args": args}}) + "\\n")
print(json.dumps({payload_obj!r}))
"""
    _install_fake_bin(fake_bin, "qstat", qstat_py)
    return runs_dir, run_dir, fake_bin, call_log


class TestSchedulerReconcileEndToEnd:
    def test_pbs_memory_kill_reconciles_through_cli(self, tmp_path: Path) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        started = time.time() - 120.0
        runs_dir, run_dir, fake_bin, call_log = _install_pbs_memory_kill_fixture(
            tmp_path, started_at_utc=started
        )
        manifest_sha = _sha256_bytes(run_dir / "manifest.json")
        env = _clean_cli_env(tmp_path, extra_path=fake_bin)

        proc = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        payload = json.loads(proc.stdout)
        assert payload["reconciliation_summary"]["reconciled"] == 1

        sidecar_path = run_dir / "reconciliation.json"
        assert sidecar_path.is_file()
        rec = json.loads(sidecar_path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=rec, schema=_load_reconciliation_schema())
        assert rec["adapter"] == "pbs"
        assert rec["status"] == STATUS_CRASHED
        assert rec["reason"] == "oom_killed"
        assert rec["confidence"] == "medium"

        calls = [
            json.loads(line)
            for line in call_log.read_text(encoding="utf-8").splitlines()
        ]
        assert len(calls) == 1
        qstat_args = calls[0]["args"]
        for expected_arg in ("-x", "-f", "-F", "json", "5001.pbs"):
            assert expected_arg in qstat_args, f"missing {expected_arg!r} in {qstat_args!r}"

        assert _sha256_bytes(run_dir / "manifest.json") == manifest_sha

    def test_lsf_run_limit_reconciles_through_cli(self, tmp_path: Path) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        started = time.time() - 120.0
        runs_dir = tmp_path / "runs"
        run_dir = _make_lock_run(
            runs_dir,
            "lsf06001",
            script="sweep.py",
            pid=42001,
            hostname="lsf-node-01",
            started_at_utc=started,
            scheduler={
                "kind": "lsf",
                "job_id": "6001",
                "array_job_id": "6001",
                "array_task_id": "2",
            },
            with_running_manifest=True,
        )
        manifest_sha = _sha256_bytes(run_dir / "manifest.json")
        bjobs_payload = {
            "COMMAND": "bjobs",
            "JOBS": 1,
            "RECORDS": [
                {
                    "JOBID": "6001",
                    "JOBINDEX": "2",
                    "STAT": "EXIT",
                    "EXIT_CODE": "140",
                    "EXIT_REASON": "TERM_RUNLIMIT: job killed after reaching LSF run time limit",
                    "START_TIME": _format_utc_lsf(started),
                    "FINISH_TIME": _format_utc_lsf(started + 60.0),
                    "RUN_TIME": "60 second(s)",
                    "MAX_MEM": "256 Mbytes",
                }
            ],
        }
        call_log = tmp_path / "lsf_calls.jsonl"
        fake_bin = tmp_path / "fake_lsf_bin"
        bjobs_py = f"""
import json, sys
args = sys.argv[1:]
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "bjobs", "args": args}}) + "\\n")
print(json.dumps({bjobs_payload!r}))
"""
        _install_fake_bin(fake_bin, "bjobs", bjobs_py)
        env = _clean_cli_env(tmp_path, extra_path=fake_bin)

        proc = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        payload = json.loads(proc.stdout)
        assert payload["reconciliation_summary"]["reconciled"] == 1

        sidecar_path = run_dir / "reconciliation.json"
        assert sidecar_path.is_file()
        rec = json.loads(sidecar_path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=rec, schema=_load_reconciliation_schema())
        assert rec["adapter"] == "lsf"
        assert rec["status"] == STATUS_CRASHED
        assert rec["reason"] == "timeout"
        assert rec["confidence"] == "medium"

        calls = [
            json.loads(line)
            for line in call_log.read_text(encoding="utf-8").splitlines()
        ]
        assert len(calls) == 1
        bjobs_args = calls[0]["args"]
        for expected_arg in ("-a", "-json", "-o", "6001[2]"):
            assert expected_arg in bjobs_args, f"missing {expected_arg!r} in {bjobs_args!r}"

        assert _sha256_bytes(run_dir / "manifest.json") == manifest_sha

    def test_sge_completed_and_not_found_through_cli(self, tmp_path: Path) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        started = time.time() - 120.0
        runs_dir = tmp_path / "runs"
        run_7001 = _make_lock_run(
            runs_dir,
            "sge07001",
            script="sge_done.py",
            pid=43001,
            hostname="sge-node-01",
            started_at_utc=started,
            scheduler={"kind": "sge", "job_id": "7001"},
            with_running_manifest=True,
        )
        run_7002 = _make_lock_run(
            runs_dir,
            "sge07002",
            script="sge_live.py",
            pid=43002,
            hostname="sge-node-02",
            started_at_utc=started,
            scheduler={"kind": "sge", "job_id": "7002"},
            with_running_manifest=True,
        )
        manifest_sha_7001 = _sha256_bytes(run_7001 / "manifest.json")
        start_str = _format_utc_ctime(started)
        end_str = _format_utc_ctime(started + 60.0)
        record_7001 = (
            "==============================================================\n"
            "qname        all.q\n"
            "hostname     sge-node-01\n"
            "jobnumber    7001\n"
            "taskid       undefined\n"
            f"start_time   {start_str}\n"
            f"end_time     {end_str}\n"
            "ru_wallclock 60s\n"
            "failed       0\n"
            "exit_status  0\n"
            "maxvmem      512.000M\n"
        )
        call_log = tmp_path / "sge_calls.jsonl"
        fake_bin = tmp_path / "fake_sge_bin"
        qacct_py = f"""
import json, sys
args = sys.argv[1:]
with open({str(call_log)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps({{"tool": "qacct", "args": args}}) + "\\n")
job_id = args[args.index("-j") + 1] if "-j" in args and args.index("-j") + 1 < len(args) else ""
if job_id == "7001":
    sys.stdout.write({record_7001!r})
    sys.exit(0)
if job_id == "7002":
    sys.stderr.write("error: job id 7002 not found\\n")
    sys.exit(1)
sys.stderr.write(f"error: job id {{job_id}} not found\\n")
sys.exit(1)
"""
        _install_fake_bin(fake_bin, "qacct", qacct_py)
        env = _clean_cli_env(tmp_path, extra_path=fake_bin)

        proc = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        payload = json.loads(proc.stdout)
        summary = payload["reconciliation_summary"]
        assert summary["reconciled"] == 1
        assert summary["unresolved"] == 1

        sidecar_7001 = run_7001 / "reconciliation.json"
        assert sidecar_7001.is_file()
        rec = json.loads(sidecar_7001.read_text(encoding="utf-8"))
        jsonschema.validate(instance=rec, schema=_load_reconciliation_schema())
        assert rec["adapter"] == "sge"
        assert rec["status"] == STATUS_COMPLETED
        assert rec["reason"] == "completed"
        assert rec["confidence"] == "medium"
        assert _sha256_bytes(run_7001 / "manifest.json") == manifest_sha_7001

        assert not (run_7002 / "reconciliation.json").exists()

        calls = [
            json.loads(line)
            for line in call_log.read_text(encoding="utf-8").splitlines()
        ]
        assert len(calls) == 2
        queried_jobs = set()
        for call in calls:
            qacct_args = call["args"]
            assert "-j" in qacct_args
            queried_jobs.add(qacct_args[qacct_args.index("-j") + 1])
        assert queried_jobs == {"7001", "7002"}

        assert not any("7002" in w for w in summary["warnings"]), summary["warnings"]
        assert "7002" not in proc.stderr, proc.stderr

    def test_missing_scheduler_binaries_keep_runs_unresolved(
        self, tmp_path: Path
    ) -> None:
        started = time.time() - 120.0
        runs_dir = tmp_path / "runs"
        pbs_dir = _make_lock_run(
            runs_dir,
            "mispbs01",
            script="pbs.py",
            pid=44001,
            hostname="pbs-node-02",
            started_at_utc=started,
            scheduler={"kind": "pbs", "job_id": "5002.pbs"},
            with_running_manifest=True,
        )
        lsf_dir = _make_lock_run(
            runs_dir,
            "mislsf01",
            script="lsf.py",
            pid=44002,
            hostname="lsf-node-02",
            started_at_utc=started,
            scheduler={"kind": "lsf", "job_id": "6002"},
            with_running_manifest=True,
        )
        sge_dir = _make_lock_run(
            runs_dir,
            "missge01",
            script="sge.py",
            pid=44003,
            hostname="sge-node-03",
            started_at_utc=started,
            scheduler={"kind": "sge", "job_id": "7003"},
            with_running_manifest=True,
        )
        empty_bin = tmp_path / "empty_bin"
        empty_bin.mkdir()
        env = _clean_cli_env(tmp_path, override_path=str(empty_bin))

        proc = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        payload = json.loads(proc.stdout)
        summary = payload["reconciliation_summary"]
        assert summary["unresolved"] == 3
        for rdir in (pbs_dir, lsf_dir, sge_dir):
            assert not (rdir / "reconciliation.json").exists()

        warnings_lower = [w.lower() for w in summary["warnings"]]
        stderr_lower = proc.stderr.lower()
        for binary_name in ("qstat", "bjobs", "qacct"):
            assert any(binary_name in w for w in warnings_lower), (
                f"expected {binary_name!r} in summary warnings: {summary['warnings']!r}"
            )
            assert binary_name in stderr_lower, (
                f"expected {binary_name!r} in stderr: {proc.stderr!r}"
            )

    def test_clean_refuses_medium_confidence_scheduler_verdict(
        self, tmp_path: Path
    ) -> None:
        started = time.time() - 120.0
        runs_dir, run_dir, fake_bin, _call_log = _install_pbs_memory_kill_fixture(
            tmp_path, started_at_utc=started
        )
        assert RunInfo(run_dir, keep_manifest=False).status == STATUS_RUNNING
        env = _clean_cli_env(tmp_path, extra_path=fake_bin)

        proc_rec = _run_cli(
            ["status", "--reconcile", "--dir", str(runs_dir), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_rec.returncode == 0, f"STDOUT:\n{proc_rec.stdout}\nSTDERR:\n{proc_rec.stderr}"
        rec_payload = json.loads(proc_rec.stdout)
        assert rec_payload["reconciliation_summary"]["reconciled"] == 1
        rec = json.loads((run_dir / "reconciliation.json").read_text(encoding="utf-8"))
        assert rec["adapter"] == "pbs"
        assert rec["status"] == STATUS_CRASHED
        assert rec["confidence"] == "medium"

        proc_clean = _run_cli(
            ["clean", "--dir", str(runs_dir), "-s", "crashed", "-y"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_clean.returncode == 0, f"STDOUT:\n{proc_clean.stdout}\nSTDERR:\n{proc_clean.stderr}"
        assert run_dir.exists()
        assert "unverified remote-host lock" in proc_clean.stdout
