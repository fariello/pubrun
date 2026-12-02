"""Behavior tests for ``pubrun.core.register_metadata`` and ``pubrun.core.register_seed``.

Covers manifest serialization into ``extensions.metadata`` and
``determinism.registered_seeds``, merge and isolation semantics, seed-name
normalization and in-place replacement, no-RNG-mutation guarantee, schema
validation, argument validation with and without an active run, inactive-run
policy handling, thread safety, fork-lock reset, and Ghost Mode behavior.
"""

from collections.abc import Mapping
import json
import logging
from pathlib import Path
import random
import threading
import types

import pytest

import pubrun.config as config_module
from pubrun.core import get_current_run, register_metadata, register_seed, start, stop
import pubrun.tracker as tracker_mod

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


class _CustomMapping(Mapping):
    """Minimal non-dict Mapping used to verify Mapping acceptance."""

    def __init__(self, items):
        self._data = dict(items)

    def __getitem__(self, key):
        return self._data[key]

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)


def _run_and_load_manifest(tmp_path, work):
    """Execute ``work(run)`` inside a real ``start()``/``stop()`` cycle and return the manifest."""
    run = start(output_dir=str(tmp_path / "runs"), console={"capture_mode": "off"})
    try:
        work(run)
    finally:
        stop()
    manifest_path = Path(run.run_dir) / "manifest.json"
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def _patch_inactive_policy(monkeypatch, policy):
    """Override ``[events].on_inactive_annotate`` via ``resolve_config``."""
    original_resolve = config_module.resolve_config

    def _mock_resolve(overrides=None):
        cfg = original_resolve(overrides)
        cfg.setdefault("events", {})["on_inactive_annotate"] = policy
        return cfg

    monkeypatch.setattr(config_module, "resolve_config", _mock_resolve)


class TestMetadataRegistration:
    """Behavior of ``register_metadata()`` and ``extensions.metadata`` manifest output."""

    def test_metadata_merge_precedence_and_caller_isolation(self, tmp_path):
        nested = {"layers": [64, 128], "dropout": 0.1}
        first_payload = {"dataset": "v1", "nested": nested, "keep": True}

        def _work(_run):
            register_metadata(first_payload)
            # Mutate caller objects after registration; recorded manifest must not change.
            first_payload["dataset"] = "mutated"
            nested["layers"].append(256)

            register_metadata({"dataset": "v2", "extra": "ok"})
            register_metadata(_CustomMapping({"a": 1, "from_mapping": "yes"}), a=2, b=3)

        manifest = _run_and_load_manifest(tmp_path, _work)
        assert manifest["extensions"] == {
            "metadata": {
                "dataset": "v2",
                "nested": {"layers": [64, 128], "dropout": 0.1},
                "keep": True,
                "extra": "ok",
                "a": 2,
                "b": 3,
                "from_mapping": "yes",
            }
        }
        assert "determinism" not in manifest

    def test_empty_metadata_calls_leave_extensions_absent(self, tmp_path):
        def _work(_run):
            register_metadata()
            register_metadata({})
            register_metadata(None)

        manifest = _run_and_load_manifest(tmp_path, _work)
        assert "extensions" not in manifest
        assert "determinism" not in manifest


class TestSeedRegistration:
    """Behavior of ``register_seed()`` and ``determinism.registered_seeds`` manifest output."""

    def test_seed_registration_strip_in_place_replacement_and_no_rng_mutation(self, tmp_path):
        random.seed(12345)
        state_before = random.getstate()
        reference_rng = random.Random(12345)

        structured_seed = {"sub_seeds": [1, 2, 3]}

        def _work(_run):
            register_seed(42)
            register_seed(7, name="numpy")
            register_seed(8, name=" numpy ")
            register_seed(43)
            register_seed(999, name="rng_check")
            register_seed(structured_seed, name="structured")
            structured_seed["sub_seeds"].append(999)

        manifest = _run_and_load_manifest(tmp_path, _work)

        assert random.getstate() == state_before
        assert random.random() == reference_rng.random()

        assert manifest["determinism"] == {
            "registered_seeds": [
                {"name": "seed", "value": 43},
                {"name": "numpy", "value": 8},
                {"name": "rng_check", "value": 999},
                {"name": "structured", "value": {"sub_seeds": [1, 2, 3]}},
            ],
            "capture_state": {"status": "complete"},
        }
        assert "extensions" not in manifest

    def test_seed_order_and_canonical_sequence(self, tmp_path):
        def _work(_run):
            register_seed(42)
            register_seed(7, name="numpy")
            register_seed(8, name=" numpy ")
            register_seed(43)

        manifest = _run_and_load_manifest(tmp_path, _work)
        assert manifest["determinism"] == {
            "registered_seeds": [
                {"name": "seed", "value": 43},
                {"name": "numpy", "value": 8},
            ],
            "capture_state": {"status": "complete"},
        }


class TestManifestAbsenceAndSchema:
    """Absence when unused, defensive snapshotting, and JSON Schema conformance."""

    def test_unregistered_run_omits_extensions_and_determinism(self, tmp_path):
        manifest = _run_and_load_manifest(tmp_path, lambda _run: None)
        assert "extensions" not in manifest
        assert "determinism" not in manifest

    def test_populated_manifest_validates_against_schema(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))

        def _work(_run):
            register_metadata({"dataset": "v3", "tags": ["a", "b"]}, lr=0.01)
            register_seed(42)
            register_seed(7, name="numpy")

        manifest = _run_and_load_manifest(tmp_path, _work)
        assert manifest["extensions"]["metadata"] == {
            "dataset": "v3",
            "tags": ["a", "b"],
            "lr": 0.01,
        }
        assert manifest["determinism"] == {
            "registered_seeds": [
                {"name": "seed", "value": 42},
                {"name": "numpy", "value": 7},
            ],
            "capture_state": {"status": "complete"},
        }
        jsonschema.validate(manifest, schema)

    def test_to_manifest_dict_handles_missing_lock_and_non_dict_seed_entries(self, tmp_path):
        run = start(output_dir=str(tmp_path / "runs"), console={"capture_mode": "off"})
        try:
            run.user_metadata = {"k": "v"}
            run.registered_seeds = [{"name": "seed", "value": 1}, "ignored"]  # type: ignore[list-item]
            del run._user_records_lock
            manifest = run.to_manifest_dict()
            assert manifest["extensions"] == {"metadata": {"k": "v"}}
            assert manifest["determinism"] == {
                "registered_seeds": [{"name": "seed", "value": 1}],
                "capture_state": {"status": "complete"},
            }
        finally:
            run._user_records_lock = threading.Lock()
            stop()


class TestArgumentValidation:
    """Invalid arguments raise ``TypeError`` or ``ValueError`` with and without an active run."""

    @pytest.mark.parametrize("with_active_run", [False, True])
    def test_register_metadata_invalid_arguments(self, tmp_path, with_active_run):
        if with_active_run:
            start(output_dir=str(tmp_path / "runs"), console={"capture_mode": "off"})
        else:
            assert get_current_run() is None

        try:
            with pytest.raises(TypeError):
                register_metadata(["not", "a", "mapping"])  # type: ignore[arg-type]
            with pytest.raises(TypeError):
                register_metadata(123)  # type: ignore[arg-type]
            with pytest.raises(TypeError):
                register_metadata({1: "bad_key"})  # type: ignore[dict-item]
            with pytest.raises(ValueError):
                register_metadata({"": "empty"})
            with pytest.raises(ValueError):
                register_metadata({"   ": "blank"})
            with pytest.raises(ValueError):
                register_metadata(**{"": "empty_kwarg"})
            with pytest.raises(ValueError):
                register_metadata(**{"   ": "blank_kwarg"})
            with pytest.raises(ValueError):
                register_metadata(score=float("nan"))
            with pytest.raises(ValueError):
                register_metadata(score=float("inf"))
            with pytest.raises(ValueError):
                register_metadata(score=float("-inf"))
            with pytest.raises(ValueError):
                register_metadata(obj=object())
        finally:
            if with_active_run:
                stop()

    @pytest.mark.parametrize("with_active_run", [False, True])
    def test_register_seed_invalid_arguments(self, tmp_path, with_active_run):
        if with_active_run:
            start(output_dir=str(tmp_path / "runs"), console={"capture_mode": "off"})
        else:
            assert get_current_run() is None

        try:
            with pytest.raises(TypeError):
                register_seed(42, name=5)  # type: ignore[arg-type]
            with pytest.raises(ValueError):
                register_seed(42, name="")
            with pytest.raises(ValueError):
                register_seed(42, name="   ")
            with pytest.raises(ValueError):
                register_seed(None)
            with pytest.raises(ValueError):
                register_seed(float("nan"))
            with pytest.raises(ValueError):
                register_seed(float("inf"))
            with pytest.raises(ValueError):
                register_seed(float("-inf"))
            with pytest.raises(ValueError):
                register_seed(object())
        finally:
            if with_active_run:
                stop()


class TestInactivePolicyAndGhostMode:
    """Inactive-run policy handling (``ignore``, ``warn``, ``error``) and Ghost Mode safety."""

    def test_inactive_ignore_policy_is_silent(self, monkeypatch, caplog, capsys):
        _patch_inactive_policy(monkeypatch, "ignore")
        assert get_current_run() is None

        with caplog.at_level(logging.DEBUG, logger="pubrun"):
            assert register_metadata(dataset="v1") is None
            assert register_seed(42) is None

        assert caplog.records == []
        assert capsys.readouterr() == ("", "")

    def test_inactive_warn_policy_logs_function_names(self, monkeypatch, caplog):
        _patch_inactive_policy(monkeypatch, "warn")
        assert get_current_run() is None

        with caplog.at_level(logging.WARNING, logger="pubrun"):
            assert register_metadata(dataset="v1") is None
            assert register_seed(42) is None

        messages = [record.message for record in caplog.records]
        assert any("pubrun.register_metadata()" in msg for msg in messages)
        assert any("pubrun.register_seed()" in msg for msg in messages)

    def test_inactive_error_policy_raises_runtime_error(self, monkeypatch):
        _patch_inactive_policy(monkeypatch, "error")
        assert get_current_run() is None

        with pytest.raises(RuntimeError, match=r"pubrun\.register_metadata\(\)"):
            register_metadata(dataset="v1")
        with pytest.raises(RuntimeError, match=r"pubrun\.register_seed\(\)"):
            register_seed(42)

    def test_ghost_mode_follows_inactive_policy(self, tmp_path, monkeypatch, caplog):
        orig_mkdir = Path.mkdir

        def _fail_mkdir(self, *args, **kwargs):
            if "pubrun-" in str(self):
                raise PermissionError("read-only filesystem")
            return orig_mkdir(self, *args, **kwargs)

        tracker_mod._active_run = None
        with monkeypatch.context() as mp:
            mp.setattr(Path, "mkdir", _fail_mkdir)
            ghost_run = start(output_dir=str(tmp_path / "runs"), console={"capture_mode": "off"})

        try:
            assert ghost_run._outcome == "ghost"
            assert ghost_run.is_active is False
            assert ghost_run.user_metadata == {}
            assert ghost_run.registered_seeds == []
            assert hasattr(ghost_run, "_user_records_lock")

            _patch_inactive_policy(monkeypatch, "ignore")
            assert register_metadata(dataset="ghost") is None
            assert register_seed(7) is None

            _patch_inactive_policy(monkeypatch, "warn")
            with caplog.at_level(logging.WARNING, logger="pubrun"):
                assert register_metadata(dataset="ghost") is None
                assert register_seed(7) is None
            messages = [record.message for record in caplog.records]
            assert any("pubrun.register_metadata()" in msg for msg in messages)
            assert any("pubrun.register_seed()" in msg for msg in messages)

            _patch_inactive_policy(monkeypatch, "error")
            with pytest.raises(RuntimeError, match=r"pubrun\.register_metadata\(\)"):
                register_metadata(dataset="ghost")
            with pytest.raises(RuntimeError, match=r"pubrun\.register_seed\(\)"):
                register_seed(7)
        finally:
            ghost_run.stop()
            tracker_mod._active_run = None


class TestConcurrencyAndForkSafety:
    """Thread-safe registration and cross-platform ``_after_fork_in_child`` lock reset."""

    def test_concurrent_registration_from_eight_threads(self, tmp_path):
        num_threads = 8
        per_thread = 50
        barrier = threading.Barrier(num_threads)
        errors = []

        def _worker(tid):
            try:
                barrier.wait(timeout=5.0)
                for idx in range(per_thread):
                    register_metadata({f"t{tid}_k{idx}": tid * 1000 + idx})
                    register_seed(tid * 1000 + idx, name=f"t{tid}_s{idx}")
            except BaseException as exc:
                errors.append(exc)

        def _work(_run):
            threads = [threading.Thread(target=_worker, args=(tid,)) for tid in range(num_threads)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=15.0)
                assert not thread.is_alive()

        manifest = _run_and_load_manifest(tmp_path, _work)
        assert errors == []

        expected_total = num_threads * per_thread
        metadata = manifest["extensions"]["metadata"]
        seeds = manifest["determinism"]["registered_seeds"]
        assert len(metadata) == expected_total
        assert len(seeds) == expected_total

        seed_map = {entry["name"]: entry["value"] for entry in seeds}
        for tid in range(num_threads):
            for idx in range(per_thread):
                expected_val = tid * 1000 + idx
                assert metadata[f"t{tid}_k{idx}"] == expected_val
                assert seed_map[f"t{tid}_s{idx}"] == expected_val

    def test_after_fork_in_child_replaces_held_user_records_lock(self):
        old_lock = threading.Lock()
        assert old_lock.acquire(blocking=False)
        fake_run = types.SimpleNamespace(
            _user_records_lock=old_lock,
            _data_files_lock=threading.Lock(),
            _errors_lock=threading.Lock(),
            _print_log_lock=threading.Lock(),
        )
        previous_run = tracker_mod._active_run
        try:
            tracker_mod._active_run = fake_run  # type: ignore[assignment]
            tracker_mod._after_fork_in_child()

            assert tracker_mod._active_run is None
            assert fake_run._user_records_lock is not old_lock
            assert fake_run._user_records_lock.acquire(blocking=False)
            fake_run._user_records_lock.release()
        finally:
            tracker_mod._active_run = previous_run
            old_lock.release()
