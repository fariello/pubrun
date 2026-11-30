"""Unit, batching, state-mapping, failure-degradation, and JSON Schema conformance
tests for ``pubrun.reconcile.slurm.SlurmReconciliationAdapter``.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import types
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

import pytest

from pubrun.reconcile import (
    RECONCILIATION_FILENAME,
    AdapterRegistry,
    ReconciliationAdapter,
    ReconciliationCandidate,
    load_reconciliation,
    reconcile_runs,
)
from pubrun.reconcile.slurm import (
    SLURM_DEFAULT_TIMEOUT_SECONDS,
    SLURM_MAX_BATCH_SIZE,
    SlurmReconciliationAdapter,
    _chunk_ids,
    _extract_slurm_query_ids,
    _map_slurm_state,
    _normalize_slurm_state,
    _parse_slurm_exit_code,
    _parse_slurm_memory_bytes,
    _parse_slurm_timestamp_utc,
    _sanitize_slurm_text,
)

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1] / "schemas" / "reconciliation.schema.json"
)


def _load_schema() -> Dict[str, Any]:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, data: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def _slurm_candidate(
    tmp_path: Path,
    name: str,
    scheduler: Optional[Dict[str, Any]],
    *,
    run_id: Optional[str] = None,
) -> ReconciliationCandidate:
    return ReconciliationCandidate(
        run_dir=tmp_path / name,
        run_id=run_id or name,
        has_lock=True,
        scheduler=scheduler,
    )


def _completed(
    cmd: Sequence[str],
    *,
    stdout: str = "",
    stderr: str = "",
    returncode: int = 0,
) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(
        args=list(cmd),
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


def _sacct_line(
    job_id: str,
    job_id_raw: str,
    state: str,
    *,
    exit_code: str = "0:0",
    derived_exit_code: str = "0:0",
    start: str = "2026-11-28T10:00:00",
    end: str = "2026-11-28T10:05:00",
    elapsed_raw: str = "300",
    max_rss: str = "",
    reason: str = "None",
) -> str:
    return "|".join(
        [
            job_id,
            job_id_raw,
            state,
            exit_code,
            derived_exit_code,
            start,
            end,
            elapsed_raw,
            max_rss,
            reason,
        ]
    )


# ---------------------------------------------------------------------------
# 1. Pure parser, validation, chunking, and state-mapping helpers (E-01)
# ---------------------------------------------------------------------------


class TestSlurmHelpers:
    def test_extract_slurm_query_ids_array_canonical_and_aliases(
        self, tmp_path: Path
    ) -> None:
        cand = _slurm_candidate(
            tmp_path,
            "array-task",
            {
                "kind": "slurm",
                "job_id": "12346",
                "array_job_id": "12345",
                "array_task_id": "0",
            },
        )
        canonical, aliases = _extract_slurm_query_ids(cand)
        assert canonical == "12345_0"
        assert aliases == ("12345_0", "12346")

        # Duplicate when job_id already equals composite array ID.
        same = _slurm_candidate(
            tmp_path,
            "array-same",
            {
                "kind": "slurm",
                "job_id": "12345_0",
                "array_job_id": "12345",
                "array_task_id": "0",
            },
        )
        assert _extract_slurm_query_ids(same) == ("12345_0", ("12345_0",))

        # Plain non-array job.
        plain = _slurm_candidate(
            tmp_path, "plain", {"kind": "slurm", "job_id": "99999"}
        )
        assert _extract_slurm_query_ids(plain) == ("99999", ("99999",))

    @pytest.mark.parametrize(
        "scheduler",
        [
            None,
            {},
            {"kind": "pbs", "job_id": "12345"},
            {"kind": "slurm"},
            {"kind": "slurm", "job_id": "-o"},
            {"kind": "slurm", "job_id": "12345;rm"},
            {"kind": "slurm", "job_id": "12345,67890"},
            {"kind": "slurm", "job_id": "   "},
            {"kind": "slurm", "job_id": "12345 67890"},
            {"kind": "slurm", "job_id": "12345\n67890"},
            {"kind": "slurm", "job_id": True},
            {"kind": "slurm", "job_id": 12345},
            {"kind": "slurm", "array_job_id": "12345"},
            {"kind": "slurm", "array_job_id": "12345", "array_task_id": "-1"},
            {"kind": "slurm", "array_job_id": "12345_0", "array_task_id": "1"},
        ],
    )
    def test_extract_slurm_query_ids_rejects_invalid_and_non_slurm(
        self, tmp_path: Path, scheduler: Optional[Dict[str, Any]]
    ) -> None:
        cand = _slurm_candidate(tmp_path, "bad", scheduler)
        assert _extract_slurm_query_ids(cand) == (None, ())

    def test_chunk_ids_deduplicates_preserves_order_and_enforces_bounds(self) -> None:
        assert _chunk_ids(["3", "1", "2", "1", "3", "4"], 2) == [["3", "1"], ["2", "4"]]
        assert _chunk_ids([], 200) == []
        for bad in (0, -1, SLURM_MAX_BATCH_SIZE + 1, True, False):
            with pytest.raises(ValueError):
                _chunk_ids(["1"], bad)

    def test_parse_slurm_timestamp_utc_python38_formats(self) -> None:
        expected_base = datetime(2026, 11, 28, 12, 34, 56, tzinfo=timezone.utc).timestamp()

        naive = _parse_slurm_timestamp_utc("2026-11-28T12:34:56")
        assert isinstance(naive, float)
        assert naive == expected_base

        z_upper = _parse_slurm_timestamp_utc("2026-11-28T12:34:56Z")
        z_lower = _parse_slurm_timestamp_utc("2026-11-28T12:34:56z")
        assert z_upper == expected_base
        assert z_lower == expected_base

        # Fractional seconds of 1, 2, 3, 6, and 9 digits.
        assert _parse_slurm_timestamp_utc("2026-11-28T12:34:56.5Z") == pytest.approx(
            expected_base + 0.5
        )
        assert _parse_slurm_timestamp_utc("2026-11-28T12:34:56.25") == pytest.approx(
            expected_base + 0.25
        )
        assert _parse_slurm_timestamp_utc(
            "2026-11-28T12:34:56.125000999+00:00"
        ) == pytest.approx(expected_base + 0.125)

        # Positive and negative offsets converted to UTC.
        assert _parse_slurm_timestamp_utc("2026-11-28T07:34:56-05:00") == expected_base
        assert _parse_slurm_timestamp_utc("2026-11-28T14:34:56+02:00") == expected_base

        # Missing/sentinel/invalid values.
        for bad in ("", "   ", "Unknown", "unknown", "None", "NONE", "N/A", "n/a", "not-a-date"):
            assert _parse_slurm_timestamp_utc(bad) is None

    def test_parse_slurm_exit_code(self) -> None:
        assert _parse_slurm_exit_code("0:0") == (0, None, None)
        assert _parse_slurm_exit_code("2:0") == (2, None, None)
        assert _parse_slurm_exit_code("0:9") == (137, 9, "SIGKILL")
        assert _parse_slurm_exit_code("0:15") == (143, 15, "SIGTERM")
        assert _parse_slurm_exit_code("0:99") == (227, 99, "SIG99")

        for bad in ("", "0", "1:2:3", "-1:0", "0:-9", "abc:0", "0:xyz", "1: 0"):
            assert _parse_slurm_exit_code(bad) == (None, None, None)

    def test_parse_slurm_memory_bytes(self) -> None:
        assert _parse_slurm_memory_bytes("0") == 0
        assert _parse_slurm_memory_bytes("1024") == 1024
        assert _parse_slurm_memory_bytes("1024B") == 1024
        assert _parse_slurm_memory_bytes("1024b") == 1024
        assert _parse_slurm_memory_bytes("512K") == 512 * 1024
        assert _parse_slurm_memory_bytes("512KiB") == 512 * 1024
        assert _parse_slurm_memory_bytes("4096M") == 4096 * 1024 ** 2
        assert _parse_slurm_memory_bytes("4096mib") == 4096 * 1024 ** 2
        assert _parse_slurm_memory_bytes("1.5G") == int(1.5 * 1024 ** 3)
        assert _parse_slurm_memory_bytes("2GiB") == 2 * 1024 ** 3
        assert _parse_slurm_memory_bytes("1T") == 1024 ** 4
        assert _parse_slurm_memory_bytes("1TiB") == 1024 ** 4
        assert _parse_slurm_memory_bytes("1P") == 1024 ** 5
        assert _parse_slurm_memory_bytes("1PiB") == 1024 ** 5

        for bad in ("", "   ", "-5M", "-0", "NaN", "nan", "inf", "100XYZ", "1.2.3G"):
            assert _parse_slurm_memory_bytes(bad) is None

    def test_sanitize_and_normalize_slurm_state(self) -> None:
        assert _sanitize_slurm_text("CANCELLED by 1000") == "CANCELLED"
        assert _sanitize_slurm_text("CANCELLED by alice") == "CANCELLED"
        assert _sanitize_slurm_text("\x1b[31mCANCELLED by 1000\x1b[0m\n") == "CANCELLED"
        assert _sanitize_slurm_text("CANCELLED\x07 by user_42") == "CANCELLED"
        assert _normalize_slurm_state("CANCELLED+") == "CANCELLED"
        assert _normalize_slurm_state("CANCELLED by 1000+") == "CANCELLED"
        assert _normalize_slurm_state("\x1b[33mrunning\x1b[0m") == "RUNNING"
        assert _normalize_slurm_state("   ") == ""

    def test_map_slurm_state_active_terminal_and_unknown(self) -> None:
        for active in (
            "PENDING", "PD", "RUNNING", "R", "CONFIGURING", "CF", "COMPLETING",
            "CG", "STAGE_OUT", "SO", "SUSPENDED", "S", "RESIZING", "RS",
            "REQUEUED", "RQ", "REQUEUE_FED", "RF", "REQUEUE_HOLD", "RH",
            "SIGNALING", "SI", "SPECIAL_EXIT", "SE",
        ):
            assert _map_slurm_state(active, exit_code=137, step_oom=True) == (
                False, "running", "slurm_active"
            )

        assert _map_slurm_state("OUT_OF_MEMORY", exit_code=137, step_oom=False) == (
            True, "crashed", "oom_killed"
        )
        assert _map_slurm_state("OOM", exit_code=None, step_oom=False) == (
            True, "crashed", "oom_killed"
        )
        for st in ("TIMEOUT", "TO", "DEADLINE", "DL"):
            assert _map_slurm_state(st, exit_code=None, step_oom=True) == (
                True, "crashed", "timeout"
            )
        for st in ("CANCELLED", "CA", "REVOKED", "RV"):
            assert _map_slurm_state(st, exit_code=None, step_oom=True) == (
                True, "interrupted", "cancelled"
            )
        for st in ("PREEMPTED", "PR"):
            assert _map_slurm_state(st, exit_code=None, step_oom=True) == (
                True, "interrupted", "preempted"
            )
        for st in ("NODE_FAIL", "NF", "BOOT_FAIL", "BF"):
            assert _map_slurm_state(st, exit_code=None, step_oom=True) == (
                True, "crashed", "node_fail"
            )
        assert _map_slurm_state("FAILED", exit_code=2, step_oom=False) == (
            True, "failed", "failed"
        )
        assert _map_slurm_state("F", exit_code=0, step_oom=True) == (
            True, "crashed", "oom_killed"
        )
        assert _map_slurm_state("COMPLETED", exit_code=0, step_oom=True) == (
            True, "completed", "completed"
        )
        assert _map_slurm_state("CD", exit_code=1, step_oom=False) == (
            True, "failed", "failed"
        )
        assert _map_slurm_state("COMPLETED", exit_code=1, step_oom=True) == (
            True, "crashed", "oom_killed"
        )
        assert _map_slurm_state("UNKNOWN_FUTURE_STATE", exit_code=0, step_oom=False) == (
            False, "unresolved", "slurm_unknown"
        )


# ---------------------------------------------------------------------------
# 2. Constructor validation and protocol compliance (E-02)
# ---------------------------------------------------------------------------


class TestSlurmAdapterConstructor:
    def test_defaults_and_protocol_conformance(self) -> None:
        adapter = SlurmReconciliationAdapter()
        assert isinstance(adapter, ReconciliationAdapter)
        assert adapter.name == "slurm"
        assert adapter.priority == 10
        assert adapter.batch_size == SLURM_MAX_BATCH_SIZE == 200
        assert adapter.timeout_seconds == SLURM_DEFAULT_TIMEOUT_SECONDS == 15.0

    @pytest.mark.parametrize("good_batch", [1, 50, 200])
    def test_accepts_valid_batch_sizes(self, good_batch: int) -> None:
        adapter = SlurmReconciliationAdapter(batch_size=good_batch)
        assert adapter.batch_size == good_batch

    @pytest.mark.parametrize("bad_batch", [0, -1, 201, True, False, "200", 10.5])
    def test_rejects_invalid_batch_sizes(self, bad_batch: Any) -> None:
        with pytest.raises(ValueError):
            SlurmReconciliationAdapter(batch_size=bad_batch)

    @pytest.mark.parametrize("good_timeout", [0.1, 1, 15.0, 60])
    def test_accepts_valid_timeouts(self, good_timeout: float) -> None:
        adapter = SlurmReconciliationAdapter(timeout_seconds=good_timeout)
        assert adapter.timeout_seconds == float(good_timeout)

    @pytest.mark.parametrize(
        "bad_timeout",
        [0, 0.0, -1.0, float("nan"), float("inf"), float("-inf"), True, False, "15"],
    )
    def test_rejects_invalid_timeouts(self, bad_timeout: Any) -> None:
        with pytest.raises(ValueError):
            SlurmReconciliationAdapter(timeout_seconds=bad_timeout)


# ---------------------------------------------------------------------------
# 3. Batching, injection rejection, two-phase flow, and fallback
# ---------------------------------------------------------------------------


class TestSlurmBatchingAndTwoPhaseFlow:
    def test_450_unique_jobs_with_shared_job_fanout_capped_at_200_per_call(
        self, tmp_path: Path
    ) -> None:
        candidates: List[ReconciliationCandidate] = []
        for idx in range(1, 451):
            candidates.append(
                _slurm_candidate(
                    tmp_path,
                    f"run-{idx}",
                    {"kind": "slurm", "job_id": str(10000 + idx)},
                )
            )
        # 451st candidate shares job_id "10001" with run-1.
        candidates.append(
            _slurm_candidate(
                tmp_path,
                "run-shared-1",
                {"kind": "slurm", "job_id": "10001"},
            )
        )

        squeue_batches: List[List[str]] = []
        sacct_batches: List[List[str]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            assert kwargs["shell"] is False
            assert kwargs["env"]["TZ"] == "UTC"
            assert kwargs["env"]["LC_ALL"] == "C"
            jobs_idx = cmd.index("--jobs")
            ids = cmd[jobs_idx + 1].split(",")
            assert len(ids) <= 200
            if cmd[0] == "/fake/squeue":
                assert "--array" in cmd
                squeue_batches.append(ids)
                return _completed(cmd, stdout="", stderr="", returncode=0)
            if cmd[0] == "/fake/sacct":
                sacct_batches.append(ids)
                lines = [
                    _sacct_line(jid, jid, "COMPLETED", exit_code="0:0")
                    for jid in ids
                ]
                return _completed(cmd, stdout="\n".join(lines) + "\n", returncode=0)
            raise AssertionError(f"Unexpected command: {cmd}")

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch(candidates)

        assert [len(b) for b in squeue_batches] == [200, 200, 50]
        assert [len(b) for b in sacct_batches] == [200, 200, 50]
        assert len(result.observations) == 451
        assert result.warnings == ()

        obs_first = result.observations[tmp_path / "run-1"]
        obs_shared = result.observations[tmp_path / "run-shared-1"]
        assert obs_first.status == "completed"
        assert obs_shared.status == "completed"
        assert obs_first.evidence["job_id"] == "10001"
        assert obs_shared.evidence["job_id"] == "10001"

    def test_injection_rejection_and_non_slurm_skipping(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: List[List[str]] = []
        which_calls: List[str] = []

        def fail_which(name: str) -> Optional[str]:
            which_calls.append(name)
            return f"/fake/{name}"

        def recording_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            calls.append(list(cmd))
            return _completed(cmd)

        monkeypatch.setattr("pubrun.reconcile.slurm.shutil.which", fail_which)

        bad_candidates = [
            _slurm_candidate(tmp_path, "non-slurm", None),
            _slurm_candidate(tmp_path, "pbs", {"kind": "pbs", "job_id": "123"}),
            _slurm_candidate(tmp_path, "opt-inj", {"kind": "slurm", "job_id": "-o"}),
            _slurm_candidate(tmp_path, "semi-inj", {"kind": "slurm", "job_id": "12345;rm"}),
            _slurm_candidate(tmp_path, "ws-only", {"kind": "slurm", "job_id": "   "}),
            _slurm_candidate(tmp_path, "ws-mid", {"kind": "slurm", "job_id": "123 456"}),
            _slurm_candidate(tmp_path, "comma", {"kind": "slurm", "job_id": "123,456"}),
        ]

        adapter = SlurmReconciliationAdapter(runner=recording_runner)
        for cand in bad_candidates:
            assert adapter.can_handle(cand) is False

        result = adapter.reconcile_batch(bad_candidates)
        assert result.observations == {}
        assert result.warnings == ()
        assert calls == []
        assert which_calls == []

    def test_two_phase_squeue_active_excluded_from_sacct_and_invalid_job_id_benign(
        self, tmp_path: Path
    ) -> None:
        c_running = _slurm_candidate(
            tmp_path, "active-run", {"kind": "slurm", "job_id": "20001"}
        )
        c_pending = _slurm_candidate(
            tmp_path, "pending-run", {"kind": "slurm", "job_id": "20002"}
        )
        c_retired = _slurm_candidate(
            tmp_path, "retired-run", {"kind": "slurm", "job_id": "20003"}
        )

        sacct_queried_ids: List[str] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/squeue":
                return _completed(
                    cmd,
                    stdout=(
                        "20001|RUNNING|None|2026-11-28T10:00:00\n"
                        "20002|PENDING|Resources|N/A\n"
                    ),
                    stderr="slurm_load_jobs error: Invalid job id specified\n",
                    returncode=1,
                )
            if cmd[0] == "/fake/sacct":
                sacct_queried_ids.extend(cmd[cmd.index("--jobs") + 1].split(","))
                return _completed(
                    cmd,
                    stdout=_sacct_line("20003", "20003", "COMPLETED", exit_code="0:0") + "\n",
                    returncode=0,
                )
            raise AssertionError(f"Unexpected cmd: {cmd}")

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([c_running, c_pending, c_retired])

        assert result.warnings == ()
        assert sacct_queried_ids == ["20003"]

        obs_run = result.observations[c_running.run_dir]
        assert obs_run.terminal is False
        assert obs_run.status == "running"
        assert obs_run.reason == "slurm_active"
        assert obs_run.confidence == "high"
        assert obs_run.evidence["query_source"] == "squeue"
        assert isinstance(obs_run.started_at_utc, float)

        obs_pend = result.observations[c_pending.run_dir]
        assert obs_pend.terminal is False
        assert obs_pend.status == "running"
        assert obs_pend.started_at_utc is None
        assert obs_pend.evidence["reason"] == "Resources"

        obs_ret = result.observations[c_retired.run_dir]
        assert obs_ret.terminal is True
        assert obs_ret.status == "completed"
        assert obs_ret.evidence["query_source"] == "sacct"

    def test_squeue_terminal_fallback_when_sacct_unavailable(
        self, tmp_path: Path
    ) -> None:
        cand = _slurm_candidate(
            tmp_path, "squeue-term", {"kind": "slurm", "job_id": "30001"}
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            assert cmd[0] == "/fake/squeue"
            return _completed(
                cmd,
                stdout="30001|CANCELLED by 1000|None|2026-11-28T11:00:00\n",
                returncode=0,
            )

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([cand])
        assert result.warnings == ()
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "interrupted"
        assert obs.reason == "cancelled"
        assert obs.confidence == "medium"
        assert obs.evidence["query_source"] == "squeue"
        assert obs.evidence["raw_state"] == "CANCELLED"
        assert obs.evidence["normalized_state"] == "CANCELLED"
        assert "1000" not in obs.detail
        assert isinstance(obs.started_at_utc, float)
        assert obs.ended_at_utc is None
        assert obs.elapsed_seconds is None
        assert obs.exit_code is None
        assert obs.signal is None
        assert obs.signal_name is None

    def test_squeue_terminal_fallback_when_sacct_returns_only_extern_row(
        self, tmp_path: Path
    ) -> None:
        cand = _slurm_candidate(
            tmp_path, "squeue-extern-only", {"kind": "slurm", "job_id": "40001"}
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/squeue":
                return _completed(
                    cmd,
                    stdout="40001|CANCELLED by 1000|None|2026-11-28T11:00:00\n",
                    returncode=0,
                )
            if cmd[0] == "/fake/sacct":
                return _completed(
                    cmd,
                    stdout=_sacct_line("40001.extern", "40001.extern", "COMPLETED") + "\n",
                    returncode=0,
                )
            raise AssertionError(f"Unexpected cmd: {cmd}")

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([cand])
        assert result.warnings == ()
        assert len(result.observations) == 1
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "interrupted"
        assert obs.reason == "cancelled"
        assert obs.confidence == "medium"
        assert obs.evidence["query_source"] == "squeue"

    def test_sacct_extern_only_without_squeue_row_leaves_unresolved_without_warning(
        self, tmp_path: Path
    ) -> None:
        cand = _slurm_candidate(
            tmp_path, "sacct-extern-only", {"kind": "slurm", "job_id": "40001"}
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/squeue":
                return _completed(cmd, stdout="", returncode=0)
            if cmd[0] == "/fake/sacct":
                return _completed(
                    cmd,
                    stdout=_sacct_line("40001.extern", "40001.extern", "COMPLETED") + "\n",
                    returncode=0,
                )
            raise AssertionError(f"Unexpected cmd: {cmd}")

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([cand])
        assert cand.run_dir not in result.observations
        assert result.warnings == ()


# ---------------------------------------------------------------------------
# 4. Terminal state mappings, multi-row OOM elevation, and JobIDRaw matching
# ---------------------------------------------------------------------------


class TestSlurmStateMappingsAndMultiRowAggregation:
    def test_all_terminal_state_mappings_and_uid_username_stripping(
        self, tmp_path: Path
    ) -> None:
        cases: List[Tuple[str, str, str, str, Optional[str], Optional[str], Optional[int], Optional[int], Optional[str]]] = [
            # (job_id, raw_state, exit_code, derived, expected_status, expected_reason, exp_exit, exp_sig, exp_sig_name)
            ("40001", "COMPLETED", "0:0", "0:0", "completed", "completed", 0, None, None),
            ("40002", "COMPLETED", "1:0", "0:0", "failed", "failed", 1, None, None),
            ("40003", "OUT_OF_MEMORY", "0:9", "0:9", "crashed", "oom_killed", 137, 9, "SIGKILL"),
            ("40004", "TIMEOUT", "0:15", "0:0", "crashed", "timeout", 143, 15, "SIGTERM"),
            ("40005", "CANCELLED by 1000", "0:0", "0:0", "interrupted", "cancelled", 0, None, None),
            ("40006", "CANCELLED by alice", "0:0", "0:0", "interrupted", "cancelled", 0, None, None),
            ("40007", "PREEMPTED", "0:0", "0:0", "interrupted", "preempted", 0, None, None),
            ("40008", "NODE_FAIL", "1:0", "0:0", "crashed", "node_fail", 1, None, None),
            ("40009", "BOOT_FAIL", "1:0", "0:0", "crashed", "node_fail", 1, None, None),
            ("40010", "FAILED", "2:0", "0:0", "failed", "failed", 2, None, None),
            ("40011", "MYSTERY_STATE", "0:0", "0:0", None, None, None, None, None),
        ]

        candidates = [
            _slurm_candidate(tmp_path, f"run-{jid}", {"kind": "slurm", "job_id": jid})
            for jid, *_ in cases
        ]
        sacct_stdout = "\n".join(
            _sacct_line(jid, jid, raw_state, exit_code=ec, derived_exit_code=dec)
            for jid, raw_state, ec, dec, *_ in cases
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            return _completed(cmd, stdout=sacct_stdout + "\n", returncode=0)

        adapter = SlurmReconciliationAdapter(
            squeue_bin="",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch(candidates)

        for (
            jid,
            _raw_state,
            _ec,
            _dec,
            exp_status,
            exp_reason,
            exp_exit,
            exp_sig,
            exp_sig_name,
        ) in cases:
            run_dir = tmp_path / f"run-{jid}"
            if exp_status is None:
                assert run_dir not in result.observations
                continue
            obs = result.observations[run_dir]
            assert obs.terminal is True
            assert obs.status == exp_status
            assert obs.reason == exp_reason
            assert obs.exit_code == exp_exit
            assert obs.signal == exp_sig
            assert obs.signal_name == exp_sig_name

        # Explicitly verify UID and username stripping on CANCELLED variants.
        for jid, forbidden in (("40005", "1000"), ("40006", "alice")):
            obs = result.observations[tmp_path / f"run-{jid}"]
            assert obs.evidence["normalized_state"] == "CANCELLED"
            assert obs.evidence["raw_state"] == "CANCELLED"
            assert forbidden not in obs.evidence["raw_state"]
            assert forbidden not in obs.evidence["normalized_state"]
            assert forbidden not in obs.detail

    def test_sacct_multi_row_step_oom_elevation_max_rss_and_job_id_raw(
        self, tmp_path: Path
    ) -> None:
        # Array task matched via JobIDRaw and composite JobID; top-level FAILED
        # elevated by .batch OUT_OF_MEMORY with MaxRSS=4096M.
        c_oom = _slurm_candidate(
            tmp_path,
            "oom-array",
            {
                "kind": "slurm",
                "job_id": "12346",
                "array_job_id": "12345",
                "array_task_id": "0",
            },
        )
        # Active RUNNING job with a step OUT_OF_MEMORY must stay running.
        c_running = _slurm_candidate(
            tmp_path, "running-with-step-oom", {"kind": "slurm", "job_id": "50001"}
        )
        # Clean COMPLETED 0:0 job with a prior step OUT_OF_MEMORY must stay completed.
        c_clean = _slurm_candidate(
            tmp_path, "completed-with-step-oom", {"kind": "slurm", "job_id": "50002"}
        )
        # Job with only JobIDRaw matching in sacct (JobID column empty or raw).
        c_raw_only = _slurm_candidate(
            tmp_path,
            "raw-match",
            {
                "kind": "slurm",
                "job_id": "60002",
                "array_job_id": "60000",
                "array_task_id": "2",
            },
        )
        # FAILED job where ONLY .extern reports OUT_OF_MEMORY must NOT elevate.
        c_extern_oom = _slurm_candidate(
            tmp_path, "extern-oom", {"kind": "slurm", "job_id": "50003"}
        )
        # Missing top-level row falls back to .batch with step_matched="batch".
        c_batch_only = _slurm_candidate(
            tmp_path, "batch-only", {"kind": "slurm", "job_id": "50004"}
        )

        sacct_stdout = "\n".join(
            [
                _sacct_line("12345_0", "12346", "FAILED", exit_code="1:0", max_rss="128M"),
                _sacct_line("12345_0.batch", "12346.batch", "OUT_OF_MEMORY", exit_code="0:9", max_rss="4096M"),
                _sacct_line("12345_0.extern", "12346.extern", "COMPLETED", exit_code="0:0", max_rss="16M"),
                _sacct_line("50001", "50001", "RUNNING", exit_code="0:0", end="Unknown", elapsed_raw="42"),
                _sacct_line("50001.0", "50001.0", "OUT_OF_MEMORY", exit_code="0:9", max_rss="1G"),
                _sacct_line("50002", "50002", "COMPLETED", exit_code="0:0", max_rss="256M"),
                _sacct_line("50002.0", "50002.0", "OUT_OF_MEMORY", exit_code="0:9", max_rss="512M"),
                _sacct_line("60002", "60002", "TIMEOUT", exit_code="0:15", max_rss="1.5G"),
                _sacct_line("50003", "50003", "FAILED", exit_code="2:0"),
                _sacct_line("50003.extern", "50003.extern", "OUT_OF_MEMORY", exit_code="0:9"),
                _sacct_line("50004.batch", "50004.batch", "FAILED", exit_code="3:0", max_rss="2048K"),
            ]
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            return _completed(cmd, stdout=sacct_stdout + "\n", returncode=0)

        adapter = SlurmReconciliationAdapter(
            squeue_bin="",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch(
            [c_oom, c_running, c_clean, c_raw_only, c_extern_oom, c_batch_only]
        )

        obs_oom = result.observations[c_oom.run_dir]
        assert obs_oom.terminal is True
        assert obs_oom.status == "crashed"
        assert obs_oom.reason == "oom_killed"
        assert obs_oom.exit_code == 137
        assert obs_oom.signal == 9
        assert obs_oom.signal_name == "SIGKILL"
        assert obs_oom.evidence["max_rss_bytes"] == 4096 * 1024 * 1024
        assert obs_oom.evidence["step_matched"] == "batch"

        obs_run = result.observations[c_running.run_dir]
        assert obs_run.terminal is False
        assert obs_run.status == "running"
        assert obs_run.reason == "slurm_active"

        obs_clean = result.observations[c_clean.run_dir]
        assert obs_clean.terminal is True
        assert obs_clean.status == "completed"
        assert obs_clean.reason == "completed"
        assert obs_clean.exit_code == 0
        assert obs_clean.signal is None

        obs_raw = result.observations[c_raw_only.run_dir]
        assert obs_raw.terminal is True
        assert obs_raw.status == "crashed"
        assert obs_raw.reason == "timeout"
        assert obs_raw.evidence["max_rss_bytes"] == int(1.5 * 1024 ** 3)

        obs_ext = result.observations[c_extern_oom.run_dir]
        assert obs_ext.status == "failed"
        assert obs_ext.reason == "failed"
        assert obs_ext.exit_code == 2

        obs_batch = result.observations[c_batch_only.run_dir]
        assert obs_batch.status == "failed"
        assert obs_batch.exit_code == 3
        assert obs_batch.evidence["step_matched"] == "batch"
        assert obs_batch.evidence["max_rss_bytes"] == 2048 * 1024

    def test_completed_nonzero_step_oom_and_derived_exit_code_fallbacks(
        self, tmp_path: Path
    ) -> None:
        c_comp_oom = _slurm_candidate(
            tmp_path, "comp-oom", {"kind": "slurm", "job_id": "51001"}
        )
        c_top_oom_derived = _slurm_candidate(
            tmp_path, "top-oom-derived", {"kind": "slurm", "job_id": "51002"}
        )
        c_missing_exit = _slurm_candidate(
            tmp_path, "missing-exit", {"kind": "slurm", "job_id": "51003"}
        )

        sacct_stdout = "\n".join(
            [
                _sacct_line("51001", "51001", "COMPLETED", exit_code="1:0"),
                _sacct_line("51001.0", "51001.0", "OUT_OF_MEMORY", exit_code="0:9", max_rss="2G"),
                _sacct_line(
                    "51002",
                    "51002",
                    "OUT_OF_MEMORY",
                    exit_code="0:0",
                    derived_exit_code="0:9",
                ),
                _sacct_line(
                    "51003",
                    "51003",
                    "FAILED",
                    exit_code="",
                    derived_exit_code="2:0",
                ),
            ]
        )

        adapter = SlurmReconciliationAdapter(
            squeue_bin="",
            sacct_bin="/fake/sacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=sacct_stdout + "\n"),
        )
        result = adapter.reconcile_batch(
            [c_comp_oom, c_top_oom_derived, c_missing_exit]
        )

        obs1 = result.observations[c_comp_oom.run_dir]
        assert obs1.status == "crashed"
        assert obs1.reason == "oom_killed"
        assert obs1.exit_code == 137
        assert obs1.signal == 9
        assert obs1.signal_name == "SIGKILL"
        assert obs1.evidence["step_matched"] == "0"

        obs2 = result.observations[c_top_oom_derived.run_dir]
        assert obs2.status == "crashed"
        assert obs2.reason == "oom_killed"
        assert obs2.exit_code == 137
        assert obs2.signal == 9
        assert obs2.signal_name == "SIGKILL"

        obs3 = result.observations[c_missing_exit.run_dir]
        assert obs3.status == "failed"
        assert obs3.exit_code == 2
        assert obs3.signal is None


# ---------------------------------------------------------------------------
# 5. UTC POSIX timestamps, ElapsedRaw fallback, disable_spy, and failures
# ---------------------------------------------------------------------------


class TestSlurmTimestampsEnvAndFailures:
    def test_utc_timestamps_elapsed_raw_fallback_and_disable_spy_hook(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        c_valid = _slurm_candidate(tmp_path, "valid-ts", {"kind": "slurm", "job_id": "70001"})
        c_bad_elapsed = _slurm_candidate(
            tmp_path, "neg-elapsed", {"kind": "slurm", "job_id": "70002"}
        )
        c_unknown_ts = _slurm_candidate(
            tmp_path, "unknown-ts", {"kind": "slurm", "job_id": "70003"}
        )

        spy_entered: List[bool] = []
        fake_subproc_mod = types.ModuleType("pubrun.capture.subprocesses")

        @contextmanager
        def fake_disable_spy() -> Iterator[None]:
            spy_entered.append(True)
            yield

        setattr(fake_subproc_mod, "disable_spy", fake_disable_spy)
        monkeypatch.setitem(sys.modules, "pubrun.capture.subprocesses", fake_subproc_mod)

        captured_envs: List[Dict[str, str]] = []

        sacct_stdout = "\n".join(
            [
                _sacct_line(
                    "70001",
                    "70001",
                    "COMPLETED",
                    start="2026-11-28T10:00:00Z",
                    end="2026-11-28T10:02:30.500+00:00",
                    elapsed_raw="150.5",
                ),
                _sacct_line(
                    "70002",
                    "70002",
                    "COMPLETED",
                    start="2026-11-28T10:00:00",
                    end="2026-11-28T10:01:00",
                    elapsed_raw="-10",
                ),
                _sacct_line(
                    "70003",
                    "70003",
                    "FAILED",
                    exit_code="1:0",
                    start="Unknown",
                    end="N/A",
                    elapsed_raw="-5",
                ),
            ]
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            captured_envs.append(kwargs["env"])
            return _completed(cmd, stdout=sacct_stdout + "\n", returncode=0)

        adapter = SlurmReconciliationAdapter(
            squeue_bin="",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([c_valid, c_bad_elapsed, c_unknown_ts])

        assert spy_entered == [True]
        assert len(captured_envs) == 1
        assert captured_envs[0]["TZ"] == "UTC"
        assert captured_envs[0]["LC_ALL"] == "C"

        obs1 = result.observations[c_valid.run_dir]
        expected_start = datetime(2026, 11, 28, 10, 0, 0, tzinfo=timezone.utc).timestamp()
        assert isinstance(obs1.started_at_utc, float)
        assert isinstance(obs1.ended_at_utc, float)
        assert obs1.started_at_utc == expected_start
        assert obs1.ended_at_utc == pytest.approx(expected_start + 150.5)
        assert obs1.elapsed_seconds == pytest.approx(150.5)

        obs2 = result.observations[c_bad_elapsed.run_dir]
        assert obs2.elapsed_seconds is not None
        assert obs2.elapsed_seconds == pytest.approx(60.0)
        assert obs2.elapsed_seconds >= 0.0

        obs3 = result.observations[c_unknown_ts.run_dir]
        assert obs3.started_at_utc is None
        assert obs3.ended_at_utc is None
        assert obs3.elapsed_seconds is None

    def test_missing_binaries_explicit_and_via_which(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cand = _slurm_candidate(tmp_path, "run-1", {"kind": "slurm", "job_id": "80001"})

        # Explicit empty strings bypass shutil.which.
        adapter_empty = SlurmReconciliationAdapter(squeue_bin="", sacct_bin="")
        res_empty = adapter_empty.reconcile_batch([cand])
        assert res_empty.observations == {}
        assert len(res_empty.warnings) == 1
        assert "not found on PATH" in res_empty.warnings[0]

        # Monkeypatched shutil.which returning None.
        monkeypatch.setattr("pubrun.reconcile.slurm.shutil.which", lambda _name: None)
        adapter_which = SlurmReconciliationAdapter()
        res_which = adapter_which.reconcile_batch([cand])
        assert res_which.observations == {}
        assert len(res_which.warnings) == 1
        assert "not found on PATH" in res_which.warnings[0]

    def test_timeout_and_nonzero_sacct_error_degrade_non_fatally(
        self, tmp_path: Path
    ) -> None:
        c1 = _slurm_candidate(tmp_path, "run-1", {"kind": "slurm", "job_id": "90001"})
        c2 = _slurm_candidate(tmp_path, "run-2", {"kind": "slurm", "job_id": "90002"})

        def timeout_squeue_and_fail_sacct(
            cmd: List[str], **kwargs: Any
        ) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/squeue":
                raise subprocess.TimeoutExpired(cmd=cmd, timeout=5.0)
            if cmd[0] == "/fake/sacct":
                jobs = cmd[cmd.index("--jobs") + 1]
                if jobs == "90001":
                    return _completed(
                        cmd,
                        stdout=_sacct_line("90001", "90001", "COMPLETED") + "\n",
                        returncode=0,
                    )
                return _completed(
                    cmd,
                    stdout="",
                    stderr="sacct: error: Slurm accounting storage is disabled",
                    returncode=1,
                )
            raise AssertionError(f"Unexpected cmd: {cmd}")

        adapter = SlurmReconciliationAdapter(
            batch_size=1,
            timeout_seconds=5.0,
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=timeout_squeue_and_fail_sacct,
        )
        result = adapter.reconcile_batch([c1, c2])

        # First sacct chunk still succeeded despite squeue timeout and second chunk error.
        assert c1.run_dir in result.observations
        assert result.observations[c1.run_dir].status == "completed"
        assert c2.run_dir not in result.observations
        assert any("squeue timed out" in w for w in result.warnings)
        assert any("sacct exited with code 1" in w for w in result.warnings)

    def test_oserror_stops_remaining_chunks_and_malformed_lines_are_ignored(
        self, tmp_path: Path
    ) -> None:
        c1 = _slurm_candidate(tmp_path, "r1", {"kind": "slurm", "job_id": "91001"})
        c2 = _slurm_candidate(tmp_path, "r2", {"kind": "slurm", "job_id": "91002"})

        squeue_calls = 0

        def runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            nonlocal squeue_calls
            if cmd[0] == "/fake/squeue":
                squeue_calls += 1
                raise FileNotFoundError("squeue disappeared")
            return _completed(
                cmd,
                stdout="malformed_garbage_line\nshort|line\n"
                + _sacct_line("91001", "91001", "COMPLETED")
                + "\n",
                returncode=0,
            )

        adapter = SlurmReconciliationAdapter(
            batch_size=1,
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=runner,
        )
        result = adapter.reconcile_batch([c1, c2])
        assert squeue_calls == 1
        assert any("Failed to execute squeue" in w for w in result.warnings)
        assert result.observations[c1.run_dir].status == "completed"
        assert c2.run_dir not in result.observations

    def test_squeue_unexpected_error_and_sacct_timeout_fallback(
        self, tmp_path: Path
    ) -> None:
        c1 = _slurm_candidate(tmp_path, "r1", {"kind": "slurm", "job_id": "92001"})
        c2 = _slurm_candidate(tmp_path, "r2", {"kind": "slurm", "job_id": "92002"})

        def runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/squeue":
                return _completed(
                    cmd,
                    stdout="92001|TIMEOUT|TimeLimit|2026-11-28T10:00:00\n",
                    stderr="squeue: error: slurmctld unreachable",
                    returncode=1,
                )
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=5.0)

        adapter = SlurmReconciliationAdapter(
            timeout_seconds=5.0,
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=runner,
        )
        result = adapter.reconcile_batch([c1, c2])

        assert any("squeue exited with code 1" in w for w in result.warnings)
        assert any("sacct timed out" in w for w in result.warnings)
        # Job 92001 still falls back cleanly to the squeue terminal observation.
        obs1 = result.observations[c1.run_dir]
        assert obs1.terminal is True
        assert obs1.status == "crashed"
        assert obs1.reason == "timeout"
        assert obs1.confidence == "medium"
        assert obs1.evidence["query_source"] == "squeue"
        assert c2.run_dir not in result.observations

    def test_slurm_cmd_env_strips_squeue_and_sacct_vars_and_pins_time_format(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SQUEUE_STATES", "RUNNING")
        monkeypatch.setenv("SQUEUE_USERS", "bob")
        monkeypatch.setenv("SACCT_FEDERATION", "1")
        monkeypatch.setenv("SACCT_FORMAT", "JobID")
        monkeypatch.setenv("SLURM_TIME_FORMAT", "relative")
        monkeypatch.setenv("SLURM_CONF", "/etc/slurm/test.conf")

        cand = _slurm_candidate(
            tmp_path, "env-check", {"kind": "slurm", "job_id": "93001"}
        )
        recorded_envs: List[Tuple[str, Dict[str, str]]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            recorded_envs.append((cmd[0], dict(kwargs["env"])))
            if cmd[0] == "/fake/squeue":
                return _completed(cmd, stdout="", returncode=0)
            if cmd[0] == "/fake/sacct":
                return _completed(
                    cmd,
                    stdout=_sacct_line("93001", "93001", "COMPLETED") + "\n",
                    returncode=0,
                )
            raise AssertionError(f"Unexpected cmd: {cmd}")

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([cand])
        assert cand.run_dir in result.observations
        assert [tool for tool, _ in recorded_envs] == ["/fake/squeue", "/fake/sacct"]
        for tool, env in recorded_envs:
            assert not any(k.startswith(("SQUEUE_", "SACCT_")) for k in env), (
                f"Unexpected SQUEUE_/SACCT_ var passed to {tool}"
            )
            assert env["SLURM_TIME_FORMAT"] == "%Y-%m-%dT%H:%M:%S"
            assert env["TZ"] == "UTC"
            assert env["LC_ALL"] == "C"
            assert env["SLURM_CONF"] == "/etc/slurm/test.conf"

    def test_non_utf8_sacct_output_is_decoded_with_replacement(
        self, tmp_path: Path
    ) -> None:
        cand = _slurm_candidate(
            tmp_path, "non-utf8-sacct", {"kind": "slurm", "job_id": "70001"}
        )
        raw_stdout = (
            b"70001|70001|FAILED|2:0|0:0|2026-11-28T10:00:00|"
            b"2026-11-28T10:05:00|300||Bad\xffReason\n"
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            encoding = kwargs.get("encoding") or "utf-8"
            errors = kwargs.get("errors") or "strict"
            decoded = raw_stdout.decode(encoding, errors=errors)
            return _completed(cmd, stdout=decoded, returncode=0)

        adapter = SlurmReconciliationAdapter(
            squeue_bin="",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([cand])
        assert result.warnings == ()
        obs = result.observations[cand.run_dir]
        assert obs.terminal is True
        assert obs.status == "failed"
        assert obs.exit_code == 2
        assert "\ufffd" in (obs.evidence["reason"] or "")

    def test_non_utf8_squeue_output_is_decoded_with_replacement(
        self, tmp_path: Path
    ) -> None:
        cand = _slurm_candidate(
            tmp_path, "non-utf8-squeue", {"kind": "slurm", "job_id": "70002"}
        )
        raw_stdout = b"70002|RUNNING|Node\xffWait|2026-11-28T10:00:00\n"
        sacct_called: List[List[str]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/sacct":
                sacct_called.append(list(cmd))
                raise AssertionError("sacct must not be called for active squeue job")
            encoding = kwargs.get("encoding") or "utf-8"
            errors = kwargs.get("errors") or "strict"
            decoded = raw_stdout.decode(encoding, errors=errors)
            return _completed(cmd, stdout=decoded, returncode=0)

        adapter = SlurmReconciliationAdapter(
            squeue_bin="/fake/squeue",
            sacct_bin="/fake/sacct",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch([cand])
        assert result.warnings == ()
        assert sacct_called == []
        obs = result.observations[cand.run_dir]
        assert obs.terminal is False
        assert obs.status == "running"
        assert "\ufffd" in (obs.evidence["reason"] or "")


# ---------------------------------------------------------------------------
# 6. End-to-end reconcile_runs persistence and JSON Schema validation
# ---------------------------------------------------------------------------


class TestSlurmEndToEndPersistence:
    def test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        schema = _load_schema()
        validator = jsonschema.Draft202012Validator(schema)

        # Run 1: OOM-killed Slurm array task with running manifest + lock.
        oom_dir = tmp_path / "run-oom"
        manifest_path = _write_json(
            oom_dir / "manifest.json",
            {
                "run": {"run_id": "run-oom-001"},
                "status": {"outcome": "running"},
                "scheduler": {
                    "kind": "slurm",
                    "job_id": "98766",
                    "array_job_id": "98765",
                    "array_task_id": "1",
                },
            },
        )
        _write_json(
            oom_dir / ".pubrun.lock",
            {
                "run_id": "run-oom-001",
                "pid": 12345,
                "hostname": "compute-01",
                "started_at_utc": 1732800000.0,
            },
        )
        manifest_sha_before = _sha256_file(manifest_path)

        # Run 2: Active running Slurm job (must NOT write reconciliation.json).
        active_dir = tmp_path / "run-active"
        _write_json(
            active_dir / ".pubrun.lock",
            {
                "run_id": "run-active-002",
                "pid": 54321,
                "hostname": "compute-02",
                "started_at_utc": 1732800100.0,
                "scheduler": {"kind": "slurm", "job_id": "98770"},
            },
        )

        # Run 3: Unresolved Slurm job when sacct returns nothing (no sidecar).
        missing_dir = tmp_path / "run-missing"
        _write_json(
            missing_dir / ".pubrun.lock",
            {
                "run_id": "run-missing-003",
                "pid": 54322,
                "scheduler": {"kind": "slurm", "job_id": "98771"},
            },
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            if cmd[0] == "/fake/squeue":
                return _completed(
                    cmd,
                    stdout="98770|RUNNING|None|2026-11-28T10:01:40\n",
                    stderr="",
                    returncode=0,
                )
            if cmd[0] == "/fake/sacct":
                return _completed(
                    cmd,
                    stdout="\n".join(
                        [
                            _sacct_line(
                                "98765_1",
                                "98766",
                                "FAILED",
                                exit_code="1:0",
                                start="2026-11-28T10:00:00",
                                end="2026-11-28T10:10:00",
                                elapsed_raw="600",
                                max_rss="256M",
                            ),
                            _sacct_line(
                                "98765_1.batch",
                                "98766.batch",
                                "OUT_OF_MEMORY",
                                exit_code="0:9",
                                start="2026-11-28T10:00:00",
                                end="2026-11-28T10:10:00",
                                elapsed_raw="600",
                                max_rss="8192M",
                                reason="OutOfMemory",
                            ),
                        ]
                    )
                    + "\n",
                    returncode=0,
                )
            raise AssertionError(f"Unexpected cmd: {cmd}")

        registry = AdapterRegistry()
        registry.register(
            SlurmReconciliationAdapter(
                squeue_bin="/fake/squeue",
                sacct_bin="/fake/sacct",
                runner=fake_runner,
            )
        )

        summary = reconcile_runs(
            [oom_dir, active_dir, missing_dir],
            registry=registry,
            now_utc=1732801000.5,
        )

        assert summary.inspected == 3
        assert summary.reconciled == 1
        assert summary.still_running == 1
        assert summary.unresolved == 1
        assert summary.errors == 0
        assert summary.adapters_used == ("slurm",)

        # Persisted sidecar validates strictly against schemas/reconciliation.schema.json.
        sidecar = load_reconciliation(oom_dir)
        assert sidecar is not None
        validator.validate(sidecar)
        assert sidecar["adapter"] == "slurm"
        assert sidecar["status"] == "crashed"
        assert sidecar["reason"] == "oom_killed"
        assert sidecar["exit_code"] == 137
        assert sidecar["signal"] == 9
        assert sidecar["signal_name"] == "SIGKILL"
        assert isinstance(sidecar["reconciled_at_utc"], float)
        assert isinstance(sidecar["started_at_utc"], float)
        assert isinstance(sidecar["ended_at_utc"], float)
        assert sidecar["elapsed_seconds"] == pytest.approx(600.0)
        assert sidecar["evidence"]["max_rss_bytes"] == 8192 * 1024 * 1024
        assert sidecar["evidence"]["step_matched"] == "batch"

        # manifest.json remained byte-for-byte unchanged.
        assert _sha256_file(manifest_path) == manifest_sha_before

        # Non-terminal and unresolved runs wrote no sidecar.
        assert not (active_dir / RECONCILIATION_FILENAME).exists()
        assert not (missing_dir / RECONCILIATION_FILENAME).exists()
