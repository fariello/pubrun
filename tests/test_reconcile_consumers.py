"""End-to-end behavioral tests for reconciliation.json downstream consumers.

Covers crash diagnostics (``diagnose_run``), reproducibility assessment
(``assess_run``), diagnostic reporting (``print_report``, ``build_show_payload``),
remote-lock cleanup (``_remote_lock_reconciled``, ``safe_delete_run_dir``,
``clean_runs``), CLI subprocesses (``inspect``, ``inspect --last-failed``,
``show``, ``clean``), ``manifest.json`` SHA-256 immutability, ``pubrun.reconcile``
import isolation, finalized-manifest precedence, and fail-closed safety guards.
"""
from __future__ import annotations

import hashlib
import io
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
from pubrun.report.diagnostics import build_show_payload, print_report
from pubrun.report.reproducibility import assess_run
from pubrun.status import (
    _remote_lock_reconciled,
    clean_runs,
    safe_delete_run_dir,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = str(REPO_ROOT / "src")


def _sha256_bytes(path: Path) -> str:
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


def _assert_rfc8259_json_safe(obj: Any) -> None:
    serialized = json.dumps(obj, allow_nan=False)
    assert isinstance(serialized, str)
    json.loads(serialized)


def _make_sidecar(
    *,
    run_id: Optional[str] = "run12345",
    adapter: str = "slurm",
    status: str = "crashed",
    reason: str = "oom_killed",
    confidence: str = "high",
    detail: Any = "Slurm job 9001 exceeded memory limit.",
    exit_code: Any = 137,
    signal: Any = 9,
    signal_name: Any = "SIGKILL",
    reconciled_at_utc: Optional[float] = None,
    ended_at_utc: Optional[float] = None,
    elapsed_seconds: Optional[float] = 42.5,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    now = time.time()
    rec: Dict[str, Any] = {
        "schema_version": "1.0",
        "record_type": "pubrun-reconciliation",
        "run_id": run_id,
        "reconciled_at_utc": now if reconciled_at_utc is None else reconciled_at_utc,
        "adapter": adapter,
        "status": status,
        "reason": reason,
        "confidence": confidence,
        "final": True,
        "detail": detail,
        "exit_code": exit_code,
        "signal": signal,
        "signal_name": signal_name,
        "started_at_utc": now - 100.0,
        "ended_at_utc": (now - 10.0) if ended_at_utc is None else ended_at_utc,
        "elapsed_seconds": elapsed_seconds,
        "evidence": {"source": adapter},
    }
    if extra:
        rec.update(extra)
    return rec


def _make_startup_manifest(
    *,
    run_id: str = "run12345",
    outcome: str = "running",
    hostname: str = "remote-compute-node-01.invalid",
    pid: int = 54321,
    exit_code: Optional[int] = None,
    started_at_utc: Optional[float] = None,
    scheduler_job_id: Optional[str] = "9001",
) -> Dict[str, Any]:
    start_ts = (time.time() - 120.0) if started_at_utc is None else started_at_utc
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "run": {"run_id": run_id},
        "status": {"outcome": outcome},
        "timing": {"started_at_utc": start_ts},
        "process": {"pid": pid},
        "host": {"hostname": hostname, "os_name": "Linux"},
        "python": {"version": "3.11.0"},
        "invocation": {
            "entrypoint_type": "script",
            "script": {"basename": "train.py", "path": "/work/train.py"},
            "argv": ["train.py"],
        },
        "signals": {},
    }
    if exit_code is not None:
        manifest["status"]["exit_code"] = exit_code
        manifest["signals"]["exit_code"] = exit_code
    if scheduler_job_id is not None:
        manifest["scheduler"] = {"kind": "slurm", "job_id": scheduler_job_id}
    return manifest


def _make_remote_lock(
    *,
    run_id: Optional[str] = "run12345",
    hostname: str = "remote-compute-node-01.invalid",
    pid: int = 54321,
    started_at_utc: Optional[float] = None,
    scheduler_job_id: Optional[str] = "9001",
) -> Dict[str, Any]:
    lock: Dict[str, Any] = {
        "pid": pid,
        "hostname": hostname,
        "started_at_utc": (time.time() - 120.0) if started_at_utc is None else started_at_utc,
        "script": "train.py",
        "cwd": "/work",
    }
    if run_id is not None:
        lock["run_id"] = run_id
    if scheduler_job_id is not None:
        lock["scheduler"] = {"kind": "slurm", "job_id": scheduler_job_id}
    return lock


def _create_run(
    runs_dir: Path,
    name: str,
    *,
    manifest: Optional[Dict[str, Any]] = None,
    lock: Optional[Dict[str, Any]] = None,
    sidecar: Optional[Dict[str, Any]] = None,
    stderr_text: Optional[str] = None,
) -> Path:
    run_dir = runs_dir / name
    run_dir.mkdir(parents=True, exist_ok=True)
    if manifest is not None:
        _write_json(run_dir / "manifest.json", manifest)
    if lock is not None:
        _write_json(run_dir / ".pubrun.lock", lock)
    if sidecar is not None:
        _write_json(run_dir / "reconciliation.json", sidecar)
    if stderr_text is not None:
        (run_dir / "stderr.log").write_text(stderr_text, encoding="utf-8")
    return run_dir


# ---------------------------------------------------------------------------
# E-01 / V-01: crash_diag.diagnose_run reconciliation support
# ---------------------------------------------------------------------------


class TestCrashDiagReconciliation:
    def test_remote_slurm_oom_killed_startup_manifest(self, tmp_path: Path) -> None:
        manifest = _make_startup_manifest(run_id="oom00001", outcome="running")
        sidecar = _make_sidecar(
            run_id="oom00001",
            adapter="slurm",
            status="crashed",
            reason="oom_killed",
            confidence="high",
            exit_code=137,
            signal=9,
            signal_name="SIGKILL",
            detail="Slurm job 9001 was OOM-killed (OUT_OF_MEMORY).",
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-120000-oom00001",
            manifest=manifest,
            lock=_make_remote_lock(run_id="oom00001"),
            sidecar=sidecar,
        )
        manifest_path = run_dir / "manifest.json"
        before_hash = _sha256_bytes(manifest_path)

        diag = diagnose_run(run_dir, manifest)
        _assert_rfc8259_json_safe(diag)
        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert "reconciliation.json" in diag["evidence_sources_checked"]
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["evidence_basis"] == "observed"
        assert diag["top_cause"]["confidence"] == "high"
        rule_ids = [c["rule_id"] for c in diag["candidates"]]
        assert all(rid in RULE_IDS for rid in rule_ids)
        assert len(rule_ids) == len(set(rule_ids))
        assert _sha256_bytes(manifest_path) == before_hash

    def test_remote_slurm_timeout_and_deduplication_with_log(self, tmp_path: Path) -> None:
        manifest = _make_startup_manifest(run_id="tmo00001", outcome="running")
        sidecar = _make_sidecar(
            run_id="tmo00001",
            adapter="slurm",
            status="crashed",
            reason="timeout",
            confidence="high",
            exit_code=143,
            signal=15,
            signal_name="SIGTERM",
            detail="Slurm job 9001 hit wall-time limit (TIMEOUT).",
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-120100-tmo00001",
            manifest=manifest,
            lock=_make_remote_lock(run_id="tmo00001"),
            sidecar=sidecar,
            stderr_text="slurmstepd: error: *** JOB 9001 CANCELLED DUE TO TIME LIMIT ***\n",
        )
        diag = diagnose_run(run_dir, manifest)
        _assert_rfc8259_json_safe(diag)
        assert diag["applicable"] is True
        assert diag["top_cause"]["rule_id"] == "timeout"
        timeout_cands = [c for c in diag["candidates"] if c["rule_id"] == "timeout"]
        assert len(timeout_cands) == 1
        ev_sources = {e["source"] for e in timeout_cands[0]["evidence"]}
        assert "reconciliation.json" in ev_sources
        assert "stderr.log" in ev_sources

    def test_squeue_fallback_preserves_medium_confidence(self, tmp_path: Path) -> None:
        manifest = _make_startup_manifest(run_id="med00001", outcome="running")
        sidecar = _make_sidecar(
            run_id="med00001",
            adapter="slurm",
            status="crashed",
            reason="oom_killed",
            confidence="medium",
            exit_code=None,
            signal=None,
            signal_name=None,
            detail="Slurm job 9001 reported OUT_OF_MEMORY in squeue fallback.",
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-120200-med00001",
            manifest=manifest,
            sidecar=sidecar,
        )
        diag = diagnose_run(run_dir, manifest)
        assert diag["applicable"] is True
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["evidence_basis"] == "observed"
        assert diag["top_cause"]["confidence"] == "medium"

    @pytest.mark.parametrize("reason", ["cancelled", "preempted"])
    def test_cancelled_and_preempted_map_to_signal_abort_without_duplicates(
        self, tmp_path: Path, reason: str
    ) -> None:
        manifest = _make_startup_manifest(run_id=f"sig-{reason}", outcome="running")
        sidecar = _make_sidecar(
            run_id=f"sig-{reason}",
            adapter="slurm",
            status="interrupted",
            reason=reason,
            confidence="high",
            exit_code=143,
            signal=15,
            signal_name="SIGTERM",
            detail=f"Slurm job 9001 {reason}.",
        )
        run_dir = _create_run(
            tmp_path,
            f"pubrun-20261128-120300-{reason}",
            manifest=manifest,
            sidecar=sidecar,
        )
        diag = diagnose_run(run_dir, manifest)
        assert diag["applicable"] is True
        sig_cands = [c for c in diag["candidates"] if c["rule_id"] == "signal_abort"]
        assert len(sig_cands) == 1
        assert any(e["source"] == "reconciliation.json" for e in sig_cands[0]["evidence"])
        assert all(c["rule_id"] in RULE_IDS for c in diag["candidates"])

    def test_local_cgroup_oom_startup_and_lock_only(self, tmp_path: Path) -> None:
        # Startup manifest + local cgroup OOM sidecar (medium shared-cgroup caveat)
        manifest = _make_startup_manifest(
            run_id="loc00001",
            outcome="running",
            hostname=get_hostname(),
            scheduler_job_id=None,
        )
        sidecar = _make_sidecar(
            run_id="loc00001",
            adapter="local",
            status="crashed",
            reason="oom_killed",
            confidence="medium",
            exit_code=None,
            signal=None,
            signal_name=None,
            detail="Linux cgroup reports OOM kill event.",
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-120400-loc00001",
            manifest=manifest,
            sidecar=sidecar,
        )
        diag = diagnose_run(run_dir, manifest)
        assert diag["applicable"] is True
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "medium"

        # Lock-only + local cgroup OOM sidecar (high confidence)
        lock_only_dir = _create_run(
            tmp_path,
            "pubrun-20261128-120401-loc00002",
            lock=_make_remote_lock(run_id="loc00002", hostname=get_hostname(), scheduler_job_id=None),
            sidecar=_make_sidecar(
                run_id="loc00002",
                adapter="local",
                status="crashed",
                reason="oom_killed",
                confidence="high",
                exit_code=137,
                signal=9,
                signal_name="SIGKILL",
            ),
        )
        diag_lock = diagnose_run(lock_only_dir, manifest=None, lock_data={"pid": 999999})
        assert diag_lock["applicable"] is True
        assert diag_lock["top_cause"]["rule_id"] == "host_oom"
        assert diag_lock["top_cause"]["confidence"] == "high"

    @pytest.mark.parametrize(
        "reason",
        ["failed", "node_fail", "host_rebooted", "process_missing", "custom_external_token"],
    )
    def test_non_specific_reasons_fall_back_with_sanitized_sidecar_evidence(
        self, tmp_path: Path, reason: str
    ) -> None:
        manifest = _make_startup_manifest(run_id=f"fb-{reason}", outcome="running")
        sidecar = _make_sidecar(
            run_id=f"fb-{reason}",
            adapter="slurm",
            status="crashed",
            reason=reason,
            confidence="high",
            exit_code=1,
            signal=None,
            signal_name=None,
            detail=f"\x1b[31mNode failure\x1b[0m\nreason={reason}\x07",
        )
        run_dir = _create_run(
            tmp_path,
            f"pubrun-20261128-120500-{reason}",
            manifest=manifest,
            sidecar=sidecar,
        )
        diag = diagnose_run(run_dir, manifest)
        assert diag["applicable"] is True
        assert diag["status"] == "inconclusive"
        assert diag["top_cause"]["rule_id"] == "unknown_crash"
        rec_evs = [
            e for e in diag["top_cause"]["evidence"] if e["source"] == "reconciliation.json"
        ]
        assert len(rec_evs) == 1
        assert "\x1b" not in rec_evs[0]["detail"]
        assert "\x07" not in rec_evs[0]["detail"]
        assert "\n" not in rec_evs[0]["detail"]

    def test_reconciled_completed_returns_not_applicable(self, tmp_path: Path) -> None:
        manifest = _make_startup_manifest(run_id="ok000001", outcome="running")
        sidecar = _make_sidecar(
            run_id="ok000001",
            adapter="slurm",
            status="completed",
            reason="completed",
            confidence="high",
            exit_code=0,
            signal=None,
            signal_name=None,
            detail="Slurm job 9001 completed with exit code 0.",
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-120600-ok000001",
            manifest=manifest,
            lock=_make_remote_lock(run_id="ok000001"),
            sidecar=sidecar,
        )
        diag = diagnose_run(run_dir, manifest, run_status="crashed")
        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"
        assert diag["candidates"] == []

    def test_finalized_manifest_and_invalid_or_symlink_sidecar_ignored(
        self, tmp_path: Path
    ) -> None:
        # Finalized completed manifest with stray oom_killed sidecar -> still not applicable.
        m_done = _make_startup_manifest(run_id="fin00001", outcome="completed", exit_code=0)
        d_done = _create_run(
            tmp_path,
            "pubrun-20261128-120700-fin00001",
            manifest=m_done,
            sidecar=_make_sidecar(run_id="fin00001", status="crashed", reason="oom_killed"),
        )
        diag_done = diagnose_run(d_done, m_done)
        assert diag_done["applicable"] is False

        # Finalized failed manifest with stray oom_killed sidecar -> ignores sidecar.
        m_fail = _make_startup_manifest(run_id="fin00002", outcome="failed", exit_code=1)
        d_fail = _create_run(
            tmp_path,
            "pubrun-20261128-120701-fin00002",
            manifest=m_fail,
            sidecar=_make_sidecar(run_id="fin00002", status="crashed", reason="oom_killed"),
        )
        diag_fail = diagnose_run(d_fail, m_fail)
        assert diag_fail["applicable"] is True
        assert "reconciliation.json" not in diag_fail["evidence_sources_checked"]
        assert diag_fail["top_cause"]["rule_id"] == "unknown_crash"

        # Malformed JSON sidecar -> ignored (remote running manifest stays not applicable).
        m_run = _make_startup_manifest(run_id="bad00001", outcome="running")
        d_bad = _create_run(tmp_path, "pubrun-20261128-120702-bad00001", manifest=m_run)
        (d_bad / "reconciliation.json").write_text("{not valid json", encoding="utf-8")
        assert diagnose_run(d_bad, m_run)["applicable"] is False

        # Symlinked sidecar -> ignored.
        target_sidecar = _write_json(
            tmp_path / "external_rec.json",
            _make_sidecar(run_id="sym00001", status="crashed", reason="oom_killed"),
        )
        m_sym = _make_startup_manifest(run_id="sym00001", outcome="running")
        d_sym = _create_run(tmp_path, "pubrun-20261128-120703-sym00001", manifest=m_sym)
        os.symlink(target_sidecar, d_sym / "reconciliation.json")
        assert diagnose_run(d_sym, m_sym)["applicable"] is False


# ---------------------------------------------------------------------------
# E-02 / V-02: reproducibility.assess_run reconciliation support
# ---------------------------------------------------------------------------


class TestReproducibilityReconciliation:
    def test_unfinalized_manifest_reports_reconciled_status_and_metadata(
        self, tmp_path: Path
    ) -> None:
        manifest = _make_startup_manifest(run_id="rep00001", outcome="running")
        sidecar = _make_sidecar(
            run_id="rep00001",
            adapter="slurm",
            status="crashed",
            reason="oom_killed",
            confidence="high",
            exit_code=137,
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-121000-rep00001",
            manifest=manifest,
            sidecar=sidecar,
        )
        manifest_path = run_dir / "manifest.json"
        before_hash = _sha256_bytes(manifest_path)

        assessment = assess_run(manifest, manifest_path=str(manifest_path))
        _assert_rfc8259_json_safe(assessment)
        outcome_findings = [
            f for f in assessment["findings"] if f["code"] == "run_outcome_incomplete"
        ]
        assert len(outcome_findings) == 1
        f = outcome_findings[0]
        assert f["severity"] == "warn"
        assert "crashed" in f["message"]
        assert "slurm" in f["message"]
        assert "oom_killed" in f["message"]
        assert "137" in f["message"]
        assert "outcome is 'running'" not in f["message"]
        assert f["details"]["reconciled"] is True
        assert f["details"]["reconciliation_status"] == "crashed"
        assert f["details"]["reconciliation_reason"] == "oom_killed"
        assert f["details"]["reconciliation_adapter"] == "slurm"
        assert f["details"]["exit_code"] == 137
        assert _sha256_bytes(manifest_path) == before_hash

    def test_reconciled_completed_on_unfinalized_manifest_still_warns(
        self, tmp_path: Path
    ) -> None:
        manifest = _make_startup_manifest(run_id="rep00002", outcome="running")
        sidecar = _make_sidecar(
            run_id="rep00002",
            adapter="slurm",
            status="completed",
            reason="completed",
            confidence="high",
            exit_code=0,
            signal=None,
            signal_name=None,
        )
        run_dir = _create_run(
            tmp_path,
            "pubrun-20261128-121100-rep00002",
            manifest=manifest,
            sidecar=sidecar,
        )
        assessment = assess_run(manifest, manifest_path=str(run_dir / "manifest.json"))
        outcome_findings = [
            f for f in assessment["findings"] if f["code"] == "run_outcome_incomplete"
        ]
        assert len(outcome_findings) == 1
        f = outcome_findings[0]
        assert f["severity"] == "warn"
        assert "never finalized" in f["message"]
        assert "completed" in f["message"]
        assert f["details"]["reconciled"] is True
        assert f["details"]["reconciliation_status"] == "completed"
        assert f["details"]["exit_code"] == 0

    def test_finalized_manifest_and_invalid_sidecar_unchanged(self, tmp_path: Path) -> None:
        # Finalized failed manifest ignores stray sidecar.
        m_fail = _make_startup_manifest(run_id="rep00003", outcome="failed", exit_code=2)
        d_fail = _create_run(
            tmp_path,
            "pubrun-20261128-121200-rep00003",
            manifest=m_fail,
            sidecar=_make_sidecar(run_id="rep00003", status="crashed", reason="oom_killed"),
        )
        a_fail = assess_run(m_fail, manifest_path=str(d_fail / "manifest.json"))
        f_fail = [f for f in a_fail["findings"] if f["code"] == "run_outcome_incomplete"][0]
        assert "reconciled" not in f_fail["details"]
        assert f_fail["details"]["outcome"] == "failed"

        # Symlinked sidecar on running manifest -> ignored.
        target = _write_json(
            tmp_path / "ext_rec.json",
            _make_sidecar(run_id="rep00004", status="crashed", reason="oom_killed"),
        )
        m_run = _make_startup_manifest(run_id="rep00004", outcome="running")
        d_run = _create_run(tmp_path, "pubrun-20261128-121201-rep00004", manifest=m_run)
        os.symlink(target, d_run / "reconciliation.json")
        a_run = assess_run(m_run, manifest_path=str(d_run / "manifest.json"))
        f_run = [f for f in a_run["findings"] if f["code"] == "run_outcome_incomplete"][0]
        assert "reconciled" not in f_run["details"]
        assert f_run["details"]["outcome"] == "running"


# ---------------------------------------------------------------------------
# E-03 / V-03: status.py reconciled remote-lock cleanup & fail-closed guards
# ---------------------------------------------------------------------------


class TestCleanReconciledRemoteLocks:
    def test_high_confidence_matching_lock_run_id_deletes_without_force(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        reconciled_dir = _create_run(
            runs_dir,
            "pubrun-20261128-122000-cln00001",
            manifest=_make_startup_manifest(run_id="cln00001", outcome="running"),
            lock=_make_remote_lock(run_id="cln00001"),
            sidecar=_make_sidecar(run_id="cln00001", confidence="high", status="crashed"),
        )
        assert _remote_lock_reconciled(reconciled_dir) is True

        deleted = clean_runs(
            output_dir=str(runs_dir),
            status_filter="crashed",
            yes=True,
            force_remote_locks=False,
        )
        out = capsys.readouterr().out
        assert deleted == 1
        assert not reconciled_dir.exists()
        assert (
            "Note: included 1 remote-locked run(s) because reconciliation.json confirms the job ended."
            in out
        )

    def test_high_confidence_falls_back_to_manifest_run_id_when_lock_omits_it(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        run_dir = _create_run(
            runs_dir,
            "pubrun-20261128-122100-cln00002",
            manifest=_make_startup_manifest(run_id="cln00002", outcome="running"),
            lock=_make_remote_lock(run_id=None),
            sidecar=_make_sidecar(run_id="cln00002", confidence="high", status="crashed"),
        )
        assert _remote_lock_reconciled(run_dir) is True
        ok, reason = safe_delete_run_dir(run_dir, runs_dir, force_remote_locks=False)
        assert ok is True
        assert reason is None
        assert not run_dir.exists()

    def test_refuses_medium_low_mismatched_missing_corrupt_symlink_and_unreconciled(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()

        # 1. Unreconciled remote lock
        d_unrec = _create_run(
            runs_dir,
            "pubrun-20261128-122201-unrec001",
            lock=_make_remote_lock(run_id="unrec001"),
        )
        # 2. Medium confidence (squeue fallback)
        d_med = _create_run(
            runs_dir,
            "pubrun-20261128-122202-med00001",
            lock=_make_remote_lock(run_id="med00001"),
            sidecar=_make_sidecar(run_id="med00001", confidence="medium", status="crashed"),
        )
        # 3. Low confidence
        d_low = _create_run(
            runs_dir,
            "pubrun-20261128-122203-low00001",
            lock=_make_remote_lock(run_id="low00001"),
            sidecar=_make_sidecar(run_id="low00001", confidence="low", status="crashed"),
        )
        # 4. Missing run_id in sidecar
        d_noid = _create_run(
            runs_dir,
            "pubrun-20261128-122204-noid0001",
            lock=_make_remote_lock(run_id="noid0001"),
            sidecar=_make_sidecar(run_id=None, confidence="high", status="crashed"),
        )
        # 5. Mismatched run_id (lock has mis00001, sidecar has other999)
        d_mis = _create_run(
            runs_dir,
            "pubrun-20261128-122205-mis00001",
            manifest=_make_startup_manifest(run_id="other999", outcome="running"),
            lock=_make_remote_lock(run_id="mis00001"),
            sidecar=_make_sidecar(run_id="other999", confidence="high", status="crashed"),
        )
        # 6. Malformed JSON sidecar
        d_bad = _create_run(
            runs_dir,
            "pubrun-20261128-122206-bad00001",
            lock=_make_remote_lock(run_id="bad00001"),
        )
        (d_bad / "reconciliation.json").write_text("{corrupt", encoding="utf-8")
        # 7. Symlinked sidecar
        ext_rec = _write_json(
            tmp_path / "ext_sidecar.json",
            _make_sidecar(run_id="sym00001", confidence="high", status="crashed"),
        )
        d_sym = _create_run(
            runs_dir,
            "pubrun-20261128-122207-sym00001",
            lock=_make_remote_lock(run_id="sym00001"),
        )
        os.symlink(ext_rec, d_sym / "reconciliation.json")

        for d in (d_unrec, d_med, d_low, d_noid, d_mis, d_bad, d_sym):
            assert _remote_lock_reconciled(d) is False
            ok, reason = safe_delete_run_dir(d, runs_dir, force_remote_locks=False)
            assert ok is False
            assert reason and "remote host" in reason
            assert d.exists()

        # Also verify clean_runs skips medium/low/mismatched/unreconciled and prints skip note.
        deleted = clean_runs(
            output_dir=str(runs_dir),
            status_filter="crashed",
            yes=True,
            force_remote_locks=False,
        )
        out = capsys.readouterr().out
        assert deleted == 0
        assert "skipped" in out and "unverified remote-host lock" in out

    def test_non_bypassable_guards_remain_strictly_refused(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        outside_dir = tmp_path / "outside"
        outside_dir.mkdir()

        # 1. Symlinked run directory
        real_target = _create_run(
            outside_dir,
            "pubrun-20261128-122301-real0001",
            lock=_make_remote_lock(run_id="real0001"),
            sidecar=_make_sidecar(run_id="real0001", confidence="high"),
        )
        sym_run = runs_dir / "pubrun-20261128-122301-real0001"
        os.symlink(real_target, sym_run)
        ok, reason = safe_delete_run_dir(sym_run, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "not a regular directory" in reason

        # 2. Path escape
        ok, reason = safe_delete_run_dir(real_target, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "escapes" in reason

        # 3. Symlinked lock file
        ext_lock = _write_json(tmp_path / "ext.lock", _make_remote_lock(run_id="slk00001"))
        d_slk = _create_run(
            runs_dir,
            "pubrun-20261128-122302-slk00001",
            sidecar=_make_sidecar(run_id="slk00001", confidence="high"),
        )
        os.symlink(ext_lock, d_slk / ".pubrun.lock")
        ok, reason = safe_delete_run_dir(d_slk, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "symlink" in reason

        # 4. Unreadable/corrupt lock
        d_corrupt = _create_run(
            runs_dir,
            "pubrun-20261128-122303-crp00001",
            sidecar=_make_sidecar(run_id="crp00001", confidence="high"),
        )
        (d_corrupt / ".pubrun.lock").write_text("{corrupt lock", encoding="utf-8")
        ok, reason = safe_delete_run_dir(d_corrupt, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "unreadable or corrupt" in reason

        # 5. Active local PID
        d_alive = _create_run(
            runs_dir,
            "pubrun-20261128-122304-alv00001",
            lock={
                "run_id": "alv00001",
                "pid": os.getpid(),
                "hostname": get_hostname(),
                "started_at_utc": time.time(),
            },
            sidecar=_make_sidecar(run_id="alv00001", confidence="high"),
        )
        ok, reason = safe_delete_run_dir(d_alive, runs_dir, force_remote_locks=True)
        assert ok is False
        assert reason and "active local process" in reason

    def test_cli_clean_deletes_high_confidence_and_keeps_medium(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()
        d_high = _create_run(
            runs_dir,
            "pubrun-20261128-122401-clnhigh1",
            manifest=_make_startup_manifest(run_id="clnhigh1", outcome="running"),
            lock=_make_remote_lock(run_id="clnhigh1"),
            sidecar=_make_sidecar(run_id="clnhigh1", confidence="high", status="crashed"),
        )
        d_med = _create_run(
            runs_dir,
            "pubrun-20261128-122402-clnmed01",
            manifest=_make_startup_manifest(run_id="clnmed01", outcome="running"),
            lock=_make_remote_lock(run_id="clnmed01"),
            sidecar=_make_sidecar(
                run_id="clnmed01",
                confidence="medium",
                status="crashed",
                exit_code=None,
                signal=None,
                signal_name=None,
            ),
        )
        env = _clean_cli_env(tmp_path)
        proc = _run_cli(
            ["clean", "--dir", str(runs_dir), "--status", "crashed", "--yes"],
            cwd=tmp_path,
            env=env,
        )
        assert proc.returncode == 0, proc.stderr
        assert not d_high.exists()
        assert d_med.exists()
        assert (
            "Note: included 1 remote-locked run(s) because reconciliation.json confirms the job ended."
            in proc.stdout
        )
        assert "skipped 1 run with an unverified remote-host lock" in proc.stdout


# ---------------------------------------------------------------------------
# E-04 / V-04: diagnostics.print_report & build_show_payload + CLI show
# ---------------------------------------------------------------------------


class TestShowReconciliation:
    def test_print_report_and_build_show_payload_reconciled_and_unreconciled(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        manifest = _make_startup_manifest(run_id="shw00001", outcome="running")
        sidecar = _make_sidecar(
            run_id="shw00001",
            adapter="slurm",
            status="crashed",
            reason="oom_killed",
            confidence="high",
            exit_code=137,
            signal=9,
            signal_name="SIGKILL",
            detail="\x1b[31mSlurm job 9001 OOM killed\x1b[0m\nline2",
        )
        run_dir = _create_run(
            runs_dir,
            "pubrun-20261128-123000-shw00001",
            manifest=manifest,
            lock=_make_remote_lock(run_id="shw00001"),
            sidecar=sidecar,
        )
        manifest_path = run_dir / "manifest.json"
        before_hash = _sha256_bytes(manifest_path)

        # Library print_report
        buf = io.StringIO()
        print_report(str(manifest_path), depth="basic", utc=True, out=buf)
        text = buf.getvalue()
        assert "crashed (reconciled)" in text
        assert "(137)" in text
        assert "Reconciled" in text
        assert "slurm" in text
        assert "reason=oom_killed" in text
        assert "confidence=high" in text
        assert "Slurm job 9001 OOM killed line2" in text
        assert "\x1b" not in text
        assert "[CRASH ]" in text
        assert "Host Out of Memory" in text

        # Library build_show_payload (mode == "run")
        payload, _warnings = build_show_payload(str(manifest_path), depth="standard")
        _assert_rfc8259_json_safe(payload)
        assert payload["mode"] == "run"
        assert payload["effective_status"] == "crashed"
        rec_obj = payload["reconciliation"]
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
        assert rec_obj["adapter"] == "slurm"
        assert rec_obj["status"] == "crashed"
        assert rec_obj["reason"] == "oom_killed"
        assert rec_obj["confidence"] == "high"
        assert rec_obj["sidecar"] == "reconciliation.json"
        assert "\x1b" not in rec_obj["detail"]
        assert payload["manifest"]["status"]["outcome"] == "running"
        assert _sha256_bytes(manifest_path) == before_hash

        # Section mode must NOT include run-level effective_status / reconciliation keys.
        env_payload, _ = build_show_payload(str(manifest_path), section="env")
        assert env_payload["mode"] == "section"
        assert "effective_status" not in env_payload
        assert "reconciliation" not in env_payload

        # Unreconciled completed run -> effective_status from manifest, reconciliation is None.
        m_ok = _make_startup_manifest(run_id="shw00002", outcome="completed", exit_code=0)
        d_ok = _create_run(runs_dir, "pubrun-20261128-123100-shw00002", manifest=m_ok)
        ok_payload, _ = build_show_payload(str(d_ok / "manifest.json"), depth="basic")
        _assert_rfc8259_json_safe(ok_payload)
        assert ok_payload["effective_status"] == "completed"
        assert ok_payload["reconciliation"] is None

        # Non-string text fields in sidecar normalized to None.
        d_nonstr = _create_run(
            runs_dir,
            "pubrun-20261128-123200-shw00003",
            manifest=_make_startup_manifest(run_id="shw00003", outcome="running"),
            sidecar=_make_sidecar(
                run_id="shw00003",
                confidence=123,  # type: ignore[arg-type]
                detail=["not", "a", "string"],
            ),
        )
        ns_payload, _ = build_show_payload(str(d_nonstr / "manifest.json"), depth="basic")
        _assert_rfc8259_json_safe(ns_payload)
        assert ns_payload["reconciliation"]["confidence"] is None
        assert ns_payload["reconciliation"]["detail"] is None

    def test_cli_show_text_and_json_on_reconciled_run(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _create_run(
            runs_dir,
            "pubrun-20261128-123500-shwcli01",
            manifest=_make_startup_manifest(run_id="shwcli01", outcome="running"),
            lock=_make_remote_lock(run_id="shwcli01"),
            sidecar=_make_sidecar(
                run_id="shwcli01",
                adapter="slurm",
                status="crashed",
                reason="oom_killed",
                confidence="high",
                exit_code=137,
            ),
        )
        manifest_path = run_dir / "manifest.json"
        before_hash = _sha256_bytes(manifest_path)
        env = _clean_cli_env(tmp_path)

        proc_text = _run_cli(["show", str(run_dir)], cwd=tmp_path, env=env)
        assert proc_text.returncode == 0, proc_text.stderr
        assert "crashed (reconciled)" in proc_text.stdout
        assert "Reconciled" in proc_text.stdout
        assert "[CRASH ]" in proc_text.stdout

        proc_json = _run_cli(["show", str(run_dir), "--json"], cwd=tmp_path, env=env)
        assert proc_json.returncode == 0, proc_json.stderr
        data = json.loads(proc_json.stdout)
        _assert_rfc8259_json_safe(data)
        assert data["effective_status"] == "crashed"
        assert data["reconciliation"]["sidecar"] == "reconciliation.json"
        assert data["manifest"]["status"]["outcome"] == "running"
        assert _sha256_bytes(manifest_path) == before_hash


# ---------------------------------------------------------------------------
# E-05 / V-05: CLI inspect (--last-failed / direct) & lock-only show
# ---------------------------------------------------------------------------


class TestCliInspectAndLockOnlyReconciliation:
    def test_cli_inspect_last_failed_and_direct_startup_manifest(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = _create_run(
            runs_dir,
            "pubrun-20261128-124000-ins00001",
            manifest=_make_startup_manifest(run_id="ins00001", outcome="running"),
            lock=_make_remote_lock(run_id="ins00001"),
            sidecar=_make_sidecar(
                run_id="ins00001",
                adapter="slurm",
                status="crashed",
                reason="oom_killed",
                confidence="high",
                exit_code=137,
                signal=9,
                signal_name="SIGKILL",
            ),
        )
        manifest_path = run_dir / "manifest.json"
        before_hash = _sha256_bytes(manifest_path)
        env = _clean_cli_env(tmp_path)

        for args in (
            ["inspect", "--dir", str(runs_dir), "--last-failed", "--json"],
            ["inspect", "--dir", str(runs_dir), str(run_dir), "--json"],
        ):
            proc = _run_cli(args, cwd=tmp_path, env=env)
            assert proc.returncode == 0, proc.stderr
            data = json.loads(proc.stdout)
            _assert_rfc8259_json_safe(data)
            diag = data["crash_diagnosis"]
            assert diag["applicable"] is True
            assert diag["top_cause"]["rule_id"] == "host_oom"
            assert "reconciliation.json" in diag["evidence_sources_checked"]
            outcome_f = [f for f in data["findings"] if f["code"] == "run_outcome_incomplete"]
            assert len(outcome_f) == 1
            assert outcome_f[0]["details"]["reconciled"] is True
            assert _sha256_bytes(manifest_path) == before_hash

    def test_cli_lock_only_timeout_and_completed_runs(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        now = time.time()

        # Older lock-only timeout crash
        d_timeout = _create_run(
            runs_dir,
            "pubrun-20261128-124100-lktmo001",
            lock=_make_remote_lock(run_id="lktmo001", started_at_utc=now - 300.0),
            sidecar=_make_sidecar(
                run_id="lktmo001",
                adapter="slurm",
                status="crashed",
                reason="timeout",
                confidence="high",
                exit_code=143,
                signal=15,
                signal_name="SIGTERM",
                detail="\x1b[33mJob 9001 hit walltime\x1b[0m",
            ),
        )
        # Newer lock-only run reconciled as completed
        d_done = _create_run(
            runs_dir,
            "pubrun-20261128-124200-lkok0001",
            lock=_make_remote_lock(run_id="lkok0001", started_at_utc=now - 100.0),
            sidecar=_make_sidecar(
                run_id="lkok0001",
                adapter="slurm",
                status="completed",
                reason="completed",
                confidence="high",
                exit_code=0,
                signal=None,
                signal_name=None,
                detail="\x1b[32mJob 9002 finished cleanly\x1b[0m",
            ),
        )

        env = _clean_cli_env(tmp_path)

        # --last-failed skips the newer completed lock-only run and selects the timeout run.
        proc_lf = _run_cli(
            ["inspect", "--dir", str(runs_dir), "--last-failed", "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_lf.returncode == 0, proc_lf.stderr
        lf_data = json.loads(proc_lf.stdout)
        assert lf_data["crash_diagnosis"]["applicable"] is True
        assert lf_data["crash_diagnosis"]["top_cause"]["rule_id"] == "timeout"
        assert "reconciliation.json" in lf_data["crash_diagnosis"]["evidence_sources_checked"]

        # Direct inspect on lock-only reconciled completed run -> applicable == False, not mislabeled crashed.
        proc_ok = _run_cli(
            ["inspect", "--dir", str(runs_dir), str(d_done), "--json"],
            cwd=tmp_path,
            env=env,
        )
        assert proc_ok.returncode == 0, proc_ok.stderr
        ok_data = json.loads(proc_ok.stdout)
        _assert_rfc8259_json_safe(ok_data)
        assert ok_data["crash_diagnosis"]["applicable"] is False
        assert ok_data["crash_diagnosis"]["status"] == "not_applicable"
        assert "crashed" not in ok_data["summary"].lower()

        # Lock-only show on reconciled completed run -> COMPLETED (reconciled), no CRASHED, no [CRASH ] banner.
        proc_show_ok = _run_cli(
            ["show", "--dir", str(runs_dir), str(d_done)],
            cwd=tmp_path,
            env=env,
        )
        assert proc_show_ok.returncode == 1
        assert "COMPLETED (reconciled)" in proc_show_ok.stderr
        assert "Status: CRASHED" not in proc_show_ok.stderr
        assert "Reconciled: adapter=slurm, reason=completed, confidence=high" in proc_show_ok.stderr
        assert "Job 9002 finished cleanly" in proc_show_ok.stderr
        assert "\x1b" not in proc_show_ok.stderr
        assert "[CRASH ]" not in proc_show_ok.stderr
        assert not (d_done / "manifest.json").exists()

        # Lock-only show on reconciled timeout run -> CRASHED (reconciled), sanitized detail, [CRASH ] banner.
        proc_show_tmo = _run_cli(
            ["show", "--dir", str(runs_dir), str(d_timeout)],
            cwd=tmp_path,
            env=env,
        )
        assert proc_show_tmo.returncode == 1
        assert "CRASHED (reconciled)" in proc_show_tmo.stderr
        assert "Reconciled: adapter=slurm, reason=timeout, confidence=high" in proc_show_tmo.stderr
        assert "Job 9001 hit walltime" in proc_show_tmo.stderr
        assert "\x1b" not in proc_show_tmo.stderr
        assert "[CRASH ]" in proc_show_tmo.stderr
        assert not (d_timeout / "manifest.json").exists()


# ---------------------------------------------------------------------------
# E-06 / V-06: pubrun.reconcile import isolation across plain consumers
# ---------------------------------------------------------------------------


class TestReconcileImportIsolation:
    def test_plain_status_show_inspect_and_clean_never_import_reconcile(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "target_runs"
        run_dir = _create_run(
            runs_dir,
            "pubrun-20261128-125000-iso00001",
            manifest=_make_startup_manifest(run_id="iso00001", outcome="running"),
            lock=_make_remote_lock(run_id="iso00001"),
            sidecar=_make_sidecar(
                run_id="iso00001",
                adapter="slurm",
                status="crashed",
                reason="oom_killed",
                confidence="high",
                exit_code=137,
                signal=9,
                signal_name="SIGKILL",
            ),
        )

        probe_script = f"""
import io, json, sys
from pathlib import Path
from pubrun import __main__ as cli_main
from pubrun.status import scan_runs, clean_runs
from pubrun.report.crash_diag import diagnose_run
from pubrun.report.reproducibility import assess_run
from pubrun.report.diagnostics import build_show_payload, print_report

runs_dir = Path({str(runs_dir)!r})
run_dir = Path({str(run_dir)!r})
manifest_path = run_dir / "manifest.json"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

# 1. Plain status scan + CLI dispatch
runs = scan_runs(str(runs_dir))
assert len(runs) == 1 and runs[0].reconciled is True
cli_main.main(["pubrun", "status", "--dir", str(runs_dir)])

# 2. Show text + JSON (library + CLI dispatch)
buf = io.StringIO()
print_report(str(manifest_path), depth="basic", out=buf)
payload, _ = build_show_payload(str(manifest_path), depth="standard")
assert payload["effective_status"] == "crashed"
cli_main.main(["pubrun", "show", "--dir", str(runs_dir), str(run_dir)])
cli_main.main(["pubrun", "show", "--dir", str(runs_dir), str(run_dir), "--json"])

# 3. Inspect engines + CLI dispatch
assessment = assess_run(manifest, manifest_path=str(manifest_path))
diag = diagnose_run(run_dir, manifest)
assert diag["applicable"] is True and diag["top_cause"]["rule_id"] == "host_oom"
cli_main.main(["pubrun", "inspect", "--dir", str(runs_dir), "--last-failed", "--json"])

# 4. Plain clean CLI dispatch (deletes high-confidence reconciled remote-locked run)
cli_main.main(["pubrun", "clean", "--dir", str(runs_dir), "--status", "crashed", "--yes"])
assert not run_dir.exists()

leaked = [m for m in sys.modules if m == "pubrun.reconcile" or m.startswith("pubrun.reconcile.")]
assert not leaked, f"Unexpected pubrun.reconcile import(s): {{leaked}}"
print("ISOLATION_OK")
"""
        env = _clean_cli_env(tmp_path)
        env["PUBRUN_DISABLE"] = "1"
        proc = subprocess.run(
            [sys.executable, "-c", probe_script],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
        assert "ISOLATION_OK" in proc.stdout
