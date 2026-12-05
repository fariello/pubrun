"""Unit, batching, state-mapping, failure-degradation, privacy, and JSON Schema
conformance tests for ``pubrun.reconcile.lsf.LsfReconciliationAdapter``.

NOTE: All ``bjobs -a -json -o`` fixtures in this module are synthesized from
the IBM Spectrum LSF 10.1+ formats recorded in research artifact ``42xuh-buf98``;
they were NOT captured from a live LSF cluster.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pytest

from pubrun.reconcile import (
    RECONCILIATION_FILENAME,
    AdapterRegistry,
    ReconciliationAdapter,
    ReconciliationCandidate,
    load_reconciliation,
    reconcile_runs,
)
from pubrun.reconcile.lsf import (
    _LSF_FIELDS,
    LsfReconciliationAdapter,
    _is_not_found_only_stderr,
    _lsf_exit_reason_keyword,
    _lsf_index_records,
    _lsf_query,
    _lsf_query_token,
    _lsf_record_key,
    _lsf_value,
    _map_lsf_outcome,
    _parse_lsf_exit_code,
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


def _lsf_candidate(
    tmp_path: Path,
    name: str,
    scheduler: Optional[Dict[str, Any]],
    *,
    run_id: Optional[str] = None,
    started_at_utc: Optional[float] = None,
) -> ReconciliationCandidate:
    return ReconciliationCandidate(
        run_dir=tmp_path / name,
        run_id=run_id or name,
        has_lock=True,
        started_at_utc=started_at_utc,
        scheduler=scheduler,
    )


def _completed(
    cmd: Sequence[str],
    *,
    stdout: Any = "",
    stderr: Any = "",
    returncode: int = 0,
) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(
        args=list(cmd),
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


# Synthesized IBM Spectrum LSF 10.1+ ``bjobs -a -json -o`` payload helper
# based on research artifact 42xuh-buf98 (not captured from a live LSF cluster).
def _bjobs_payload(
    records: List[Dict[str, Any]], *, records_key: str = "RECORDS"
) -> str:
    return json.dumps(
        {
            "COMMAND": "bjobs",
            "JOBS": len(records),
            records_key: records,
        }
    )


def _lsf_record(
    *,
    jobid: Any = "1234",
    jobindex: Any = "0",
    stat: Any = "DONE",
    exit_code: Any = "-",
    exit_reason: Any = "-",
    start_time: Any = "Nov 30 10:00:00 2026",
    finish_time: Any = "Nov 30 10:05:00 2026",
    run_time: Any = "300 second(s)",
    max_mem: Any = "123 Mbytes",
    error: Any = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    rec: Dict[str, Any] = {
        "JOBID": jobid,
        "JOBINDEX": jobindex,
        "STAT": stat,
        "EXIT_CODE": exit_code,
        "EXIT_REASON": exit_reason,
        "START_TIME": start_time,
        "FINISH_TIME": finish_time,
        "RUN_TIME": run_time,
        "MAX_MEM": max_mem,
    }
    if error is not None:
        rec["ERROR"] = error
    if extra:
        rec.update(extra)
    return rec


# ---------------------------------------------------------------------------
# 1. Pure helpers and can_handle validation (E-01)
# ---------------------------------------------------------------------------


class TestLsfHelpersAndCanHandle:
    def test_can_handle_accepts_valid_lsf_ids_and_normalizes_task(
        self, tmp_path: Path
    ) -> None:
        adapter = LsfReconciliationAdapter()
        assert isinstance(adapter, ReconciliationAdapter)
        assert adapter.name == "lsf"
        assert adapter.priority == 12

        plain = _lsf_candidate(
            tmp_path, "plain", {"kind": "lsf", "job_id": "1234"}
        )
        array_task = _lsf_candidate(
            tmp_path,
            "array-task",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "7"},
        )
        leading_zero_task = _lsf_candidate(
            tmp_path,
            "leading-zero",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "07"},
        )
        zero_task = _lsf_candidate(
            tmp_path,
            "zero-task",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "0"},
        )
        unicode_superscript_task = _lsf_candidate(
            tmp_path,
            "unicode-task",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "\u00b2"},
        )

        assert adapter.can_handle(plain) is True
        assert _lsf_query(plain) == ("1234", None)
        assert _lsf_query_token(*_lsf_query(plain)) == "1234"  # type: ignore[misc]

        assert adapter.can_handle(array_task) is True
        assert _lsf_query(array_task) == ("1234", "7")
        assert _lsf_query_token(*_lsf_query(array_task)) == "1234[7]"  # type: ignore[misc]

        assert adapter.can_handle(leading_zero_task) is True
        assert _lsf_query(leading_zero_task) == ("1234", "7")
        assert _lsf_query_token(*_lsf_query(leading_zero_task)) == "1234[7]"  # type: ignore[misc]

        assert adapter.can_handle(zero_task) is True
        assert _lsf_query(zero_task) == ("1234", None)
        assert _lsf_query_token(*_lsf_query(zero_task)) == "1234"  # type: ignore[misc]

        assert adapter.can_handle(unicode_superscript_task) is True
        assert _lsf_query(unicode_superscript_task) == ("1234", None)
        assert _lsf_query_token(*_lsf_query(unicode_superscript_task)) == "1234"  # type: ignore[misc]

    @pytest.mark.parametrize(
        "scheduler",
        [
            None,
            {},
            {"kind": "pbs", "job_id": "1234"},
            {"kind": "lsf"},
            {"kind": "lsf", "job_id": "-a"},
            {"kind": "lsf", "job_id": "1234[7]"},
            {"kind": "lsf", "job_id": "12 34"},
            {"kind": "lsf", "job_id": True},
            {"kind": "lsf", "job_id": 1234},
            {"kind": "lsf", "job_id": "1234\n5678"},
            {"kind": "lsf", "job_id": "   "},
            {"kind": "lsf", "job_id": "123456789012345678901"},
        ],
    )
    def test_can_handle_rejects_invalid_and_non_lsf(
        self, tmp_path: Path, scheduler: Optional[Dict[str, Any]]
    ) -> None:
        adapter = LsfReconciliationAdapter()
        cand = _lsf_candidate(tmp_path, "bad", scheduler)
        assert adapter.can_handle(cand) is False
        assert _lsf_query(cand) is None

    def test_record_key_value_exit_code_stderr_and_keyword_helpers(self) -> None:
        assert _lsf_record_key("not-a-dict") is None
        assert _lsf_record_key({"JOBID": "1234", "JOBINDEX": "0"}) == ("1234", None)
        assert _lsf_record_key({"JOBID": 1234, "JOBINDEX": 0}) == ("1234", None)
        assert _lsf_record_key({"JOBID": "1234", "JOBINDEX": "07"}) == ("1234", "7")
        assert _lsf_record_key({"JOBID": "1234", "JOBINDEX": 7}) == ("1234", "7")
        assert _lsf_record_key({"JOBID": "1234[07]"}) == ("1234", "7")
        assert _lsf_record_key({"JOBID": "1234[7]", "JOBINDEX": 7}) == ("1234", "7")
        assert _lsf_record_key({"JOBID": "1234[0]", "JOBINDEX": "0"}) == ("1234", None)
        assert _lsf_record_key({"JOBID": "1234[7]", "JOBINDEX": "8"}) is None
        assert _lsf_record_key({"JOBID": True}) is None
        assert _lsf_record_key({"JOBID": -1}) is None
        assert _lsf_record_key({1: "ignored", "jobid": "1234", "jobindex": "4"}) == (
            "1234",
            "4",
        )

        assert _lsf_value("not-a-dict", "STAT") is None
        assert _lsf_value({"stat": " DONE "}, "STAT") == "DONE"
        assert _lsf_value({"STAT": ""}, "STAT") is None
        assert _lsf_value({"STAT": " - "}, "STAT") is None
        assert _lsf_value({"STAT": 123}, "STAT") is None

        assert _parse_lsf_exit_code(0) == 0
        assert _parse_lsf_exit_code(137) == 137
        assert _parse_lsf_exit_code(" 137 ") == 137
        for bad in (True, False, -1, "-1", "-", "", "abc", 1.5, "\u00b2", None):
            assert _parse_lsf_exit_code(bad) is None

        assert _is_not_found_only_stderr("") is False
        assert _is_not_found_only_stderr("   \n ") is False
        assert _is_not_found_only_stderr("Job <1234> is not found\n") is True
        assert (
            _is_not_found_only_stderr(
                "Job <1234> is not found\nJob <5678> IS NOT FOUND\n"
            )
            is True
        )
        assert (
            _is_not_found_only_stderr(
                "Job <1234> is not found\nCannot contact mbatchd\n"
            )
            is False
        )

        assert (
            _lsf_exit_reason_keyword(
                "\x1b[31mTERM_MEMLIMIT\x1b[0m: job killed after reaching limit"
            )
            == "TERM_MEMLIMIT"
        )
        assert _lsf_exit_reason_keyword("no keyword here") is None
        assert _lsf_exit_reason_keyword(None) is None

        # Non-dict / non-list payloads return empty dict from _lsf_index_records.
        assert _lsf_index_records(None) == {}
        assert _lsf_index_records({"RECORDS": "bad"}) == {}


# ---------------------------------------------------------------------------
# 2. Constructor validation, batching, command, and environment (E-02)
# ---------------------------------------------------------------------------


class TestLsfConstructorBatchingAndEnv:
    def test_constructor_validation_batch_size_and_timeout(self) -> None:
        assert LsfReconciliationAdapter(batch_size=1).batch_size == 1
        assert LsfReconciliationAdapter(batch_size=200).batch_size == 200
        assert LsfReconciliationAdapter(timeout_seconds=1.5).timeout_seconds == 1.5

        for bad_batch in (0, -1, 201, True, False):
            with pytest.raises(ValueError):
                LsfReconciliationAdapter(batch_size=bad_batch)  # type: ignore[arg-type]

        for bad_timeout in (0, 0.0, -5.0, float("nan"), float("inf"), True, False):
            with pytest.raises(ValueError):
                LsfReconciliationAdapter(timeout_seconds=bad_timeout)  # type: ignore[arg-type]

    def test_batching_450_distinct_ids_array_token_and_no_path_lookup_when_empty(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # 1. Empty or non-LSF candidates make zero shutil.which calls and no warnings.
        which_calls: List[str] = []

        def fake_which(name: str) -> Optional[str]:
            which_calls.append(name)
            return None

        monkeypatch.setattr("shutil.which", fake_which)
        adapter_empty = LsfReconciliationAdapter()
        res_empty = adapter_empty.reconcile_batch([])
        assert res_empty.observations == {}
        assert res_empty.warnings == ()

        pbs_only = _lsf_candidate(
            tmp_path, "pbs-only", {"kind": "pbs", "job_id": "1234.srv"}
        )
        res_other = adapter_empty.reconcile_batch([pbs_only])
        assert res_other.observations == {}
        assert res_other.warnings == ()
        assert which_calls == []

        # 2. 450 distinct IDs (including one array candidate) -> 3 calls of 200, 200, 50.
        candidates: List[ReconciliationCandidate] = [
            _lsf_candidate(
                tmp_path,
                "arr-0",
                {"kind": "lsf", "job_id": "1234", "array_task_id": "7"},
            )
        ]
        for idx in range(1, 450):
            candidates.append(
                _lsf_candidate(
                    tmp_path,
                    f"run-{idx}",
                    {"kind": "lsf", "job_id": str(2000 + idx)},
                )
            )
        # Shared candidate reusing the array element ID should deduplicate.
        shared = _lsf_candidate(
            tmp_path,
            "arr-dup",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "07"},
        )
        candidates.append(shared)

        recorded_chunks: List[List[str]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            assert cmd[:5] == ["/fake/bjobs", "-a", "-json", "-o", _LSF_FIELDS]
            chunk = cmd[5:]
            recorded_chunks.append(chunk)
            records = [_lsf_record(jobid=tok, stat="DONE") for tok in chunk]
            return _completed(cmd, stdout=_bjobs_payload(records), returncode=0)

        adapter = LsfReconciliationAdapter(bjobs_bin="/fake/bjobs", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert [len(c) for c in recorded_chunks] == [200, 200, 50]
        assert recorded_chunks[0][0] == "1234[7]"
        assert result.warnings == ()
        assert len(result.observations) == 451
        assert result.observations[candidates[0].run_dir].status == "completed"
        assert result.observations[shared.run_dir].status == "completed"

    def test_command_flags_shell_false_and_env_overrides_and_stripping(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("LSB_BJOBS_FORMAT", "jobid stat")
        monkeypatch.setenv("LSB_HMS_TIME_FORMAT", "Y")
        monkeypatch.setenv("LSF_ENVDIR", "/opt/lsf/conf")
        cand = _lsf_candidate(
            tmp_path,
            "env-run",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "7"},
        )

        calls: List[Tuple[List[str], Dict[str, Any]]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            calls.append((list(cmd), dict(kwargs)))
            return _completed(
                cmd,
                stdout=_bjobs_payload([_lsf_record(jobid="1234[7]", stat="DONE")]),
                returncode=0,
            )

        adapter = LsfReconciliationAdapter(
            bjobs_bin="/usr/bin/bjobs", runner=fake_runner
        )
        result = adapter.reconcile_batch([cand])

        assert len(calls) == 1
        cmd, kwargs = calls[0]
        assert cmd == ["/usr/bin/bjobs", "-a", "-json", "-o", _LSF_FIELDS, "1234[7]"]
        assert kwargs["shell"] is False
        assert kwargs["env"]["TZ"] == "UTC"
        assert kwargs["env"]["LC_ALL"] == "C"
        assert kwargs["env"]["LSB_DISPLAY_YEAR"] == "Y"
        assert "LSB_BJOBS_FORMAT" not in kwargs["env"]
        assert "LSB_HMS_TIME_FORMAT" not in kwargs["env"]
        assert kwargs["env"]["LSF_ENVDIR"] == "/opt/lsf/conf"
        assert cand.run_dir in result.observations


# ---------------------------------------------------------------------------
# 3. Outcome mapping, matching, timestamps, memory, and reuse guard
# ---------------------------------------------------------------------------


class TestLsfOutcomeMappingMatchingAndTimestamps:
    @pytest.mark.parametrize(
        (
            "case_id",
            "stat",
            "exit_code",
            "exit_reason",
            "expected_status",
            "expected_reason",
            "expected_exit_code",
            "expected_signal",
            "expected_signal_name",
            "expected_keyword",
        ),
        [
            ("DONE", "DONE", "-", "-", "completed", "completed", 0, None, None, None),
            (
                "TERM_MEMLIMIT",
                "EXIT",
                "137",
                "TERM_MEMLIMIT: job killed after reaching LSF memory usage limit",
                "crashed",
                "oom_killed",
                137,
                None,
                None,
                "TERM_MEMLIMIT",
            ),
            (
                "TERM_SWAP",
                "EXIT",
                "137",
                "TERM_SWAP",
                "crashed",
                "oom_killed",
                137,
                None,
                None,
                "TERM_SWAP",
            ),
            (
                "TERM_RUNLIMIT",
                "EXIT",
                "140",
                "TERM_RUNLIMIT: job killed after reaching LSF run time limit",
                "crashed",
                "timeout",
                140,
                None,
                None,
                "TERM_RUNLIMIT",
            ),
            (
                "TERM_CPULIMIT",
                "EXIT",
                "152",
                "TERM_CPULIMIT",
                "crashed",
                "timeout",
                152,
                None,
                None,
                "TERM_CPULIMIT",
            ),
            (
                "TERM_DEADLINE",
                "EXIT",
                "140",
                "TERM_DEADLINE",
                "crashed",
                "timeout",
                140,
                None,
                None,
                "TERM_DEADLINE",
            ),
            (
                "TERM_PREEMPT",
                "EXIT",
                "143",
                "TERM_PREEMPT",
                "interrupted",
                "preempted",
                143,
                None,
                None,
                "TERM_PREEMPT",
            ),
            (
                "TERM_OWNER",
                "EXIT",
                "143",
                "TERM_OWNER: job killed by owner",
                "interrupted",
                "cancelled",
                143,
                None,
                None,
                "TERM_OWNER",
            ),
            (
                "TERM_ADMIN",
                "EXIT",
                "143",
                "TERM_ADMIN",
                "interrupted",
                "cancelled",
                143,
                None,
                None,
                "TERM_ADMIN",
            ),
            (
                "TERM_FORCE_OWNER",
                "EXIT",
                "137",
                "TERM_FORCE_OWNER",
                "interrupted",
                "cancelled",
                137,
                None,
                None,
                "TERM_FORCE_OWNER",
            ),
            (
                "TERM_FORCE_ADMIN",
                "EXIT",
                "137",
                "TERM_FORCE_ADMIN",
                "interrupted",
                "cancelled",
                137,
                None,
                None,
                "TERM_FORCE_ADMIN",
            ),
            (
                "EXIT_137_str",
                "EXIT",
                "137",
                "-",
                "crashed",
                "failed",
                137,
                9,
                "SIGKILL",
                None,
            ),
            (
                "EXIT_137_int",
                "EXIT",
                137,
                "-",
                "crashed",
                "failed",
                137,
                9,
                "SIGKILL",
                None,
            ),
            (
                "EXIT_128_boundary",
                "EXIT",
                "128",
                "-",
                "failed",
                "failed",
                128,
                None,
                None,
                None,
            ),
            (
                "EXIT_193_boundary",
                "EXIT",
                "193",
                "-",
                "failed",
                "failed",
                193,
                None,
                None,
                None,
            ),
            (
                "EXIT_3",
                "EXIT",
                "3",
                "-",
                "failed",
                "failed",
                3,
                None,
                None,
                None,
            ),
            (
                "EXIT_missing",
                "EXIT",
                "-",
                "-",
                "failed",
                "failed",
                None,
                None,
                None,
                None,
            ),
            (
                "EXIT_TERM_LOAD_signal",
                "EXIT",
                "137",
                "TERM_LOAD",
                "crashed",
                "failed",
                137,
                9,
                "SIGKILL",
                "TERM_LOAD",
            ),
            (
                "EXIT_TERM_LOAD_failed",
                "EXIT",
                "3",
                "TERM_LOAD",
                "failed",
                "failed",
                3,
                None,
                None,
                "TERM_LOAD",
            ),
        ],
    )
    def test_terminal_outcome_mapping_and_medium_confidence(
        self,
        tmp_path: Path,
        case_id: str,
        stat: str,
        exit_code: Any,
        exit_reason: str,
        expected_status: str,
        expected_reason: str,
        expected_exit_code: Optional[int],
        expected_signal: Optional[int],
        expected_signal_name: Optional[str],
        expected_keyword: Optional[str],
    ) -> None:
        cand = _lsf_candidate(
            tmp_path, case_id, {"kind": "lsf", "job_id": "2001"}
        )
        payload = _bjobs_payload(
            [
                _lsf_record(
                    jobid="2001",
                    stat=stat,
                    exit_code=exit_code,
                    exit_reason=exit_reason,
                )
            ]
        )
        adapter = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload, returncode=0),
        )
        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]

        assert obs.adapter == "lsf"
        assert obs.terminal is True
        assert obs.confidence == "medium"
        assert obs.status == expected_status
        assert obs.reason == expected_reason
        assert obs.exit_code == expected_exit_code
        assert obs.signal == expected_signal
        assert obs.signal_name == expected_signal_name
        assert obs.evidence["query_source"] == "bjobs"
        assert obs.evidence["job_id"] == "2001"
        assert obs.evidence["job_index"] is None
        assert obs.evidence["stat"] == stat
        assert obs.evidence["exit_code"] == expected_exit_code
        assert obs.evidence["exit_reason_keyword"] == expected_keyword
        if expected_exit_code is not None:
            assert f"EXIT_CODE={expected_exit_code}" in obs.detail
        else:
            assert "EXIT_CODE=" not in obs.detail
        if expected_keyword is not None:
            assert expected_keyword in obs.detail

    @pytest.mark.parametrize("active_state", ["RUN", "PEND"])
    def test_active_states_running_without_ended_at_or_exit_code_in_detail(
        self, tmp_path: Path, active_state: str
    ) -> None:
        cand = _lsf_candidate(
            tmp_path, f"active-{active_state}", {"kind": "lsf", "job_id": "3001"}
        )
        payload = _bjobs_payload(
            [
                _lsf_record(
                    jobid="3001",
                    stat=active_state,
                    exit_code="-",
                    exit_reason="-",
                    finish_time="Nov 30 12:00:00 2026",
                )
            ]
        )
        adapter = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload, returncode=0),
        )
        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]

        assert obs.terminal is False
        assert obs.status == "running"
        assert obs.reason == "lsf_active"
        assert obs.confidence == "medium"
        assert obs.ended_at_utc is None
        assert obs.exit_code is None
        assert obs.signal is None
        assert obs.signal_name is None
        assert obs.evidence["exit_code"] is None
        assert "EXIT_CODE" not in obs.detail
        assert obs.detail == f"LSF job 3001: STAT={active_state}."

    @pytest.mark.parametrize("unknown_state", ["UNKWN", "ZOMBI"])
    def test_unknown_and_zombi_states_stay_unresolved(
        self, tmp_path: Path, unknown_state: str
    ) -> None:
        assert _map_lsf_outcome(unknown_state, None, None) == (
            False,
            "unresolved",
            "lsf_unknown",
            None,
            None,
            None,
        )
        cand = _lsf_candidate(
            tmp_path, f"unk-{unknown_state}", {"kind": "lsf", "job_id": "4001"}
        )
        payload = _bjobs_payload([_lsf_record(jobid="4001", stat=unknown_state)])
        adapter = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload, returncode=0),
        )
        result = adapter.reconcile_batch([cand])
        assert cand.run_dir not in result.observations
        assert result.warnings == ()

    def test_matching_array_shapes_conflicts_lowercase_and_error_records(
        self, tmp_path: Path
    ) -> None:
        # 1. Shape A: JOBID "1234" with string JOBINDEX "7"
        c_shape_str = _lsf_candidate(
            tmp_path, "arr-str", {"kind": "lsf", "job_id": "1234", "array_task_id": "7"}
        )
        res_str = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd,
                stdout=_bjobs_payload(
                    [_lsf_record(jobid="1234", jobindex="7", stat="DONE")]
                ),
            ),
        ).reconcile_batch([c_shape_str])
        obs_str = res_str.observations[c_shape_str.run_dir]
        assert obs_str.status == "completed"
        assert obs_str.evidence["job_id"] == "1234"
        assert obs_str.evidence["job_index"] == "7"

        # 2. Shape A with JSON int JOBINDEX 7
        c_shape_int = _lsf_candidate(
            tmp_path, "arr-int", {"kind": "lsf", "job_id": "1234", "array_task_id": "7"}
        )
        res_int = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd,
                stdout=_bjobs_payload(
                    [_lsf_record(jobid="1234", jobindex=7, stat="DONE")]
                ),
            ),
        ).reconcile_batch([c_shape_int])
        assert res_int.observations[c_shape_int.run_dir].status == "completed"

        # 3. Shape B: JOBID "1234[7]"
        c_shape_bracket = _lsf_candidate(
            tmp_path,
            "arr-bracket",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "7"},
        )
        res_bracket = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd,
                stdout=_bjobs_payload(
                    [_lsf_record(jobid="1234[7]", jobindex="-", stat="DONE")]
                ),
            ),
        ).reconcile_batch([c_shape_bracket])
        assert res_bracket.observations[c_shape_bracket.run_dir].status == "completed"

        # 4. Conflicting bracket index vs JOBINDEX stays unresolved
        c_conflict = _lsf_candidate(
            tmp_path,
            "arr-conflict",
            {"kind": "lsf", "job_id": "1234", "array_task_id": "7"},
        )
        res_conflict = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd,
                stdout=_bjobs_payload(
                    [_lsf_record(jobid="1234[7]", jobindex="8", stat="DONE")]
                ),
            ),
        ).reconcile_batch([c_conflict])
        assert c_conflict.run_dir not in res_conflict.observations
        assert res_conflict.warnings == ()

        # 5. Non-empty ERROR skipped with no warning; ERROR "" or "-" kept; lowercase keys accepted
        c_err = _lsf_candidate(tmp_path, "err", {"kind": "lsf", "job_id": "5001"})
        c_err_blank = _lsf_candidate(
            tmp_path, "err-blank", {"kind": "lsf", "job_id": "5002"}
        )
        c_err_dash = _lsf_candidate(
            tmp_path, "err-dash", {"kind": "lsf", "job_id": "5003"}
        )
        c_lower = _lsf_candidate(
            tmp_path, "lower", {"kind": "lsf", "job_id": "5004"}
        )
        payload_mixed = _bjobs_payload(
            [
                {"JOBID": "5001", "ERROR": "Job <5001> is not found"},
                _lsf_record(jobid="5002", stat="DONE", error=""),
                _lsf_record(jobid="5003", stat="DONE", error="-"),
                {
                    "jobid": "5004",
                    "jobindex": "0",
                    "stat": "done",
                    "exit_code": "-",
                    "exit_reason": "-",
                    "start_time": "Nov 30 10:00:00 2026",
                    "finish_time": "Nov 30 10:05:00 2026",
                    "run_time": "300 second(s)",
                    "max_mem": "123 Mbytes",
                },
            ],
            records_key="records",
        )
        res_mixed = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload_mixed),
        ).reconcile_batch([c_err, c_err_blank, c_err_dash, c_lower])
        assert c_err.run_dir not in res_mixed.observations
        assert res_mixed.observations[c_err_blank.run_dir].status == "completed"
        assert res_mixed.observations[c_err_dash.run_dir].status == "completed"
        assert res_mixed.observations[c_lower.run_dir].status == "completed"
        assert res_mixed.warnings == ()

    def test_duplicate_records_two_and_three_occurrences_stay_unresolved(
        self, tmp_path: Path
    ) -> None:
        c_dup2 = _lsf_candidate(tmp_path, "dup2", {"kind": "lsf", "job_id": "6001"})
        c_dup3 = _lsf_candidate(tmp_path, "dup3", {"kind": "lsf", "job_id": "6002"})
        c_ok = _lsf_candidate(tmp_path, "ok", {"kind": "lsf", "job_id": "6003"})

        payload = _bjobs_payload(
            [
                _lsf_record(jobid="6001", stat="DONE"),
                _lsf_record(jobid="6001", stat="EXIT", exit_code="1"),
                _lsf_record(jobid="6002", stat="DONE"),
                _lsf_record(jobid="6002", stat="EXIT", exit_code="1"),
                _lsf_record(jobid="6002", stat="DONE"),
                _lsf_record(jobid="6003", stat="DONE"),
            ]
        )
        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload),
        ).reconcile_batch([c_dup2, c_dup3, c_ok])

        assert c_dup2.run_dir not in res.observations
        assert c_dup3.run_dir not in res.observations
        assert res.observations[c_ok.run_dir].status == "completed"

        # Also verify cross-chunk duplicates stay excluded when a later chunk repeats the key.
        c_xchunk1 = _lsf_candidate(
            tmp_path, "xc1", {"kind": "lsf", "job_id": "6101"}
        )
        c_xchunk2 = _lsf_candidate(
            tmp_path, "xc2", {"kind": "lsf", "job_id": "6102"}
        )
        call_num = 0

        def cross_chunk_runner(
            cmd: List[str], **_kw: Any
        ) -> subprocess.CompletedProcess:
            nonlocal call_num
            call_num += 1
            if call_num == 1:
                recs = [
                    _lsf_record(jobid="6101", stat="DONE"),
                    _lsf_record(jobid="6101", stat="EXIT", exit_code="2"),
                ]
            else:
                recs = [
                    _lsf_record(jobid="6101", stat="DONE"),
                    _lsf_record(jobid="6102", stat="DONE"),
                ]
            return _completed(cmd, stdout=_bjobs_payload(recs))

        res_xc = LsfReconciliationAdapter(
            batch_size=1, bjobs_bin="/fake/bjobs", runner=cross_chunk_runner
        ).reconcile_batch([c_xchunk1, c_xchunk2])
        assert c_xchunk1.run_dir not in res_xc.observations
        assert res_xc.observations[c_xchunk2.run_dir].status == "completed"

    def test_times_estimated_finish_runtime_fallback_and_memory(
        self, tmp_path: Path
    ) -> None:
        expected_start_a = datetime(
            2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc
        ).timestamp()
        expected_end_a = datetime(
            2026, 11, 30, 11, 0, 0, tzinfo=timezone.utc
        ).timestamp()

        c_sec = _lsf_candidate(tmp_path, "sec", {"kind": "lsf", "job_id": "7001"})
        c_hms = _lsf_candidate(tmp_path, "hms", {"kind": "lsf", "job_id": "7002"})
        c_est = _lsf_candidate(tmp_path, "est", {"kind": "lsf", "job_id": "7003"})
        c_fallback = _lsf_candidate(
            tmp_path, "fallback", {"kind": "lsf", "job_id": "7004"}
        )

        payload = _bjobs_payload(
            [
                _lsf_record(
                    jobid="7001",
                    stat="DONE",
                    start_time="Nov 30 10:00:00 2026",
                    finish_time="Nov 30 11:00:00 2026",
                    run_time="3600 second(s)",
                    max_mem="123 Mbytes",
                ),
                _lsf_record(
                    jobid="7002",
                    stat="DONE",
                    start_time="Nov 30 2026 10:00",
                    finish_time="Nov 30 2026 11:00",
                    run_time="01:00:00",
                    max_mem="123 Mbytes",
                ),
                _lsf_record(
                    jobid="7003",
                    stat="DONE",
                    start_time="Nov 30 10:00:00 2026",
                    finish_time="Nov 30 11:00:00 2026 L",
                    run_time="-",
                    max_mem="-",
                ),
                _lsf_record(
                    jobid="7004",
                    stat="DONE",
                    start_time="Nov 30 10:00:00 2026",
                    finish_time="Nov 30 11:00:00 2026",
                    run_time="-",
                    max_mem="-",
                ),
            ]
        )
        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload),
        ).reconcile_batch([c_sec, c_hms, c_est, c_fallback])

        obs_sec = res.observations[c_sec.run_dir]
        assert obs_sec.started_at_utc == pytest.approx(expected_start_a)
        assert obs_sec.ended_at_utc == pytest.approx(expected_end_a)
        assert obs_sec.elapsed_seconds == pytest.approx(3600.0)
        assert obs_sec.evidence["max_mem_bytes"] == 128974848

        obs_hms = res.observations[c_hms.run_dir]
        assert obs_hms.started_at_utc == pytest.approx(expected_start_a)
        assert obs_hms.ended_at_utc == pytest.approx(expected_end_a)
        assert obs_hms.elapsed_seconds == pytest.approx(3600.0)
        assert obs_hms.evidence["max_mem_bytes"] == 128974848

        obs_est = res.observations[c_est.run_dir]
        assert obs_est.started_at_utc == pytest.approx(expected_start_a)
        assert obs_est.ended_at_utc is None
        assert obs_est.elapsed_seconds is None

        obs_fb = res.observations[c_fallback.run_dir]
        assert obs_fb.started_at_utc == pytest.approx(expected_start_a)
        assert obs_fb.ended_at_utc == pytest.approx(expected_end_a)
        assert obs_fb.elapsed_seconds == pytest.approx(3600.0)

    def test_job_id_reuse_guard_rejects_mismatched_start_time(
        self, tmp_path: Path
    ) -> None:
        finish_epoch = datetime(
            2026, 11, 30, 10, 5, 0, tzinfo=timezone.utc
        ).timestamp()
        cand = _lsf_candidate(
            tmp_path,
            "reused",
            {"kind": "lsf", "job_id": "8001", "array_task_id": "3"},
            started_at_utc=finish_epoch + 7200.0,
        )
        payload = _bjobs_payload(
            [
                _lsf_record(
                    jobid="8001",
                    jobindex="3",
                    stat="DONE",
                    start_time="Nov 30 10:00:00 2026",
                    finish_time="Nov 30 10:05:00 2026",
                )
            ]
        )
        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload),
        ).reconcile_batch([cand])

        assert cand.run_dir not in res.observations
        assert res.warnings == (
            "LSF job 8001[3] record does not match the run start time; "
            "the job ID may have been reused.",
        )


# ---------------------------------------------------------------------------
# 4. Failure handling and privacy (E-02)
# ---------------------------------------------------------------------------


class TestLsfFailureHandlingAndPrivacy:
    def test_missing_bjobs_binary_empty_string_and_which_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cand = _lsf_candidate(tmp_path, "run", {"kind": "lsf", "job_id": "9001"})
        called: List[List[str]] = []

        def fail_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            called.append(list(cmd))
            raise AssertionError("runner should not be invoked")

        res_empty = LsfReconciliationAdapter(
            bjobs_bin="", runner=fail_runner
        ).reconcile_batch([cand])
        assert res_empty.observations == {}
        assert res_empty.warnings == (
            "LSF bjobs was not found on PATH; skipping LSF reconciliation.",
        )
        assert called == []

        monkeypatch.setattr("shutil.which", lambda _name: None)
        res_missing = LsfReconciliationAdapter(
            bjobs_bin=None, runner=fail_runner
        ).reconcile_batch([cand])
        assert res_missing.observations == {}
        assert res_missing.warnings == (
            "LSF bjobs was not found on PATH; skipping LSF reconciliation.",
        )
        assert called == []

    def test_oserror_aborts_remaining_chunks(self, tmp_path: Path) -> None:
        candidates = [
            _lsf_candidate(
                tmp_path, f"run-{idx}", {"kind": "lsf", "job_id": str(10000 + idx)}
            )
            for idx in range(250)
        ]
        calls = 0

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            nonlocal calls
            calls += 1
            raise FileNotFoundError("bjobs not found")

        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs", runner=fake_runner
        ).reconcile_batch(candidates)

        assert calls == 1
        assert res.observations == {}
        assert len(res.warnings) == 1
        assert "bjobs" in res.warnings[0]

    def test_timeout_on_chunk1_continues_to_chunk2(self, tmp_path: Path) -> None:
        candidates = [
            _lsf_candidate(
                tmp_path, f"run-{idx}", {"kind": "lsf", "job_id": str(11000 + idx)}
            )
            for idx in range(250)
        ]
        calls = 0

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise subprocess.TimeoutExpired(cmd=cmd, timeout=15.0)
            records = [_lsf_record(jobid=tok, stat="DONE") for tok in cmd[5:]]
            return _completed(cmd, stdout=_bjobs_payload(records), returncode=0)

        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs", runner=fake_runner
        ).reconcile_batch(candidates)

        assert calls == 2
        assert len(res.observations) == 50
        assert len(res.warnings) == 1
        assert "timed out" in res.warnings[0].lower()

    @pytest.mark.parametrize(
        ("label", "stdout", "stderr", "returncode", "expect_warning"),
        [
            ("non_json", "not-json{{{", "bjobs: syntax error", 1, True),
            ("empty_stdout_empty_stderr", "", "", 0, True),
            ("non_str_outputs", None, None, 0, True),
            ("json_list_not_dict", "[]", "", 0, True),
            ("records_not_list", '{"RECORDS": "bad"}', "", 0, True),
            ("missing_records_key", '{"COMMAND": "bjobs"}', "", 0, True),
            (
                "not_found_only_stderr",
                "",
                "Job <1234> is not found\n",
                255,
                False,
            ),
            (
                "exit_code_1_empty_records",
                '{"COMMAND": "bjobs", "JOBS": 0, "RECORDS": []}',
                "Cannot contact mbatchd on host master01\n",
                1,
                True,
            ),
        ],
    )
    def test_malformed_empty_not_found_and_unexpected_exit_outputs(
        self,
        tmp_path: Path,
        label: str,
        stdout: Any,
        stderr: Any,
        returncode: int,
        expect_warning: bool,
    ) -> None:
        cand = _lsf_candidate(tmp_path, label, {"kind": "lsf", "job_id": "1234"})
        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd, stdout=stdout, stderr=stderr, returncode=returncode
            ),
        ).reconcile_batch([cand])

        assert res.observations == {}
        if expect_warning:
            assert len(res.warnings) == 1
            if label == "exit_code_1_empty_records":
                assert "1" in res.warnings[0]
                assert "Cannot contact mbatchd" in res.warnings[0]
        else:
            assert res.warnings == ()

    def test_exit_code_255_with_valid_partial_json_and_raw_control_chars(
        self, tmp_path: Path
    ) -> None:
        c_found = _lsf_candidate(tmp_path, "found", {"kind": "lsf", "job_id": "1234"})
        c_missing = _lsf_candidate(
            tmp_path, "missing", {"kind": "lsf", "job_id": "9999"}
        )
        raw_json = (
            '{"COMMAND": "bjobs", "JOBS": 2, "RECORDS": ['
            '{"JOBID": "1234", "JOBINDEX": "0", "STAT": "DONE", '
            '"EXIT_CODE": "-", "EXIT_REASON": "-", '
            '"START_TIME": "Nov 30 10:00:00 2026", '
            '"FINISH_TIME": "Nov 30 10:05:00 2026", '
            '"RUN_TIME": "300 second(s)", "MAX_MEM": "123 Mbytes", '
            '"JOB_NAME": "raw\x07ctrl"}, '
            '{"JOBID": "9999", "ERROR": "Job <9999> is not found"}'
            "]}"
        )
        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd,
                stdout=raw_json,
                stderr="Job <9999> is not found\n",
                returncode=255,
            ),
        ).reconcile_batch([c_found, c_missing])

        assert res.observations[c_found.run_dir].status == "completed"
        assert c_missing.run_dir not in res.observations
        assert res.warnings == ()

    def test_bounded_warnings_more_than_five_failures(self, tmp_path: Path) -> None:
        candidates = [
            _lsf_candidate(
                tmp_path, f"chunk-{idx}", {"kind": "lsf", "job_id": str(12000 + idx)}
            )
            for idx in range(7)
        ]

        res = LsfReconciliationAdapter(
            batch_size=1,
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd, stdout="not-json", stderr="mbatchd unavailable", returncode=1
            ),
        ).reconcile_batch(candidates)

        assert res.observations == {}
        assert len(res.warnings) == 6
        assert res.warnings[-1] == "Suppressed 2 additional bjobs warning(s)."

    def test_privacy_allowlist_strips_exit_reason_free_text_and_sensitive_fields(
        self, tmp_path: Path
    ) -> None:
        free_text = "killed on host SECRET_EXEC_HOST for user SECRET_USER_ALICE running /secret/train.py"
        markers = [
            "SECRET_EXEC_HOST",
            "SECRET_USER_ALICE",
            "/secret/train.py",
            "SECRET_JOB_NAME_42",
            "SECRET_CMD_ARG_TOKEN",
        ]
        cand = _lsf_candidate(tmp_path, "privacy", {"kind": "lsf", "job_id": "13001"})
        record = _lsf_record(
            jobid="13001",
            stat="EXIT",
            exit_code="137",
            exit_reason=f"TERM_MEMLIMIT: {free_text}",
            extra={
                "USER": "SECRET_USER_ALICE",
                "EXEC_HOST": "SECRET_EXEC_HOST",
                "JOB_NAME": "SECRET_JOB_NAME_42",
                "COMMAND": "python /secret/train.py --token SECRET_CMD_ARG_TOKEN",
            },
        )
        res = LsfReconciliationAdapter(
            bjobs_bin="/fake/bjobs",
            runner=lambda cmd, **_kw: _completed(
                cmd, stdout=_bjobs_payload([record]), returncode=0
            ),
        ).reconcile_batch([cand])
        obs = res.observations[cand.run_dir]

        assert set(obs.evidence.keys()) == {
            "query_source",
            "job_id",
            "job_index",
            "stat",
            "exit_code",
            "exit_reason_keyword",
            "max_mem_bytes",
        }
        assert obs.evidence["exit_reason_keyword"] == "TERM_MEMLIMIT"
        assert obs.detail == "LSF job 13001: STAT=EXIT, EXIT_CODE=137, TERM_MEMLIMIT."
        serialized = json.dumps(obs.evidence) + "\n" + obs.detail
        for marker in markers:
            assert marker not in serialized


# ---------------------------------------------------------------------------
# 5. End-to-end reconcile_runs persistence and JSON Schema validation (E-03)
# ---------------------------------------------------------------------------


class TestLsfEndToEndPersistence:
    def test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        schema = _load_schema()
        validator = jsonschema.Draft202012Validator(schema)

        start_epoch = datetime(2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc).timestamp()

        # Run 1: OOM-killed LSF array element with running manifest + lock.
        oom_dir = tmp_path / "run-lsf-oom"
        manifest_path = _write_json(
            oom_dir / "manifest.json",
            {
                "run": {"run_id": "run-lsf-oom-001"},
                "status": {"outcome": "running"},
                "scheduler": {
                    "kind": "lsf",
                    "job_id": "88001",
                    "array_job_id": "88001",
                    "array_task_id": "7",
                },
            },
        )
        _write_json(
            oom_dir / ".pubrun.lock",
            {
                "run_id": "run-lsf-oom-001",
                "pid": 12345,
                "hostname": "lsf-node-01",
                "started_at_utc": start_epoch,
            },
        )
        manifest_sha_before = _sha256_file(manifest_path)

        # Run 2: Active running LSF job (must NOT write reconciliation.json).
        active_dir = tmp_path / "run-lsf-active"
        _write_json(
            active_dir / ".pubrun.lock",
            {
                "run_id": "run-lsf-active-002",
                "pid": 12346,
                "hostname": "lsf-node-02",
                "started_at_utc": start_epoch,
                "scheduler": {"kind": "lsf", "job_id": "88002"},
            },
        )

        # Run 3: Purged LSF job (ERROR record -> unresolved, no sidecar).
        missing_dir = tmp_path / "run-lsf-missing"
        _write_json(
            missing_dir / ".pubrun.lock",
            {
                "run_id": "run-lsf-missing-003",
                "pid": 12347,
                "hostname": "lsf-node-03",
                "started_at_utc": start_epoch,
                "scheduler": {"kind": "lsf", "job_id": "88003"},
            },
        )

        payload = _bjobs_payload(
            [
                _lsf_record(
                    jobid="88001",
                    jobindex="7",
                    stat="EXIT",
                    exit_code="137",
                    exit_reason="TERM_MEMLIMIT: job killed after reaching LSF memory usage limit",
                    start_time="Nov 30 10:00:00 2026",
                    finish_time="Nov 30 10:10:00 2026",
                    run_time="600 second(s)",
                    max_mem="123 Mbytes",
                ),
                _lsf_record(
                    jobid="88002",
                    jobindex="0",
                    stat="RUN",
                    exit_code="-",
                    exit_reason="-",
                    start_time="Nov 30 10:00:00 2026",
                    finish_time="Nov 30 11:00:00 2026 L",
                    run_time="120 second(s)",
                    max_mem="64 Mbytes",
                ),
                {"JOBID": "88003", "ERROR": "Job <88003> is not found"},
            ]
        )

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            assert cmd[:5] == ["/fake/bjobs", "-a", "-json", "-o", _LSF_FIELDS]
            return _completed(cmd, stdout=payload, returncode=255)

        registry = AdapterRegistry()
        registry.register(
            LsfReconciliationAdapter(bjobs_bin="/fake/bjobs", runner=fake_runner)
        )

        summary = reconcile_runs(
            [oom_dir, active_dir, missing_dir],
            registry=registry,
            now_utc=start_epoch + 900.5,
        )

        assert summary.inspected == 3
        assert summary.reconciled == 1
        assert summary.still_running == 1
        assert summary.unresolved == 1
        assert summary.errors == 0
        assert summary.adapters_used == ("lsf",)

        sidecar = load_reconciliation(oom_dir)
        assert sidecar is not None
        validator.validate(sidecar)
        assert sidecar["adapter"] == "lsf"
        assert sidecar["status"] == "crashed"
        assert sidecar["reason"] == "oom_killed"
        assert sidecar["confidence"] == "medium"
        assert sidecar["final"] is True
        assert sidecar["exit_code"] == 137
        assert sidecar["signal"] is None
        assert sidecar["signal_name"] is None
        assert sidecar["elapsed_seconds"] == pytest.approx(600.0)
        assert sidecar["evidence"]["query_source"] == "bjobs"
        assert sidecar["evidence"]["job_id"] == "88001"
        assert sidecar["evidence"]["job_index"] == "7"
        assert sidecar["evidence"]["stat"] == "EXIT"
        assert sidecar["evidence"]["exit_code"] == 137
        assert sidecar["evidence"]["exit_reason_keyword"] == "TERM_MEMLIMIT"
        assert sidecar["evidence"]["max_mem_bytes"] == 128974848

        # manifest.json remained byte-for-byte unchanged.
        assert _sha256_file(manifest_path) == manifest_sha_before

        # Non-terminal and unresolved runs wrote no sidecar.
        assert not (active_dir / RECONCILIATION_FILENAME).exists()
        assert not (missing_dir / RECONCILIATION_FILENAME).exists()
