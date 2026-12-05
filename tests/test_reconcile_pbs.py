"""Unit, batching, state-mapping, failure-degradation, privacy, and JSON Schema
conformance tests for ``pubrun.reconcile.pbs.PbsReconciliationAdapter``.

NOTE: All ``qstat -x -f -F json`` fixtures in this module are synthesized from
the documented OpenPBS and PBS Professional formats recorded in research
artifact ``42xuh-buf98``; they were NOT captured from a live PBS cluster.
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
from pubrun.reconcile.pbs import (
    PbsReconciliationAdapter,
    _is_unknown_job_only_stderr,
    _map_pbs_outcome,
    _parse_pbs_exit_status,
    _pbs_attr,
    _pbs_index_jobs,
    _pbs_match_key,
    _pbs_query_id,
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


def _pbs_candidate(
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


# Synthesized OpenPBS / PBS Professional ``qstat -x -f -F json`` payload helper
# based on research artifact 42xuh-buf98 (not captured from a live PBS cluster).
def _qstat_payload(jobs: Dict[str, Any]) -> str:
    return json.dumps(
        {
            "timestamp": 1796032800,
            "pbs_version": "23.06.06",
            "pbs_server": "srv",
            "Jobs": jobs,
        }
    )


def _pbs_job_record(
    *,
    job_state: Any = "F",
    exit_status: Any = 0,
    include_exit_status: bool = True,
    substate: Any = 92,
    stime: Any = "Mon Nov 30 10:00:00 2026",
    obittime: Any = "Mon Nov 30 10:05:00 2026",
    walltime: Any = "00:05:00",
    mem: Any = "1048576kb",
    flat_resources: bool = False,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    rec: Dict[str, Any] = {
        "job_state": job_state,
        "substate": substate,
    }
    if include_exit_status:
        rec["Exit_status"] = exit_status
    if stime is not None:
        rec["stime"] = stime
    if obittime is not None:
        rec["obittime"] = obittime
    if flat_resources:
        if walltime is not None:
            rec["resources_used.walltime"] = walltime
        if mem is not None:
            rec["resources_used.mem"] = mem
    else:
        res: Dict[str, Any] = {}
        if walltime is not None:
            res["walltime"] = walltime
        if mem is not None:
            res["mem"] = mem
        if res:
            rec["resources_used"] = res
    if extra:
        rec.update(extra)
    return rec


# ---------------------------------------------------------------------------
# 1. Pure helpers and can_handle validation (E-01)
# ---------------------------------------------------------------------------


class TestPbsHelpersAndCanHandle:
    def test_can_handle_accepts_valid_pbs_ids_and_array_substitution(
        self, tmp_path: Path
    ) -> None:
        adapter = PbsReconciliationAdapter()
        assert isinstance(adapter, ReconciliationAdapter)
        assert adapter.name == "pbs"
        assert adapter.priority == 11

        plain = _pbs_candidate(
            tmp_path, "plain", {"kind": "pbs", "job_id": "1234.srv"}
        )
        subjob = _pbs_candidate(
            tmp_path, "subjob", {"kind": "pbs", "job_id": "1234[5].srv"}
        )
        array_with_task = _pbs_candidate(
            tmp_path,
            "array-task",
            {"kind": "pbs", "job_id": "1234[].srv", "array_task_id": "5"},
        )
        array_non_ascii_task = _pbs_candidate(
            tmp_path,
            "array-non-ascii",
            {"kind": "pbs", "job_id": "1234[].srv", "array_task_id": "\u00b2"},
        )

        assert adapter.can_handle(plain) is True
        assert _pbs_query_id(plain) == "1234.srv"

        assert adapter.can_handle(subjob) is True
        assert _pbs_query_id(subjob) == "1234[5].srv"

        assert adapter.can_handle(array_with_task) is True
        assert _pbs_query_id(array_with_task) == "1234[5].srv"

        # Non-ASCII digit array_task_id (e.g. superscript "²") must NOT be substituted.
        assert adapter.can_handle(array_non_ascii_task) is True
        assert _pbs_query_id(array_non_ascii_task) == "1234[].srv"

    @pytest.mark.parametrize(
        "scheduler",
        [
            None,
            {},
            {"kind": "slurm", "job_id": "1234.srv"},
            {"kind": "pbs"},
            {"kind": "pbs", "job_id": "-x"},
            {"kind": "pbs", "job_id": "1234;rm"},
            {"kind": "pbs", "job_id": "12 34"},
            {"kind": "pbs", "job_id": "1234,5678"},
            {"kind": "pbs", "job_id": True},
            {"kind": "pbs", "job_id": 1234},
            {"kind": "pbs", "job_id": "1234.srv\n5678.srv"},
            {"kind": "pbs", "job_id": "   "},
        ],
    )
    def test_can_handle_rejects_invalid_and_non_pbs(
        self, tmp_path: Path, scheduler: Optional[Dict[str, Any]]
    ) -> None:
        adapter = PbsReconciliationAdapter()
        cand = _pbs_candidate(tmp_path, "bad", scheduler)
        assert adapter.can_handle(cand) is False
        assert _pbs_query_id(cand) is None

    def test_pbs_match_key_and_index_jobs(self) -> None:
        assert _pbs_match_key("1234[5].srv") == ("1234", "5")
        assert _pbs_match_key("1234[5].srv.example.org") == ("1234", "5")
        assert _pbs_match_key("1234[].srv") == ("1234", "")
        assert _pbs_match_key("1234.srv") == ("1234", None)
        assert _pbs_match_key("1234") == ("1234", None)
        assert _pbs_match_key("1234abc") is None
        assert _pbs_match_key("not-a-job") is None

        # Non-dict payloads or missing dict "Jobs" produce empty indexes.
        assert _pbs_index_jobs(None) == ({}, {})
        assert _pbs_index_jobs([]) == ({}, {})
        assert _pbs_index_jobs({"Jobs": "bad"}) == ({}, {})

        rec_a = {"job_state": "F", "Exit_status": 0}
        rec_b = {"job_state": "F", "Exit_status": 1}
        rec_arr = {"job_state": "F", "Exit_status": 2}
        exact, aliases = _pbs_index_jobs(
            {
                "Jobs": {
                    "1234.srv": rec_a,
                    "1234.other": rec_b,
                    "1234[].srv": rec_arr,
                    "5678.srv": "not-a-dict",
                }
            }
        )
        assert exact == {
            "1234.srv": rec_a,
            "1234.other": rec_b,
            "1234[].srv": rec_arr,
        }
        assert ("1234", None) not in aliases
        assert aliases[("1234", "")] == ("1234[].srv", rec_arr)

    def test_pbs_attr_and_parse_pbs_exit_status(self) -> None:
        assert _pbs_attr("not-a-dict", "job_state") is None
        assert _pbs_attr({"resources_used": "not-a-dict"}, "resources_used.mem") is None
        assert _pbs_attr({"resources_used": {"mem": "512kb"}}, "resources_used.mem") == "512kb"
        assert _pbs_attr({"resources_used.mem": "256kb"}, "resources_used.mem") == "256kb"

        assert _parse_pbs_exit_status(0) == 0
        assert _parse_pbs_exit_status(-27) == -27
        assert _parse_pbs_exit_status(" -27 ") == -27
        assert _parse_pbs_exit_status("271") == 271
        for bad in (True, False, None, 1.5, "+5", "", "abc", "\u00b2"):
            assert _parse_pbs_exit_status(bad) is None

    def test_is_unknown_job_only_stderr(self) -> None:
        assert _is_unknown_job_only_stderr("") is False
        assert _is_unknown_job_only_stderr("   \n  ") is False
        assert _is_unknown_job_only_stderr("qstat: Unknown Job Id 1234.srv\n") is True
        assert (
            _is_unknown_job_only_stderr(
                "qstat: Unknown Job Id 1234.srv\nqstat: UNKNOWN JOB ID 5678.srv\n"
            )
            is True
        )
        assert (
            _is_unknown_job_only_stderr(
                "qstat: Unknown Job Id 1234.srv\nqstat: cannot connect to server\n"
            )
            is False
        )


# ---------------------------------------------------------------------------
# 2. Constructor validation, batching, command, and environment (E-02)
# ---------------------------------------------------------------------------


class TestPbsConstructorBatchingAndEnv:
    def test_constructor_validation_batch_size_and_timeout(self) -> None:
        assert PbsReconciliationAdapter(batch_size=1).batch_size == 1
        assert PbsReconciliationAdapter(batch_size=200).batch_size == 200
        assert PbsReconciliationAdapter(timeout_seconds=1.5).timeout_seconds == 1.5

        for bad_batch in (0, -1, 201, True, False):
            with pytest.raises(ValueError):
                PbsReconciliationAdapter(batch_size=bad_batch)  # type: ignore[arg-type]

        for bad_timeout in (0, 0.0, -5.0, float("nan"), float("inf"), True, False):
            with pytest.raises(ValueError):
                PbsReconciliationAdapter(timeout_seconds=bad_timeout)  # type: ignore[arg-type]

    def test_batching_450_distinct_ids_plus_shared_id(self, tmp_path: Path) -> None:
        candidates: List[ReconciliationCandidate] = [
            _pbs_candidate(
                tmp_path,
                f"run-{idx}",
                {"kind": "pbs", "job_id": f"{1000 + idx}.srv"},
            )
            for idx in range(450)
        ]
        # Two additional candidates sharing one already-present ID ("1000.srv").
        shared_a = _pbs_candidate(
            tmp_path, "run-shared-a", {"kind": "pbs", "job_id": "1000.srv"}
        )
        shared_b = _pbs_candidate(
            tmp_path, "run-shared-b", {"kind": "pbs", "job_id": "1000.srv"}
        )
        candidates.extend([shared_a, shared_b])

        recorded_chunks: List[List[str]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            assert cmd[:5] == ["/fake/qstat", "-x", "-f", "-F", "json"]
            chunk = cmd[5:]
            recorded_chunks.append(chunk)
            jobs = {jid: _pbs_job_record(job_state="F", exit_status=0) for jid in chunk}
            return _completed(cmd, stdout=_qstat_payload(jobs), returncode=0)

        adapter = PbsReconciliationAdapter(qstat_bin="/fake/qstat", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert [len(c) for c in recorded_chunks] == [200, 200, 50]
        assert result.warnings == ()
        assert len(result.observations) == 452
        assert result.observations[candidates[0].run_dir].status == "completed"
        assert result.observations[shared_a.run_dir].status == "completed"
        assert result.observations[shared_b.run_dir].status == "completed"

    def test_command_flags_shell_false_and_env_preserves_pbs_server(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("PBS_SERVER", "pbs-head.cluster.local")
        cand = _pbs_candidate(
            tmp_path, "env-run", {"kind": "pbs", "job_id": "4242.srv"}
        )

        calls: List[Tuple[List[str], Dict[str, Any]]] = []

        def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
            calls.append((list(cmd), dict(kwargs)))
            return _completed(
                cmd,
                stdout=_qstat_payload(
                    {"4242.srv": _pbs_job_record(job_state="F", exit_status=0)}
                ),
                returncode=0,
            )

        adapter = PbsReconciliationAdapter(qstat_bin="/usr/bin/qstat", runner=fake_runner)
        result = adapter.reconcile_batch([cand])

        assert len(calls) == 1
        cmd, kwargs = calls[0]
        assert cmd == ["/usr/bin/qstat", "-x", "-f", "-F", "json", "4242.srv"]
        assert kwargs["shell"] is False
        assert kwargs["env"]["TZ"] == "UTC"
        assert kwargs["env"]["LC_ALL"] == "C"
        assert kwargs["env"]["PBS_SERVER"] == "pbs-head.cluster.local"
        assert cand.run_dir in result.observations


# ---------------------------------------------------------------------------
# 3. Outcome mapping, confidence cap, matching, timestamps, and reuse guard
# ---------------------------------------------------------------------------


class TestPbsOutcomeMappingMatchingAndTimestamps:
    @pytest.mark.parametrize(
        (
            "case_id",
            "job_state",
            "exit_status",
            "expected_status",
            "expected_reason",
            "expected_exit_code",
            "expected_signal",
            "expected_signal_name",
            "expected_exec_code_name",
        ),
        [
            ("F_0", "F", 0, "completed", "completed", 0, None, None, None),
            ("F_3", "F", 3, "failed", "failed", 3, None, None, None),
            ("F_256", "F", 256, "failed", "failed", 256, None, None, None),
            ("F_321", "F", 321, "failed", "failed", 321, None, None, None),
            ("F_neg27_oom", "F", -27, "crashed", "oom_killed", None, None, None, "JOB_EXEC_KILL_MEM"),
            ("F_str_neg27_oom", "F", "-27", "crashed", "oom_killed", None, None, None, "JOB_EXEC_KILL_MEM"),
            ("F_neg26_vmem", "F", -26, "crashed", "oom_killed", None, None, None, "JOB_EXEC_KILL_VMEM"),
            ("F_neg29_walltime", "F", -29, "crashed", "timeout", None, None, None, "JOB_EXEC_KILL_WALLTIME"),
            ("F_neg28_cput", "F", -28, "crashed", "timeout", None, None, None, "JOB_EXEC_KILL_CPUT"),
            ("F_neg1_fail1", "F", -1, "crashed", "failed", None, None, None, "JOB_EXEC_FAIL1"),
            ("F_271_sigterm", "F", 271, "crashed", "failed", 143, 15, "SIGTERM", None),
            ("X_0_subjob", "X", 0, "completed", "completed", 0, None, None, None),
        ],
    )
    def test_terminal_outcome_mapping_and_medium_confidence(
        self,
        tmp_path: Path,
        case_id: str,
        job_state: str,
        exit_status: Any,
        expected_status: str,
        expected_reason: str,
        expected_exit_code: Optional[int],
        expected_signal: Optional[int],
        expected_signal_name: Optional[str],
        expected_exec_code_name: Optional[str],
    ) -> None:
        cand = _pbs_candidate(
            tmp_path, case_id, {"kind": "pbs", "job_id": "2001.srv"}
        )
        payload = _qstat_payload(
            {"2001.srv": _pbs_job_record(job_state=job_state, exit_status=exit_status)}
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload, returncode=0),
        )
        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]

        assert obs.adapter == "pbs"
        assert obs.terminal is True
        assert obs.confidence == "medium"
        assert obs.status == expected_status
        assert obs.reason == expected_reason
        assert obs.exit_code == expected_exit_code
        assert obs.signal == expected_signal
        assert obs.signal_name == expected_signal_name
        assert obs.evidence["query_source"] == "qstat"
        assert obs.evidence["job_id"] == "2001.srv"
        assert obs.evidence["job_state"] == job_state
        assert obs.evidence["exec_code_name"] == expected_exec_code_name
        if expected_exec_code_name is not None:
            assert expected_exec_code_name in obs.detail

    @pytest.mark.parametrize("active_state", ["R", "Q"])
    def test_active_states_running_without_ended_at_or_exit_status_none(
        self, tmp_path: Path, active_state: str
    ) -> None:
        cand = _pbs_candidate(
            tmp_path, f"active-{active_state}", {"kind": "pbs", "job_id": "3001.srv"}
        )
        payload = _qstat_payload(
            {
                "3001.srv": _pbs_job_record(
                    job_state=active_state,
                    include_exit_status=False,
                    obittime="Mon Nov 30 10:05:00 2026",
                )
            }
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload, returncode=0),
        )
        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]

        assert obs.terminal is False
        assert obs.status == "running"
        assert obs.reason == "pbs_active"
        assert obs.confidence == "medium"
        assert obs.ended_at_utc is None
        assert obs.exit_code is None
        assert obs.signal is None
        assert obs.signal_name is None
        assert "Exit_status=None" not in obs.detail
        assert obs.detail == f"PBS job 3001.srv: job_state={active_state}."

    def test_unresolved_states_missing_exit_status_and_bool_coercion(
        self, tmp_path: Path
    ) -> None:
        c_moved = _pbs_candidate(
            tmp_path, "moved", {"kind": "pbs", "job_id": "4001.srv"}
        )
        c_no_exit = _pbs_candidate(
            tmp_path, "no-exit", {"kind": "pbs", "job_id": "4002.srv"}
        )
        c_bool_exit = _pbs_candidate(
            tmp_path, "bool-exit", {"kind": "pbs", "job_id": "4003.srv"}
        )
        c_bool_substate = _pbs_candidate(
            tmp_path, "bool-substate", {"kind": "pbs", "job_id": "4004.srv"}
        )

        # Direct helper checks for unresolved mappings as well.
        assert _map_pbs_outcome("M", 0) == (
            False,
            "unresolved",
            "pbs_unknown",
            None,
            None,
            None,
        )
        assert _map_pbs_outcome("F", None) == (
            False,
            "unresolved",
            "pbs_no_exit_status",
            None,
            None,
            None,
        )

        payload = _qstat_payload(
            {
                "4001.srv": _pbs_job_record(job_state="M", exit_status=0),
                "4002.srv": _pbs_job_record(
                    job_state="F", include_exit_status=False
                ),
                "4003.srv": _pbs_job_record(job_state="F", exit_status=True),
                "4004.srv": _pbs_job_record(
                    job_state="F", exit_status=0, substate=True
                ),
            }
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload, returncode=0),
        )
        result = adapter.reconcile_batch(
            [c_moved, c_no_exit, c_bool_exit, c_bool_substate]
        )

        assert c_moved.run_dir not in result.observations
        assert c_no_exit.run_dir not in result.observations
        assert c_bool_exit.run_dir not in result.observations

        obs_sub = result.observations[c_bool_substate.run_dir]
        assert obs_sub.status == "completed"
        assert obs_sub.evidence["substate"] is None

    def test_matching_alias_fqdn_exact_vs_collision_brackets_and_subjob(
        self, tmp_path: Path
    ) -> None:
        # 1. FQDN alias match records the matched record key in evidence["job_id"].
        c_fqdn = _pbs_candidate(
            tmp_path, "fqdn", {"kind": "pbs", "job_id": "1234.srv"}
        )
        payload_fqdn = _qstat_payload(
            {"1234.srv.example.org": _pbs_job_record(job_state="F", exit_status=0)}
        )
        adapter_fqdn = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload_fqdn),
        )
        res_fqdn = adapter_fqdn.reconcile_batch([c_fqdn])
        obs_fqdn = res_fqdn.observations[c_fqdn.run_dir]
        assert obs_fqdn.evidence["job_id"] == "1234.srv.example.org"

        # 2. Exact match "1234.srv" still succeeds when "1234.other" is also present,
        # while a non-exact query "1234.third" matches neither colliding record.
        c_exact = _pbs_candidate(
            tmp_path, "exact", {"kind": "pbs", "job_id": "1234.srv"}
        )
        c_ambig = _pbs_candidate(
            tmp_path, "ambig", {"kind": "pbs", "job_id": "1234.third"}
        )
        payload_collision = _qstat_payload(
            {
                "1234.srv": _pbs_job_record(job_state="F", exit_status=0),
                "1234.other": _pbs_job_record(job_state="F", exit_status=7),
            }
        )
        adapter_col = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload_collision),
        )
        res_col = adapter_col.reconcile_batch([c_exact, c_ambig])
        assert res_col.observations[c_exact.run_dir].status == "completed"
        assert res_col.observations[c_exact.run_dir].evidence["job_id"] == "1234.srv"
        assert c_ambig.run_dir not in res_col.observations

        # 3. "1234[].srv" does NOT alias "1234.srv".
        c_array_empty = _pbs_candidate(
            tmp_path, "arr-empty", {"kind": "pbs", "job_id": "1234[].srv"}
        )
        payload_non_array = _qstat_payload(
            {"1234.srv": _pbs_job_record(job_state="F", exit_status=0)}
        )
        adapter_arr = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload_non_array),
        )
        assert c_array_empty.run_dir not in adapter_arr.reconcile_batch(
            [c_array_empty]
        ).observations

        # 4. Subjob key "1234[5].srv" matches task 5 only (not task 6).
        c_task5 = _pbs_candidate(
            tmp_path,
            "task5",
            {"kind": "pbs", "job_id": "1234[].srv", "array_task_id": "5"},
        )
        c_task6 = _pbs_candidate(
            tmp_path,
            "task6",
            {"kind": "pbs", "job_id": "1234[].srv", "array_task_id": "6"},
        )
        payload_subjob = _qstat_payload(
            {"1234[5].srv": _pbs_job_record(job_state="X", exit_status=0)}
        )
        adapter_sub = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload_subjob),
        )
        res_sub = adapter_sub.reconcile_batch([c_task5, c_task6])
        assert c_task5.run_dir in res_sub.observations
        assert res_sub.observations[c_task5.run_dir].evidence["job_id"] == "1234[5].srv"
        assert c_task6.run_dir not in res_sub.observations

    def test_timestamps_ctime_numeric_resources_nested_flat_and_elapsed_fallback(
        self, tmp_path: Path
    ) -> None:
        expected_start = datetime(
            2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc
        ).timestamp()
        expected_end = datetime(
            2026, 11, 30, 10, 5, 0, tzinfo=timezone.utc
        ).timestamp()

        c_nested = _pbs_candidate(
            tmp_path, "nested", {"kind": "pbs", "job_id": "5001.srv"}
        )
        c_flat_num = _pbs_candidate(
            tmp_path, "flat-num", {"kind": "pbs", "job_id": "5002.srv"}
        )
        c_fallback = _pbs_candidate(
            tmp_path, "fallback", {"kind": "pbs", "job_id": "5003.srv"}
        )

        payload = _qstat_payload(
            {
                "5001.srv": _pbs_job_record(
                    job_state="F",
                    exit_status=0,
                    stime="Mon Nov 30 10:00:00 2026",
                    obittime="Mon Nov 30 10:05:00 2026",
                    walltime="00:05:00",
                    mem="1048576kb",
                    flat_resources=False,
                ),
                "5002.srv": _pbs_job_record(
                    job_state="F",
                    exit_status=0,
                    stime=expected_start,
                    obittime=expected_end,
                    walltime="00:04:30",
                    mem="512mb",
                    flat_resources=True,
                ),
                "5003.srv": _pbs_job_record(
                    job_state="F",
                    exit_status=0,
                    stime="Mon Nov 30 10:00:00 2026",
                    obittime="Mon Nov 30 10:05:00 2026",
                    walltime=None,
                    mem=None,
                    flat_resources=False,
                ),
            }
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload),
        )
        result = adapter.reconcile_batch([c_nested, c_flat_num, c_fallback])

        obs1 = result.observations[c_nested.run_dir]
        assert obs1.started_at_utc == pytest.approx(expected_start)
        assert obs1.ended_at_utc == pytest.approx(expected_end)
        assert obs1.elapsed_seconds == pytest.approx(300.0)
        assert obs1.evidence["max_mem_bytes"] == 1048576 * 1024

        obs2 = result.observations[c_flat_num.run_dir]
        assert obs2.started_at_utc == pytest.approx(expected_start)
        assert obs2.ended_at_utc == pytest.approx(expected_end)
        assert obs2.elapsed_seconds == pytest.approx(270.0)
        assert obs2.evidence["max_mem_bytes"] == 512 * 1024 * 1024

        obs3 = result.observations[c_fallback.run_dir]
        assert obs3.started_at_utc == pytest.approx(expected_start)
        assert obs3.ended_at_utc == pytest.approx(expected_end)
        assert obs3.elapsed_seconds == pytest.approx(300.0)

    def test_job_id_reuse_guard_rejects_mismatched_start_time(
        self, tmp_path: Path
    ) -> None:
        obittime_epoch = datetime(
            2026, 11, 30, 10, 5, 0, tzinfo=timezone.utc
        ).timestamp()
        # Run started 2 hours after obittime -> reused job ID.
        cand = _pbs_candidate(
            tmp_path,
            "reused",
            {"kind": "pbs", "job_id": "6001.srv"},
            started_at_utc=obittime_epoch + 7200.0,
        )
        payload = _qstat_payload(
            {
                "6001.srv": _pbs_job_record(
                    job_state="F",
                    exit_status=0,
                    stime="Mon Nov 30 10:00:00 2026",
                    obittime="Mon Nov 30 10:05:00 2026",
                )
            }
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(cmd, stdout=payload),
        )
        result = adapter.reconcile_batch([cand])

        assert cand.run_dir not in result.observations
        assert len(result.warnings) == 1
        assert (
            result.warnings[0]
            == "PBS job 6001.srv record does not match the run start time; "
            "the job ID may have been reused."
        )


# ---------------------------------------------------------------------------
# 4. Failure handling and privacy (E-02)
# ---------------------------------------------------------------------------


class TestPbsFailureHandlingAndPrivacy:
    def test_no_eligible_candidates_skips_path_lookup(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        which_called: List[str] = []

        def fake_which(name: str) -> Optional[str]:
            which_called.append(name)
            return None

        monkeypatch.setattr("shutil.which", fake_which)
        other = _pbs_candidate(
            tmp_path, "slurm-only", {"kind": "slurm", "job_id": "123"}
        )
        adapter = PbsReconciliationAdapter()
        result = adapter.reconcile_batch([other])

        assert result.observations == {}
        assert result.warnings == ()
        assert which_called == []

    def test_missing_qstat_binary_empty_string_and_which_none(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cand = _pbs_candidate(
            tmp_path, "run", {"kind": "pbs", "job_id": "7001.srv"}
        )
        called: List[List[str]] = []

        def fail_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            called.append(list(cmd))
            raise AssertionError("runner should not be invoked")

        # 1. Explicit qstat_bin="" disables PATH lookup and warns.
        res_empty = PbsReconciliationAdapter(
            qstat_bin="", runner=fail_runner
        ).reconcile_batch([cand])
        assert res_empty.observations == {}
        assert res_empty.warnings == (
            "PBS qstat was not found on PATH; skipping PBS reconciliation.",
        )
        assert called == []

        # 2. shutil.which returns None.
        monkeypatch.setattr("shutil.which", lambda _name: None)
        res_missing = PbsReconciliationAdapter(
            qstat_bin=None, runner=fail_runner
        ).reconcile_batch([cand])
        assert res_missing.observations == {}
        assert res_missing.warnings == (
            "PBS qstat was not found on PATH; skipping PBS reconciliation.",
        )
        assert called == []

    def test_oserror_aborts_remaining_chunks(self, tmp_path: Path) -> None:
        candidates = [
            _pbs_candidate(
                tmp_path, f"run-{idx}", {"kind": "pbs", "job_id": f"{8000 + idx}.srv"}
            )
            for idx in range(250)
        ]
        calls = 0

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            nonlocal calls
            calls += 1
            raise FileNotFoundError("qstat not found")

        adapter = PbsReconciliationAdapter(qstat_bin="/fake/qstat", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert calls == 1
        assert result.observations == {}
        assert len(result.warnings) == 1
        assert "qstat" in result.warnings[0]

    def test_timeout_on_chunk1_continues_to_chunk2(self, tmp_path: Path) -> None:
        candidates = [
            _pbs_candidate(
                tmp_path, f"run-{idx}", {"kind": "pbs", "job_id": f"{9000 + idx}.srv"}
            )
            for idx in range(250)
        ]
        calls = 0

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise subprocess.TimeoutExpired(cmd=cmd, timeout=15.0)
            jobs = {jid: _pbs_job_record(job_state="F", exit_status=0) for jid in cmd[5:]}
            return _completed(cmd, stdout=_qstat_payload(jobs), returncode=0)

        adapter = PbsReconciliationAdapter(qstat_bin="/fake/qstat", runner=fake_runner)
        result = adapter.reconcile_batch(candidates)

        assert calls == 2
        assert len(result.observations) == 50
        assert len(result.warnings) == 1
        assert "timed out" in result.warnings[0].lower()

    @pytest.mark.parametrize(
        ("label", "stdout", "stderr", "returncode", "expect_warning"),
        [
            ("non_json", "not-json{{{", "qstat: syntax error", 1, True),
            ("json_list", "[]", "", 0, True),
            ("jobs_not_dict", '{"Jobs": "bad"}', "", 0, True),
            ("empty_both", "", "", 0, True),
            ("non_str_outputs", None, None, 0, True),
            (
                "unknown_job_only",
                "",
                "qstat: Unknown Job Id 1234.srv\n",
                153,
                False,
            ),
        ],
    )
    def test_malformed_empty_and_unknown_job_outputs(
        self,
        tmp_path: Path,
        label: str,
        stdout: Any,
        stderr: Any,
        returncode: int,
        expect_warning: bool,
    ) -> None:
        cand = _pbs_candidate(
            tmp_path, label, {"kind": "pbs", "job_id": "1234.srv"}
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(
                cmd, stdout=stdout, stderr=stderr, returncode=returncode
            ),
        )
        result = adapter.reconcile_batch([cand])

        assert result.observations == {}
        if expect_warning:
            assert len(result.warnings) == 1
        else:
            assert result.warnings == ()

    def test_nonzero_exit_with_valid_partial_json_and_raw_control_chars(
        self, tmp_path: Path
    ) -> None:
        c_found = _pbs_candidate(
            tmp_path, "found", {"kind": "pbs", "job_id": "1234.srv"}
        )
        c_missing = _pbs_candidate(
            tmp_path, "missing", {"kind": "pbs", "job_id": "9999.srv"}
        )
        # Include a raw control character inside a non-allowlisted JSON string
        # to verify strict=False JSON parsing.
        raw_json = (
            '{"Jobs": {"1234.srv": {"job_state": "F", "Exit_status": 0, '
            '"Comment": "line1\x07line2"}}}'
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(
                cmd,
                stdout=raw_json,
                stderr="qstat: Unknown Job Id 9999.srv\n",
                returncode=153,
            ),
        )
        result = adapter.reconcile_batch([c_found, c_missing])

        assert c_found.run_dir in result.observations
        assert result.observations[c_found.run_dir].status == "completed"
        assert c_missing.run_dir not in result.observations
        assert result.warnings == ()

    def test_bounded_warnings_more_than_five_failures(self, tmp_path: Path) -> None:
        candidates = [
            _pbs_candidate(
                tmp_path, f"chunk-{idx}", {"kind": "pbs", "job_id": f"{100 + idx}.srv"}
            )
            for idx in range(7)
        ]

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            return _completed(cmd, stdout="not-json", stderr="server error", returncode=1)

        adapter = PbsReconciliationAdapter(
            batch_size=1,
            qstat_bin="/fake/qstat",
            runner=fake_runner,
        )
        result = adapter.reconcile_batch(candidates)

        assert result.observations == {}
        assert len(result.warnings) == 6
        assert result.warnings[-1] == "Suppressed 2 additional qstat warning(s)."

    def test_privacy_allowlist_strips_sensitive_pbs_attributes(
        self, tmp_path: Path
    ) -> None:
        markers = [
            "SECRET_OWNER_ALICE@login01",
            "SECRET_EUSER_ALICE",
            "SECRET_EGROUP_LAB",
            "SECRET_EXEC_HOST_NODE42",
            "SECRET_API_TOKEN_9999",
            "/secret/output/path.out",
            "/secret/error/path.err",
        ]
        cand = _pbs_candidate(
            tmp_path, "privacy", {"kind": "pbs", "job_id": "7777.srv"}
        )
        record = _pbs_job_record(
            job_state="F",
            exit_status=-27,
            extra={
                "Job_Owner": markers[0],
                "euser": markers[1],
                "egroup": markers[2],
                "exec_host": markers[3],
                "Variable_List": {"API_KEY": markers[4]},
                "Output_Path": markers[5],
                "Error_Path": markers[6],
            },
        )
        adapter = PbsReconciliationAdapter(
            qstat_bin="/fake/qstat",
            runner=lambda cmd, **_kw: _completed(
                cmd, stdout=_qstat_payload({"7777.srv": record}), returncode=0
            ),
        )
        result = adapter.reconcile_batch([cand])
        obs = result.observations[cand.run_dir]

        assert set(obs.evidence.keys()) == {
            "query_source",
            "job_id",
            "job_state",
            "substate",
            "exit_status",
            "exec_code_name",
            "max_mem_bytes",
        }
        serialized = json.dumps(obs.evidence) + "\n" + obs.detail
        for marker in markers:
            assert marker not in serialized


# ---------------------------------------------------------------------------
# 5. End-to-end reconcile_runs persistence and JSON Schema validation (E-03)
# ---------------------------------------------------------------------------


class TestPbsEndToEndPersistence:
    def test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        schema = _load_schema()
        validator = jsonschema.Draft202012Validator(schema)

        start_epoch = datetime(2026, 11, 30, 10, 0, 0, tzinfo=timezone.utc).timestamp()

        # Run 1: OOM-killed PBS job with running manifest + lock.
        oom_dir = tmp_path / "run-pbs-oom"
        manifest_path = _write_json(
            oom_dir / "manifest.json",
            {
                "run": {"run_id": "run-pbs-oom-001"},
                "status": {"outcome": "running"},
                "scheduler": {
                    "kind": "pbs",
                    "job_id": "88001.srv",
                },
            },
        )
        _write_json(
            oom_dir / ".pubrun.lock",
            {
                "run_id": "run-pbs-oom-001",
                "pid": 12345,
                "hostname": "pbs-node-01",
                "started_at_utc": start_epoch,
            },
        )
        manifest_sha_before = _sha256_file(manifest_path)

        # Run 2: Active running PBS job (must NOT write reconciliation.json).
        active_dir = tmp_path / "run-pbs-active"
        _write_json(
            active_dir / ".pubrun.lock",
            {
                "run_id": "run-pbs-active-002",
                "pid": 12346,
                "hostname": "pbs-node-02",
                "started_at_utc": start_epoch,
                "scheduler": {"kind": "pbs", "job_id": "88002.srv"},
            },
        )

        # Run 3: Purged PBS job (no record -> unresolved, no sidecar).
        missing_dir = tmp_path / "run-pbs-missing"
        _write_json(
            missing_dir / ".pubrun.lock",
            {
                "run_id": "run-pbs-missing-003",
                "pid": 12347,
                "started_at_utc": start_epoch,
                "scheduler": {"kind": "pbs", "job_id": "88003.srv"},
            },
        )

        payload = _qstat_payload(
            {
                "88001.srv": _pbs_job_record(
                    job_state="F",
                    exit_status=-27,
                    substate=92,
                    stime="Mon Nov 30 10:00:00 2026",
                    obittime="Mon Nov 30 10:10:00 2026",
                    walltime="00:10:00",
                    mem="4194304kb",
                ),
                "88002.srv": _pbs_job_record(
                    job_state="R",
                    include_exit_status=False,
                    substate=42,
                    stime="Mon Nov 30 10:00:00 2026",
                    obittime=None,
                    walltime="00:02:00",
                    mem="512mb",
                ),
            }
        )

        def fake_runner(cmd: List[str], **_kw: Any) -> subprocess.CompletedProcess:
            assert cmd[:5] == ["/fake/qstat", "-x", "-f", "-F", "json"]
            return _completed(
                cmd,
                stdout=payload,
                stderr="qstat: Unknown Job Id 88003.srv\n",
                returncode=153,
            )

        registry = AdapterRegistry()
        registry.register(
            PbsReconciliationAdapter(qstat_bin="/fake/qstat", runner=fake_runner)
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
        assert summary.adapters_used == ("pbs",)

        sidecar = load_reconciliation(oom_dir)
        assert sidecar is not None
        validator.validate(sidecar)
        assert sidecar["adapter"] == "pbs"
        assert sidecar["status"] == "crashed"
        assert sidecar["reason"] == "oom_killed"
        assert sidecar["confidence"] == "medium"
        assert sidecar["final"] is True
        assert sidecar["exit_code"] is None
        assert sidecar["signal"] is None
        assert sidecar["signal_name"] is None
        assert sidecar["elapsed_seconds"] == pytest.approx(600.0)
        assert sidecar["evidence"]["query_source"] == "qstat"
        assert sidecar["evidence"]["job_id"] == "88001.srv"
        assert sidecar["evidence"]["exec_code_name"] == "JOB_EXEC_KILL_MEM"
        assert sidecar["evidence"]["max_mem_bytes"] == 4194304 * 1024

        # manifest.json remained byte-for-byte unchanged.
        assert _sha256_file(manifest_path) == manifest_sha_before

        # Non-terminal and unresolved runs wrote no sidecar.
        assert not (active_dir / RECONCILIATION_FILENAME).exists()
        assert not (missing_dir / RECONCILIATION_FILENAME).exists()
