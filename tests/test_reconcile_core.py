"""Core unit, immutability, schema conformance, lock identity, and isolation tests
for ``pubrun.reconcile`` and ``schemas/reconciliation.schema.json``.
"""
from __future__ import annotations

import errno
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import pytest

import pubrun.reconcile as reconcile_pkg
from pubrun.reconcile import (
    ADAPTER_ENTRY_POINT_GROUP,
    RECONCILIATION_FILENAME,
    RECONCILIATION_RECORD_TYPE,
    RECONCILIATION_SCHEMA_VERSION,
    AdapterBatchResult,
    AdapterRegistry,
    ReconciliationAdapter,
    ReconciliationCandidate,
    ReconciliationObservation,
    ReconciliationWriteError,
    build_reconciliation_record,
    candidate_from_run_dir,
    load_reconciliation,
    reconcile_runs,
    write_reconciliation,
)
from pubrun.tracker import Run, _read_linux_lock_identity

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


class _StubAdapter:
    """Configurable test adapter conforming to ``ReconciliationAdapter``."""

    def __init__(
        self,
        name: str,
        priority: int,
        *,
        can_handle_fn: Optional[Callable[[ReconciliationCandidate], bool]] = None,
        batch_fn: Optional[Callable[[Sequence[ReconciliationCandidate]], AdapterBatchResult]] = None,
    ) -> None:
        self.name = name
        self.priority = priority
        self._can_handle_fn = can_handle_fn
        self._batch_fn = batch_fn
        self.can_handle_calls: List[Path] = []
        self.batch_calls: List[List[Path]] = []

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        self.can_handle_calls.append(candidate.run_dir)
        if self._can_handle_fn is not None:
            return self._can_handle_fn(candidate)
        return True

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        self.batch_calls.append([c.run_dir for c in candidates])
        if self._batch_fn is not None:
            return self._batch_fn(candidates)
        return AdapterBatchResult(observations={})


# ---------------------------------------------------------------------------
# 1. JSON Schema conformance and record builder validation
# ---------------------------------------------------------------------------


class TestReconciliationSchemaAndBuilder:
    def test_schema_is_valid_draft_2020_12_and_accepts_local_and_slurm_records(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        schema = _load_schema()
        jsonschema.Draft202012Validator.check_schema(schema)
        validator = jsonschema.Draft202012Validator(schema)

        local_cand = ReconciliationCandidate(
            run_dir=tmp_path / "run-local",
            run_id="abc12345",
            started_at_utc=1732800000.25,
            has_lock=True,
        )
        local_obs = ReconciliationObservation(
            adapter="local",
            terminal=True,
            status="crashed",
            reason="oom_killed",
            confidence="high",
            detail="Linux cgroup OOM kill detected after process exited.",
            exit_code=137,
            signal=9,
            signal_name="SIGKILL",
            ended_at_utc=None,
            elapsed_seconds=None,
            evidence={
                "pid": 12345,
                "pid_alive": False,
                "cgroup_version": 2,
                "cgroup_oom_kill_delta": 1,
                "non_finite": float("nan"),
            },
        )
        local_record = build_reconciliation_record(
            local_cand, local_obs, reconciled_at_utc=1732800123.5
        )
        validator.validate(local_record)
        assert local_record["schema_version"] == RECONCILIATION_SCHEMA_VERSION
        assert local_record["record_type"] == RECONCILIATION_RECORD_TYPE
        assert local_record["final"] is True
        assert local_record["started_at_utc"] == 1732800000.25
        assert local_record["reconciled_at_utc"] == 1732800123.5
        assert local_record["evidence"]["non_finite"] is None

        slurm_cand = ReconciliationCandidate(
            run_dir=tmp_path / "run-slurm",
            run_id="def67890",
            started_at_utc=1732800000.0,
            has_manifest=True,
            scheduler={"kind": "slurm", "job_id": "98765"},
        )
        slurm_obs = ReconciliationObservation(
            adapter="slurm",
            terminal=True,
            status="completed",
            reason="completed",
            confidence="high",
            detail="Slurm sacct reported COMPLETED (exit 0:0).",
            exit_code=0,
            signal=None,
            signal_name=None,
            started_at_utc=1732800001.0,
            ended_at_utc=1732800061.5,
            elapsed_seconds=60.5,
            evidence={"query_source": "sacct", "job_id": "98765", "max_rss_bytes": 1048576},
        )
        slurm_record = build_reconciliation_record(
            slurm_cand, slurm_obs, reconciled_at_utc=1732800200.0
        )
        validator.validate(slurm_record)
        assert slurm_record["started_at_utc"] == 1732800001.0
        assert slurm_record["ended_at_utc"] == 1732800061.5
        assert slurm_record["elapsed_seconds"] == 60.5

    @pytest.mark.parametrize(
        "mutator",
        [
            lambda r: r.__setitem__("reconciled_at_utc", "2026-11-28T00:00:00Z"),
            lambda r: r.__setitem__("started_at_utc", "2026-11-28T00:00:00Z"),
            lambda r: r.__setitem__("ended_at_utc", "2026-11-28T00:01:00Z"),
            lambda r: r.__setitem__("final", False),
            lambda r: r.__setitem__("status", "running"),
            lambda r: r.__setitem__("status", "ghost"),
            lambda r: r.__setitem__("unexpected_extra_key", 1),
            lambda r: r.__setitem__("signal", 0),
            lambda r: r.__setitem__("elapsed_seconds", -0.1),
            lambda r: r.__setitem__("detail", "x" * 501),
        ],
    )
    def test_schema_rejects_invalid_records(
        self, tmp_path: Path, mutator: Callable[[Dict[str, Any]], None]
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        validator = jsonschema.Draft202012Validator(_load_schema())
        cand = ReconciliationCandidate(run_dir=tmp_path / "run1", run_id="r1")
        obs = ReconciliationObservation(
            adapter="local",
            terminal=True,
            status="crashed",
            reason="process_missing",
            confidence="high",
            detail="Process is gone.",
        )
        record = build_reconciliation_record(cand, obs, reconciled_at_utc=1732800100.0)
        validator.validate(record)
        mutator(record)
        with pytest.raises(jsonschema.ValidationError):
            validator.validate(record)

    def test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence(
        self, tmp_path: Path
    ) -> None:
        cand = ReconciliationCandidate(
            run_dir=tmp_path / "run1",
            run_id="r1",
            started_at_utc=float("nan"),  # malformed candidate timestamp -> fallback None
        )
        valid_obs = ReconciliationObservation(
            adapter="local",
            terminal=True,
            status="crashed",
            reason="process_missing",
            confidence="high",
            detail="Dead process.",
        )
        rec = build_reconciliation_record(cand, valid_obs, reconciled_at_utc=1732800100.0)
        assert rec["started_at_utc"] is None

        # Reject non-terminal
        with pytest.raises(ValueError):
            build_reconciliation_record(
                cand,
                ReconciliationObservation(
                    adapter="local",
                    terminal=False,
                    status="running",
                    reason="process_alive",
                    confidence="high",
                    detail="Alive.",
                ),
            )

        # Reject bool timestamps and numeric fields
        with pytest.raises(ValueError):
            build_reconciliation_record(cand, valid_obs, reconciled_at_utc=True)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            build_reconciliation_record(cand, valid_obs, reconciled_at_utc="2026-01-01T00:00:00Z")  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            build_reconciliation_record(cand, valid_obs, reconciled_at_utc=float("inf"))

        for bad_kwargs in (
            {"started_at_utc": True},
            {"ended_at_utc": False},
            {"ended_at_utc": "2026-01-01T00:00:00Z"},
            {"exit_code": True},
            {"signal": True},
            {"signal": 0},
            {"signal": -9},
            {"elapsed_seconds": False},
            {"elapsed_seconds": -1.0},
            {"elapsed_seconds": float("nan")},
            {"evidence": ["not", "a", "dict"]},
            {"status": "running"},
            {"confidence": "certain"},
            {"adapter": "BadAdapter!"},
            {"adapter": "local\n"},
            {"reason": "Bad-Reason"},
            {"reason": "failed\n"},
        ):
            obs_kwargs: Dict[str, Any] = {
                "adapter": "local",
                "terminal": True,
                "status": "crashed",
                "reason": "process_missing",
                "confidence": "high",
                "detail": "Dead.",
            }
            obs_kwargs.update(bad_kwargs)
            with pytest.raises(ValueError):
                build_reconciliation_record(
                    cand,
                    ReconciliationObservation(**obs_kwargs),
                    reconciled_at_utc=1732800100.0,
                )

    def test_builder_strips_ansi_control_redacts_secrets_and_caps_detail_after_redaction(
        self, tmp_path: Path
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        cand = ReconciliationCandidate(run_dir=tmp_path / "run1", run_id="r1")
        # Construct a detail string that expands past 500 chars when short tokens are
        # replaced with "[REDACTED]", plus ANSI escapes and ASCII control chars.
        raw_detail = (
            "\x1b[31mFailed\x1b[0m\n\t\x07 "
            + " ".join(f"Bearer t{i}" for i in range(60))
            + " https://alice:supersecret@db.internal/prod"
        )
        obs = ReconciliationObservation(
            adapter="local",
            terminal=True,
            status="failed",
            reason="failed",
            confidence="medium",
            detail=raw_detail,
        )
        rec = build_reconciliation_record(cand, obs, reconciled_at_utc=1732800100.0)
        detail = rec["detail"]
        assert len(detail) <= 500
        assert "\x1b" not in detail
        assert "\n" not in detail
        assert "\x07" not in detail
        assert "[REDACTED]" in detail
        assert "supersecret" not in detail
        assert "Bearer t0" not in detail

        # Validate the redacted record against the formal schema as well.
        jsonschema.Draft202012Validator(_load_schema()).validate(rec)

    def test_builder_normalizes_non_json_evidence_values_and_mixed_keys(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-norm"
        run_dir.mkdir()
        cand = ReconciliationCandidate(run_dir=run_dir, run_id="r-norm")
        raw_evidence: Dict[Any, Any] = {
            "path": Path("x"),
            1: "a",
            "b": 2,
            "nested": {"t": (1, Path("y"))},
        }
        obs = ReconciliationObservation(
            adapter="custom",
            terminal=True,
            status="crashed",
            reason="process_missing",
            confidence="high",
            detail="Normalized evidence.",
            evidence=raw_evidence,
        )
        expected_evidence = {
            "path": str(Path("x")),
            "1": "a",
            "b": 2,
            "nested": {"t": [1, str(Path("y"))]},
        }
        rec = build_reconciliation_record(cand, obs, reconciled_at_utc=1732800100.0)
        assert rec["evidence"] == expected_evidence

        write_reconciliation(run_dir, rec)
        loaded = load_reconciliation(run_dir)
        assert loaded is not None
        assert loaded["evidence"] == expected_evidence

        # Explicit str key wins over colliding converted non-str key regardless of order.
        for colliding in ({1: "int", "1": "str"}, {"1": "str", 1: "int"}):
            obs_collide = ReconciliationObservation(
                adapter="custom",
                terminal=True,
                status="crashed",
                reason="process_missing",
                confidence="high",
                detail="Key collision.",
                evidence=colliding,
            )
            rec_collide = build_reconciliation_record(
                cand, obs_collide, reconciled_at_utc=1732800100.0
            )
            assert rec_collide["evidence"] == {"1": "str"}

        # Bool, None, and float keys map to JSON-style string keys.
        obs_types = ReconciliationObservation(
            adapter="custom",
            terminal=True,
            status="crashed",
            reason="process_missing",
            confidence="high",
            detail="Typed keys.",
            evidence={True: 1, False: 2, None: 3, 1.5: 4},
        )
        rec_types = build_reconciliation_record(
            cand, obs_types, reconciled_at_utc=1732800100.0
        )
        assert rec_types["evidence"] == {
            "true": 1,
            "false": 2,
            "null": 3,
            "1.5": 4,
        }


# ---------------------------------------------------------------------------
# 2. Write-once immutability, symlink refusal, and O_CREAT|O_EXCL fallback
# ---------------------------------------------------------------------------


class TestSidecarWriteOnceAndSymlinks:
    def _sample_record(self, tmp_path: Path) -> Dict[str, Any]:
        cand = ReconciliationCandidate(run_dir=tmp_path, run_id="run1")
        obs = ReconciliationObservation(
            adapter="local",
            terminal=True,
            status="crashed",
            reason="process_missing",
            confidence="high",
            detail="Process is no longer running.",
        )
        return build_reconciliation_record(cand, obs, reconciled_at_utc=1732800100.0)

    def test_write_once_immutability_and_load_roundtrip(self, tmp_path: Path) -> None:
        run_dir = tmp_path / "run-01"
        run_dir.mkdir()
        first = self._sample_record(run_dir)
        path = write_reconciliation(run_dir, first)
        assert path == run_dir / RECONCILIATION_FILENAME
        assert path.read_text(encoding="utf-8").endswith("\n")
        original_bytes = path.read_bytes()

        loaded = load_reconciliation(run_dir)
        assert loaded == first

        second = dict(first)
        second["reason"] = "host_rebooted"
        with pytest.raises(FileExistsError):
            write_reconciliation(run_dir, second)
        assert path.read_bytes() == original_bytes
        # No stray temp files left behind
        assert [p.name for p in run_dir.iterdir()] == [RECONCILIATION_FILENAME]

    def test_write_rejects_non_dict_and_non_directory(self, tmp_path: Path) -> None:
        run_dir = tmp_path / "run-01"
        run_dir.mkdir()
        with pytest.raises(ValueError):
            write_reconciliation(run_dir, ["not-a-dict"])  # type: ignore[arg-type]

        missing = tmp_path / "does-not-exist"
        with pytest.raises(ReconciliationWriteError):
            write_reconciliation(missing, self._sample_record(run_dir))

        regular_file = tmp_path / "not-a-dir"
        regular_file.write_text("hi", encoding="utf-8")
        with pytest.raises(ReconciliationWriteError):
            write_reconciliation(regular_file, self._sample_record(run_dir))

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlinks")
    def test_write_and_load_refuse_symlinks_and_dangling_symlinks(
        self, tmp_path: Path
    ) -> None:
        # 1. Symlinked run_dir
        real_dir = tmp_path / "real-run"
        real_dir.mkdir()
        link_dir = tmp_path / "link-run"
        link_dir.symlink_to(real_dir)
        with pytest.raises(ReconciliationWriteError):
            write_reconciliation(link_dir, self._sample_record(real_dir))
        assert load_reconciliation(link_dir) is None

        # 2. Symlinked reconciliation.json pointing to an existing file
        target_file = tmp_path / "outside.json"
        target_file.write_text("original", encoding="utf-8")
        run_with_link = tmp_path / "run-with-link"
        run_with_link.mkdir()
        (run_with_link / RECONCILIATION_FILENAME).symlink_to(target_file)
        with pytest.raises(ReconciliationWriteError):
            write_reconciliation(run_with_link, self._sample_record(run_with_link))
        assert target_file.read_text(encoding="utf-8") == "original"
        assert load_reconciliation(run_with_link) is None

        # 3. Dangling symlink reconciliation.json
        run_with_dangling = tmp_path / "run-with-dangling"
        run_with_dangling.mkdir()
        dangling_target = tmp_path / "nonexistent-target.json"
        (run_with_dangling / RECONCILIATION_FILENAME).symlink_to(dangling_target)
        with pytest.raises(ReconciliationWriteError):
            write_reconciliation(
                run_with_dangling, self._sample_record(run_with_dangling)
            )
        assert not dangling_target.exists()
        assert load_reconciliation(run_with_dangling) is None

    @pytest.mark.parametrize("err_code", [errno.EPERM, errno.EXDEV])
    def test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, err_code: int
    ) -> None:
        run_dir = tmp_path / f"run-fallback-{err_code}"
        run_dir.mkdir()

        def _failing_link(src: str, dst: str) -> None:
            raise OSError(err_code, "hardlinks unsupported")

        monkeypatch.setattr(os, "link", _failing_link)
        rec = self._sample_record(run_dir)
        path = write_reconciliation(run_dir, rec)
        assert load_reconciliation(run_dir) == rec
        assert [p.name for p in run_dir.iterdir()] == [RECONCILIATION_FILENAME]

        # Second write still fails with FileExistsError without overwriting
        original = path.read_bytes()
        with pytest.raises(FileExistsError):
            write_reconciliation(run_dir, rec)
        assert path.read_bytes() == original

    def test_write_exclusive_fallback_cleans_up_partial_file_on_write_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_dir = tmp_path / "run-fallback-fail"
        run_dir.mkdir()

        def _failing_link(src: str, dst: str) -> None:
            raise OSError(errno.EPERM, "hardlinks unsupported")

        def _failing_write(fd: int, data: Any) -> int:
            raise OSError(errno.ENOSPC, "no space left on device")

        monkeypatch.setattr(os, "link", _failing_link)
        monkeypatch.setattr(os, "write", _failing_write)
        rec = self._sample_record(run_dir)
        with pytest.raises(OSError):
            write_reconciliation(run_dir, rec)
        assert not (run_dir / RECONCILIATION_FILENAME).exists()
        assert list(run_dir.iterdir()) == []

    def test_load_reconciliation_rejects_invalid_payloads_safely(
        self, tmp_path: Path
    ) -> None:
        cases = [
            "not valid json{{{",
            json.dumps(["a", "list"]),
            json.dumps({"record_type": "wrong", "status": "crashed", "final": True, "reconciled_at_utc": 1.0}),
            json.dumps({"record_type": RECONCILIATION_RECORD_TYPE, "status": "running", "final": True, "reconciled_at_utc": 1.0}),
            json.dumps({"record_type": RECONCILIATION_RECORD_TYPE, "status": "crashed", "final": False, "reconciled_at_utc": 1.0}),
            json.dumps({"record_type": RECONCILIATION_RECORD_TYPE, "status": "crashed", "final": True, "reconciled_at_utc": "2026-01-01T00:00:00Z"}),
            json.dumps({"record_type": RECONCILIATION_RECORD_TYPE, "status": "crashed", "final": True, "reconciled_at_utc": True}),
        ]
        for idx, raw in enumerate(cases):
            rd = tmp_path / f"bad-{idx}"
            rd.mkdir()
            (rd / RECONCILIATION_FILENAME).write_text(raw, encoding="utf-8")
            assert load_reconciliation(rd) is None

    def test_load_reconciliation_rejects_missing_or_malformed_adapter_and_reason(
        self, tmp_path: Path
    ) -> None:
        base_dir = tmp_path / "valid-base"
        base_dir.mkdir()
        base_record = self._sample_record(base_dir)
        _write_json(base_dir / RECONCILIATION_FILENAME, base_record)
        assert load_reconciliation(base_dir) == base_record

        variants: List[Tuple[str, Callable[[Dict[str, Any]], None]]] = [
            ("adapter-missing", lambda r: r.pop("adapter", None)),
            ("adapter-int", lambda r: r.__setitem__("adapter", 5)),
            ("adapter-empty", lambda r: r.__setitem__("adapter", "")),
            ("adapter-bad-pattern", lambda r: r.__setitem__("adapter", "Bad Name")),
            ("reason-missing", lambda r: r.pop("reason", None)),
            ("reason-bad-pattern", lambda r: r.__setitem__("reason", "OOM-Killed")),
        ]
        for label, mutate in variants:
            rd = tmp_path / f"invalid-{label}"
            rd.mkdir()
            rec = dict(base_record)
            mutate(rec)
            _write_json(rd / RECONCILIATION_FILENAME, rec)
            assert load_reconciliation(rd) is None, f"expected None for {label}"

    def test_load_reconciliation_rejects_missing_or_invalid_confidence_and_detail(
        self, tmp_path: Path
    ) -> None:
        base_dir = tmp_path / "valid-conf-detail"
        base_dir.mkdir()
        base_record = self._sample_record(base_dir)
        (base_dir / RECONCILIATION_FILENAME).write_text(
            json.dumps(base_record), encoding="utf-8"
        )
        assert load_reconciliation(base_dir) is not None

        variants: List[Tuple[str, Callable[[Dict[str, Any]], None]]] = [
            ("confidence-missing", lambda r: r.pop("confidence", None)),
            ("confidence-invalid-enum", lambda r: r.__setitem__("confidence", "certain")),
            ("confidence-int", lambda r: r.__setitem__("confidence", 1)),
            ("detail-missing", lambda r: r.pop("detail", None)),
            ("detail-int", lambda r: r.__setitem__("detail", 5)),
            ("detail-too-long", lambda r: r.__setitem__("detail", "x" * 501)),
        ]
        for label, mutate in variants:
            rd = tmp_path / f"invalid-{label}"
            rd.mkdir()
            rec = dict(base_record)
            mutate(rec)
            (rd / RECONCILIATION_FILENAME).write_text(
                json.dumps(rec), encoding="utf-8"
            )
            assert load_reconciliation(rd) is None, f"expected None for {label}"


# ---------------------------------------------------------------------------
# 3. Engine orchestration, priority dispatch, manifest immutability, edge cases
# ---------------------------------------------------------------------------


class TestReconciliationEngineAndRegistry:
    def test_manifest_never_mutated_and_lock_only_creates_no_manifest(
        self, tmp_path: Path
    ) -> None:
        # Run 1: startup manifest (outcome == running) + lock
        run_manifest = tmp_path / "run-manifest"
        manifest_path = _write_json(
            run_manifest / "manifest.json",
            {
                "run": {"run_id": "m1"},
                "status": {"outcome": "running"},
                "timing": {"started_at_utc": 1732800000.0},
                "process": {"pid": 99999},
                "host": {"hostname": "node-a"},
            },
        )
        _write_json(
            run_manifest / ".pubrun.lock",
            {"run_id": "m1", "pid": 99999, "hostname": "node-a", "started_at_utc": 1732800000.0},
        )
        before_digest = _sha256_file(manifest_path)
        before_bytes = manifest_path.read_bytes()

        # Run 2: lock-only (no manifest.json)
        run_lock_only = tmp_path / "run-lock-only"
        _write_json(
            run_lock_only / ".pubrun.lock",
            {"run_id": "l1", "pid": 88888, "hostname": "node-a", "started_at_utc": 1732800010.0},
        )

        adapter = _StubAdapter(
            "custom",
            10,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    c.run_dir: ReconciliationObservation(
                        adapter="custom",
                        terminal=True,
                        status="crashed",
                        reason="process_missing",
                        confidence="high",
                        detail="Confirmed dead.",
                    )
                    for c in cands
                }
            ),
        )
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs(
            [run_manifest, run_lock_only, run_manifest],  # includes duplicate path
            registry=reg,
            now_utc=1732800500.0,
        )
        assert summary.inspected == 2
        assert summary.reconciled == 2
        assert summary.errors == 0
        assert summary.adapters_used == ("custom",)
        assert _sha256_file(manifest_path) == before_digest
        assert manifest_path.read_bytes() == before_bytes
        assert not (run_lock_only / "manifest.json").exists()
        assert load_reconciliation(run_manifest) is not None
        assert load_reconciliation(run_lock_only) is not None
        summary_json = summary.to_json_dict()
        assert summary_json["reconciled"] == 2
        assert summary_json["adapters_used"] == ["custom"]

    def test_priority_dispatch_fallthrough_still_running_and_adapters_used(
        self, tmp_path: Path
    ) -> None:
        run_a = tmp_path / "run-a"
        run_b = tmp_path / "run-b"
        run_c = tmp_path / "run-c"
        for rd, rid in ((run_a, "ra"), (run_b, "rb"), (run_c, "rc")):
            _write_json(rd / ".pubrun.lock", {"run_id": rid, "pid": 1234, "started_at_utc": 1732800000.0})

        high = _StubAdapter(
            "high_prio",
            5,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    run_a: ReconciliationObservation(
                        adapter="high_prio",
                        terminal=True,
                        status="crashed",
                        reason="oom_killed",
                        confidence="high",
                        detail="High priority resolved run_a.",
                        exit_code=137,
                        signal=9,
                        signal_name="SIGKILL",
                    ),
                    run_c: ReconciliationObservation(
                        adapter="high_prio",
                        terminal=False,
                        status="running",
                        reason="process_alive",
                        confidence="high",
                        detail="Still running.",
                    ),
                    # run_b intentionally omitted -> falls through to low_prio
                }
            ),
        )
        low = _StubAdapter(
            "low_prio",
            15,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    c.run_dir: ReconciliationObservation(
                        adapter="low_prio",
                        terminal=True,
                        status="crashed",
                        reason="process_missing",
                        confidence="medium",
                        detail="Low priority resolved fallback.",
                    )
                    for c in cands
                }
            ),
        )
        unused = _StubAdapter("unused_prio", 25, can_handle_fn=lambda _c: False)

        reg = AdapterRegistry()
        # Register out of order to verify deterministic (priority, name) sorting
        reg.register(unused)
        reg.register(low)
        reg.register(high)
        assert [a.name for a in reg.list_adapters()] == ["high_prio", "low_prio", "unused_prio"]

        summary = reconcile_runs([run_a, run_b, run_c], registry=reg, now_utc=1732800900.0)
        assert summary.inspected == 3
        assert summary.reconciled == 2
        assert summary.still_running == 1
        assert summary.unresolved == 0
        # unused_prio had no handled candidates and must not appear in adapters_used
        assert summary.adapters_used == ("high_prio", "low_prio")
        assert low.batch_calls == [[run_b]]
        assert unused.batch_calls == []

        assert load_reconciliation(run_a)["adapter"] == "high_prio"  # type: ignore[index]
        assert load_reconciliation(run_b)["adapter"] == "low_prio"  # type: ignore[index]
        assert not (run_c / RECONCILIATION_FILENAME).exists()

    def test_already_reconciled_finalized_and_empty_dirs_make_zero_adapter_calls(
        self, tmp_path: Path
    ) -> None:
        # 1. Already reconciled
        run_done_sidecar = tmp_path / "run-sidecar"
        run_done_sidecar.mkdir()
        rec = build_reconciliation_record(
            ReconciliationCandidate(run_dir=run_done_sidecar, run_id="s1"),
            ReconciliationObservation(
                adapter="local",
                terminal=True,
                status="crashed",
                reason="host_rebooted",
                confidence="high",
                detail="Rebooted.",
            ),
            reconciled_at_utc=1732800000.0,
        )
        write_reconciliation(run_done_sidecar, rec)

        # 2. Finalized via manifest["status"]["outcome"]
        run_fin_status = tmp_path / "run-fin-status"
        _write_json(
            run_fin_status / "manifest.json",
            {"run": {"run_id": "f1"}, "status": {"outcome": "completed"}},
        )

        # 3. Finalized via legacy manifest["run"]["outcome"]
        run_fin_legacy = tmp_path / "run-fin-legacy"
        _write_json(
            run_fin_legacy / "manifest.json",
            {"run": {"run_id": "f2", "outcome": "failed"}},
        )

        # 4. Empty directory (neither lock nor manifest)
        run_empty = tmp_path / "run-empty"
        run_empty.mkdir()

        adapter = _StubAdapter("watcher", 10)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs(
            [run_done_sidecar, run_fin_status, run_fin_legacy, run_empty],
            registry=reg,
        )
        assert summary.inspected == 4
        assert summary.already_reconciled == 1
        assert summary.skipped_finalized == 2
        assert summary.unresolved == 1
        assert summary.reconciled == 0
        assert summary.errors == 0
        assert summary.adapters_used == ()
        assert adapter.can_handle_calls == []
        assert adapter.batch_calls == []

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlinks")
    def test_engine_handles_symlinked_run_dir_dangling_and_malformed_sidecars(
        self, tmp_path: Path
    ) -> None:
        real_run = tmp_path / "real"
        _write_json(real_run / ".pubrun.lock", {"run_id": "r-real", "pid": 100})
        sym_run = tmp_path / "sym-run"
        sym_run.symlink_to(real_run)

        run_dangling = tmp_path / "run-dangling"
        run_dangling.mkdir()
        (run_dangling / RECONCILIATION_FILENAME).symlink_to(tmp_path / "missing.json")

        run_malformed = tmp_path / "run-malformed"
        run_malformed.mkdir()
        malformed_path = run_malformed / RECONCILIATION_FILENAME
        malformed_path.write_text("{corrupt", encoding="utf-8")

        adapter = _StubAdapter("noop", 10)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([sym_run, run_dangling, run_malformed], registry=reg)
        assert summary.inspected == 3
        assert summary.errors == 3
        assert len(summary.warnings) == 3
        assert adapter.batch_calls == []
        assert malformed_path.read_text(encoding="utf-8") == "{corrupt"
        assert not (tmp_path / "missing.json").exists()

    def test_engine_handles_concurrent_file_exists_race_valid_and_invalid(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_valid_race = tmp_path / "race-valid"
        _write_json(run_valid_race / ".pubrun.lock", {"run_id": "rv", "pid": 11})

        run_bad_race = tmp_path / "race-bad"
        _write_json(run_bad_race / ".pubrun.lock", {"run_id": "rb", "pid": 12})

        raced_record = build_reconciliation_record(
            ReconciliationCandidate(run_dir=run_valid_race, run_id="rv"),
            ReconciliationObservation(
                adapter="peer",
                terminal=True,
                status="crashed",
                reason="host_rebooted",
                confidence="high",
                detail="Written by peer reconciler.",
            ),
            reconciled_at_utc=1732800050.0,
        )

        def _raced_write(run_dir: Path, record: Dict[str, Any]) -> Path:
            if run_dir == run_valid_race:
                _write_json(run_dir / RECONCILIATION_FILENAME, raced_record)
            else:
                (run_dir / RECONCILIATION_FILENAME).write_text("not-json", encoding="utf-8")
            raise FileExistsError("raced")

        import pubrun.reconcile.engine as engine_mod

        monkeypatch.setattr(engine_mod, "write_reconciliation", _raced_write)

        adapter = _StubAdapter(
            "racer",
            10,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    c.run_dir: ReconciliationObservation(
                        adapter="racer",
                        terminal=True,
                        status="crashed",
                        reason="process_missing",
                        confidence="high",
                        detail="Attempted write.",
                    )
                    for c in cands
                }
            ),
        )
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([run_valid_race, run_bad_race], registry=reg)
        assert summary.already_reconciled == 1
        assert summary.errors == 1
        assert summary.reconciled == 0
        assert summary.outcomes[0].action == "already_reconciled"
        assert summary.outcomes[0].adapter == "peer"
        assert summary.outcomes[1].action == "error"
        assert (run_bad_race / RECONCILIATION_FILENAME).read_text(encoding="utf-8") == "not-json"

    def test_engine_isolates_adapter_exceptions_without_aborting(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-exc"
        _write_json(run_dir / ".pubrun.lock", {"run_id": "re1", "pid": 42})

        def _boom_handle(_cand: ReconciliationCandidate) -> bool:
            raise RuntimeError("can_handle boom")

        def _boom_batch(_cands: Sequence[ReconciliationCandidate]) -> AdapterBatchResult:
            raise RuntimeError("reconcile_batch boom")

        bad_handle = _StubAdapter("bad_handle", 1, can_handle_fn=_boom_handle)
        bad_batch = _StubAdapter("bad_batch", 5, batch_fn=_boom_batch)
        bad_obs = _StubAdapter(
            "bad_obs",
            10,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    None: "not-an-observation",  # type: ignore[dict-item]
                    cands[0].run_dir: {"not": "an observation"},  # type: ignore[dict-item]
                }
            ),
        )
        good = _StubAdapter(
            "good_fallback",
            20,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    c.run_dir: ReconciliationObservation(
                        adapter="good_fallback",
                        terminal=True,
                        status="crashed",
                        reason="process_missing",
                        confidence="high",
                        detail="Recovered after earlier adapter failed.",
                    )
                    for c in cands
                }
            ),
        )
        reg = AdapterRegistry()
        reg.register(bad_handle)
        reg.register(bad_batch)
        reg.register(bad_obs)
        reg.register(good)

        summary = reconcile_runs([run_dir], registry=reg, now_utc=1732800300.0)
        assert summary.reconciled == 1
        assert summary.errors == 0
        assert summary.adapters_used == ("bad_batch", "bad_obs", "good_fallback")
        assert any("can_handle boom" in w for w in summary.warnings)
        assert any("reconcile_batch boom" in w for w in summary.warnings)
        assert any("non-path observation key" in w for w in summary.warnings)
        assert any("non-observation value" in w for w in summary.warnings)
        assert load_reconciliation(run_dir)["adapter"] == "good_fallback"  # type: ignore[index]

    def test_candidate_from_run_dir_extracts_lock_manifest_and_legacy_slurm(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-legacy-slurm"
        _write_json(
            run_dir / "manifest.json",
            {
                "run": {"run_id": "sl1"},
                "status": {"outcome": "running"},
                "timing": {"started_at_utc": 1732800000.5},
                "invocation": {"script": {"basename": "train.py"}},
                "process": {"pid": 54321},
                "host": {"hostname": {"representation": "plain", "value": "compute01"}},
                "environment": {
                    "variables": [
                        {"name": "SLURM_JOB_ID", "value": {"representation": "plain", "value": "55501"}},
                        {"name": "SLURM_ARRAY_JOB_ID", "value": {"representation": "plain", "value": "55500"}},
                        {"name": "SLURM_ARRAY_TASK_ID", "value": {"representation": "plain", "value": "3"}},
                    ]
                },
            },
        )
        _write_json(
            run_dir / ".pubrun.lock",
            {
                "run_id": "sl1",
                "pid": 54321,
                "boot_id": "11111111-2222-3333-4444-555555555555",
                "cgroup_version": 2,
                "cgroup_path": "/slurm/uid_1000/job_55501",
                "cgroup_oom_kill_start": 0,
                "cgroup_oom_group_kill_start": 0,
            },
        )
        cand = candidate_from_run_dir(run_dir)
        assert cand is not None
        assert cand.run_id == "sl1"
        assert cand.pid == 54321
        assert cand.hostname == "compute01"
        assert cand.raw_script == "train.py"
        assert cand.boot_id == "11111111-2222-3333-4444-555555555555"
        assert cand.cgroup_version == 2
        assert cand.cgroup_path == "/slurm/uid_1000/job_55501"
        assert cand.cgroup_oom_kill_start == 0
        assert cand.cgroup_oom_group_kill_start == 0
        assert cand.scheduler == {
            "kind": "slurm",
            "job_id": "55501",
            "array_job_id": "55500",
            "array_task_id": "3",
        }

    @pytest.mark.parametrize(
        ("case_id", "env_vars", "manifest_scheduler", "lock_scheduler", "expected_scheduler"),
        [
            (
                "dict_form_plain_and_wrapped",
                {
                    "SLURM_JOB_ID": "777",
                    "SLURM_JOB_PARTITION": {"representation": "plain", "value": "gpu"},
                    "HOME": "/x",
                },
                None,
                None,
                {"job_id": "777", "partition": "gpu", "kind": "slurm"},
            ),
            (
                "dict_form_array_job_id_stripped",
                {"SLURM_ARRAY_JOB_ID": " 55 "},
                None,
                None,
                {"array_job_id": "55", "kind": "slurm"},
            ),
            (
                "list_form_non_dict_redacted_and_name_only",
                [
                    "junk",
                    {"name": "SLURM_JOB_ID", "value": {"representation": "redacted"}},
                    {"name": "SLURM_JOB_NAME", "value": "train"},
                ],
                None,
                None,
                None,
            ),
            (
                "list_form_whitespace_job_id",
                [{"name": "SLURM_JOB_ID", "value": "   "}],
                None,
                None,
                None,
            ),
            (
                "variables_as_string",
                "SLURM_JOB_ID=777",
                None,
                None,
                None,
            ),
            (
                "manifest_scheduler_precedence_over_env",
                {"SLURM_JOB_ID": "2"},
                {"kind": "slurm", "job_id": "1"},
                None,
                {"kind": "slurm", "job_id": "1"},
            ),
            (
                "lock_scheduler_precedence_over_env",
                {"SLURM_JOB_ID": "2"},
                None,
                {"kind": "slurm", "job_id": "9"},
                {"kind": "slurm", "job_id": "9"},
            ),
        ],
        ids=[
            "dict_form_plain_and_wrapped",
            "dict_form_array_job_id_stripped",
            "list_form_non_dict_redacted_and_name_only",
            "list_form_whitespace_job_id",
            "variables_as_string",
            "manifest_scheduler_precedence_over_env",
            "lock_scheduler_precedence_over_env",
        ],
    )
    def test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence(
        self,
        tmp_path: Path,
        case_id: str,
        env_vars: Any,
        manifest_scheduler: Optional[Dict[str, Any]],
        lock_scheduler: Optional[Dict[str, Any]],
        expected_scheduler: Optional[Dict[str, Any]],
    ) -> None:
        run_dir = tmp_path / f"run-{case_id}"
        manifest_doc: Dict[str, Any] = {
            "run": {"run_id": f"rid-{case_id}"},
            "status": {"outcome": "running"},
            "environment": {"variables": env_vars},
        }
        if manifest_scheduler is not None:
            manifest_doc["scheduler"] = manifest_scheduler
        _write_json(run_dir / "manifest.json", manifest_doc)

        if lock_scheduler is not None:
            _write_json(
                run_dir / ".pubrun.lock",
                {
                    "run_id": f"rid-{case_id}",
                    "pid": 12345,
                    "scheduler": lock_scheduler,
                },
            )

        cand = candidate_from_run_dir(run_dir)
        assert cand is not None
        assert cand.scheduler == expected_scheduler

    def test_registry_validation_replace_unregister_and_entry_points(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        reg = AdapterRegistry()
        a1 = _StubAdapter("alpha", 10)
        a2 = _StubAdapter("alpha", 5)
        assert isinstance(a1, ReconciliationAdapter)

        reg.register(a1)
        assert reg.get("alpha") is a1
        with pytest.raises(ValueError):
            reg.register(a2, replace=False)
        reg.register(a2, replace=True)
        assert reg.get("alpha") is a2
        assert reg.unregister("alpha") is True
        assert reg.unregister("alpha") is False
        assert reg.get("alpha") is None

        with pytest.raises(ValueError):
            reg.register(_StubAdapter("INVALID_NAME", 10))
        with pytest.raises(ValueError):
            reg.register(_StubAdapter("local\n", 10))
        with pytest.raises(ValueError):
            reg.register(_StubAdapter("valid", True))  # type: ignore[arg-type]

        class _PluginAdapter:
            name = "plugin_one"
            priority = 30

            def can_handle(self, candidate: ReconciliationCandidate) -> bool:
                return False

            def reconcile_batch(
                self, candidates: Sequence[ReconciliationCandidate]
            ) -> AdapterBatchResult:
                return AdapterBatchResult()

        class _FakeEP:
            def __init__(self, name: str, loader: Callable[[], Any]) -> None:
                self.name = name
                self._loader = loader

            def load(self) -> Any:
                return self._loader()

        class _FakeEntryPoints:
            def select(self, *, group: str) -> List[_FakeEP]:
                if group != ADAPTER_ENTRY_POINT_GROUP:
                    return []
                return [
                    _FakeEP("good_ep", lambda: _PluginAdapter),
                    _FakeEP("broken_ep", lambda: (_ for _ in ()).throw(ImportError("missing plugin dep"))),
                    _FakeEP("bad_obj_ep", lambda: object()),
                ]

        monkeypatch.setattr(importlib.metadata, "entry_points", lambda: _FakeEntryPoints())
        ep_warnings = reg.load_entry_points()
        assert reg.get("plugin_one") is not None
        assert len(ep_warnings) == 2
        assert any("broken_ep" in w for w in ep_warnings)
        assert any("bad_obj_ep" in w for w in ep_warnings)

    def test_stale_lock_with_finalized_manifest_skips_reconciliation(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-stale-lock"
        _write_json(run_dir / ".pubrun.lock", {"run_id": "st1", "pid": 4242})
        _write_json(
            run_dir / "manifest.json",
            {"run": {"run_id": "st1"}, "status": {"outcome": "completed"}},
        )
        adapter = _StubAdapter(
            "stub",
            10,
            batch_fn=lambda cands: AdapterBatchResult(
                observations={
                    c.run_dir: ReconciliationObservation(
                        adapter="stub",
                        terminal=True,
                        status="crashed",
                        reason="process_missing",
                        confidence="high",
                        detail="Dead process.",
                    )
                    for c in cands
                }
            ),
        )
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([run_dir], registry=reg, now_utc=1732800500.0)
        assert summary.skipped_finalized == 1
        assert summary.reconciled == 0
        assert summary.outcomes[0].action == "skipped_finalized"
        assert summary.outcomes[0].status == "completed"
        assert adapter.batch_calls == []
        assert not (run_dir / RECONCILIATION_FILENAME).exists()

    def test_in_band_finalization_during_adapter_work_skips_sidecar_write(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-race-finalize"
        _write_json(run_dir / ".pubrun.lock", {"run_id": "rf1", "pid": 4343})
        manifest_path = _write_json(
            run_dir / "manifest.json",
            {"run": {"run_id": "rf1"}, "status": {"outcome": "running"}},
        )
        written_bytes: List[bytes] = []

        def _finalize_and_report_crashed(
            cands: Sequence[ReconciliationCandidate],
        ) -> AdapterBatchResult:
            _write_json(
                manifest_path,
                {"run": {"run_id": "rf1"}, "status": {"outcome": "completed"}},
            )
            written_bytes.append(manifest_path.read_bytes())
            return AdapterBatchResult(
                observations={
                    c.run_dir: ReconciliationObservation(
                        adapter="stub",
                        terminal=True,
                        status="crashed",
                        reason="process_missing",
                        confidence="high",
                        detail="Process gone after finalizing.",
                    )
                    for c in cands
                }
            )

        adapter = _StubAdapter("stub", 10, batch_fn=_finalize_and_report_crashed)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([run_dir], registry=reg, now_utc=1732800500.0)
        assert summary.reconciled == 0
        assert summary.skipped_finalized == 1
        assert summary.outcomes[0].action == "skipped_finalized"
        assert summary.outcomes[0].status == "completed"
        assert not (run_dir / RECONCILIATION_FILENAME).exists()
        assert len(written_bytes) == 1
        assert manifest_path.read_bytes() == written_bytes[0]

    def test_unserializable_evidence_type_error_is_isolated_per_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_a = tmp_path / "a"
        run_bad = tmp_path / "bad"
        run_c = tmp_path / "c"
        for rd, rid in ((run_a, "ra"), (run_bad, "rbad"), (run_c, "rc")):
            _write_json(rd / ".pubrun.lock", {"run_id": rid, "pid": 1001})

        import pubrun.reconcile.engine as engine_mod

        real_build = engine_mod.build_reconciliation_record
        real_write = engine_mod.write_reconciliation

        def _inject_build_type_error(
            candidate: ReconciliationCandidate,
            observation: ReconciliationObservation,
            *,
            reconciled_at_utc: Optional[float] = None,
        ) -> Dict[str, Any]:
            if candidate.run_dir == run_bad:
                raise TypeError("injected build TypeError")
            return real_build(
                candidate, observation, reconciled_at_utc=reconciled_at_utc
            )

        def _inject_write_type_error(
            run_dir: Path, record: Dict[str, Any]
        ) -> Path:
            if run_dir == run_c:
                raise TypeError("injected write TypeError")
            return real_write(run_dir, record)

        monkeypatch.setattr(
            engine_mod, "build_reconciliation_record", _inject_build_type_error
        )
        monkeypatch.setattr(
            engine_mod, "write_reconciliation", _inject_write_type_error
        )

        def _batch(cands: Sequence[ReconciliationCandidate]) -> AdapterBatchResult:
            obs: Dict[Path, ReconciliationObservation] = {}
            for cand in cands:
                obs[cand.run_dir] = ReconciliationObservation(
                    adapter="stub",
                    terminal=True,
                    status="crashed",
                    reason="process_missing",
                    confidence="high",
                    detail="Dead.",
                    evidence={},
                )
            return AdapterBatchResult(observations=obs)

        adapter = _StubAdapter("stub", 10, batch_fn=_batch)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([run_a, run_bad, run_c], registry=reg, now_utc=1732800500.0)
        assert summary.reconciled == 1
        assert summary.errors == 2
        assert summary.outcomes[0].action == "reconciled"
        assert load_reconciliation(run_a) is not None
        assert summary.outcomes[1].action == "error"
        assert summary.outcomes[1].detail is not None
        assert "Failed to write" in summary.outcomes[1].detail
        assert summary.outcomes[2].action == "error"
        assert summary.outcomes[2].detail is not None
        assert "Failed to write" in summary.outcomes[2].detail
        assert any(str(run_bad) in w for w in summary.warnings)
        assert any(str(run_c) in w for w in summary.warnings)
        assert sorted(p.name for p in run_bad.iterdir()) == [".pubrun.lock"]
        assert sorted(p.name for p in run_c.iterdir()) == [".pubrun.lock"]

    def test_candidate_from_run_dir_extracts_exec_executable_basename(
        self, tmp_path: Path
    ) -> None:
        run_exec = tmp_path / "run-exec"
        _write_json(
            run_exec / "manifest.json",
            {
                "run": {"run_id": "ex1"},
                "status": {"outcome": "running"},
                "invocation": {
                    "argv": ["/usr/bin/env", "python3", "x.py"],
                    "script": {},
                    "executable": {"basename": "env"},
                },
            },
        )
        cand_exec = candidate_from_run_dir(run_exec)
        assert cand_exec is not None
        assert cand_exec.raw_script == "env"

        run_lock_precedence = tmp_path / "run-exec-lock"
        _write_json(
            run_lock_precedence / "manifest.json",
            {
                "run": {"run_id": "ex2"},
                "status": {"outcome": "running"},
                "invocation": {
                    "argv": ["/usr/bin/env", "python3", "x.py"],
                    "script": {},
                    "executable": {"basename": "env"},
                },
            },
        )
        _write_json(
            run_lock_precedence / ".pubrun.lock",
            {"run_id": "ex2", "pid": 123, "script": "train.py"},
        )
        cand_lock = candidate_from_run_dir(run_lock_precedence)
        assert cand_lock is not None
        assert cand_lock.raw_script == "train.py"

        run_blank_exec = tmp_path / "run-exec-blank"
        _write_json(
            run_blank_exec / "manifest.json",
            {
                "run": {"run_id": "ex3"},
                "status": {"outcome": "running"},
                "invocation": {
                    "argv": ["/usr/bin/env", "python3", "x.py"],
                    "script": {},
                    "executable": {"basename": "  "},
                },
            },
        )
        cand_blank = candidate_from_run_dir(run_blank_exec)
        assert cand_blank is not None
        assert cand_blank.raw_script == "/usr/bin/env"

    def test_engine_refuses_sidecar_missing_adapter_without_calling_adapters(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-missing-adapter-sidecar"
        _write_json(run_dir / ".pubrun.lock", {"run_id": "ma1", "pid": 777})
        rec = build_reconciliation_record(
            ReconciliationCandidate(run_dir=run_dir, run_id="ma1"),
            ReconciliationObservation(
                adapter="local",
                terminal=True,
                status="crashed",
                reason="process_missing",
                confidence="high",
                detail="Dead.",
            ),
            reconciled_at_utc=1732800100.0,
        )
        rec.pop("adapter")
        sidecar_path = _write_json(run_dir / RECONCILIATION_FILENAME, rec)
        original_bytes = sidecar_path.read_bytes()

        adapter = _StubAdapter("stub", 10)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([run_dir], registry=reg)
        assert summary.errors == 1
        assert summary.already_reconciled == 0
        assert summary.outcomes[0].action == "error"
        assert summary.outcomes[0].detail is not None
        assert "malformed or invalid" in summary.outcomes[0].detail
        assert sidecar_path.read_bytes() == original_bytes
        assert adapter.can_handle_calls == []
        assert adapter.batch_calls == []

    def test_engine_refuses_sidecar_with_invalid_confidence_without_overwriting(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "run-bad-confidence"
        _write_json(run_dir / ".pubrun.lock", {"run_id": "bc1", "pid": 778})
        rec = build_reconciliation_record(
            ReconciliationCandidate(run_dir=run_dir, run_id="bc1"),
            ReconciliationObservation(
                adapter="local",
                terminal=True,
                status="crashed",
                reason="process_missing",
                confidence="high",
                detail="Dead.",
            ),
            reconciled_at_utc=1732800100.0,
        )
        rec["confidence"] = "certain"
        sidecar_path = _write_json(run_dir / RECONCILIATION_FILENAME, rec)
        original_bytes = sidecar_path.read_bytes()

        adapter = _StubAdapter("stub", 10)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([run_dir], registry=reg)
        assert summary.errors == 1
        assert summary.outcomes[0].action == "error"
        assert sidecar_path.read_bytes() == original_bytes
        assert adapter.can_handle_calls == []
        assert adapter.batch_calls == []


# ---------------------------------------------------------------------------
# 4. Startup .pubrun.lock Linux identity capture
# ---------------------------------------------------------------------------


class TestLinuxLockIdentityCapture:
    def test_cgroup_v2_and_boot_id_capture_with_leading_slash(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        cg_v2 = tmp_path / "sys_cgroup"
        cg_v1 = tmp_path / "sys_cgroup_mem"

        boot_file = proc_root / "sys" / "kernel" / "random" / "boot_id"
        boot_file.parent.mkdir(parents=True)
        boot_file.write_text("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee\n", encoding="utf-8")

        cg_file = proc_root / "self" / "cgroup"
        cg_file.parent.mkdir(parents=True)
        cg_file.write_text("0::/user.slice/job_42\n", encoding="utf-8")

        events = cg_v2 / "user.slice" / "job_42" / "memory.events"
        events.parent.mkdir(parents=True)
        events.write_text(
            "low 0\nhigh 0\nmax 12\noom 2\noom_kill 1\noom_group_kill 3\n",
            encoding="utf-8",
        )

        ident = _read_linux_lock_identity(
            proc_root=proc_root,
            cgroup_v2_root=cg_v2,
            cgroup_v1_memory_root=cg_v1,
            platform_name="linux",
        )
        assert ident == {
            "boot_id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
            "cgroup_version": 2,
            "cgroup_path": "/user.slice/job_42",
            "cgroup_oom_kill_start": 1,
            "cgroup_oom_group_kill_start": 3,
        }

    def test_cgroup_v1_and_hybrid_v1_v2_fallback(self, tmp_path: Path) -> None:
        proc_root = tmp_path / "proc"
        cg_v2 = tmp_path / "sys_cgroup_v2"
        cg_v1 = tmp_path / "sys_cgroup_v1_mem"

        (proc_root / "self").mkdir(parents=True)
        # Hybrid host: unified 0:: line exists without memory.events, v1 memory has oom_control
        (proc_root / "self" / "cgroup").write_text(
            "4:memory:/slurm/job_99\n0::/init.scope\n",
            encoding="utf-8",
        )
        (cg_v2 / "init.scope").mkdir(parents=True)  # no memory.events here

        oom_ctrl = cg_v1 / "slurm" / "job_99" / "memory.oom_control"
        oom_ctrl.parent.mkdir(parents=True)
        oom_ctrl.write_text(
            "oom_kill_disable 1\nunder_oom 0\noom_kill 4\n",
            encoding="utf-8",
        )

        ident = _read_linux_lock_identity(
            proc_root=proc_root,
            cgroup_v2_root=cg_v2,
            cgroup_v1_memory_root=cg_v1,
            platform_name="linux",
        )
        assert ident == {
            "cgroup_version": 1,
            "cgroup_path": "/slurm/job_99",
            "cgroup_oom_kill_start": 4,
        }

    def test_cgroup_v2_without_readable_counters_still_records_path(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        (proc_root / "self").mkdir(parents=True)
        (proc_root / "self" / "cgroup").write_text("0::/user.slice/session-1\n", encoding="utf-8")

        ident = _read_linux_lock_identity(
            proc_root=proc_root,
            cgroup_v2_root=tmp_path / "missing_v2",
            cgroup_v1_memory_root=tmp_path / "missing_v1",
            platform_name="linux",
        )
        assert ident == {
            "cgroup_version": 2,
            "cgroup_path": "/user.slice/session-1",
        }

    def test_mountinfo_fallback_for_non_default_cgroup2_mount(
        self, tmp_path: Path
    ) -> None:
        proc_root = tmp_path / "proc"
        alt_mount = tmp_path / "custom_cg2"
        (proc_root / "self").mkdir(parents=True)
        (proc_root / "self" / "cgroup").write_text("0::/work\n", encoding="utf-8")
        (proc_root / "self" / "mountinfo").write_text(
            f"35 28 0:29 / {alt_mount} rw,nosuid shared:1 - cgroup2 cgroup2 rw\n",
            encoding="utf-8",
        )
        events = alt_mount / "work" / "memory.events"
        events.parent.mkdir(parents=True)
        events.write_text("oom_kill 2\noom_group_kill 0\n", encoding="utf-8")

        ident = _read_linux_lock_identity(
            proc_root=proc_root,
            cgroup_v2_root=tmp_path / "absent_default",
            cgroup_v1_memory_root=tmp_path / "absent_v1",
            platform_name="linux",
        )
        assert ident["cgroup_version"] == 2
        assert ident["cgroup_path"] == "/work"
        assert ident["cgroup_oom_kill_start"] == 2
        assert ident["cgroup_oom_group_kill_start"] == 0

    def test_path_traversal_and_nul_bytes_are_rejected(self, tmp_path: Path) -> None:
        proc_root = tmp_path / "proc"
        cg_v2 = tmp_path / "sys_cgroup"
        cg_v2.mkdir()
        # Plant a decoy memory.events outside cg_v2 that traversal would reach
        (tmp_path / "memory.events").write_text("oom_kill 99\n", encoding="utf-8")

        (proc_root / "self").mkdir(parents=True)
        for bad_line in ("0::/../../tmp\n", "0::/..\n", "0::/bad\x00path\n"):
            (proc_root / "self" / "cgroup").write_text(bad_line, encoding="utf-8")
            ident = _read_linux_lock_identity(
                proc_root=proc_root,
                cgroup_v2_root=cg_v2,
                cgroup_v1_memory_root=tmp_path / "v1",
                platform_name="linux",
            )
            assert "cgroup_version" not in ident
            assert "cgroup_path" not in ident
            assert "cgroup_oom_kill_start" not in ident

    @pytest.mark.parametrize("plat", ["darwin", "win32"])
    def test_non_linux_platforms_return_empty_dict(
        self, tmp_path: Path, plat: str
    ) -> None:
        assert _read_linux_lock_identity(
            proc_root=tmp_path,
            cgroup_v2_root=tmp_path,
            cgroup_v1_memory_root=tmp_path,
            platform_name=plat,
        ) == {}

    def test_run_lock_captures_linux_identity_and_never_writes_to_manifest(
        self, tmp_path: Path
    ) -> None:
        run = Run(overrides={"core": {"output_dir": str(tmp_path / "runs")}})
        lock_path = run.run_dir / Run.LOCK_FILENAME
        assert lock_path.exists()
        lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
        if sys.platform == "linux" and Path("/proc/sys/kernel/random/boot_id").is_file():
            assert isinstance(lock_data.get("boot_id"), str) and lock_data["boot_id"]
        run.stop()

        manifest_path = run.run_dir / "manifest.json"
        assert manifest_path.exists()
        manifest_text = manifest_path.read_text(encoding="utf-8")
        manifest = json.loads(manifest_text)
        for forbidden_key in (
            "boot_id",
            "cgroup_version",
            "cgroup_path",
            "cgroup_oom_kill_start",
            "cgroup_oom_group_kill_start",
        ):
            assert forbidden_key not in manifest
            assert f'"{forbidden_key}"' not in manifest_text


# ---------------------------------------------------------------------------
# 5. Bare `import pubrun` host-path isolation and package exports
# ---------------------------------------------------------------------------


class TestHostPathImportIsolation:
    def test_bare_import_pubrun_never_imports_pubrun_reconcile(
        self, tmp_path: Path
    ) -> None:
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
        src_dir = str(Path(__file__).resolve().parents[1] / "src")
        existing_pythonpath = clean_env.get("PYTHONPATH", "")
        clean_env["PYTHONPATH"] = (
            f"{src_dir}{os.pathsep}{existing_pythonpath}"
            if existing_pythonpath
            else src_dir
        )
        code = (
            "import sys\n"
            "import pubrun\n"
            "assert 'pubrun.reconcile' not in sys.modules, "
            "'pubrun.reconcile loaded on bare import pubrun'\n"
            "pubrun.stop()\n"
            "assert 'pubrun.reconcile' not in sys.modules, "
            "'pubrun.reconcile loaded on pubrun.stop()'\n"
            "print('OK')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "OK" in proc.stdout

    def test_register_adapter_holds_default_registry_lock(
        self, tmp_path: Path
    ) -> None:
        clean_env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
        src_dir = str(Path(__file__).resolve().parents[1] / "src")
        existing_pythonpath = clean_env.get("PYTHONPATH", "")
        clean_env["PYTHONPATH"] = (
            f"{src_dir}{os.pathsep}{existing_pythonpath}"
            if existing_pythonpath
            else src_dir
        )
        code = (
            "import threading\n"
            "import pubrun.reconcile.base as base\n"
            "from pubrun.reconcile.base import AdapterBatchResult, get_default_registry, register_adapter\n"
            "class _CustomSlurm:\n"
            "    name = 'slurm'\n"
            "    priority = 1\n"
            "    def can_handle(self, candidate):\n"
            "        return False\n"
            "    def reconcile_batch(self, candidates):\n"
            "        return AdapterBatchResult()\n"
            "custom_slurm = _CustomSlurm()\n"
            "orig_get = base._DEFAULT_REGISTRY.get\n"
            "triggered = [False]\n"
            "thread_errors = []\n"
            "worker_holder = []\n"
            "def _worker():\n"
            "    try:\n"
            "        register_adapter(custom_slurm, replace=True)\n"
            "    except BaseException as exc:\n"
            "        thread_errors.append(exc)\n"
            "def _wrapped_get(name):\n"
            "    res = orig_get(name)\n"
            "    if name == 'slurm' and not triggered[0]:\n"
            "        triggered[0] = True\n"
            "        t = threading.Thread(target=_worker)\n"
            "        worker_holder.append(t)\n"
            "        t.start()\n"
            "        t.join(0.5)\n"
            "    return res\n"
            "base._DEFAULT_REGISTRY.get = _wrapped_get\n"
            "reg = get_default_registry(include_entry_points=False)\n"
            "assert len(worker_holder) == 1\n"
            "worker_holder[0].join(5.0)\n"
            "assert not worker_holder[0].is_alive(), 'worker thread did not finish'\n"
            "assert not thread_errors, f'worker raised: {thread_errors!r}'\n"
            "assert reg.get('slurm') is custom_slurm\n"
            "print('OK')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        assert "OK" in proc.stdout

    def test_reconcile_subpackage_exports_expected_public_api(self) -> None:
        expected = {
            "AdapterBatchResult",
            "AdapterRegistry",
            "ReconciliationAdapter",
            "ReconciliationCandidate",
            "ReconciliationObservation",
            "ReconciliationSummary",
            "ReconciliationWriteError",
            "RunReconciliationOutcome",
            "build_reconciliation_record",
            "candidate_from_run_dir",
            "get_default_registry",
            "load_reconciliation",
            "reconcile_runs",
            "register_adapter",
            "write_reconciliation",
        }
        assert expected.issubset(set(reconcile_pkg.__all__))


class TestWindowsCaseInsensitiveRunDirKeys:
    """Regression tests for Windows case-insensitive path keys in reconcile.engine."""

    def test_reconcile_runs_dedupes_case_variants_under_simulated_windows(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import ntpath

        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(os.path, "normcase", ntpath.normcase)

        first = tmp_path / "MissingRun_Alpha"
        second = tmp_path / "missingrun_alpha"
        summary = reconcile_runs([first, second], registry=AdapterRegistry())

        assert len(summary.outcomes) == 1
        assert summary.outcomes[0].run_dir == first
        assert summary.outcomes[0].action == "error"

    def test_lookup_observation_matches_case_variant_under_simulated_windows(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import ntpath
        from pubrun.reconcile.engine import _lookup_observation, _norm_nonresolving

        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(os.path, "normcase", ntpath.normcase)

        stored_dir = tmp_path / "Runs" / "Pubrun_CaseTest"
        candidate_dir = tmp_path / "runs" / "pubrun_casetest"
        obs = ReconciliationObservation(
            adapter="local",
            terminal=True,
            status="crashed",
            reason="process_missing",
            confidence="high",
            detail="observed under mixed case",
        )
        observations: Dict[Path, ReconciliationObservation] = {stored_dir: obs}
        norm_obs: Dict[str, ReconciliationObservation] = {
            _norm_nonresolving(stored_dir): obs
        }

        found = _lookup_observation(observations, candidate_dir, norm_obs)
        assert found is obs

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX case-sensitive path behavior")
    def test_reconcile_runs_keeps_case_variants_distinct_on_posix(
        self, tmp_path: Path
    ) -> None:
        first = tmp_path / "MissingRun_Alpha"
        second = tmp_path / "missingrun_alpha"
        summary = reconcile_runs([first, second], registry=AdapterRegistry())

        assert len(summary.outcomes) == 2
        assert [o.run_dir for o in summary.outcomes] == [first, second]

    @pytest.mark.skipif(sys.platform != "win32", reason="Native Windows normcase verification")
    def test_norm_nonresolving_native_windows_case_and_separators(self) -> None:
        from pubrun.reconcile.engine import _norm_nonresolving

        assert _norm_nonresolving(Path("C:/Runs/X")) == _norm_nonresolving(Path(r"c:\runs\x"))


class TestManifestPrefetchDeduplication:
    """Verify reconcile_runs avoids duplicate manifest.json reads without cross-run leakage."""

    def test_reconcile_runs_reads_unfinalized_manifest_once_and_isolates_subsequent_locked_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import pubrun.reconcile.engine as engine_mod

        # 1. Unfinalized lockless run with manifest.json
        lockless_dir = tmp_path / "pubrun-lockless-1"
        _write_json(
            lockless_dir / "manifest.json",
            {
                "run": {"run_id": "lockless-id-1"},
                "status": {"outcome": "running"},
                "process": {"pid": 41001},
                "host": {"hostname": "node-lockless"},
                "timing": {"started_at_utc": 1732800100.0},
                "invocation": {"script": {"basename": "train_lockless.py"}},
                "scheduler": {"kind": "slurm", "job_id": "77001"},
            },
        )

        # 2. Subsequent locked run with its own distinct manifest.json
        locked_dir = tmp_path / "pubrun-locked-2"
        _write_json(
            locked_dir / ".pubrun.lock",
            {
                "run_id": "locked-id-2",
                "pid": 42002,
                "started_at_utc": 1732800200.0,
            },
        )
        _write_json(
            locked_dir / "manifest.json",
            {
                "run": {"run_id": "locked-id-2"},
                "status": {"outcome": "running"},
                "host": {"hostname": "node-locked"},
                "invocation": {"script": {"basename": "eval_locked.py"}},
                "scheduler": {"kind": "slurm", "job_id": "88002"},
            },
        )

        # Expected reference candidates computed directly without prefetched manifest_data
        expected_lockless = candidate_from_run_dir(lockless_dir)
        expected_locked = candidate_from_run_dir(locked_dir)
        assert expected_lockless is not None
        assert expected_locked is not None

        # Count _read_json_dict_readonly calls during reconcile_runs
        read_paths: List[Path] = []
        orig_read = engine_mod._read_json_dict_readonly

        def counting_read(path: Path) -> Optional[Dict[str, Any]]:
            read_paths.append(Path(path))
            return orig_read(path)

        monkeypatch.setattr(engine_mod, "_read_json_dict_readonly", counting_read)

        captured_candidates: List[ReconciliationCandidate] = []

        def capture_batch(cands: Sequence[ReconciliationCandidate]) -> AdapterBatchResult:
            captured_candidates.extend(cands)
            return AdapterBatchResult(observations={})

        adapter = _StubAdapter("spy", 10, batch_fn=capture_batch)
        reg = AdapterRegistry()
        reg.register(adapter)

        summary = reconcile_runs([lockless_dir, locked_dir], registry=reg)
        assert summary.inspected == 2
        assert len(captured_candidates) == 2

        # Unfinalized lockless run's manifest.json was read exactly once
        lockless_manifest_reads = [
            p for p in read_paths if p == lockless_dir / "manifest.json"
        ]
        assert len(lockless_manifest_reads) == 1

        # Locked run's manifest.json was also read exactly once (no duplicate read)
        locked_manifest_reads = [
            p for p in read_paths if p == locked_dir / "manifest.json"
        ]
        assert len(locked_manifest_reads) == 1

        # Candidate field parity and no cross-run leakage
        cand_lockless, cand_locked = captured_candidates
        assert cand_lockless == expected_lockless
        assert cand_locked == expected_locked
        assert cand_locked.hostname == "node-locked"
        assert cand_locked.raw_script == "eval_locked.py"
        assert cand_locked.scheduler == {"kind": "slurm", "job_id": "88002"}

    def test_load_reconciliation_rejects_bad_schema_version_or_non_dict_evidence(
        self, tmp_path: Path
    ) -> None:
        base = {
            "schema_version": "1.0",
            "record_type": "pubrun-reconciliation",
            "run_id": "run-1",
            "reconciled_at_utc": 1700000000.0,
            "adapter": "local",
            "status": "crashed",
            "reason": "process_missing",
            "confidence": "high",
            "final": True,
            "detail": "pid gone",
            "evidence": {},
        }
        r1 = tmp_path / "bad-ver"
        r1.mkdir()
        _write_json(r1 / "reconciliation.json", {**base, "schema_version": "2.0"})
        assert load_reconciliation(r1) is None

        r2 = tmp_path / "bad-evidence"
        r2.mkdir()
        _write_json(r2 / "reconciliation.json", {**base, "evidence": ["not-a-dict"]})
        assert load_reconciliation(r2) is None

        r3 = tmp_path / "good"
        r3.mkdir()
        _write_json(r3 / "reconciliation.json", base)
        loaded = load_reconciliation(r3)
        assert loaded is not None and loaded["schema_version"] == "1.0"
