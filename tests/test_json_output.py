"""Unit tests for ``pubrun.report.json_output``."""

import errno
import io
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import subprocess
import sys
from typing import Any, Dict, Iterator, List

import pytest

import pubrun
from pubrun.analysis.diff import compare_manifests
from pubrun.report.json_output import (
    CLI_JSON_SCHEMA_VERSION,
    _is_broken_pipe_error,
    _neutralize_broken_stdout,
    build_json_envelope,
    dumps_strict_json,
    dumps_strict_jsonl_line,
    emit_json,
    emit_jsonl,
    flatten_config_records,
    iter_diff_jsonl_records,
    resolve_output_format,
    sanitize_strict_json,
)

_SRC_DIR = str(Path(__file__).resolve().parent.parent / "src")


def _reject_nonstandard(token: str) -> Any:
    raise AssertionError(f"Non-RFC-8259 JSON constant encountered: {token!r}")


def _loads_strict(text: str) -> Any:
    return json.loads(text, parse_constant=_reject_nonstandard)


class _StrPathLike:
    def __init__(self, value: str) -> None:
        self._value = value

    def __fspath__(self) -> str:
        return self._value


class _BytesPathLike:
    def __init__(self, value: bytes) -> None:
        self._value = value

    def __fspath__(self) -> bytes:
        return self._value


class _RecordingStream:
    """Minimal TextIO-compatible stream that records writes/flushes and can raise BrokenPipeError."""

    def __init__(self, *, fail_on_write: int = -1, fail_on_flush: int = -1) -> None:
        self.writes: List[str] = []
        self.flush_count = 0
        self._fail_on_write = fail_on_write
        self._fail_on_flush = fail_on_flush

    def write(self, s: str) -> int:
        if len(self.writes) == self._fail_on_write:
            raise BrokenPipeError("simulated broken pipe on write")
        self.writes.append(s)
        return len(s)

    def flush(self) -> None:
        if self.flush_count == self._fail_on_flush:
            raise BrokenPipeError("simulated broken pipe on flush")
        self.flush_count += 1


class TestResolveOutputFormat:
    def test_returns_none_json_or_jsonl(self) -> None:
        assert resolve_output_format(False, False) is None
        assert resolve_output_format(True, False) == "json"
        assert resolve_output_format(False, True) == "jsonl"

    def test_rejects_combined_json_and_jsonl(self) -> None:
        with pytest.raises(ValueError, match="--json and --jsonl cannot be combined"):
            resolve_output_format(True, True)


class TestBuildJsonEnvelope:
    def test_injects_headers_first_without_mutating_input(self) -> None:
        payload: Dict[str, Any] = {
            "run_id": "abc123",
            "crash_diagnosis": {"kind": "oom"},
            "extensions": {"extra": [1, 2]},
        }
        snapshot = dict(payload)

        envelope = build_json_envelope(payload)

        assert payload == snapshot
        assert "schema_version" not in payload
        assert "pubrun_version" not in payload
        assert list(envelope.keys()) == [
            "schema_version",
            "pubrun_version",
            "run_id",
            "crash_diagnosis",
            "extensions",
        ]
        assert envelope["schema_version"] == CLI_JSON_SCHEMA_VERSION == "1.0"
        assert envelope["pubrun_version"] == pubrun.__version__
        assert envelope["crash_diagnosis"] == {"kind": "oom"}
        assert envelope["extensions"] == {"extra": [1, 2]}

    def test_preserves_valid_existing_schema_version(self) -> None:
        payload = {"schema_version": "2.1", "value": 42}
        envelope = build_json_envelope(payload)
        assert list(envelope.keys()) == ["schema_version", "pubrun_version", "value"]
        assert envelope["schema_version"] == "2.1"
        assert envelope["pubrun_version"] == pubrun.__version__

    @pytest.mark.parametrize("bad_schema", [None, "", "   ", "\t\n", 123, ["1.0"]])
    def test_ignores_null_empty_whitespace_or_non_string_schema_version(
        self, bad_schema: Any
    ) -> None:
        payload: Dict[str, Any] = {"schema_version": bad_schema, "ok": True}
        envelope = build_json_envelope(payload)
        assert envelope["schema_version"] == CLI_JSON_SCHEMA_VERSION
        assert envelope["ok"] is True

    @pytest.mark.parametrize("bad_ver", [None, "", "   ", "0.0.0-spoofed"])
    def test_payload_pubrun_version_cannot_overwrite_resolved_header(
        self, bad_ver: Any
    ) -> None:
        payload: Dict[str, Any] = {"pubrun_version": bad_ver, "k": "v"}
        envelope = build_json_envelope(payload)
        assert envelope["pubrun_version"] == pubrun.__version__
        assert envelope["k"] == "v"

    def test_explicit_keyword_overrides(self) -> None:
        envelope = build_json_envelope(
            {"a": 1}, schema_version="3.0", pubrun_version="9.9.9"
        )
        assert envelope == {
            "schema_version": "3.0",
            "pubrun_version": "9.9.9",
            "a": 1,
        }

    @pytest.mark.parametrize("bad_payload", [None, [], ["a"], "text", 42, (1, 2)])
    def test_rejects_non_dict_payload(self, bad_payload: Any) -> None:
        with pytest.raises(TypeError, match="payload must be a dict"):
            build_json_envelope(bad_payload)  # type: ignore[arg-type]


class TestSanitizeAndDumpsStrictJson:
    def test_sanitizes_non_finite_floats_paths_tuples_and_bools(self) -> None:
        data: Dict[Any, Any] = {
            "nan": float("nan"),
            "pos_inf": float("inf"),
            "neg_inf": float("-inf"),
            "finite": 3.5,
            "zero": 0,
            "flag_true": True,
            "flag_false": False,
            "tuple_val": (1, float("nan"), Path("sub/file.txt")),
            "nested": {
                float("nan"): "nan_key_val",
                float("inf"): "inf_key_val",
                PurePosixPath("/tmp/a"): PureWindowsPath("C:/work/b"),
                _StrPathLike("custom/str/path"): _BytesPathLike(b"custom/bytes/path"),
            },
        }

        sanitized = sanitize_strict_json(data)
        assert sanitized["nan"] is None
        assert sanitized["pos_inf"] is None
        assert sanitized["neg_inf"] is None
        assert sanitized["finite"] == 3.5
        assert sanitized["zero"] == 0
        assert sanitized["flag_true"] is True
        assert sanitized["flag_false"] is False
        assert isinstance(sanitized["tuple_val"], list)
        assert sanitized["tuple_val"] == [1, None, os.fspath(Path("sub/file.txt"))]
        assert sanitized["nested"]["null"] in ("nan_key_val", "inf_key_val")
        assert sanitized["nested"]["/tmp/a"] == os.fspath(PureWindowsPath("C:/work/b"))
        assert sanitized["nested"]["custom/str/path"] == "custom/bytes/path"

        dumped = dumps_strict_json(data)
        parsed = _loads_strict(dumped)
        assert parsed["nan"] is None
        assert parsed["pos_inf"] is None
        assert parsed["neg_inf"] is None
        assert parsed["flag_true"] is True
        assert parsed["flag_false"] is False
        assert parsed["tuple_val"] == [1, None, os.fspath(Path("sub/file.txt"))]

    def test_allows_shared_non_circular_dag_references(self) -> None:
        shared_list = [1, float("inf"), 3]
        shared_dict = {"x": float("-inf"), "items": shared_list}
        payload = {
            "left": shared_dict,
            "right": shared_dict,
            "extra": [shared_list, shared_list],
        }

        sanitized = sanitize_strict_json(payload)
        assert sanitized == {
            "left": {"x": None, "items": [1, None, 3]},
            "right": {"x": None, "items": [1, None, 3]},
            "extra": [[1, None, 3], [1, None, 3]],
        }
        parsed = _loads_strict(dumps_strict_json(payload))
        assert parsed == sanitized

    def test_rejects_circular_references(self) -> None:
        cyclic_dict: Dict[str, Any] = {}
        cyclic_dict["self"] = cyclic_dict
        with pytest.raises(ValueError, match="Circular reference detected"):
            sanitize_strict_json(cyclic_dict)

        cyclic_list: List[Any] = []
        cyclic_list.append(cyclic_list)
        with pytest.raises(ValueError, match="Circular reference detected"):
            sanitize_strict_json(cyclic_list)

        inner_list: List[Any] = []
        cyclic_tuple = (inner_list,)
        inner_list.append(cyclic_tuple)
        with pytest.raises(ValueError, match="Circular reference detected"):
            sanitize_strict_json(cyclic_tuple)

    def test_dumps_strict_json_uses_default_str_fallback(self) -> None:
        class _Custom:
            def __str__(self) -> str:
                return "custom-value"

        parsed = _loads_strict(dumps_strict_json({"obj": _Custom()}, indent=None))
        assert parsed == {"obj": "custom-value"}


class TestEmitJsonAndJsonl:
    def test_emit_json_writes_indented_trailing_newline_to_stream(self) -> None:
        buf = io.StringIO()
        emit_json({"metric": float("nan"), "ok": True}, stream=buf)
        raw = buf.getvalue()
        assert raw.endswith("\n")
        assert "\n  " in raw
        parsed = _loads_strict(raw)
        assert parsed == {
            "schema_version": "1.0",
            "pubrun_version": pubrun.__version__,
            "metric": None,
            "ok": True,
        }

    def test_emit_json_defaults_to_sys_stdout(self, monkeypatch: pytest.MonkeyPatch) -> None:
        buf = io.StringIO()
        monkeypatch.setattr(sys, "stdout", buf)
        emit_json({"hello": "world"})
        parsed = _loads_strict(buf.getvalue())
        assert parsed["schema_version"] == "1.0"
        assert parsed["pubrun_version"] == pubrun.__version__
        assert parsed["hello"] == "world"

    def test_emit_json_handles_broken_pipe_cleanly(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        stream_write_fail = _RecordingStream(fail_on_write=0)
        emit_json({"a": 1}, stream=stream_write_fail)  # type: ignore[arg-type]
        assert stream_write_fail.writes == []

        stream_flush_fail = _RecordingStream(fail_on_flush=0)
        emit_json({"a": 1}, stream=stream_flush_fail)  # type: ignore[arg-type]
        assert len(stream_flush_fail.writes) == 1

        stdout_non_fd = _RecordingStream(fail_on_write=0)
        monkeypatch.setattr(sys, "stdout", stdout_non_fd)
        emit_json({"a": 1})
        assert stdout_non_fd.writes == []

    def test_dumps_strict_jsonl_line_escapes_newlines_separators_and_unicode(self) -> None:
        line = dumps_strict_jsonl_line(
            {
                "text": "line1\nline2\rline3\u2028line4\u2029cafe\u00e9",
                "bad_float": float("inf"),
            }
        )
        assert "\n" not in line
        assert "\r" not in line
        assert "\u2028" not in line
        assert "\u2029" not in line
        assert line.isascii()
        parsed = _loads_strict(line)
        assert parsed == {
            "text": "line1\nline2\rline3\u2028line4\u2029cafe\u00e9",
            "bad_float": None,
        }

    def test_emit_jsonl_streams_versioned_single_lines(self) -> None:
        buf = io.StringIO()
        records = [
            {"idx": 1, "msg": "a\nb\rc\u2028d\u2029\u2603", "val": float("nan")},
            {"idx": 2, "path": Path("runs/r1"), "ok": True},
        ]
        emit_jsonl(records, stream=buf)
        raw = buf.getvalue()
        assert raw.endswith("\n")
        lines = raw.splitlines()
        assert len(lines) == 2
        parsed_rows = [_loads_strict(line) for line in lines]
        for row in parsed_rows:
            assert row["schema_version"] == "1.0"
            assert row["pubrun_version"] == pubrun.__version__
        assert parsed_rows[0]["msg"] == "a\nb\rc\u2028d\u2029\u2603"
        assert parsed_rows[0]["val"] is None
        assert parsed_rows[1]["path"] == os.fspath(Path("runs/r1"))
        assert parsed_rows[1]["ok"] is True

    def test_emit_jsonl_empty_iterable_writes_zero_bytes(self) -> None:
        stream = _RecordingStream()
        emit_jsonl([], stream=stream)  # type: ignore[arg-type]
        assert stream.writes == []
        assert stream.flush_count == 0

    def test_emit_jsonl_stops_consuming_generator_on_broken_pipe(self) -> None:
        produced = 0

        def _gen() -> Iterator[Dict[str, Any]]:
            nonlocal produced
            for i in range(100):
                produced += 1
                yield {"i": i}

        stream = _RecordingStream(fail_on_write=2)
        emit_jsonl(_gen(), stream=stream)  # type: ignore[arg-type]

        assert len(stream.writes) == 2
        assert produced == 3

    def test_emit_jsonl_real_stdout_broken_pipe_has_clean_stderr(self) -> None:
        env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{_SRC_DIR}{os.pathsep}{existing}" if existing else _SRC_DIR
        code = (
            "from pubrun.report.json_output import emit_jsonl\n"
            "emit_jsonl({'i': i, 'pad': 'x' * 4096} for i in range(10000))\n"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        assert proc.stdout is not None
        assert proc.stderr is not None
        first_line = proc.stdout.readline()
        proc.stdout.close()
        stderr_bytes = proc.stderr.read()
        proc.stderr.close()
        rc = proc.wait(timeout=30)

        parsed = _loads_strict(first_line.decode("utf-8"))
        assert parsed["i"] == 0
        assert parsed["schema_version"] == "1.0"
        assert rc == 0
        assert stderr_bytes == b""


class TestIterDiffJsonlRecords:
    def test_deterministic_bucket_and_key_order_all_detail_kinds(self) -> None:
        diff_report: Dict[str, Any] = {
            "same": {"z_same": 1, "a_same": 2},
            "modified": {
                "timing.elapsed_seconds": {
                    "type": "standard",
                    "old": 1.0,
                    "new": 2.0,
                    "note": "timing definition changed (wall_clock_legacy/wall_clock -> monotonic/monotonic)",
                },
                "invocation.argv": {
                    "type": "list_diff",
                    "added": ["--fast"],
                    "removed": ["--slow"],
                    "order_changed": False,
                    "old": ["train.py", "--slow"],
                    "new": ["train.py", "--fast"],
                },
                "environment.PATH": {
                    "type": "path_split",
                    "added": ["/opt/bin"],
                    "removed": ["/old/bin"],
                    "order_changed": True,
                    "old": "/old/bin:/usr/bin",
                    "new": "/usr/bin:/opt/bin",
                },
                "custom.opaque": "raw-change-summary",
            },
            "removed": {"packages.old_b": "2.0", "packages.old_a": "1.0"},
            "added": {"packages.new_b": "2.0", "packages.new_a": "1.0"},
        }

        without_same = list(
            iter_diff_jsonl_records(
                diff_report, run_a="run_a", run_b="run_b", depth="standard", show_same=False
            )
        )
        assert [(r["change"], r["field"]) for r in without_same] == [
            ("added", "packages.new_a"),
            ("added", "packages.new_b"),
            ("removed", "packages.old_a"),
            ("removed", "packages.old_b"),
            ("modified", "custom.opaque"),
            ("modified", "environment.PATH"),
            ("modified", "invocation.argv"),
            ("modified", "timing.elapsed_seconds"),
        ]
        assert without_same[0] == {
            "run_a": "run_a",
            "run_b": "run_b",
            "depth": "standard",
            "change": "added",
            "field": "packages.new_a",
            "new": "1.0",
        }
        assert without_same[2] == {
            "run_a": "run_a",
            "run_b": "run_b",
            "depth": "standard",
            "change": "removed",
            "field": "packages.old_a",
            "old": "1.0",
        }
        # Non-dict detail fallback
        assert without_same[4] == {
            "run_a": "run_a",
            "run_b": "run_b",
            "depth": "standard",
            "change": "modified",
            "field": "custom.opaque",
            "detail": "raw-change-summary",
        }
        # Dict detail preserves old, new, and full detail (including note)
        timing_rec = without_same[7]
        assert timing_rec["old"] == 1.0
        assert timing_rec["new"] == 2.0
        assert timing_rec["detail"]["note"].startswith("timing definition changed")
        path_rec = without_same[5]
        assert path_rec["detail"]["type"] == "path_split"
        assert path_rec["detail"]["order_changed"] is True
        list_rec = without_same[6]
        assert list_rec["detail"]["type"] == "list_diff"
        assert list_rec["detail"]["added"] == ["--fast"]

        with_same = list(
            iter_diff_jsonl_records(
                diff_report, run_a="run_a", run_b="run_b", depth="standard", show_same=True
            )
        )
        assert [(r["change"], r["field"]) for r in with_same[-2:]] == [
            ("same", "a_same"),
            ("same", "z_same"),
        ]
        assert with_same[-2] == {
            "run_a": "run_a",
            "run_b": "run_b",
            "depth": "standard",
            "change": "same",
            "field": "a_same",
            "value": 2,
        }

    def test_skips_missing_or_non_dict_buckets_and_works_with_compare_manifests(self) -> None:
        malformed: Dict[str, Any] = {
            "added": ["not", "a", "dict"],
            "removed": None,
            "modified": {"k": {"type": "standard", "old": 1, "new": 2}},
        }
        records = list(
            iter_diff_jsonl_records(
                malformed, run_a="a", run_b="b", depth="basic", show_same=True
            )
        )
        assert len(records) == 1
        assert records[0]["field"] == "k"

        assert list(
            iter_diff_jsonl_records(
                "not-a-dict",  # type: ignore[arg-type]
                run_a="a",
                run_b="b",
                depth="basic",
            )
        ) == []

        manifest_a = {
            "host": {"os_name": "Linux"},
            "environment": {"variables": [{"name": "PATH", "value": "/a:/b"}]},
            "packages": {"records": [{"name": "pkgA", "version": "1.0"}]},
        }
        manifest_b = {
            "host": {"os_name": "Linux"},
            "environment": {"variables": [{"name": "PATH", "value": "/b:/c"}]},
            "packages": {"records": [{"name": "pkgB", "version": "2.0"}]},
        }
        report = compare_manifests(manifest_a, manifest_b, show_same=True, depth="standard")
        buf = io.StringIO()
        emit_jsonl(
            iter_diff_jsonl_records(
                report, run_a="r1", run_b="r2", depth="standard", show_same=True
            ),
            stream=buf,
        )
        emitted = [_loads_strict(line) for line in buf.getvalue().splitlines()]
        changes = {(r["change"], r["field"]) for r in emitted}
        assert ("added", "packages.pkgB") in changes
        assert ("removed", "packages.pkgA") in changes
        assert ("modified", "environment.PATH") in changes
        assert ("same", "host.os_name") in changes


class TestFlattenConfigRecords:
    def test_lexicographic_order_empty_dicts_omitted_and_optional_fields(self) -> None:
        cfg: Dict[str, Any] = {
            "z_section": {"b": 2, "a": 1, "empty_nested": {}},
            "a_section": {"enabled": True, "empty": {"deeper": {}}},
        }
        records = flatten_config_records(
            cfg,
            config_source="run",
            run_dir="/tmp/runs/r1",
            finalized=False,
        )
        assert records == [
            {
                "config_source": "run",
                "key": "a_section.enabled",
                "value": True,
                "run_dir": "/tmp/runs/r1",
                "finalized": False,
            },
            {
                "config_source": "run",
                "key": "z_section.a",
                "value": 1,
                "run_dir": "/tmp/runs/r1",
                "finalized": False,
            },
            {
                "config_source": "run",
                "key": "z_section.b",
                "value": 2,
                "run_dir": "/tmp/runs/r1",
                "finalized": False,
            },
        ]

    def test_omits_run_dir_and_finalized_when_none_and_attaches_provenance(self) -> None:
        cfg = {"core": {"depth": "deep", "mode": "auto", "other": 1}}
        overrides = [{"layer": "built-in", "value": "basic"}]
        provenance: Dict[str, Any] = {
            "core.depth": {"layer": "local", "overrides": overrides},
            "core.mode": {"layer": "built-in", "overrides": None},
            "core.other": "malformed-not-a-dict",
        }
        records = flatten_config_records(
            cfg, config_source="current", provenance=provenance
        )
        assert records == [
            {
                "config_source": "current",
                "key": "core.depth",
                "value": "deep",
                "layer": "local",
                "overrides": [{"layer": "built-in", "value": "basic"}],
            },
            {
                "config_source": "current",
                "key": "core.mode",
                "value": "auto",
                "layer": "built-in",
                "overrides": [],
            },
            {
                "config_source": "current",
                "key": "core.other",
                "value": 1,
            },
        ]
        # Verify shallow copy of overrides does not alias caller's list
        assert records[0]["overrides"] is not overrides

        # Non-dict provenance is ignored safely
        plain = flatten_config_records(
            {"a": 1}, config_source="default", provenance="bad"  # type: ignore[arg-type]
        )
        assert plain == [{"config_source": "default", "key": "a", "value": 1}]

    def test_shared_dag_allowed_and_circular_config_rejected(self) -> None:
        shared = {"k": 1}
        records = flatten_config_records({"a": shared, "b": shared}, config_source="default")
        assert [r["key"] for r in records] == ["a.k", "b.k"]

        cyclic: Dict[str, Any] = {}
        cyclic["loop"] = cyclic
        with pytest.raises(ValueError, match="Circular reference detected"):
            flatten_config_records(cyclic, config_source="default")

    def test_rejects_non_dict_config(self) -> None:
        with pytest.raises(TypeError, match="config must be a dict"):
            flatten_config_records(["not", "dict"], config_source="default")  # type: ignore[arg-type]


class TestStdlibOnlyImportIsolation:
    def test_import_and_use_do_not_load_writer_capture_or_tui(self, tmp_path: Path) -> None:
        env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{_SRC_DIR}{os.pathsep}{existing}" if existing else _SRC_DIR
        code = (
            "import io, sys\n"
            "import pubrun.noauto\n"
            "import pubrun\n"
            "from pubrun.report.json_output import (\n"
            "    CLI_JSON_SCHEMA_VERSION,\n"
            "    build_json_envelope,\n"
            "    emit_json,\n"
            ")\n"
            "buf = io.StringIO()\n"
            "emit_json({'ok': True}, stream=buf)\n"
            "assert pubrun.get_current_run() is None\n"
            "heavy = {'pubrun.writer', 'pubrun.capture', 'pubrun.tui'} & set(sys.modules)\n"
            "assert not heavy, f'unexpectedly imported heavy modules: {heavy}'\n"
            "print('ISOLATED_OK', CLI_JSON_SCHEMA_VERSION)\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert result.returncode == 0, f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        assert "ISOLATED_OK 1.0" in result.stdout


class TestBrokenPipeHelpers:
    @pytest.mark.parametrize("platform", ["linux", "win32"])
    def test_is_broken_pipe_error_broken_pipe_instance(
        self, monkeypatch: pytest.MonkeyPatch, platform: str
    ) -> None:
        monkeypatch.setattr(sys, "platform", platform)
        assert _is_broken_pipe_error(BrokenPipeError()) is True

    @pytest.mark.parametrize("platform", ["linux", "win32"])
    def test_is_broken_pipe_error_non_broken_pipe_epipe_oserror(
        self, monkeypatch: pytest.MonkeyPatch, platform: str
    ) -> None:
        monkeypatch.setattr(sys, "platform", platform)
        exc = OSError("x")
        exc.errno = errno.EPIPE
        assert not isinstance(exc, BrokenPipeError)
        assert _is_broken_pipe_error(exc) is True

    @pytest.mark.parametrize(
        ("platform", "expected"),
        [("win32", True), ("linux", False)],
    )
    def test_is_broken_pipe_error_einval_platform_specific(
        self, monkeypatch: pytest.MonkeyPatch, platform: str, expected: bool
    ) -> None:
        monkeypatch.setattr(sys, "platform", platform)
        assert _is_broken_pipe_error(OSError(errno.EINVAL, "x")) is expected

    @pytest.mark.parametrize("platform", ["linux", "win32"])
    def test_is_broken_pipe_error_eacces_false(
        self, monkeypatch: pytest.MonkeyPatch, platform: str
    ) -> None:
        monkeypatch.setattr(sys, "platform", platform)
        assert _is_broken_pipe_error(OSError(errno.EACCES, "x")) is False

    def test_neutralize_broken_stdout_ignores_non_stdout_stream(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        sentinel_stdout = io.StringIO()
        other_stream = io.StringIO()
        monkeypatch.setattr(sys, "stdout", sentinel_stdout)
        _neutralize_broken_stdout(other_stream)
        assert sys.stdout is sentinel_stdout
        assert not other_stream.closed

    def test_neutralize_broken_stdout_leaves_stream_without_fileno_in_place(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        stream = io.StringIO()
        monkeypatch.setattr(sys, "stdout", stream)
        with pytest.raises(io.UnsupportedOperation):
            stream.fileno()
        _neutralize_broken_stdout(stream)
        assert sys.stdout is stream
        assert not stream.closed

    def test_neutralize_broken_stdout_redirects_fd_to_devnull_on_linux(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "platform", "linux")
        out_file = tmp_path / "out.txt"
        with open(out_file, "w", encoding="utf-8") as fh:
            monkeypatch.setattr(sys, "stdout", fh)
            fh.write("before")
            fh.flush()
            _neutralize_broken_stdout(fh)
            fh.write("after")
            fh.flush()
            assert sys.stdout is fh
            assert not fh.closed
        assert out_file.read_text(encoding="utf-8") == "before"

    def test_neutralize_broken_stdout_closes_and_replaces_stdout_on_win32(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "platform", "win32")
        out_file = tmp_path / "out_win.txt"
        fh = open(out_file, "w", encoding="utf-8")
        try:
            monkeypatch.setattr(sys, "stdout", fh)
            _neutralize_broken_stdout(fh)
            assert isinstance(sys.stdout, io.StringIO)
            assert sys.stdout is not fh
            assert fh.closed is True
        finally:
            if not fh.closed:
                fh.close()

    def test_neutralize_broken_stdout_replaces_stdout_when_flush_fails_on_linux(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "platform", "linux")
        out_file = tmp_path / "out_flush_fail.txt"
        raw_fh = open(out_file, "w", encoding="utf-8")

        class _FlushFailWrapper:
            def __init__(self, inner: Any) -> None:
                self._inner = inner
                self.closed = False

            def fileno(self) -> int:
                return self._inner.fileno()

            def flush(self) -> None:
                raise BrokenPipeError("broken on flush")

            def close(self) -> None:
                self.closed = True
                self._inner.close()

        wrapper = _FlushFailWrapper(raw_fh)
        try:
            monkeypatch.setattr(sys, "stdout", wrapper)
            _neutralize_broken_stdout(wrapper)  # type: ignore[arg-type]
            assert isinstance(sys.stdout, io.StringIO)
            assert wrapper.closed is True
        finally:
            if not raw_fh.closed:
                raw_fh.close()

    def test_neutralize_broken_stdout_tolerates_dup2_devnull_close_and_stream_close_errors(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(sys, "platform", "linux")
        out_file = tmp_path / "out_os_errors.txt"
        raw_fh = open(out_file, "w", encoding="utf-8")

        real_open = os.open
        real_dup2 = os.dup2
        real_close = os.close
        target_fd = raw_fh.fileno()
        opened_devnull_fd: List[int] = []

        def _tracking_open(path: Any, flags: int, *args: Any, **kwargs: Any) -> int:
            fd = real_open(path, flags, *args, **kwargs)
            if path == os.devnull:
                opened_devnull_fd.append(fd)
            return fd

        def _failing_dup2(fd1: int, fd2: int) -> int:
            if fd2 == target_fd:
                raise OSError(errno.EBADF, "simulated dup2 error")
            return real_dup2(fd1, fd2)

        def _failing_close(fd: int) -> None:
            real_close(fd)
            if fd in opened_devnull_fd:
                raise OSError(errno.EBADF, "simulated devnull close error")

        class _CloseFailWrapper:
            def __init__(self, inner: Any) -> None:
                self._inner = inner
                self.closed = False

            def fileno(self) -> int:
                return self._inner.fileno()

            def flush(self) -> None:
                raise BrokenPipeError("broken on flush")

            def close(self) -> None:
                self.closed = True
                self._inner.close()
                raise OSError(errno.EBADF, "simulated stream close error")

        wrapper = _CloseFailWrapper(raw_fh)
        try:
            with monkeypatch.context() as mp:
                mp.setattr(os, "open", _tracking_open)
                mp.setattr(os, "dup2", _failing_dup2)
                mp.setattr(os, "close", _failing_close)
                mp.setattr(sys, "stdout", wrapper)
                _neutralize_broken_stdout(wrapper)  # type: ignore[arg-type]
                assert isinstance(sys.stdout, io.StringIO)
            assert wrapper.closed is True
            assert len(opened_devnull_fd) == 1
        finally:
            if not raw_fh.closed:
                raw_fh.close()
