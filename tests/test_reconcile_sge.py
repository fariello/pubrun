"""Unit, call-pattern, state-mapping, failure-degradation, privacy, and JSON
Schema conformance tests for ``pubrun.reconcile.sge.SgeReconciliationAdapter``.

NOTE: All ``qacct -j`` fixtures in this module are synthesized from the Son of
Grid Engine, Open Grid Scheduler, and Univa or Altair Grid Engine formats
recorded in research artifact ``42xuh-buf98`` (both ``ctime`` and
``MM/DD/YYYY HH:MM:SS.fff`` timestamp forms); they were NOT captured from a
live SGE cluster.
"""
from __future__ import annotations

import hashlib
import json
import shutil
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
from pubrun.reconcile.sge import (
    SgeReconciliationAdapter,
    _is_not_found_only_stderr,
    _map_sge_outcome,
    _parse_qacct_records,
    _parse_sge_int,
    _select_sge_record,
    _sge_query,
    _sge_record_task,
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


def _sge_candidate(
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


# Synthesized SGE ``qacct -j`` record builder based on research artifact 42xuh-buf98
# (not captured from a live SGE cluster). Supports both Son of Grid Engine
# ctime strings and Univa/Altair Grid Engine MM/DD/YYYY HH:MM:SS.fff strings.
def _qacct_record(
    *,
    jobnumber: Optional[str] = "4321",
    taskid: Optional[str] = "undefined",
    failed: Optional[str] = "0",
    exit_status: Optional[str] = "0",
    start_time: Optional[str] = "Mon Nov 30 10:00:00 2026",
    end_time: Optional[str] = "Mon Nov 30 11:00:00 2026",
    ru_wallclock: Optional[str] = "3600",
    maxvmem: Optional[str] = "1.500G",
    extra_lines: Optional[Sequence[str]] = None,
) -> str:
    lines: List[str] = ["=============================================================="]
    fields: List[Tuple[str, Optional[str]]] = [
        ("qname", "all.q"),
        ("hostname", "compute-01.example"),
        ("group", "research"),
        ("owner", "alice"),
        ("project", "NONE"),
        ("department", "defaultdepartment"),
        ("jobname", "train_model"),
        ("jobnumber", jobnumber),
        ("taskid", taskid),
        ("account", "sge"),
        ("start_time", start_time),
        ("end_time", end_time),
        ("failed", failed),
        ("exit_status", exit_status),
        ("ru_wallclock", ru_wallclock),
        ("maxvmem", maxvmem),
    ]
    for key, val in fields:
        if val is not None:
            lines.append(f"{key:<14s}{val}" if val else key)
    if extra_lines:
        lines.extend(extra_lines)
    return "\n".join(lines) + "\n"


def _qacct_output(*records: str) -> str:
    return "".join(records)


# ---------------------------------------------------------------------------
# 1. Pure helpers and can_handle validation (E-01)
# ---------------------------------------------------------------------------


class TestSgeHelpersAndCanHandle:
    def test_can_handle_accepts_valid_sge_ids_and_normalizes_task(
        self, tmp_path: Path
    ) -> None:
        adapter = SgeReconciliationAdapter()
        assert isinstance(adapter, ReconciliationAdapter)
        assert adapter.name == "sge"
        assert adapter.priority == 13

        plain = _sge_candidate(
            tmp_path, "plain", {"kind": "sge", "job_id": "4321"}
        )
        array_task = _sge_candidate(
            tmp_path,
            "array-task",
            {"kind": "sge", "job_id": "4321", "array_task_id": "3"},
        )
        leading_zero_task = _sge_candidate(
            tmp_path,
            "leading-zero",
            {"kind": "sge", "job_id": "4321", "array_task_id": "03"},
        )
        undefined_task = _sge_candidate(
            tmp_path,
            "undefined-task",
            {"kind": "sge", "job_id": "4321", "array_task_id": "undefined"},
        )
        unicode_digit_task = _sge_candidate(
            tmp_path,
            "unicode-task",
            {"kind": "sge", "job_id": "4321", "array_task_id": "\u00b2"},
        )

        assert adapter.can_handle(plain) is True
        assert _sge_query(plain) == ("4321", None)

        assert adapter.can_handle(array_task) is True
        assert _sge_query(array_task) == ("4321", "3")

        assert adapter.can_handle(leading_zero_task) is True
        assert _sge_query(leading_zero_task) == ("4321", "3")

        assert adapter.can_handle(undefined_task) is True
        assert _sge_query(undefined_task) == ("4321", None)

        assert adapter.can_handle(unicode_digit_task) is True
        assert _sge_query(unicode_digit_task) == ("4321", None)

    @pytest.mark.parametrize(
        "scheduler",
        [
            None,
            {},
            {"kind": "lsf", "job_id": "4321"},
            {"kind": "pbs", "job_id": "4321"},
            {"kind": "slurm", "job_id": "4321"},
            {"kind": "sge"},
            {"kind": "sge", "job_id": "-j"},
            {"kind": "sge", "job_id": "4321.3"},
            {"kind": "sge", "job_id": "43 21"},
            {"kind": "sge", "job_id": True},
            {"kind": "sge", "job_id": 4321},
            {"kind": "sge", "job_id": "   "},
            {"kind": "sge", "job_id": "123456789012345678901"},
        ],
    )
    def test_can_handle_rejects_invalid_and_non_sge(
        self, tmp_path: Path, scheduler: Optional[Dict[str, Any]]
    ) -> None:
        adapter = SgeReconciliationAdapter()
        cand = _sge_candidate(tmp_path, "bad", scheduler)
        assert adapter.can_handle(cand) is False
        assert _sge_query(cand) is None

    def test_parse_qacct_records_multi_record_blank_values_and_repeated_keys(
        self,
    ) -> None:
        raw = _qacct_output(
            _qacct_record(
                jobnumber="4321",
                taskid="1",
                failed="0",
                exit_status="0",
                extra_lines=["department", "failed       99 : ignored duplicate"],
            ),
            _qacct_record(
                jobnumber="4321",
                taskid="2",
                failed="100 : assumedly after job",
                exit_status="1",
            ),
            _qacct_record(
                jobnumber="4321",
                taskid="3",
                failed="37 : qmaster enforced h_rt limit",
                exit_status="137",
            ),
        )
        records = _parse_qacct_records(raw)
        assert len(records) == 3
        assert [rec["taskid"] for rec in records] == ["1", "2", "3"]
        # First value wins when a key repeats within one record.
        assert records[0]["failed"] == "0"
        assert records[0]["department"] == "defaultdepartment"
        # Values containing spaces are preserved verbatim.
        assert records[1]["failed"] == "100 : assumedly after job"
        assert records[2]["failed"] == "37 : qmaster enforced h_rt limit"

        # Single-token blank-value line does not raise and stores "".
        blank_val_raw = (
            "===\n"
            "jobnumber 4321\n"
            "department\n"
            "taskid undefined\n"
            "==\n"
        )
        blank_records = _parse_qacct_records(blank_val_raw)
        assert len(blank_records) == 1
        assert blank_records[0]["department"] == ""
        assert blank_records[0]["=="] == ""
        assert _sge_record_task(blank_records[0]) is None

        # Records without a non-empty jobnumber and non-string input are dropped.
        assert _parse_qacct_records("===\nfailed 0\njobnumber\n") == []
        assert _parse_qacct_records(None) == []  # type: ignore[arg-type]

    def test_parse_sge_int_record_task_and_not_found_stderr(self) -> None:
        assert _parse_sge_int("0") == 0
        assert _parse_sge_int("  137  ") == 137
        assert _parse_sge_int("100 : assumedly after job") == 100
        assert _parse_sge_int("100: assumedly after job") == 100
        for bad in ("-1", "+1", "100abc", "\u00b2", "", "   ", 100, True, None):
            assert _parse_sge_int(bad) is None

        assert _sge_record_task({}) is None
        assert _sge_record_task({"taskid": None}) is None
        assert _sge_record_task({"taskid": "undefined"}) is None
        assert _sge_record_task({"taskid": "  UNDEFINED  "}) is None
        assert _sge_record_task({"taskid": "03"}) == "3"
        assert _sge_record_task({"taskid": "3"}) == "3"
        assert _sge_record_task({"taskid": ""}) == "invalid"
        assert _sge_record_task({"taskid": "abc"}) == "invalid"
        assert _sge_record_task({"taskid": "-1"}) == "invalid"
        assert _sge_record_task({"taskid": "\u00b2"}) == "invalid"
        assert _sge_record_task({"taskid": 3}) == "invalid"
        assert _sge_record_task("not-a-mapping") == "invalid"  # type: ignore[arg-type]

        assert _is_not_found_only_stderr("error: job id 4321 not found\n") is True
        assert _is_not_found_only_stderr("") is False
        assert _is_not_found_only_stderr("   \n\t ") is False
        assert (
            _is_not_found_only_stderr(
                "error: job id 4321 not found\nfatal: permission denied\n"
            )
            is False
        )
        assert _is_not_found_only_stderr(None) is False  # type: ignore[arg-type]

    def test_map_sge_outcome_rejects_booleans(self) -> None:
        assert _map_sge_outcome(True, 0) == (
            False,
            "unresolved",
            "sge_no_failed_field",
            None,
            None,
            None,
        )
        assert _map_sge_outcome(0, True) == (
            False,
            "unresolved",
            "sge_no_exit_status",
            None,
            None,
            None,
        )
        assert _map_sge_outcome(0, False) == (
            False,
            "unresolved",
            "sge_no_exit_status",
            None,
            None,
            None,
        )


# ---------------------------------------------------------------------------
# 2. Constructor validation (E-02)
# ---------------------------------------------------------------------------


class TestSgeConstructorValidation:
    @pytest.mark.parametrize("max_queries", [1, 200])
    def test_constructor_accepts_valid_max_queries(self, max_queries: int) -> None:
        adapter = SgeReconciliationAdapter(max_queries=max_queries)
        assert adapter.max_queries == max_queries

    @pytest.mark.parametrize("bad_max", [0, -1, 201, True, False, "10"])
    def test_constructor_rejects_invalid_max_queries(self, bad_max: Any) -> None:
        with pytest.raises(ValueError):
            SgeReconciliationAdapter(max_queries=bad_max)

    @pytest.mark.parametrize(
        "bad_timeout", [0, -5.0, float("nan"), float("inf"), float("-inf"), True]
    )
    def test_constructor_rejects_invalid_timeout_seconds(
        self, bad_timeout: Any
    ) -> None:
        with pytest.raises(ValueError):
            SgeReconciliationAdapter(timeout_seconds=bad_timeout)


# ---------------------------------------------------------------------------
# 3. Call pattern, cap, and environment handling (E-02)
# ---------------------------------------------------------------------------


class TestSgeCallPatternAndEnvironment:
    def test_three_array_tasks_make_one_qacct_call_and_preserve_sge_env(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SGE_ROOT", "/opt/sge")
        monkeypatch.setenv("SGE_CELL", "default")
        monkeypatch.setenv("TZ", "America/New_York")
        monkeypatch.setenv("LC_ALL", "fr_FR.UTF-8")

        candidates = [
            _sge_candidate(
                tmp_path,
                f"task-{idx}",
                {"kind": "sge", "job_id": "4321", "array_task_id": str(idx)},
            )
            for idx in (1, 2, 3)
        ]

        recorded: List[Tuple[List[str], Dict[str, Any]]] = []
        stdout = _qacct_output(
            _qacct_record(jobnumber="4321", taskid="1", failed="0", exit_status="0"),
            _qacct_record(jobnumber="4321", taskid="2", failed="0", exit_status="0"),
            _qacct_record(jobnumber="4321", taskid="3", failed="0", exit_status="0"),
        )

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            recorded.append((list(cmd), dict(kwargs)))
            return _completed(cmd, stdout=stdout)

        adapter = SgeReconciliationAdapter(qacct_bin="/fake/qacct", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert len(recorded) == 1
        cmd, kwargs = recorded[0]
        assert cmd == ["/fake/qacct", "-j", "4321"]
        assert kwargs["shell"] is False
        assert kwargs["env"]["TZ"] == "UTC"
        assert kwargs["env"]["LC_ALL"] == "C"
        assert kwargs["env"]["SGE_ROOT"] == "/opt/sge"
        assert kwargs["env"]["SGE_CELL"] == "default"
        assert result.warnings == ()
        assert len(result.observations) == 3
        for idx, cand in enumerate(candidates, start=1):
            obs = result.observations[cand.run_dir]
            assert obs.status == "completed"
            assert obs.evidence["task_id"] == str(idx)
            assert f"SGE job 4321.{idx}:" in obs.detail

    def test_max_queries_cap_limits_calls_and_warns_skipped_five(
        self, tmp_path: Path
    ) -> None:
        candidates = [
            _sge_candidate(
                tmp_path,
                f"job-{idx}",
                {"kind": "sge", "job_id": str(1000 + idx)},
            )
            for idx in range(205)
        ]
        called_jobs: List[str] = []

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            job_num = cmd[2]
            called_jobs.append(job_num)
            return _completed(
                cmd,
                stdout=_qacct_record(jobnumber=job_num, failed="0", exit_status="0"),
            )

        adapter = SgeReconciliationAdapter(
            max_queries=200, qacct_bin="/fake/qacct", runner=fake_runner
        )
        result = adapter.reconcile_batch(candidates)

        assert len(called_jobs) == 200
        assert called_jobs[0] == "1000"
        assert called_jobs[-1] == "1199"
        assert len(result.observations) == 200
        for extra in candidates[200:]:
            assert extra.run_dir not in result.observations
        assert any(
            "Skipped 5 SGE job(s) beyond the limit of 200 qacct calls" in w
            for w in result.warnings
        )

    def test_empty_or_non_sge_candidates_skip_path_lookup(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        which_calls: List[str] = []

        def spy_which(name: str) -> Optional[str]:
            which_calls.append(name)
            return "/usr/bin/qacct"

        monkeypatch.setattr(shutil, "which", spy_which)
        adapter = SgeReconciliationAdapter()

        empty_res = adapter.reconcile_batch([])
        assert empty_res.observations == {}
        assert empty_res.warnings == ()

        non_sge = [
            _sge_candidate(tmp_path, "lsf-run", {"kind": "lsf", "job_id": "1234"}),
            _sge_candidate(tmp_path, "none-run", None),
        ]
        non_sge_res = adapter.reconcile_batch(non_sge)
        assert non_sge_res.observations == {}
        assert non_sge_res.warnings == ()
        assert which_calls == []


# ---------------------------------------------------------------------------
# 4. Outcome mapping through reconcile_batch (E-01 / E-02)
# ---------------------------------------------------------------------------


class TestSgeOutcomeMapping:
    @pytest.mark.parametrize(
        "label,failed_raw,exit_raw,expected_terminal,expected_status,expected_reason,expected_exit,expected_sig,expected_sig_name",
        [
            ("failed_0_exit_0", "0", "0", True, "completed", "completed", 0, None, None),
            ("failed_0_exit_3", "0", "3", True, "failed", "failed", 3, None, None),
            ("failed_0_exit_137", "0", "137", True, "crashed", "failed", 137, 9, "SIGKILL"),
            ("failed_0_exit_128", "0", "128", True, "failed", "failed", 128, None, None),
            ("failed_0_exit_193", "0", "193", True, "failed", "failed", 193, None, None),
            ("failed_0_missing_exit", "0", None, False, None, None, None, None, None),
            ("failed_37_exit_0", "37 : qmaster enforced h_rt limit", "0", True, "crashed", "failed", 0, None, None),
            ("failed_37_exit_137", "37 : qmaster enforced h_vmem limit", "137", True, "crashed", "failed", 137, 9, "SIGKILL"),
            ("failed_100_exit_1", "100 : assumedly after job", "1", True, "crashed", "failed", 1, None, None),
            ("failed_1_exit_0", "1 : assumedly before job", "0", True, "failed", "failed", 0, None, None),
            ("failed_1_missing_exit", "1 : assumedly before job", None, True, "failed", "failed", None, None, None),
            ("failed_24_migrating", "24 : migrating", "0", False, None, None, None, None, None),
            ("failed_25_rescheduling", "25 : rescheduling", "0", False, None, None, None, None, None),
            ("missing_failed_line", None, "0", False, None, None, None, None, None),
        ],
    )
    def test_outcome_mapping_row_via_reconcile_batch(
        self,
        tmp_path: Path,
        label: str,
        failed_raw: Optional[str],
        exit_raw: Optional[str],
        expected_terminal: bool,
        expected_status: Optional[str],
        expected_reason: Optional[str],
        expected_exit: Optional[int],
        expected_sig: Optional[int],
        expected_sig_name: Optional[str],
    ) -> None:
        cand = _sge_candidate(tmp_path, label, {"kind": "sge", "job_id": "4321"})
        stdout = _qacct_record(
            jobnumber="4321",
            taskid="undefined",
            failed=failed_raw,
            exit_status=exit_raw,
        )

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            return _completed(cmd, stdout=stdout)

        adapter = SgeReconciliationAdapter(qacct_bin="/fake/qacct", runner=fake_runner)
        result = adapter.reconcile_batch([cand])

        if not expected_terminal:
            assert cand.run_dir not in result.observations
            return

        obs = result.observations[cand.run_dir]
        assert obs.adapter == "sge"
        assert obs.terminal is True
        assert obs.confidence == "medium"
        assert obs.status != "running"
        assert obs.status == expected_status
        assert obs.reason == expected_reason
        assert obs.exit_code == expected_exit
        assert obs.signal == expected_sig
        assert obs.signal_name == expected_sig_name
        assert "exit_status=None" not in obs.detail
        if exit_raw is None:
            assert "exit_status=" not in obs.detail
        else:
            assert f"exit_status={expected_exit}" in obs.detail

    def test_every_terminal_observation_has_medium_confidence_and_never_running(
        self, tmp_path: Path
    ) -> None:
        cases = [
            ("c1", "5001", "0", "0"),
            ("c2", "5002", "0", "2"),
            ("c3", "5003", "0", "143"),
            ("c4", "5004", "37", "0"),
            ("c5", "5005", "100 : assumedly after job", "1"),
            ("c6", "5006", "1", None),
        ]
        by_job = {
            jid: _qacct_record(jobnumber=jid, failed=f, exit_status=e)
            for _, jid, f, e in cases
        }
        candidates = [
            _sge_candidate(tmp_path, name, {"kind": "sge", "job_id": jid})
            for name, jid, _, _ in cases
        ]

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            return _completed(cmd, stdout=by_job[cmd[2]])

        adapter = SgeReconciliationAdapter(qacct_bin="/fake/qacct", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert len(result.observations) == len(cases)
        for obs in result.observations.values():
            assert obs.terminal is True
            assert obs.confidence == "medium"
            assert obs.status != "running"


# ---------------------------------------------------------------------------
# 5. Record selection: reruns, ties, missing end_time, reuse guard (E-01)
# ---------------------------------------------------------------------------


class TestSgeRecordSelection:
    def test_rerun_pair_earlier_failed_25_later_failed_0_completes(
        self, tmp_path: Path
    ) -> None:
        cand = _sge_candidate(tmp_path, "rerun-ok", {"kind": "sge", "job_id": "4321"})
        stdout = _qacct_output(
            _qacct_record(
                jobnumber="4321",
                taskid="undefined",
                failed="25 : rescheduling",
                exit_status="0",
                start_time="Mon Nov 30 10:00:00 2026",
                end_time="Mon Nov 30 10:05:00 2026",
            ),
            _qacct_record(
                jobnumber="4321",
                taskid="undefined",
                failed="0",
                exit_status="0",
                start_time="Mon Nov 30 10:06:00 2026",
                end_time="Mon Nov 30 10:20:00 2026",
            ),
        )
        adapter = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=stdout),
        )
        result = adapter.reconcile_batch([cand])
        assert result.observations[cand.run_dir].status == "completed"
        assert result.warnings == ()

    def test_rerun_pair_reversed_earlier_failed_0_later_failed_25_stays_unresolved(
        self, tmp_path: Path
    ) -> None:
        cand = _sge_candidate(tmp_path, "rerun-rev", {"kind": "sge", "job_id": "4321"})
        stdout = _qacct_output(
            _qacct_record(
                jobnumber="4321",
                taskid="undefined",
                failed="0",
                exit_status="0",
                start_time="Mon Nov 30 10:00:00 2026",
                end_time="Mon Nov 30 10:05:00 2026",
            ),
            _qacct_record(
                jobnumber="4321",
                taskid="undefined",
                failed="25 : rescheduling",
                exit_status="0",
                start_time="Mon Nov 30 10:06:00 2026",
                end_time="Mon Nov 30 10:20:00 2026",
            ),
        )
        adapter = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=stdout),
        )
        result = adapter.reconcile_batch([cand])
        assert cand.run_dir not in result.observations
        assert result.warnings == ()

    def test_tied_end_time_and_missing_end_time_stay_unresolved(
        self, tmp_path: Path
    ) -> None:
        cand_tie = _sge_candidate(tmp_path, "tie", {"kind": "sge", "job_id": "4321"})
        stdout_tie = _qacct_output(
            _qacct_record(
                jobnumber="4321",
                failed="0",
                exit_status="0",
                end_time="Mon Nov 30 11:00:00 2026",
            ),
            _qacct_record(
                jobnumber="4321",
                failed="0",
                exit_status="1",
                end_time="Mon Nov 30 11:00:00 2026",
            ),
        )
        adapter_tie = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=stdout_tie),
        )
        res_tie = adapter_tie.reconcile_batch([cand_tie])
        assert cand_tie.run_dir not in res_tie.observations

        cand_missing = _sge_candidate(
            tmp_path, "missing-end", {"kind": "sge", "job_id": "4322"}
        )
        stdout_missing = _qacct_output(
            _qacct_record(
                jobnumber="4322",
                failed="0",
                exit_status="0",
                end_time="Mon Nov 30 11:00:00 2026",
            ),
            _qacct_record(
                jobnumber="4322",
                failed="1",
                exit_status="0",
                end_time="-/-",
            ),
        )
        adapter_missing = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=stdout_missing),
        )
        res_missing = adapter_missing.reconcile_batch([cand_missing])
        assert cand_missing.run_dir not in res_missing.observations

    def test_reused_job_id_older_record_warns_through_bounded_warnings(
        self, tmp_path: Path
    ) -> None:
        # Older job ended at 08:00 UTC; our run started 2 hours later at 10:00 UTC.
        run_start = datetime(2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc).timestamp()
        cand = _sge_candidate(
            tmp_path,
            "reused",
            {"kind": "sge", "job_id": "4321"},
            started_at_utc=run_start,
        )
        stdout = _qacct_record(
            jobnumber="4321",
            failed="0",
            exit_status="0",
            start_time="Mon Nov 30 07:00:00 2026",
            end_time="Mon Nov 30 08:00:00 2026",
        )
        adapter = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=stdout),
        )
        result = adapter.reconcile_batch([cand])
        assert cand.run_dir not in result.observations
        assert result.warnings == (
            "SGE job 4321 accounting does not match the run start time; "
            "the job ID may have been reused.",
        )

        # Direct helper check: when an old record and a matching record coexist,
        # the old record is dropped and the matching record is returned cleanly.
        mixed = _parse_qacct_records(
            _qacct_output(
                stdout,
                _qacct_record(
                    jobnumber="4321",
                    failed="0",
                    exit_status="0",
                    start_time="Mon Nov 30 10:00:00 2026",
                    end_time="Mon Nov 30 10:15:00 2026",
                ),
            )
        )
        selected, warn = _select_sge_record(mixed, "4321", None, run_start)
        assert selected is not None
        assert selected["end_time"] == "Mon Nov 30 10:15:00 2026"
        assert warn is None


# ---------------------------------------------------------------------------
# 6. Timestamps, ru_wallclock, elapsed fallback, and maxvmem (E-02)
# ---------------------------------------------------------------------------


class TestSgeTimesAndResources:
    def test_ctime_and_uge_timestamps_unset_wallclock_fallback_and_maxvmem(
        self, tmp_path: Path
    ) -> None:
        expected_start = datetime(
            2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc
        ).timestamp()
        expected_end = datetime(
            2026, 11, 30, 11, 0, 0, tzinfo=timezone.utc
        ).timestamp()
        expected_uge_end = datetime(
            2026, 11, 30, 11, 0, 0, 250000, tzinfo=timezone.utc
        ).timestamp()

        by_job = {
            # Son of Grid Engine ctime, plain seconds ru_wallclock, 1.500G maxvmem.
            "6001": _qacct_record(
                jobnumber="6001",
                start_time="Mon Nov 30 10:00:00 2026",
                end_time="Mon Nov 30 11:00:00 2026",
                ru_wallclock="3600",
                maxvmem="1.500G",
            ),
            # Univa/Altair Grid Engine MM/DD/YYYY HH:MM:SS.fff and "3600s".
            "6002": _qacct_record(
                jobnumber="6002",
                start_time="11/30/2026 10:00:00.000",
                end_time="11/30/2026 11:00:00.250",
                ru_wallclock="3600s",
                maxvmem="1.500G",
            ),
            # Absent ru_wallclock falls back to ended_at_utc - started_at_utc.
            "6003": _qacct_record(
                jobnumber="6003",
                start_time="Mon Nov 30 10:00:00 2026",
                end_time="Mon Nov 30 10:30:00 2026",
                ru_wallclock=None,
                maxvmem="1.500G",
            ),
            # "-/-" ru_wallclock also falls back to ended_at_utc - started_at_utc.
            "6004": _qacct_record(
                jobnumber="6004",
                start_time="Mon Nov 30 10:00:00 2026",
                end_time="Mon Nov 30 10:15:00 2026",
                ru_wallclock="-/-",
                maxvmem="1.500G",
            ),
            # "-/-" timestamps produce None times and None elapsed when no wallclock.
            "6005": _qacct_record(
                jobnumber="6005",
                failed="1",
                exit_status="0",
                start_time="-/-",
                end_time="-/-",
                ru_wallclock="-/-",
                maxvmem="0.000",
            ),
        }
        candidates = [
            _sge_candidate(tmp_path, f"j-{jid}", {"kind": "sge", "job_id": jid})
            for jid in by_job
        ]

        adapter = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=by_job[cmd[2]]),
        )
        result = adapter.reconcile_batch(candidates)

        obs1 = result.observations[candidates[0].run_dir]
        assert obs1.started_at_utc == pytest.approx(expected_start)
        assert obs1.ended_at_utc == pytest.approx(expected_end)
        assert obs1.elapsed_seconds == pytest.approx(3600.0)
        assert obs1.evidence["max_vmem_bytes"] == 1610612736

        obs2 = result.observations[candidates[1].run_dir]
        assert obs2.started_at_utc == pytest.approx(expected_start)
        assert obs2.ended_at_utc == pytest.approx(expected_uge_end)
        assert obs2.elapsed_seconds == pytest.approx(3600.0)
        assert obs2.evidence["max_vmem_bytes"] == 1610612736

        obs3 = result.observations[candidates[2].run_dir]
        assert obs3.elapsed_seconds == pytest.approx(1800.0)

        obs4 = result.observations[candidates[3].run_dir]
        assert obs4.elapsed_seconds == pytest.approx(900.0)

        obs5 = result.observations[candidates[4].run_dir]
        assert obs5.started_at_utc is None
        assert obs5.ended_at_utc is None
        assert obs5.elapsed_seconds is None
        assert obs5.evidence["max_vmem_bytes"] == 0


# ---------------------------------------------------------------------------
# 7. Failure handling and bounded warnings (E-02)
# ---------------------------------------------------------------------------


class TestSgeFailureHandling:
    def test_empty_qacct_bin_skips_path_and_warns_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        which_called = False

        def fail_which(_name: str) -> Optional[str]:
            nonlocal which_called
            which_called = True
            return "/usr/bin/qacct"

        monkeypatch.setattr(shutil, "which", fail_which)
        cand = _sge_candidate(tmp_path, "r1", {"kind": "sge", "job_id": "4321"})
        adapter = SgeReconciliationAdapter(qacct_bin="")
        result = adapter.reconcile_batch([cand])

        assert which_called is False
        assert result.observations == {}
        assert result.warnings == (
            "SGE qacct was not found on PATH; skipping SGE reconciliation.",
        )

    def test_missing_qacct_on_path_warns_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(shutil, "which", lambda _name: None)
        cand = _sge_candidate(tmp_path, "r1", {"kind": "sge", "job_id": "4321"})
        adapter = SgeReconciliationAdapter()
        result = adapter.reconcile_batch([cand])

        assert result.observations == {}
        assert result.warnings == (
            "SGE qacct was not found on PATH; skipping SGE reconciliation.",
        )

    def test_oserror_on_first_job_stops_remaining_queries(
        self, tmp_path: Path
    ) -> None:
        candidates = [
            _sge_candidate(tmp_path, f"r{i}", {"kind": "sge", "job_id": str(7000 + i)})
            for i in range(3)
        ]
        calls: List[List[str]] = []

        def raising_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            calls.append(list(cmd))
            raise FileNotFoundError("No such file or directory: '/fake/qacct'")

        adapter = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct", runner=raising_runner
        )
        result = adapter.reconcile_batch(candidates)

        assert len(calls) == 1
        assert result.observations == {}
        assert len(result.warnings) == 1
        assert "Failed to execute SGE qacct" in result.warnings[0]

    def test_timeout_on_first_job_stops_remaining_queries(
        self, tmp_path: Path
    ) -> None:
        candidates = [
            _sge_candidate(tmp_path, f"r{i}", {"kind": "sge", "job_id": str(7100 + i)})
            for i in range(3)
        ]
        calls: List[List[str]] = []

        def timeout_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            calls.append(list(cmd))
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=5.0)

        adapter = SgeReconciliationAdapter(
            timeout_seconds=5.0, qacct_bin="/fake/qacct", runner=timeout_runner
        )
        result = adapter.reconcile_batch(candidates)

        assert len(calls) == 1
        assert result.observations == {}
        assert len(result.warnings) == 1
        assert "timed out after 5s" in result.warnings[0]

    def test_not_found_stderr_suppressed_and_other_errors_warn(
        self, tmp_path: Path
    ) -> None:
        cand_nf = _sge_candidate(tmp_path, "nf", {"kind": "sge", "job_id": "4321"})
        cand_empty = _sge_candidate(
            tmp_path, "empty-err", {"kind": "sge", "job_id": "4322"}
        )
        cand_err = _sge_candidate(tmp_path, "other-err", {"kind": "sge", "job_id": "4323"})
        cand_nonstr = _sge_candidate(
            tmp_path, "nonstr", {"kind": "sge", "job_id": "4324"}
        )

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            jid = cmd[2]
            if jid == "4321":
                return _completed(
                    cmd,
                    stdout="",
                    stderr="error: job id 4321 not found\n",
                    returncode=1,
                )
            if jid == "4322":
                return _completed(cmd, stdout="", stderr="", returncode=1)
            if jid == "4323":
                return _completed(
                    cmd,
                    stdout="",
                    stderr="\x1b[31merror: cannot open accounting file\x1b[0m\n",
                    returncode=2,
                )
            return _completed(cmd, stdout=None, stderr=None, returncode=0)

        adapter = SgeReconciliationAdapter(qacct_bin="/fake/qacct", runner=fake_runner)
        result = adapter.reconcile_batch([cand_nf, cand_empty, cand_err, cand_nonstr])

        assert result.observations == {}
        assert len(result.warnings) == 2
        assert "4322" in result.warnings[0] and "code 1" in result.warnings[0]
        assert "4323" in result.warnings[1] and "code 2" in result.warnings[1]
        assert "\x1b" not in result.warnings[1]
        assert "cannot open accounting file" in result.warnings[1]

    def test_more_than_five_failing_jobs_bounded_with_suppressed_line(
        self, tmp_path: Path
    ) -> None:
        candidates = [
            _sge_candidate(tmp_path, f"f{i}", {"kind": "sge", "job_id": str(8000 + i)})
            for i in range(7)
        ]

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            return _completed(
                cmd, stdout="", stderr="fatal: accounting read error", returncode=2
            )

        adapter = SgeReconciliationAdapter(qacct_bin="/fake/qacct", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert result.observations == {}
        assert len(result.warnings) == 6
        assert result.warnings[-1] == "Suppressed 2 additional qacct warning(s)."


# ---------------------------------------------------------------------------
# 8. Privacy allowlist (E-02)
# ---------------------------------------------------------------------------


class TestSgePrivacyAllowlist:
    def test_evidence_and_detail_exclude_non_allowlisted_fields(
        self, tmp_path: Path
    ) -> None:
        markers = [
            "SECRET_OWNER_MARKER",
            "SECRET_GROUP_MARKER",
            "SECRET_HOST_MARKER",
            "SECRET_QNAME_MARKER",
            "SECRET_JOBNAME_MARKER",
            "SECRET_ACCOUNT_MARKER",
            "SECRET_PROJECT_MARKER",
            "SECRET_DEPT_MARKER",
        ]
        stdout = "\n".join(
            [
                "==============================================================",
                f"owner        {markers[0]}",
                f"group        {markers[1]}",
                f"hostname     {markers[2]}",
                f"qname        {markers[3]}",
                f"jobname      {markers[4]}",
                f"account      {markers[5]}",
                f"project      {markers[6]}",
                f"department   {markers[7]}",
                "jobnumber    4321",
                "taskid       undefined",
                "start_time   Mon Nov 30 10:00:00 2026",
                "end_time     Mon Nov 30 10:10:00 2026",
                "failed       100 : assumedly after job",
                "exit_status  1",
                "ru_wallclock 600",
                "maxvmem      1.500G",
            ]
        ) + "\n"

        cand = _sge_candidate(tmp_path, "priv", {"kind": "sge", "job_id": "4321"})
        adapter = SgeReconciliationAdapter(
            qacct_bin="/fake/qacct",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=stdout),
        )
        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]

        assert set(obs.evidence.keys()) == {
            "query_source",
            "job_id",
            "task_id",
            "failed_code",
            "exit_status",
            "max_vmem_bytes",
        }
        serialized = json.dumps(obs.evidence) + "\n" + obs.detail
        for marker in markers:
            assert marker not in serialized


# ---------------------------------------------------------------------------
# 9. End-to-end reconcile_runs and JSON Schema validation (E-03)
# ---------------------------------------------------------------------------


class TestSgeEndToEndSchema:
    def test_reconcile_runs_writes_schema_valid_sidecar_and_preserves_manifest(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        schema = _load_schema()
        validator = jsonschema.Draft202012Validator(schema)

        start_epoch = datetime(
            2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc
        ).timestamp()

        # Run 1: Terminated SGE array task (limit-killed with SIGKILL, UGE times).
        killed_dir = tmp_path / "run-sge-killed"
        manifest_path = _write_json(
            killed_dir / "manifest.json",
            {
                "schema_version": "1.0",
                "run": {"run_id": "run-sge-killed-001", "outcome": "running"},
                "status": {"outcome": "running"},
                "scheduler": {
                    "kind": "sge",
                    "job_id": "99001",
                    "array_job_id": "99001",
                    "array_task_id": "3",
                },
            },
        )
        _write_json(
            killed_dir / ".pubrun.lock",
            {
                "run_id": "run-sge-killed-001",
                "pid": 54321,
                "hostname": "sge-node-01",
                "started_at_utc": start_epoch,
                "scheduler": {
                    "kind": "sge",
                    "job_id": "99001",
                    "array_job_id": "99001",
                    "array_task_id": "3",
                },
            },
        )
        manifest_sha_before = _sha256_file(manifest_path)

        # Run 2: Running / not-yet-accounted SGE job (not found -> unresolved).
        running_dir = tmp_path / "run-sge-running"
        _write_json(
            running_dir / ".pubrun.lock",
            {
                "run_id": "run-sge-running-002",
                "pid": 54322,
                "hostname": "sge-node-02",
                "started_at_utc": start_epoch,
                "scheduler": {"kind": "sge", "job_id": "99002"},
            },
        )

        # Run 3: Rescheduled SGE job (failed 25 -> unresolved).
        resched_dir = tmp_path / "run-sge-resched"
        _write_json(
            resched_dir / ".pubrun.lock",
            {
                "run_id": "run-sge-resched-003",
                "pid": 54323,
                "hostname": "sge-node-03",
                "started_at_utc": start_epoch,
                "scheduler": {"kind": "sge", "job_id": "99003"},
            },
        )

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            assert cmd[:2] == ["/fake/qacct", "-j"]
            jid = cmd[2]
            if jid == "99001":
                return _completed(
                    cmd,
                    stdout=_qacct_record(
                        jobnumber="99001",
                        taskid="3",
                        failed="37 : qmaster enforced h_vmem limit",
                        exit_status="137",
                        start_time="11/30/2026 10:00:00.000",
                        end_time="11/30/2026 10:15:00.000",
                        ru_wallclock="900s",
                        maxvmem="1.500G",
                    ),
                )
            if jid == "99002":
                return _completed(
                    cmd,
                    stdout="",
                    stderr="error: job id 99002 not found\n",
                    returncode=1,
                )
            return _completed(
                cmd,
                stdout=_qacct_record(
                    jobnumber="99003",
                    taskid="undefined",
                    failed="25 : rescheduling",
                    exit_status="0",
                    start_time="Mon Nov 30 10:00:00 2026",
                    end_time="Mon Nov 30 10:02:00 2026",
                ),
            )

        registry = AdapterRegistry()
        registry.register(
            SgeReconciliationAdapter(qacct_bin="/fake/qacct", runner=fake_runner)
        )

        summary = reconcile_runs(
            [killed_dir, running_dir, resched_dir],
            registry=registry,
            now_utc=start_epoch + 1200.5,
        )

        assert summary.inspected == 3
        assert summary.reconciled == 1
        assert summary.still_running == 0
        assert summary.unresolved == 2
        assert summary.errors == 0
        assert summary.adapters_used == ("sge",)
        assert summary.warnings == ()

        sidecar = load_reconciliation(killed_dir)
        assert sidecar is not None
        validator.validate(sidecar)
        assert sidecar["adapter"] == "sge"
        assert sidecar["status"] == "crashed"
        assert sidecar["reason"] == "failed"
        assert sidecar["confidence"] == "medium"
        assert sidecar["final"] is True
        assert sidecar["exit_code"] == 137
        assert sidecar["signal"] == 9
        assert sidecar["signal_name"] == "SIGKILL"
        assert sidecar["elapsed_seconds"] == pytest.approx(900.0)
        assert sidecar["evidence"] == {
            "query_source": "qacct",
            "job_id": "99001",
            "task_id": "3",
            "failed_code": 37,
            "exit_status": 137,
            "max_vmem_bytes": 1610612736,
        }

        # manifest.json remained byte-for-byte unchanged.
        assert _sha256_file(manifest_path) == manifest_sha_before

        # Unresolved runs wrote no sidecar.
        assert not (running_dir / RECONCILIATION_FILENAME).exists()
        assert not (resched_dir / RECONCILIATION_FILENAME).exists()
