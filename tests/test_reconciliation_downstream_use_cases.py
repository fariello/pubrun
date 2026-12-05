"""End-to-end downstream use-case tests for reconciliation.json consumers (IPD 58pox-xop41).

Covers crash diagnosis (``diagnose_run``), ``pubrun inspect`` (direct and ``--last-failed``),
``pubrun show`` (text and ``--json``), ``pubrun clean`` / ``safe_delete_run_dir`` under resolved
OQ-01 Option 1 (high-confidence valid sidecar with matching ``run_id``), ``pubrun.reconcile``
import isolation, ``manifest.json`` SHA-256 immutability, and TUI ``ActionsPanel`` prune preview
plus ``RunDetailsView`` reconciliation rendering.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

from pubrun.capture.liveness import get_hostname
from pubrun.report.crash_diag import RULE_IDS, diagnose_run
from pubrun.status import (
    STATUS_COMPLETED,
    STATUS_CRASHED,
    STATUS_INTERRUPTED,
    RunInfo,
    clean_runs,
    safe_delete_run_dir,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = str(REPO_ROOT / "src")
REMOTE_HOST = "compute-node-99.cluster.invalid"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _clean_cli_env(tmp_path: Path) -> Dict[str, str]:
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
    state_dir = tmp_path / "_state"
    state_dir.mkdir(parents=True, exist_ok=True)
    env["PUBRUN_STATE_DIR"] = str(state_dir)
    env["NO_COLOR"] = "1"
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else SRC_DIR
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


def _make_lock_run(
    root: Path,
    run_id: str,
    *,
    script: str = "train.py",
    pid: int = 99999991,
    hostname: str = REMOTE_HOST,
    started_at_utc: Optional[float] = None,
    scheduler: Optional[Dict[str, Any]] = None,
    with_running_manifest: bool = True,
    manifest_outcome: str = "running",
    manifest_exit_code: Optional[int] = None,
    lock_run_id: Optional[str] = "USE_RUN_ID",
) -> Path:
    started = time.time() - 180.0 if started_at_utc is None else started_at_utc
    ts_str = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started))
    run_dir = root / f"pubrun-{Path(script).stem}-{ts_str}-{pid}-{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    lock_payload: Dict[str, Any] = {
        "pid": pid,
        "started_at_utc": started,
        "script": script,
        "argv": [],
        "sys_argv": [script],
        "hostname": hostname,
    }
    if lock_run_id == "USE_RUN_ID":
        lock_payload["run_id"] = run_id
    elif lock_run_id is not None:
        lock_payload["run_id"] = lock_run_id
    if scheduler is not None:
        lock_payload["scheduler"] = scheduler
    _write_json(run_dir / ".pubrun.lock", lock_payload)

    if with_running_manifest:
        status_block: Dict[str, Any] = {
            "outcome": manifest_outcome,
            "capture_state": {"status": "complete" if manifest_outcome != "running" else "partial"},
        }
        if manifest_exit_code is not None:
            status_block["exit_code"] = manifest_exit_code
        manifest: Dict[str, Any] = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "run": {"run_id": run_id, "script_name": Path(script).stem},
            "status": status_block,
            "timing": {
                "started_at_utc": started,
                "ended_at_utc": None if manifest_outcome == "running" else started + 60.0,
                "elapsed_seconds": None if manifest_outcome == "running" else 60.0,
            },
            "process": {"pid": pid},
            "host": {"hostname": hostname},
            "invocation": {
                "argv": [script],
                "script": {"basename": script},
                "rerun_command": f"python {script}",
            },
            "signals": {"exit_code": manifest_exit_code, "signals_received": []},
        }
        if scheduler is not None:
            manifest["scheduler"] = dict(scheduler)
        _write_json(run_dir / "manifest.json", manifest)

    return run_dir


def _make_valid_sidecar_dict(
    *,
    run_id: Optional[str] = "uc010001",
    adapter: Optional[str] = "slurm",
    status: str = STATUS_CRASHED,
    reason: str = "oom_killed",
    confidence: str = "high",
    final: bool = True,
    reconciled_at_utc: Optional[float] = None,
    exit_code: Optional[int] = 137,
    signal: Optional[int] = 9,
    signal_name: Optional[str] = "SIGKILL",
    detail: Optional[str] = "Slurm job 55102 hit OUT_OF_MEMORY (MaxRSS=64G)",
) -> Dict[str, Any]:
    now = time.time() - 30.0 if reconciled_at_utc is None else reconciled_at_utc
    rec: Dict[str, Any] = {
        "schema_version": "1.0",
        "record_type": "pubrun-reconciliation",
        "reconciled_at_utc": now,
        "final": final,
        "status": status,
        "reason": reason,
        "confidence": confidence,
        "exit_code": exit_code,
        "signal": signal,
        "signal_name": signal_name,
        "detail": detail,
        "evidence": {"raw_state": "OUT_OF_MEMORY"},
    }
    if run_id is not None:
        rec["run_id"] = run_id
    if adapter is not None:
        rec["adapter"] = adapter
    return rec


def _symlink_or_skip(target: Path, link_path: Path) -> None:
    try:
        os.symlink(target, link_path)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlinks unavailable on this platform/environment: {exc}")


# ---------------------------------------------------------------------------
# E-01 / V-01: diagnose_run reconciliation mapping and fail-closed reads
# ---------------------------------------------------------------------------


class TestDiagnoseReconciliation:
    def test_diagnose_oom_killed_maps_to_host_oom_observed_high(self, tmp_path: Path) -> None:
        run_dir = _make_lock_run(tmp_path, "oom10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="oom10001",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        before_hash = _sha256_file(run_dir / "manifest.json")

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert "reconciliation.json" in diag["evidence_sources_checked"]
        top = diag["top_cause"]
        assert top is not None
        assert top["rule_id"] == "host_oom"
        assert top["rule_id"] in RULE_IDS
        assert top["confidence"] == "high"
        assert top["evidence_basis"] == "observed"
        assert sum(1 for c in diag["candidates"] if c["rule_id"] == "host_oom") == 1
        assert _sha256_file(run_dir / "manifest.json") == before_hash

    def test_diagnose_timeout_maps_to_timeout(self, tmp_path: Path) -> None:
        run_dir = _make_lock_run(tmp_path, "tmo10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="tmo10001",
                status=STATUS_CRASHED,
                reason="timeout",
                confidence="high",
                exit_code=143,
                signal=15,
                signal_name="SIGTERM",
                detail="Slurm job 55103 exceeded walltime",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert diag["top_cause"]["rule_id"] == "timeout"
        assert diag["top_cause"]["confidence"] == "high"
        assert diag["top_cause"]["evidence_basis"] == "observed"
        assert "reconciliation.json" in diag["evidence_sources_checked"]

    def test_diagnose_cancelled_and_preempted_map_to_signal_abort(self, tmp_path: Path) -> None:
        for reason in ("cancelled", "preempted"):
            run_dir = _make_lock_run(tmp_path, f"sig{reason[:4]}")
            _write_json(
                run_dir / "reconciliation.json",
                _make_valid_sidecar_dict(
                    run_id=f"sig{reason[:4]}",
                    status=STATUS_INTERRUPTED,
                    reason=reason,
                    confidence="high",
                    exit_code=143,
                    signal=15,
                    signal_name="SIGTERM",
                    detail=f"Slurm job {reason}",
                ),
            )
            manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

            diag = diagnose_run(run_dir, manifest)

            assert diag["applicable"] is True
            assert diag["status"] == "diagnosed"
            assert diag["top_cause"]["rule_id"] == "signal_abort"
            assert diag["top_cause"]["evidence_basis"] == "observed"
            assert sum(1 for c in diag["candidates"] if c["rule_id"] == "signal_abort") == 1
            assert "reconciliation.json" in diag["evidence_sources_checked"]

    def test_diagnose_node_fail_falls_back_with_reconciliation_evidence(
        self, tmp_path: Path
    ) -> None:
        run_dir = _make_lock_run(tmp_path, "ndf10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="ndf10001",
                status=STATUS_CRASHED,
                reason="node_fail",
                confidence="high",
                exit_code=None,
                signal=None,
                signal_name=None,
                detail="Compute node went offline",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is True
        assert diag["status"] == "inconclusive"
        assert diag["top_cause"]["rule_id"] == "unknown_crash"
        assert "reconciliation.json" in diag["evidence_sources_checked"]
        rec_ev = [
            ev for ev in diag["top_cause"]["evidence"] if ev["source"] == "reconciliation.json"
        ]
        assert len(rec_ev) == 1
        assert "node_fail" in rec_ev[0]["detail"]

    def test_diagnose_medium_confidence_sidecar_preserves_medium_confidence(
        self, tmp_path: Path
    ) -> None:
        run_dir = _make_lock_run(tmp_path, "med10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="med10001",
                adapter="slurm",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="medium",
                exit_code=None,
                signal=None,
                signal_name=None,
                detail="Terminal squeue state OUT_OF_MEMORY (sacct unavailable)",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "medium"
        assert diag["top_cause"]["evidence_basis"] == "observed"

    def test_diagnose_completed_sidecar_is_not_applicable_even_on_lock_only_crashed_status(
        self, tmp_path: Path
    ) -> None:
        # Startup manifest + completed sidecar
        run_dir = _make_lock_run(tmp_path, "done1001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="done1001",
                status=STATUS_COMPLETED,
                reason="completed",
                confidence="high",
                exit_code=0,
                signal=None,
                signal_name=None,
                detail="Job completed normally",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        diag_manifest = diagnose_run(run_dir, manifest)
        assert diag_manifest["applicable"] is False
        assert diag_manifest["status"] == "not_applicable"

        # Lock-only caller passing hardcoded run_status="crashed"
        lock_only_dir = _make_lock_run(tmp_path, "done1002", with_running_manifest=False)
        _write_json(
            lock_only_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="done1002",
                status=STATUS_COMPLETED,
                reason="completed",
                confidence="high",
                exit_code=0,
                signal=None,
                signal_name=None,
            ),
        )
        lock_data = json.loads((lock_only_dir / ".pubrun.lock").read_text(encoding="utf-8"))
        diag_lock_only = diagnose_run(
            lock_only_dir, None, lock_data=lock_data, run_status="crashed"
        )
        assert diag_lock_only["applicable"] is False
        assert diag_lock_only["status"] == "not_applicable"

    def test_diagnose_finalized_completed_manifest_ignores_crashed_sidecar(
        self, tmp_path: Path
    ) -> None:
        run_dir = _make_lock_run(
            tmp_path,
            "fin10001",
            manifest_outcome="completed",
            manifest_exit_code=0,
        )
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="fin10001",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"

    def test_diagnose_merges_duplicate_rule_id_and_upgrades_inferred_candidate(
        self, tmp_path: Path
    ) -> None:
        run_dir = _make_lock_run(tmp_path, "mrg10001")
        # Include stderr OOM marker so _eval_host_oom also fires for host_oom.
        (run_dir / "stderr.log").write_text("MemoryError: unable to allocate array\n", encoding="utf-8")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="mrg10001",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        host_oom_cands = [c for c in diag["candidates"] if c["rule_id"] == "host_oom"]
        assert len(host_oom_cands) == 1
        assert host_oom_cands[0]["evidence_basis"] == "observed"
        assert host_oom_cands[0]["confidence"] == "high"
        sources = {ev["source"] for ev in host_oom_cands[0]["evidence"]}
        assert "reconciliation.json" in sources

    def test_diagnose_fail_closed_symlinked_sidecar(self, tmp_path: Path) -> None:
        target = _write_json(
            tmp_path / "external_rec.json",
            _make_valid_sidecar_dict(run_id="sym10001", status=STATUS_CRASHED, reason="oom_killed"),
        )
        run_dir = _make_lock_run(tmp_path, "sym10001")
        _symlink_or_skip(target, run_dir / "reconciliation.json")
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"

    def test_diagnose_fail_closed_malformed_json_sidecar(self, tmp_path: Path) -> None:
        run_dir = _make_lock_run(tmp_path, "bad10001")
        (run_dir / "reconciliation.json").write_text("{not valid json", encoding="utf-8")
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"

    def test_diagnose_fail_closed_non_final_sidecar(self, tmp_path: Path) -> None:
        run_dir = _make_lock_run(tmp_path, "nf100001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="nf100001", final=False),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"

    def test_diagnose_fail_closed_missing_adapter_sidecar(self, tmp_path: Path) -> None:
        run_dir = _make_lock_run(tmp_path, "na100001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="na100001", adapter=None),
        )
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        diag = diagnose_run(run_dir, manifest)

        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"


# ---------------------------------------------------------------------------
# E-01 / E-02 / V-01 / V-02: CLI subprocess inspect, show, SHA-256 & isolation
# ---------------------------------------------------------------------------


class TestCliInspectShowAndIsolation:
    def test_cli_inspect_direct_and_last_failed_and_show_text_json(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        run_dir = _make_lock_run(runs_dir, "cli10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="cli10001",
                adapter="slurm",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
                exit_code=137,
                signal=9,
                signal_name="SIGKILL",
                detail="Slurm job 77100 killed by OOM",
            ),
        )
        # Unreconciled completed run for reconciliation: null verification
        ok_dir = _make_lock_run(
            runs_dir,
            "cli10002",
            started_at_utc=time.time() - 60.0,
            manifest_outcome="completed",
            manifest_exit_code=0,
        )
        (ok_dir / ".pubrun.lock").unlink()

        manifest_path = run_dir / "manifest.json"
        before_hash = _sha256_file(manifest_path)
        env = _clean_cli_env(tmp_path)

        # 1. inspect <dir> --json
        proc_ins = _run_cli(["inspect", str(run_dir), "--json"], cwd=tmp_path, env=env)
        assert proc_ins.returncode == 0, proc_ins.stderr
        ins_data = json.loads(proc_ins.stdout)
        diag = ins_data["crash_diagnosis"]
        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "high"
        assert diag["top_cause"]["evidence_basis"] == "observed"
        assert "reconciliation.json" in diag["evidence_sources_checked"]

        # 2. inspect --last-failed --json (skips newer completed run)
        proc_lf = _run_cli(
            ["inspect", "--dir", str(runs_dir), "--last-failed", "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_lf.returncode == 0, proc_lf.stderr
        lf_data = json.loads(proc_lf.stdout)
        assert lf_data["crash_diagnosis"]["applicable"] is True
        assert lf_data["crash_diagnosis"]["top_cause"]["rule_id"] == "host_oom"
        assert "reconciliation.json" in lf_data["crash_diagnosis"]["evidence_sources_checked"]

        # 3. show <dir> (text)
        proc_show = _run_cli(["show", str(run_dir)], cwd=tmp_path, env=env)
        assert proc_show.returncode == 0, proc_show.stderr
        assert "Status      : crashed (reconciled)" in proc_show.stdout
        assert "Reconciled  :" in proc_show.stdout
        assert "slurm" in proc_show.stdout
        assert "oom_killed" in proc_show.stdout
        assert "[CRASH ]" in proc_show.stdout

        # 4. show <dir> --json (reconciled)
        proc_show_json = _run_cli(["show", str(run_dir), "--json"], cwd=tmp_path, env=env)
        assert proc_show_json.returncode == 0, proc_show_json.stderr
        show_data = json.loads(proc_show_json.stdout)
        assert show_data["effective_status"] == "crashed"
        rec_obj = show_data["reconciliation"]
        assert isinstance(rec_obj, dict)
        assert set(rec_obj.keys()) == {
            "adapter",
            "status",
            "reason",
            "confidence",
            "reconciled_at_utc",
            "detail",
            "sidecar",
        }
        assert rec_obj["sidecar"] == "reconciliation.json"
        assert rec_obj["adapter"] == "slurm"
        assert rec_obj["status"] == "crashed"
        assert rec_obj["reason"] == "oom_killed"
        assert rec_obj["confidence"] == "high"
        assert show_data["manifest"]["status"]["outcome"] == "running"

        # 5. show <ok_dir> --json (unreconciled -> reconciliation: None)
        proc_ok_json = _run_cli(["show", str(ok_dir), "--json"], cwd=tmp_path, env=env)
        assert proc_ok_json.returncode == 0, proc_ok_json.stderr
        ok_data = json.loads(proc_ok_json.stdout)
        assert ok_data["effective_status"] == "completed"
        assert ok_data["reconciliation"] is None

        # 6. manifest.json untouched (SHA-256 identical)
        assert _sha256_file(manifest_path) == before_hash

    def test_show_and_inspect_never_import_pubrun_reconcile(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        run_dir = _make_lock_run(runs_dir, "iso10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="iso10001", status=STATUS_CRASHED, reason="oom_killed"),
        )
        probe = f"""
import sys
from pubrun import __main__ as cli_main

cli_main.main(["pubrun", "show", {str(run_dir)!r}])
cli_main.main(["pubrun", "show", {str(run_dir)!r}, "--json"])
cli_main.main(["pubrun", "inspect", {str(run_dir)!r}, "--json"])
cli_main.main(["pubrun", "inspect", "--dir", {str(runs_dir)!r}, "--last-failed", "--json"])

leaked = [m for m in sys.modules if m == "pubrun.reconcile" or m.startswith("pubrun.reconcile.")]
assert not leaked, f"pubrun.reconcile unexpectedly imported: {{leaked}}"
print("NO_RECONCILE_IMPORT")
"""
        env = _clean_cli_env(tmp_path)
        env["PUBRUN_DISABLE"] = "1"
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
        assert "NO_RECONCILE_IMPORT" in proc.stdout


# ---------------------------------------------------------------------------
# E-03 / V-03: clean_runs, safe_delete_run_dir, and TUI prune preview
# ---------------------------------------------------------------------------


class TestCleanDeleteAndPruneReconciliation:
    def test_clean_deletes_high_confidence_matching_run_id_without_force(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        run_dir = _make_lock_run(runs_dir, "cln10001")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="cln10001",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )

        deleted = clean_runs(
            output_dir=str(runs_dir),
            status_filter="crashed",
            yes=True,
            force_remote_locks=False,
        )
        out = capsys.readouterr().out

        assert deleted == 1
        assert not run_dir.exists()
        assert (
            "Note: included 1 remote-locked run(s) because reconciliation.json confirms the job ended."
            in out
        )

    def test_delete_falls_back_to_manifest_run_id_and_trims_whitespace(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        run_dir = _make_lock_run(runs_dir, "cln10002", lock_run_id="   ")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id=" cln10002 ",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )

        ok, reason = safe_delete_run_dir(run_dir, runs_dir, force_remote_locks=False)

        assert ok is True
        assert reason is None
        assert not run_dir.exists()

    def test_clean_and_delete_skip_unreconciled_remote_lock(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        # Remote-locked run older than 48h without a sidecar: RunInfo classifies
        # it as crashed, and both safe_delete_run_dir and clean_runs must skip it
        # because the remote-host lock is unverified.
        run_dir = _make_lock_run(
            runs_dir,
            "cln10003",
            started_at_utc=time.time() - 200000.0,
            with_running_manifest=False,
        )

        ok, reason = safe_delete_run_dir(run_dir, runs_dir, force_remote_locks=False)
        assert ok is False
        assert reason and "remote host" in reason
        assert run_dir.exists()

        deleted = clean_runs(
            output_dir=str(runs_dir),
            status_filter="crashed",
            yes=True,
            force_remote_locks=False,
        )
        out = capsys.readouterr().out
        assert deleted == 0
        assert "skipped 1 run with an unverified remote-host lock" in out
        assert run_dir.exists()

    def test_clean_and_delete_skip_medium_confidence_sidecar(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        run_dir = _make_lock_run(runs_dir, "cln10004")
        _write_json(
            run_dir / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="cln10004",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="medium",
            ),
        )

        ok, reason = safe_delete_run_dir(run_dir, runs_dir, force_remote_locks=False)
        assert ok is False
        assert reason and "remote host" in reason

        deleted = clean_runs(
            output_dir=str(runs_dir),
            status_filter="crashed",
            yes=True,
            force_remote_locks=False,
        )
        out = capsys.readouterr().out
        assert deleted == 0
        assert "skipped 1 run with an unverified remote-host lock" in out
        assert "included" not in out
        assert run_dir.exists()

    def test_clean_and_delete_skip_mismatched_and_missing_run_id(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        d_mismatch = _make_lock_run(runs_dir, "cln10005")
        _write_json(
            d_mismatch / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="wrong999",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )
        d_missing = _make_lock_run(runs_dir, "cln10006")
        _write_json(
            d_missing / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id=None,
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )

        for d in (d_mismatch, d_missing):
            ok, reason = safe_delete_run_dir(d, runs_dir, force_remote_locks=False)
            assert ok is False
            assert reason and "remote host" in reason
            assert d.exists()

        deleted = clean_runs(
            output_dir=str(runs_dir),
            status_filter="crashed",
            yes=True,
            force_remote_locks=False,
        )
        out = capsys.readouterr().out
        assert deleted == 0
        assert "skipped 2 runs with an unverified remote-host lock" in out
        assert d_mismatch.exists()
        assert d_missing.exists()

    def test_delete_skips_symlinked_sidecar(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        ext = _write_json(
            tmp_path / "ext_sidecar.json",
            _make_valid_sidecar_dict(run_id="cln10007", confidence="high"),
        )
        run_dir = _make_lock_run(runs_dir, "cln10007")
        _symlink_or_skip(ext, run_dir / "reconciliation.json")

        ok, reason = safe_delete_run_dir(run_dir, runs_dir, force_remote_locks=False)
        assert ok is False
        assert reason and "remote host" in reason
        assert run_dir.exists()

    def test_delete_still_refuses_symlinked_corrupt_and_active_local_locks_with_force(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()

        # Symlinked lock
        ext_lock = _write_json(
            tmp_path / "ext.lock",
            {"pid": 99999991, "hostname": REMOTE_HOST, "run_id": "grd10001"},
        )
        d_sym_lock = _make_lock_run(runs_dir, "grd10001")
        (d_sym_lock / ".pubrun.lock").unlink()
        _symlink_or_skip(ext_lock, d_sym_lock / ".pubrun.lock")
        _write_json(
            d_sym_lock / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="grd10001", confidence="high"),
        )
        ok, reason = safe_delete_run_dir(d_sym_lock, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "symlink" in reason
        assert d_sym_lock.exists()

        # Corrupt lock
        d_corrupt = _make_lock_run(runs_dir, "grd10002")
        (d_corrupt / ".pubrun.lock").write_text("{corrupt", encoding="utf-8")
        _write_json(
            d_corrupt / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="grd10002", confidence="high"),
        )
        ok, reason = safe_delete_run_dir(d_corrupt, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "unreadable or corrupt" in reason
        assert d_corrupt.exists()

        # Active local lock (omit script mismatch so PID liveness confirms active local process)
        d_active = _make_lock_run(
            runs_dir,
            "grd10003",
            pid=os.getpid(),
            hostname=get_hostname(),
        )
        _write_json(
            d_active / ".pubrun.lock",
            {
                "run_id": "grd10003",
                "pid": os.getpid(),
                "hostname": get_hostname(),
                "started_at_utc": time.time(),
            },
        )
        _write_json(
            d_active / "reconciliation.json",
            _make_valid_sidecar_dict(run_id="grd10003", confidence="high"),
        )
        ok, reason = safe_delete_run_dir(d_active, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "active local process" in reason
        assert d_active.exists()

    def test_tui_prune_preview_includes_reconciled_remote_run_and_skips_unqualified(
        self, tmp_path: Path
    ) -> None:
        pytest.importorskip("textual")
        import asyncio
        from pubrun.tui.widgets.actions import ActionsPanel

        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()

        d_high = _make_lock_run(runs_dir, "prn10001")
        _write_json(
            d_high / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="prn10001",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
            ),
        )
        d_med = _make_lock_run(runs_dir, "prn10002")
        _write_json(
            d_med / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="prn10002",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="medium",
            ),
        )
        d_unrec = _make_lock_run(
            runs_dir,
            "prn10003",
            started_at_utc=time.time() - 200000.0,
            with_running_manifest=False,
        )

        async def _drive():
            panel = ActionsPanel(output_dir=str(runs_dir))
            return panel._preview_prune_candidates(older_val="", status_val="crashed")

        candidates = asyncio.run(_drive())
        candidate_dirs = {c.run_dir.resolve() for c in candidates}

        assert d_high.resolve() in candidate_dirs
        assert d_med.resolve() not in candidate_dirs
        assert d_unrec.resolve() not in candidate_dirs


# ---------------------------------------------------------------------------
# E-04 / V-04: TUI RunDetailsView RECONCILIATION block & markup escaping
# ---------------------------------------------------------------------------


class TestTuiRunDetailsReconciliation:
    def test_tui_run_details_view_renders_reconciliation_block_with_literal_markup(
        self, tmp_path: Path
    ) -> None:
        pytest.importorskip("textual")
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()

        d_rec = _make_lock_run(runs_dir, "tui10001")
        _write_json(
            d_rec / "reconciliation.json",
            _make_valid_sidecar_dict(
                run_id="tui10001",
                adapter="slurm",
                status=STATUS_CRASHED,
                reason="oom_killed",
                confidence="high",
                reconciled_at_utc=1764333000.0,
                detail="\x1b[31mKilled by [bold]x[/bold] cgroup limit\x1b[0m\nline2",
            ),
        )
        d_plain = _make_lock_run(
            runs_dir,
            "tui10002",
            started_at_utc=time.time() - 400.0,
            manifest_outcome="completed",
            manifest_exit_code=0,
        )
        (d_plain / ".pubrun.lock").unlink()

        rec_info = RunInfo(d_rec, keep_manifest=False)
        plain_info = RunInfo(d_plain, keep_manifest=False)

        async def _exercise() -> tuple[str, str]:
            app = PubrunTUIApp(output_dir=str(runs_dir))
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.pause()
                details = app.query_one("#details-view", RunDetailsView)

                details.display_run(rec_info)
                await pilot.pause()
                rec_rendered = str(details.query_one("#lbl-general-info").render())

                details.display_run(plain_info)
                await pilot.pause()
                plain_rendered = str(details.query_one("#lbl-general-info").render())
                return rec_rendered, plain_rendered

        rec_text, plain_text = asyncio.run(_exercise())

        assert "=== RECONCILIATION ===" in rec_text
        assert "Adapter:" in rec_text and "slurm" in rec_text
        assert "Status:" in rec_text and "crashed" in rec_text
        assert "Reason:" in rec_text and "oom_killed" in rec_text
        assert "Confidence:" in rec_text and "high" in rec_text
        assert "Reconciled at:" in rec_text
        assert "Detail:" in rec_text
        assert "[bold]x[/bold]" in rec_text
        assert "Killed by [bold]x[/bold] cgroup limit line2" in rec_text
        assert "\x1b" not in rec_text
        # Status in RUN IDENTITY still displays reconciled status cleanly
        assert "CRASHED" in rec_text
        # Run without a sidecar omits the RECONCILIATION block
        assert "=== RECONCILIATION ===" not in plain_text
