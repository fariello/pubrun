"""Unit, security/confinement, cross-platform, and JSON Schema conformance tests
for ``pubrun.reconcile.local.LocalReconciliationAdapter``.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

from pubrun.reconcile import (
    RECONCILIATION_FILENAME,
    AdapterRegistry,
    ReconciliationAdapter,
    ReconciliationCandidate,
    load_reconciliation,
    reconcile_runs,
)
from pubrun.reconcile.local import (
    LocalReconciliationAdapter,
    _resolve_confined_cgroup_dir,
    _valid_finite_float,
    _valid_nonneg_int,
    _valid_pid,
)

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1] / "schemas" / "reconciliation.schema.json"
)
_SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")

_BOOT_UUID_OLD = "11111111-2222-3333-4444-555555555555"
_BOOT_UUID_NEW = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
_UID_CGROUP_PATH = "/user.slice/user-1042.slice/session-77.scope"


def _load_schema() -> Dict[str, Any]:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_text(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _write_json(path: Path, data: Any) -> Path:
    return _write_text(path, json.dumps(data, indent=2) + "\n")


def _make_candidate(
    tmp_path: Path,
    name: str = "run-1",
    *,
    run_id: Optional[str] = "abc12345",
    pid: Any = 4242,
    hostname: Any = "node-alpha",
    started_at_utc: Any = 1732800000.0,
    raw_script: Optional[str] = "train.py",
    boot_id: Optional[str] = None,
    cgroup_version: Optional[int] = None,
    cgroup_path: Optional[str] = None,
    cgroup_oom_kill_start: Optional[int] = None,
    cgroup_oom_group_kill_start: Optional[int] = None,
) -> ReconciliationCandidate:
    return ReconciliationCandidate(
        run_dir=tmp_path / name,
        run_id=run_id,
        has_lock=True,
        pid=pid,
        hostname=hostname,
        started_at_utc=started_at_utc,
        raw_script=raw_script,
        boot_id=boot_id,
        cgroup_version=cgroup_version,
        cgroup_path=cgroup_path,
        cgroup_oom_kill_start=cgroup_oom_kill_start,
        cgroup_oom_group_kill_start=cgroup_oom_group_kill_start,
    )


def _make_adapter(
    tmp_path: Path,
    *,
    hostname: str = "node-alpha",
    alive: bool = False,
    same_process: bool = False,
    platform_name: str = "linux",
    proc_root: Optional[Path] = None,
    cgroup_v2_root: Optional[Path] = None,
    cgroup_v1_memory_root: Optional[Path] = None,
    hostname_fn: Optional[Any] = None,
    is_pid_alive_fn: Optional[Any] = None,
    is_same_process_fn: Optional[Any] = None,
) -> LocalReconciliationAdapter:
    return LocalReconciliationAdapter(
        proc_root=proc_root if proc_root is not None else tmp_path / "proc",
        cgroup_v2_root=(
            cgroup_v2_root if cgroup_v2_root is not None else tmp_path / "sys_cg2"
        ),
        cgroup_v1_memory_root=(
            cgroup_v1_memory_root
            if cgroup_v1_memory_root is not None
            else tmp_path / "sys_cg1_mem"
        ),
        hostname_fn=hostname_fn if hostname_fn is not None else (lambda: hostname),
        is_pid_alive_fn=(
            is_pid_alive_fn if is_pid_alive_fn is not None else (lambda _pid: alive)
        ),
        is_same_process_fn=(
            is_same_process_fn
            if is_same_process_fn is not None
            else (lambda _pid, _started, expected_script=None: same_process)
        ),
        platform_name=platform_name,
    )


# ---------------------------------------------------------------------------
# 1. Protocol compliance, scalar validators, host filtering, and batch guard
# ---------------------------------------------------------------------------


class TestProtocolAndHostFiltering:
    def test_protocol_compliance_and_priority(self, tmp_path: Path) -> None:
        adapter = _make_adapter(tmp_path)
        assert isinstance(adapter, ReconciliationAdapter)
        assert adapter.name == "local"
        assert adapter.priority == 20

        registry = AdapterRegistry()
        registry.register(adapter)
        assert registry.get("local") is adapter

    def test_scalar_validators_reject_bools_and_non_finite(self) -> None:
        assert _valid_pid(123) == 123
        assert _valid_pid(True) is None
        assert _valid_pid(False) is None
        assert _valid_pid(0) is None
        assert _valid_pid(-7) is None
        assert _valid_pid("123") is None
        assert _valid_pid(None) is None

        assert _valid_nonneg_int(0) == 0
        assert _valid_nonneg_int(5) == 5
        assert _valid_nonneg_int(-1) is None
        assert _valid_nonneg_int(True) is None
        assert _valid_nonneg_int(False) is None
        assert _valid_nonneg_int("0") is None

        assert _valid_finite_float(1732800000) == 1732800000.0
        assert _valid_finite_float(1732800000.5) == 1732800000.5
        assert _valid_finite_float(True) is None
        assert _valid_finite_float(False) is None
        assert _valid_finite_float(float("nan")) is None
        assert _valid_finite_float(float("inf")) is None
        assert _valid_finite_float(float("-inf")) is None
        assert _valid_finite_float("1732800000.0") is None

    def test_can_handle_host_and_identity_rules(self, tmp_path: Path) -> None:
        adapter = _make_adapter(tmp_path, hostname="node-alpha")

        assert adapter.can_handle(_make_candidate(tmp_path, hostname="node-alpha", pid=42))
        assert adapter.can_handle(_make_candidate(tmp_path, hostname="  node-alpha  ", pid=42))
        assert adapter.can_handle(_make_candidate(tmp_path, hostname="", pid=42))
        assert adapter.can_handle(_make_candidate(tmp_path, hostname="   ", pid=42))
        assert adapter.can_handle(_make_candidate(tmp_path, hostname=None, pid=42))
        assert adapter.can_handle(
            _make_candidate(tmp_path, hostname="node-alpha", pid=None, boot_id=_BOOT_UUID_OLD)
        )

        # Remote host is always rejected.
        assert not adapter.can_handle(
            _make_candidate(tmp_path, hostname="node-beta", pid=42, boot_id=_BOOT_UUID_OLD)
        )

        # Missing/invalid/bool PID without boot_id is rejected.
        for bad_pid in (None, 0, -5, True, False, "42"):
            assert not adapter.can_handle(
                _make_candidate(tmp_path, hostname="node-alpha", pid=bad_pid, boot_id=None)
            )
            assert not adapter.can_handle(
                _make_candidate(tmp_path, hostname="node-alpha", pid=bad_pid, boot_id="   ")
            )

    def test_direct_reconcile_batch_guard_skips_remote_host(self, tmp_path: Path) -> None:
        alive_calls: List[int] = []
        same_calls: List[Tuple[int, float, Optional[str]]] = []
        host_calls: List[int] = []

        def _host() -> str:
            host_calls.append(1)
            return "node-alpha"

        adapter = _make_adapter(
            tmp_path,
            hostname_fn=_host,
            is_pid_alive_fn=lambda pid: (alive_calls.append(pid) or True),
            is_same_process_fn=lambda pid, st, expected_script=None: (
                same_calls.append((pid, st, expected_script)) or True
            ),
        )

        remote = _make_candidate(
            tmp_path,
            "remote-run",
            hostname="node-remote",
            pid=999,
            boot_id=_BOOT_UUID_OLD,
            cgroup_version=2,
            cgroup_path=_UID_CGROUP_PATH,
        )
        local = _make_candidate(tmp_path, "local-run", hostname="node-alpha", pid=111)

        result = adapter.reconcile_batch([remote, local])
        assert remote.run_dir not in result.observations
        assert local.run_dir in result.observations
        assert alive_calls == [111]
        assert len(host_calls) == 1

    def test_missing_pid_with_matching_boot_id_leaves_unresolved_with_warning(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        _write_text(proc_root / "sys" / "kernel" / "random" / "boot_id", _BOOT_UUID_NEW + "\n")

        alive_calls: List[int] = []
        adapter = _make_adapter(
            tmp_path,
            proc_root=proc_root,
            is_pid_alive_fn=lambda pid: (alive_calls.append(pid) or False),
        )
        cand = _make_candidate(
            tmp_path,
            "no-pid-run",
            run_id="nopid01",
            pid=None,
            boot_id=_BOOT_UUID_NEW,
        )
        assert adapter.can_handle(cand)
        result = adapter.reconcile_batch([cand])
        assert result.observations == {}
        assert alive_calls == []
        assert len(result.warnings) == 1
        assert "nopid01" in result.warnings[0]
        assert _BOOT_UUID_NEW not in result.warnings[0]

    def test_empty_batch_skips_hostname_lookup(self, tmp_path: Path) -> None:
        called = False

        def _host() -> str:
            nonlocal called
            called = True
            return "node-alpha"

        adapter = _make_adapter(tmp_path, hostname_fn=_host)
        result = adapter.reconcile_batch([])
        assert result.observations == {}
        assert result.warnings == ()
        assert called is False


# ---------------------------------------------------------------------------
# 2. Linux host reboot detection (boot_id and /proc/stat btime fallback)
# ---------------------------------------------------------------------------


class TestHostRebootDetection:
    def test_boot_id_mismatch_beats_recycled_live_pid_and_hides_uuid(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        _write_text(proc_root / "sys" / "kernel" / "random" / "boot_id", _BOOT_UUID_NEW + "\n")

        alive_calls: List[int] = []
        same_calls: List[int] = []
        adapter = _make_adapter(
            tmp_path,
            proc_root=proc_root,
            is_pid_alive_fn=lambda pid: (alive_calls.append(pid) or True),
            is_same_process_fn=lambda pid, _s, expected_script=None: (
                same_calls.append(pid) or True
            ),
        )
        cand = _make_candidate(
            tmp_path,
            "rebooted-run",
            pid=5555,
            boot_id=_BOOT_UUID_OLD,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.adapter == "local"
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "host_rebooted"
        assert obs.confidence == "high"
        assert obs.ended_at_utc is None
        assert obs.evidence["boot_id_checked"] is True
        assert obs.evidence["boot_id_matched"] is False
        assert obs.evidence["pid_alive"] is None
        assert alive_calls == []
        assert same_calls == []

        serialized = json.dumps({"detail": obs.detail, "evidence": obs.evidence})
        assert _BOOT_UUID_OLD not in serialized
        assert _BOOT_UUID_NEW not in serialized

    def test_boot_id_mismatch_succeeds_even_without_pid(self, tmp_path: Path) -> None:
        proc_root = tmp_path / "proc"
        _write_text(proc_root / "sys" / "kernel" / "random" / "boot_id", _BOOT_UUID_NEW + "\n")

        adapter = _make_adapter(tmp_path, proc_root=proc_root)
        cand = _make_candidate(tmp_path, "rebooted-nopid", pid=None, boot_id=_BOOT_UUID_OLD)

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "host_rebooted"
        assert obs.confidence == "high"
        assert obs.evidence["pid"] is None

    def test_btime_fallback_triggers_outside_jitter_and_respects_5s_window(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        btime = 1732801000
        _write_text(
            proc_root / "stat",
            f"cpu  1 2 3 4\nintr 100\nbtime {btime}\nprocesses 50\n",
        )

        adapter = _make_adapter(tmp_path, proc_root=proc_root, alive=True, same_process=True)

        # Older than btime - 5.0 -> medium-confidence host_rebooted.
        before_boot = _make_candidate(
            tmp_path,
            "before-boot",
            pid=1001,
            started_at_utc=float(btime) - 5.1,
            boot_id=None,
        )
        # Exactly at boundary (btime - 5.0) -> within 5s jitter window, NOT rebooted.
        at_boundary = _make_candidate(
            tmp_path,
            "at-boundary",
            pid=1002,
            started_at_utc=float(btime) - 5.0,
            boot_id=None,
        )
        # Inside jitter window (btime - 2.0) -> NOT rebooted.
        inside_jitter = _make_candidate(
            tmp_path,
            "inside-jitter",
            pid=1003,
            started_at_utc=float(btime) - 2.0,
            boot_id=None,
        )
        # Non-finite and bool started_at_utc -> safely ignored (no reboot, no crash).
        nan_start = _make_candidate(
            tmp_path,
            "nan-start",
            pid=1004,
            started_at_utc=float("nan"),
            boot_id=None,
        )
        bool_start = _make_candidate(
            tmp_path,
            "bool-start",
            pid=1005,
            started_at_utc=True,
            boot_id=None,
        )

        result = adapter.reconcile_batch(
            [before_boot, at_boundary, inside_jitter, nan_start, bool_start]
        )

        obs_before = result.observations[before_boot.run_dir]
        assert obs_before.terminal is True
        assert obs_before.status == "crashed"
        assert obs_before.reason == "host_rebooted"
        assert obs_before.confidence == "medium"
        assert obs_before.ended_at_utc is None
        assert obs_before.evidence["boot_id_checked"] is False
        assert obs_before.evidence["boot_time_after_start"] is True

        for still_cand in (at_boundary, inside_jitter, nan_start, bool_start):
            obs = result.observations[still_cand.run_dir]
            assert obs.terminal is False
            assert obs.status == "running"
            assert obs.reason == "process_alive"

    def test_btime_fallback_when_proc_boot_id_unreadable(self, tmp_path: Path) -> None:
        proc_root = tmp_path / "proc"
        # No boot_id file in proc_root, only /proc/stat btime.
        _write_text(proc_root / "stat", "btime 1732802000\n")

        adapter = _make_adapter(tmp_path, proc_root=proc_root, alive=True, same_process=True)
        cand = _make_candidate(
            tmp_path,
            "proc-boot-id-missing",
            pid=2001,
            started_at_utc=1732801000.0,
            boot_id=_BOOT_UUID_OLD,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "host_rebooted"
        assert obs.confidence == "medium"
        assert obs.evidence["boot_time_after_start"] is True


# ---------------------------------------------------------------------------
# 3. Live process, dead PID, and recycled PID classification
# ---------------------------------------------------------------------------


class TestLivenessAndPidRecycling:
    def test_live_matching_process_emits_non_terminal_and_writes_no_sidecar(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-live"
        _write_json(
            run_dir / ".pubrun.lock",
            {
                "run_id": "live0001",
                "pid": 8888,
                "hostname": "node-alpha",
                "started_at_utc": 1732800000.0,
                "script": "train.py",
            },
        )

        seen_same_args: List[Tuple[int, float, Optional[str]]] = []
        adapter = _make_adapter(
            tmp_path,
            alive=True,
            is_same_process_fn=lambda pid, st, expected_script=None: (
                seen_same_args.append((pid, st, expected_script)) or True
            ),
        )
        registry = AdapterRegistry()
        registry.register(adapter)

        summary = reconcile_runs([run_dir], registry=registry, now_utc=1732800500.0)
        assert summary.still_running == 1
        assert summary.reconciled == 0
        assert not (run_dir / RECONCILIATION_FILENAME).exists()
        assert seen_same_args == [(8888, 1732800000.0, "train.py")]

    def test_live_exec_wrapper_pid_emits_non_terminal_and_writes_no_sidecar(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-exec-live"
        _write_json(
            run_dir / ".pubrun.lock",
            {
                "run_id": "execlive1",
                "pid": 8888,
                "wrapper_pid": 8887,
                "exec_wrapper": True,
                "hostname": "node-alpha",
                "started_at_utc": 1732800000.0,
                "script": "run_model.sh",
            },
        )

        adapter = _make_adapter(
            tmp_path,
            alive=True,
            is_same_process_fn=lambda pid, st, expected_script=None: pid == 8887,
        )
        registry = AdapterRegistry()
        registry.register(adapter)

        summary = reconcile_runs([run_dir], registry=registry, now_utc=1732800500.0)
        assert summary.still_running == 1
        assert summary.reconciled == 0
        assert not (run_dir / RECONCILIATION_FILENAME).exists()

    def test_recycled_pid_without_oom_classifies_process_missing(
        self, tmp_path: Path
    ) -> None:
        adapter = _make_adapter(tmp_path, alive=True, same_process=False)
        cand = _make_candidate(tmp_path, "recycled-run", pid=4321)

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "process_missing"
        assert obs.confidence == "high"
        assert obs.ended_at_utc is None
        assert obs.evidence["pid_alive"] is True
        assert obs.evidence["same_process"] is False
        assert "recycled" in obs.detail.lower()

    def test_recycled_pid_with_cgroup_oom_delta_classifies_oom_killed(
        self, tmp_path: Path
    ) -> None:
        cg2_root = tmp_path / "sys_cg2"
        _write_text(
            cg2_root / _UID_CGROUP_PATH.lstrip("/") / "memory.events",
            "low 0\nhigh 0\nmax 1\noom 1\noom_kill 1\noom_group_kill 0\n",
        )
        adapter = _make_adapter(
            tmp_path,
            cgroup_v2_root=cg2_root,
            alive=True,
            same_process=False,
        )
        cand = _make_candidate(
            tmp_path,
            "recycled-oom",
            pid=4321,
            cgroup_version=2,
            cgroup_path=_UID_CGROUP_PATH,
            cgroup_oom_kill_start=0,
            cgroup_oom_group_kill_start=0,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "oom_killed"
        assert obs.confidence == "high"
        assert obs.exit_code == 137
        assert obs.signal == 9
        assert obs.signal_name == "SIGKILL"
        assert obs.evidence["pid_alive"] is True
        assert obs.evidence["same_process"] is False
        assert obs.evidence["cgroup_oom_kill_delta"] == 1

    def test_dead_pid_does_not_call_is_same_process(self, tmp_path: Path) -> None:
        same_called = False

        def _same(_pid: int, _started: float, expected_script: Optional[str] = None) -> bool:
            nonlocal same_called
            same_called = True
            return True

        adapter = _make_adapter(tmp_path, alive=False, is_same_process_fn=_same)
        cand = _make_candidate(tmp_path, "dead-run", pid=7777)

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "process_missing"
        assert obs.evidence["pid_alive"] is False
        assert obs.evidence["same_process"] is False
        assert "absent" in obs.detail.lower()
        assert same_called is False


# ---------------------------------------------------------------------------
# 4. Linux cgroup v2 & v1 OOM detection, mountinfo fallback, and confinement
# ---------------------------------------------------------------------------


class TestLinuxCgroupOomDetection:
    def test_cgroup_v2_oom_kill_delta_and_privacy_hygiene(self, tmp_path: Path) -> None:
        cg2_root = tmp_path / "sys_cg2"
        _write_text(
            cg2_root / _UID_CGROUP_PATH.lstrip("/") / "memory.events",
            "low 0\nhigh 0\nmax 2\noom 1\noom_kill 1\noom_group_kill 0\n",
        )
        adapter = _make_adapter(tmp_path, cgroup_v2_root=cg2_root, alive=False)
        cand = _make_candidate(
            tmp_path,
            "v2-oom",
            cgroup_version=2,
            cgroup_path=_UID_CGROUP_PATH,
            cgroup_oom_kill_start=0,
            cgroup_oom_group_kill_start=0,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "oom_killed"
        assert obs.confidence == "high"
        assert obs.exit_code == 137
        assert obs.signal == 9
        assert obs.signal_name == "SIGKILL"
        assert obs.ended_at_utc is None
        assert obs.evidence["cgroup_version"] == 2
        assert obs.evidence["cgroup_oom_checked"] is True
        assert obs.evidence["cgroup_oom_detected"] is True
        assert obs.evidence["cgroup_oom_kill_start"] == 0
        assert obs.evidence["cgroup_oom_kill_end"] == 1
        assert obs.evidence["cgroup_oom_kill_delta"] == 1
        assert obs.evidence["cgroup_oom_group_kill_delta"] == 0
        assert obs.evidence["cgroup_shared_caveat"] is False

        serialized = json.dumps({"detail": obs.detail, "evidence": obs.evidence})
        assert _UID_CGROUP_PATH not in serialized
        assert "user-1042" not in serialized
        assert "session-77" not in serialized

    def test_cgroup_v2_oom_group_kill_delta_emits_high_confidence(
        self, tmp_path: Path
    ) -> None:
        cg2_root = tmp_path / "sys_cg2"
        _write_text(
            cg2_root / "job.scope" / "memory.events",
            "oom 1\noom_kill 0\noom_group_kill 1\n",
        )
        adapter = _make_adapter(tmp_path, cgroup_v2_root=cg2_root, alive=False)
        cand = _make_candidate(
            tmp_path,
            "v2-group-oom",
            cgroup_version=2,
            cgroup_path="/job.scope",
            cgroup_oom_kill_start=0,
            cgroup_oom_group_kill_start=0,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.reason == "oom_killed"
        assert obs.confidence == "high"
        assert obs.exit_code == 137
        assert obs.signal == 9
        assert obs.signal_name == "SIGKILL"
        assert obs.evidence["cgroup_oom_kill_delta"] == 0
        assert obs.evidence["cgroup_oom_group_kill_delta"] == 1
        assert obs.evidence["cgroup_shared_caveat"] is False

    @pytest.mark.parametrize(
        "events_content",
        [
            "oom 2\noom_kill 2\noom_group_kill 0\n",
            "oom 1\noom_kill 0\noom_group_kill 1\n",
        ],
    )
    def test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat(
        self, tmp_path: Path, events_content: str
    ) -> None:
        cg2_root = tmp_path / "sys_cg2"
        _write_text(cg2_root / "shared.slice" / "memory.events", events_content)
        adapter = _make_adapter(tmp_path, cgroup_v2_root=cg2_root, alive=False)
        cand = _make_candidate(
            tmp_path,
            "v2-nobaseline",
            cgroup_version=None,
            cgroup_path="/shared.slice",
            cgroup_oom_kill_start=None,
            cgroup_oom_group_kill_start=None,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "oom_killed"
        assert obs.confidence == "medium"
        assert obs.exit_code is None
        assert obs.signal is None
        assert obs.signal_name is None
        assert obs.ended_at_utc is None
        assert obs.evidence["cgroup_oom_detected"] is True
        assert obs.evidence["cgroup_shared_caveat"] is True
        assert "baseline" in obs.detail.lower()
        assert "shared cgroup" in obs.detail.lower()

    def test_cgroup_v1_oom_control_exact_key_matching(self, tmp_path: Path) -> None:
        cg1_root = tmp_path / "sys_cg1_mem"
        _write_text(
            cg1_root / "job_oom" / "memory.oom_control",
            "oom_kill_disable 0\nunder_oom 0\noom_kill 1\n",
        )
        _write_text(
            cg1_root / "job_disabled" / "memory.oom_control",
            "oom_kill_disable 1\nunder_oom 0\noom_kill 0\n",
        )
        adapter = _make_adapter(tmp_path, cgroup_v1_memory_root=cg1_root, alive=False)

        oom_cand = _make_candidate(
            tmp_path,
            "v1-oom",
            cgroup_version=1,
            cgroup_path="/job_oom",
            cgroup_oom_kill_start=0,
        )
        disabled_with_base = _make_candidate(
            tmp_path,
            "v1-disabled-base",
            cgroup_version=1,
            cgroup_path="/job_disabled",
            cgroup_oom_kill_start=0,
        )
        disabled_no_base = _make_candidate(
            tmp_path,
            "v1-disabled-nobase",
            cgroup_version=1,
            cgroup_path="/job_disabled",
            cgroup_oom_kill_start=None,
        )

        result = adapter.reconcile_batch([oom_cand, disabled_with_base, disabled_no_base])

        obs_oom = result.observations[oom_cand.run_dir]
        assert obs_oom.reason == "oom_killed"
        assert obs_oom.confidence == "high"
        assert obs_oom.exit_code == 137
        assert obs_oom.signal == 9
        assert obs_oom.signal_name == "SIGKILL"
        assert obs_oom.evidence["cgroup_version"] == 1
        assert obs_oom.evidence["cgroup_oom_kill_delta"] == 1

        for clean_cand in (disabled_with_base, disabled_no_base):
            obs = result.observations[clean_cand.run_dir]
            assert obs.reason == "process_missing"
            assert obs.evidence["cgroup_oom_checked"] is True
            assert obs.evidence["cgroup_oom_detected"] is False
            assert obs.evidence["cgroup_oom_kill_end"] == 0

    def test_mountinfo_fallback_with_optional_fields_and_escaped_spaces(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        v2_custom = tmp_path / "custom mount v2"
        v1_custom = tmp_path / "custom mount v1"
        _write_text(
            v2_custom / "workload.scope" / "memory.events",
            "oom 1\noom_kill 3\noom_group_kill 0\n",
        )
        _write_text(
            v1_custom / "legacy_job" / "memory.oom_control",
            "oom_kill_disable 0\nunder_oom 0\noom_kill 2\n",
        )

        v2_escaped = str(v2_custom).replace(" ", "\\040")
        v1_escaped = str(v1_custom).replace(" ", "\\040")
        _write_text(
            proc_root / "self" / "mountinfo",
            "\n".join(
                [
                    "22 1 8:1 / / rw,relatime shared:1 - ext4 /dev/sda1 rw",
                    f"29 24 0:26 / {v2_escaped} rw,nosuid shared:4 master:2 - cgroup2 cgroup2 rw,nsdelegate",
                    f"35 28 0:31 / {v1_escaped} rw - cgroup cgroup rw,cpu,memory",
                ]
            )
            + "\n",
        )

        adapter = _make_adapter(
            tmp_path,
            proc_root=proc_root,
            cgroup_v2_root=tmp_path / "absent_cg2",
            cgroup_v1_memory_root=tmp_path / "absent_cg1",
            alive=False,
        )

        cand_v2 = _make_candidate(
            tmp_path,
            "mountinfo-v2",
            cgroup_version=2,
            cgroup_path="/workload.scope",
            cgroup_oom_kill_start=2,
        )
        cand_v1 = _make_candidate(
            tmp_path,
            "mountinfo-v1",
            cgroup_version=1,
            cgroup_path="/legacy_job",
            cgroup_oom_kill_start=1,
        )

        result = adapter.reconcile_batch([cand_v2, cand_v1])
        obs_v2 = result.observations[cand_v2.run_dir]
        obs_v1 = result.observations[cand_v1.run_dir]

        assert obs_v2.reason == "oom_killed"
        assert obs_v2.confidence == "high"
        assert obs_v2.evidence["cgroup_oom_kill_delta"] == 1

        assert obs_v1.reason == "oom_killed"
        assert obs_v1.confidence == "high"
        assert obs_v1.evidence["cgroup_oom_kill_delta"] == 1

    def test_root_cgroup_path_resolves_to_mount_root(self, tmp_path: Path) -> None:
        cg2_root = tmp_path / "sys_cg2"
        _write_text(cg2_root / "memory.events", "oom 0\noom_kill 1\noom_group_kill 0\n")

        assert _resolve_confined_cgroup_dir(cg2_root, "/") == cg2_root.resolve()
        assert _resolve_confined_cgroup_dir(cg2_root, "") == cg2_root.resolve()

        adapter = _make_adapter(tmp_path, cgroup_v2_root=cg2_root, alive=False)
        cand = _make_candidate(
            tmp_path,
            "root-cg",
            cgroup_version=2,
            cgroup_path="/",
            cgroup_oom_kill_start=0,
        )
        obs = adapter.reconcile_batch([cand]).observations[cand.run_dir]
        assert obs.reason == "oom_killed"
        assert obs.confidence == "high"

    def test_cgroup_traversal_symlinks_and_deleted_dir_degrade_safely(
        self, tmp_path: Path
    ) -> None:
        cg2_root = tmp_path / "sys_cg2"
        cg2_root.mkdir(parents=True)
        outside = tmp_path / "outside"
        outside_events = _write_text(outside / "memory.events", "oom 99\noom_kill 99\n")

        symlink_cg_dir = cg2_root / "symlink_events_dir"
        symlink_cg_dir.mkdir(parents=True)
        symlink_events = symlink_cg_dir / "memory.events"
        try:
            os.symlink(str(outside_events), str(symlink_events))
            os.symlink(str(outside), str(cg2_root / "symlink_escape_dir"))
            symlinks_supported = True
        except OSError:
            symlinks_supported = False

        adapter = _make_adapter(tmp_path, cgroup_v2_root=cg2_root, alive=False)

        attack_paths = [
            "../../etc/passwd",
            "../outside",
            "/user.slice/bad\x00null",
            "/user.slice\\backslash",
            "/transient_deleted.scope",
        ]
        if symlinks_supported:
            attack_paths.extend(["/symlink_events_dir", "/symlink_escape_dir"])

        cands = [
            _make_candidate(
                tmp_path,
                f"attack-{idx}",
                cgroup_version=2,
                cgroup_path=bad_path,
                cgroup_oom_kill_start=0,
            )
            for idx, bad_path in enumerate(attack_paths)
        ]

        result = adapter.reconcile_batch(cands)
        for cand in cands:
            obs = result.observations[cand.run_dir]
            assert obs.terminal is True
            assert obs.status == "crashed"
            assert obs.reason == "process_missing"
            assert obs.evidence["cgroup_oom_checked"] is False
            assert obs.evidence["cgroup_oom_detected"] is False

    def test_bool_cgroup_version_does_not_alias_cgroup_v1(self, tmp_path: Path) -> None:
        cg1_root = tmp_path / "sys_cg1_mem"
        _write_text(cg1_root / "job" / "memory.oom_control", "oom_kill 5\n")
        adapter = _make_adapter(tmp_path, cgroup_v1_memory_root=cg1_root, alive=False)
        cand = _make_candidate(
            tmp_path,
            "bool-cg-ver",
            cgroup_version=True,  # type: ignore[arg-type]
            cgroup_path="/job",
            cgroup_oom_kill_start=0,
        )
        obs = adapter.reconcile_batch([cand]).observations[cand.run_dir]
        assert obs.reason == "process_missing"
        assert obs.evidence["cgroup_oom_checked"] is False


# ---------------------------------------------------------------------------
# 5. Non-Linux platforms (macOS and Windows)
# ---------------------------------------------------------------------------


class TestNonLinuxPlatforms:
    @pytest.mark.parametrize("platform_name", ["darwin", "win32"])
    def test_non_linux_skips_proc_and_cgroup_reads(
        self, tmp_path: Path, platform_name: str
    ) -> None:
        proc_root = tmp_path / "proc"
        cg2_root = tmp_path / "sys_cg2"
        _write_text(proc_root / "sys" / "kernel" / "random" / "boot_id", _BOOT_UUID_NEW + "\n")
        _write_text(proc_root / "stat", "btime 1732900000\n")
        _write_text(cg2_root / "job.scope" / "memory.events", "oom 5\noom_kill 5\n")

        adapter = _make_adapter(
            tmp_path,
            proc_root=proc_root,
            cgroup_v2_root=cg2_root,
            alive=False,
            platform_name=platform_name,
        )
        cand = _make_candidate(
            tmp_path,
            f"run-{platform_name}",
            pid=1234,
            started_at_utc=1732800000.0,
            boot_id=_BOOT_UUID_OLD,
            cgroup_version=2,
            cgroup_path="/job.scope",
            cgroup_oom_kill_start=0,
        )

        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "crashed"
        assert obs.reason == "process_missing"
        assert obs.confidence == "high"
        assert obs.evidence["boot_id_checked"] is False
        assert obs.evidence["boot_time_after_start"] is None
        assert obs.evidence["cgroup_oom_checked"] is False
        assert obs.evidence["cgroup_oom_detected"] is False


# ---------------------------------------------------------------------------
# 6. End-to-end reconcile_runs persistence, schema conformance, and isolation
# ---------------------------------------------------------------------------


class TestEndToEndPersistenceAndIsolation:
    def test_reconcile_runs_persists_schema_valid_sidecars_and_preserves_manifest(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        schema = _load_schema()
        jsonschema.Draft202012Validator.check_schema(schema)
        validator = jsonschema.Draft202012Validator(schema)

        proc_root = tmp_path / "proc"
        cg2_root = tmp_path / "sys_cg2"
        _write_text(proc_root / "sys" / "kernel" / "random" / "boot_id", _BOOT_UUID_NEW + "\n")
        _write_text(
            cg2_root / _UID_CGROUP_PATH.lstrip("/") / "memory.events",
            "oom 1\noom_kill 1\noom_group_kill 0\n",
        )

        # 1) OOM-killed run with existing manifest.json (outcome=running).
        oom_dir = tmp_path / "run-oom"
        oom_manifest = _write_json(
            oom_dir / "manifest.json",
            {
                "run": {"run_id": "oom00001"},
                "status": {"outcome": "running"},
                "timing": {"started_at_utc": 1732800000.25},
                "process": {"pid": 3001},
            },
        )
        _write_json(
            oom_dir / ".pubrun.lock",
            {
                "run_id": "oom00001",
                "pid": 3001,
                "hostname": "node-alpha",
                "started_at_utc": 1732800000.25,
                "boot_id": _BOOT_UUID_NEW,
                "cgroup_version": 2,
                "cgroup_path": _UID_CGROUP_PATH,
                "cgroup_oom_kill_start": 0,
                "cgroup_oom_group_kill_start": 0,
            },
        )
        oom_manifest_sha_before = _sha256_file(oom_manifest)

        # 2) Rebooted run (lock-only).
        reboot_dir = tmp_path / "run-reboot"
        _write_json(
            reboot_dir / ".pubrun.lock",
            {
                "run_id": "reb00002",
                "pid": 3002,
                "hostname": "node-alpha",
                "started_at_utc": 1732790000.5,
                "boot_id": _BOOT_UUID_OLD,
            },
        )

        # 3) Still-running live process.
        live_dir = tmp_path / "run-live"
        _write_json(
            live_dir / ".pubrun.lock",
            {
                "run_id": "liv00003",
                "pid": 3003,
                "hostname": "node-alpha",
                "started_at_utc": 1732800050.0,
                "boot_id": _BOOT_UUID_NEW,
                "script": "train.py",
            },
        )

        # 4) Remote-host run (must stay unresolved).
        remote_dir = tmp_path / "run-remote"
        _write_json(
            remote_dir / ".pubrun.lock",
            {
                "run_id": "rem00004",
                "pid": 3004,
                "hostname": "node-other",
                "started_at_utc": 1732800000.0,
            },
        )

        adapter = _make_adapter(
            tmp_path,
            proc_root=proc_root,
            cgroup_v2_root=cg2_root,
            is_pid_alive_fn=lambda pid: pid == 3003,
            is_same_process_fn=lambda pid, _s, expected_script=None: pid == 3003,
        )
        registry = AdapterRegistry()
        registry.register(adapter)

        summary = reconcile_runs(
            [oom_dir, reboot_dir, live_dir, remote_dir],
            registry=registry,
            now_utc=1732800999.75,
        )

        assert summary.inspected == 4
        assert summary.reconciled == 2
        assert summary.still_running == 1
        assert summary.unresolved == 1
        assert summary.errors == 0
        assert summary.adapters_used == ("local",)

        # Validate OOM sidecar against JSON Schema and immutability invariants.
        oom_rec = load_reconciliation(oom_dir)
        assert oom_rec is not None
        validator.validate(oom_rec)
        assert oom_rec["adapter"] == "local"
        assert oom_rec["status"] == "crashed"
        assert oom_rec["reason"] == "oom_killed"
        assert oom_rec["confidence"] == "high"
        assert oom_rec["exit_code"] == 137
        assert oom_rec["signal"] == 9
        assert oom_rec["signal_name"] == "SIGKILL"
        assert isinstance(oom_rec["reconciled_at_utc"], float)
        assert oom_rec["reconciled_at_utc"] == 1732800999.75
        assert isinstance(oom_rec["started_at_utc"], float)
        assert oom_rec["started_at_utc"] == 1732800000.25
        assert oom_rec["ended_at_utc"] is None
        assert _sha256_file(oom_manifest) == oom_manifest_sha_before

        oom_raw_text = (oom_dir / RECONCILIATION_FILENAME).read_text(encoding="utf-8")
        assert _UID_CGROUP_PATH not in oom_raw_text
        assert "user-1042" not in oom_raw_text
        assert _BOOT_UUID_NEW not in oom_raw_text

        # Validate reboot sidecar against JSON Schema and privacy hygiene.
        reb_rec = load_reconciliation(reboot_dir)
        assert reb_rec is not None
        validator.validate(reb_rec)
        assert reb_rec["reason"] == "host_rebooted"
        assert reb_rec["confidence"] == "high"
        assert isinstance(reb_rec["reconciled_at_utc"], float)
        assert isinstance(reb_rec["started_at_utc"], float)
        assert reb_rec["ended_at_utc"] is None
        assert not (reboot_dir / "manifest.json").exists()

        reb_raw_text = (reboot_dir / RECONCILIATION_FILENAME).read_text(encoding="utf-8")
        assert _BOOT_UUID_OLD not in reb_raw_text
        assert _BOOT_UUID_NEW not in reb_raw_text

        # Live and remote runs have no sidecar written.
        assert not (live_dir / RECONCILIATION_FILENAME).exists()
        assert not (remote_dir / RECONCILIATION_FILENAME).exists()

    def test_host_path_import_isolation_and_no_autostart(
        self, tmp_path: Path
    ) -> None:
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
        existing_pp = clean_env.get("PYTHONPATH", "")
        clean_env["PYTHONPATH"] = (
            f"{_SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else _SRC_DIR
        )

        bare_code = (
            "import sys\n"
            "import pubrun\n"
            "assert 'pubrun.reconcile' not in sys.modules\n"
            "assert 'pubrun.reconcile.local' not in sys.modules\n"
            "pubrun.stop()\n"
            "assert 'pubrun.reconcile' not in sys.modules\n"
            "assert 'pubrun.reconcile.local' not in sys.modules\n"
            "print('OK')\n"
        )
        proc_bare = subprocess.run(
            [sys.executable, "-c", bare_code],
            cwd=tmp_path,
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc_bare.returncode == 0, f"STDOUT:{proc_bare.stdout}\nSTDERR:{proc_bare.stderr}"
        assert "OK" in proc_bare.stdout

        noauto_code = (
            "import pubrun.noauto as pubrun\n"
            "from pubrun.reconcile.local import LocalReconciliationAdapter\n"
            "assert pubrun.get_current_run() is None\n"
            "adapter = LocalReconciliationAdapter()\n"
            "assert adapter.name == 'local' and adapter.priority == 20\n"
            "assert pubrun.get_current_run() is None\n"
            "print('OK')\n"
        )
        proc_noauto = subprocess.run(
            [sys.executable, "-c", noauto_code],
            cwd=tmp_path,
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert (
            proc_noauto.returncode == 0
        ), f"STDOUT:{proc_noauto.stdout}\nSTDERR:{proc_noauto.stderr}"
        assert "OK" in proc_noauto.stdout
