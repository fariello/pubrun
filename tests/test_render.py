"""Tests for pubrun.analysis.render -- diff rendering (inline fallback and color control)."""
import io
import math
import time
import sys
import pytest

from pubrun.analysis.render import (
    _format_array_diff,
    _has_color,
    _render_inline,
    _render_table,
    _summarize_change,
    print_diff,
)


class _FakeTty(io.StringIO):
    def isatty(self) -> bool:
        return True


class TestHasColor:
    """Tests for TTY-aware color detection logic delegated to report.output.use_color."""

    def test_no_color_flag_disables(self, monkeypatch):
        """Explicit no_color flag returns False even with FORCE_COLOR or TTY."""
        monkeypatch.setenv("FORCE_COLOR", "1")
        assert _has_color(no_color_flag=True, stream=_FakeTty()) is False

    def test_no_color_env_var_disables(self, monkeypatch):
        """NO_COLOR overrides FORCE_COLOR and TTY."""
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setenv("FORCE_COLOR", "1")
        assert _has_color(no_color_flag=False, stream=_FakeTty()) is False

    def test_default_with_no_env_var(self, monkeypatch):
        """Non-TTY returns False; TTY or FORCE_COLOR=1 returns True."""
        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.delenv("FORCE_COLOR", raising=False)
        assert _has_color(no_color_flag=False, stream=io.StringIO()) is False
        assert _has_color(no_color_flag=False, stream=_FakeTty()) is True
        monkeypatch.setenv("FORCE_COLOR", "1")
        assert _has_color(no_color_flag=False, stream=io.StringIO()) is True

    def test_no_color_env_empty_string(self, monkeypatch):
        """Empty NO_COLOR string does NOT disable color on a TTY or under FORCE_COLOR."""
        monkeypatch.setenv("NO_COLOR", "")
        monkeypatch.delenv("FORCE_COLOR", raising=False)
        assert _has_color(no_color_flag=False, stream=io.StringIO()) is False
        assert _has_color(no_color_flag=False, stream=_FakeTty()) is True
        monkeypatch.setenv("FORCE_COLOR", "1")
        assert _has_color(no_color_flag=False, stream=io.StringIO()) is True


class TestRenderInline:
    """Tests for the plain-text diff renderer (no-rich fallback)."""

    def test_renders_added_keys(self, capsys):
        """Added keys appear with + prefix."""
        diff = {"added": {"host.hostname": "server1"}, "removed": {}, "modified": {}, "same": {}}
        _render_inline(diff, use_color=False)
        output = capsys.readouterr().out
        assert "+ [ADDED] host.hostname: server1" in output

    def test_renders_removed_keys(self, capsys):
        """Removed keys appear with - prefix."""
        diff = {"added": {}, "removed": {"git.branch": "main"}, "modified": {}, "same": {}}
        _render_inline(diff, use_color=False)
        output = capsys.readouterr().out
        assert "- [REMOVED] git.branch: main" in output

    def test_renders_modified_keys(self, capsys):
        """Modified keys show old and new values."""
        diff = {
            "added": {}, "removed": {},
            "modified": {"python.version": {"type": "value", "old": "3.10", "new": "3.11"}},
            "same": {}
        }
        _render_inline(diff, use_color=False)
        output = capsys.readouterr().out
        assert "[CHANGED] python.version" in output
        assert "- 3.10" in output
        assert "+ 3.11" in output

    def test_renders_path_split(self, capsys):
        """Path-split diffs show added/removed segments."""
        diff = {
            "added": {}, "removed": {},
            "modified": {"environment.PATH": {
                "type": "path_split",
                "added": ["/opt/new"],
                "removed": ["/opt/old"],
            }},
            "same": {}
        }
        _render_inline(diff, use_color=False)
        output = capsys.readouterr().out
        assert "+ /opt/new" in output
        assert "- /opt/old" in output

    def test_color_output_includes_ansi(self, capsys):
        """With use_color=True, output includes ANSI escape codes."""
        diff = {"added": {"x": "y"}, "removed": {}, "modified": {}, "same": {}}
        _render_inline(diff, use_color=True)
        output = capsys.readouterr().out
        assert "\033[92m" in output  # GREEN
        assert "\033[0m" in output   # RESET

    def test_empty_diff_renders_header(self, capsys):
        """An empty diff still renders the header line."""
        diff = {"added": {}, "removed": {}, "modified": {}, "same": {}}
        _render_inline(diff, use_color=False)
        output = capsys.readouterr().out
        assert "Pubrun Diagnostic Difference" in output

    def test_renders_list_diff_basic_depth(self, capsys):
        """Under basic depth, list_diff outputs line-by-line added/removed items."""
        diff = {
            "added": {}, "removed": {},
            "modified": {"python.sys_path": {
                "type": "list_diff",
                "added": ["/path/c"],
                "removed": ["/path/a"],
                "order_changed": False,
                "old": ["/path/a", "/path/b"],
                "new": ["/path/b", "/path/c"]
            }},
            "same": {}
        }
        _render_inline(diff, use_color=False, depth="basic")
        output = capsys.readouterr().out
        assert "- /path/a" in output
        assert "+ /path/c" in output
        assert "[" not in output.split("python.sys_path:")[-1]

    def test_renders_list_diff_standard_depth_no_color(self, capsys):
        """Under standard depth without color, list_diff outputs the old/new array representation with prefixes."""
        diff = {
            "added": {}, "removed": {},
            "modified": {"python.sys_path": {
                "type": "list_diff",
                "added": ["/path/c"],
                "removed": ["/path/a"],
                "order_changed": False,
                "old": ["/path/a", "/path/b"],
                "new": ["/path/b", "/path/c"]
            }},
            "same": {}
        }
        _render_inline(diff, use_color=False, depth="standard")
        output = capsys.readouterr().out
        assert "- [-'/path/a', '/path/b']" in output
        assert "+ ['/path/b', +'/path/c']" in output

    def test_renders_list_diff_standard_depth_add_delete_rearrange(self, capsys):
        """Under standard depth, verify formatting when elements are added, deleted, and rearranged simultaneously."""
        diff = {
            "added": {}, "removed": {},
            "modified": {"python.sys_path": {
                "type": "list_diff",
                "added": ["/path/added"],
                "removed": ["/path/deleted"],
                "order_changed": True,
                "old": ["/path/deleted", "/path/a", "/path/b"],
                "new": ["/path/b", "/path/a", "/path/added"]
            }},
            "same": {}
        }
        _render_inline(diff, use_color=False, depth="standard")
        output = capsys.readouterr().out
        assert "- [-'/path/deleted', ~'/path/a', ~'/path/b']" in output
        assert "+ [~'/path/b', ~'/path/a', +'/path/added']" in output

    def test_renders_list_diff_standard_depth_with_color_and_rearrange(self, capsys):
        """Under standard depth with color, list_diff formats elements with ANSI and bold/yellow for rearranged ones."""
        diff = {
            "added": {}, "removed": {},
            "modified": {"python.sys_path": {
                "type": "list_diff",
                "added": [],
                "removed": [],
                "order_changed": True,
                "old": ["/path/a", "/path/b"],
                "new": ["/path/b", "/path/a"]
            }},
            "same": {}
        }
        _render_inline(diff, use_color=True, depth="standard")
        output = capsys.readouterr().out
        assert "\033[1m\033[93m~" in output


class TestPrintDiff:
    """Test that print_diff renders correctly."""

    def test_print_diff_renders_inline(self, capsys):
        """print_diff produces inline ANSI output."""
        diff = {"added": {"test.key": "value"}, "removed": {}, "modified": {}, "same": {}}
        print_diff(diff, no_color=True)
        output = capsys.readouterr().out
        assert "[ADDED] test.key: value" in output

    def test_print_diff_truncates_long_values(self, capsys):
        """Long values are truncated with [TRUNCATED] when wrap=False."""
        long_value = "x" * 500
        diff = {"added": {"key": long_value}, "removed": {}, "modified": {}, "same": {}}
        print_diff(diff, no_color=True, max_length=50, wrap=False)
        output = capsys.readouterr().out
        assert "[TRUNCATED]" in output
        assert "x" * 500 not in output

    def test_print_diff_wrap_preserves_full_value(self, capsys):
        """Long values are NOT truncated when wrap=True."""
        long_value = "x" * 500
        diff = {"added": {"key": long_value}, "removed": {}, "modified": {}, "same": {}}
        print_diff(diff, no_color=True, max_length=50, wrap=True)
        output = capsys.readouterr().out
        assert "[TRUNCATED]" not in output
        assert "x" * 500 in output

    def test_print_diff_shows_same_section(self, capsys):
        """The 'same' bucket is rendered when present."""
        diff = {"added": {}, "removed": {}, "modified": {}, "same": {"host.os": "Linux"}}
        print_diff(diff, no_color=True)
        output = capsys.readouterr().out
        assert "Unchanged" in output
        assert "host.os" in output


class TestRenderTableAndSummarize:
    """Tests for _summarize_change and _render_table."""

    def test_render_table_list_diff_reordered(self, capsys):
        diff = {
            "modified": {
                "pkgs": {
                    "type": "list_diff",
                    "added": ["a", "b"],
                    "removed": ["c"],
                    "order_changed": True,
                }
            }
        }
        _render_table(diff, use_color=False)
        lines = capsys.readouterr().out.splitlines()
        assert "~  pkgs   list [+2, -1, reordered]" in lines

    def test_summarize_change_truncation_and_empty_list_diff(self):
        assert _summarize_change({"type": "path_split", "added": ["a"] * 3}, 5) == "PATH  ..."
        assert _summarize_change({"type": "list_diff", "added": ["a"] * 3}, 5) == "list  ..."
        assert (
            _summarize_change({"type": "standard", "old": "abcdef", "new": "ghijkl"}, 10)
            == "abcdef  -> ..."
        )
        assert _summarize_change({"type": "list_diff"}, 300) == "list changed"

    def test_render_table_long_key_truncation_and_newline_flattening(self, capsys):
        diff = {"added": {"k" * 60: "a\nb"}}
        _render_table(diff, use_color=False)
        lines = capsys.readouterr().out.splitlines()
        assert len(lines) == 4
        assert lines[-1] == "+  " + ("k" * 47) + "\u2026  a b"

    def test_render_table_with_color(self, capsys):
        diff = {
            "added": {"y": 1},
            "removed": {"z": 0},
            "modified": {"x": {"type": "standard", "old": 1, "new": 2}},
            "same": {"w": 3},
        }
        _render_table(diff, use_color=True)
        output = capsys.readouterr().out
        lines = output.splitlines()
        assert "\x1b[1m   Field  Change\x1b[0m" in lines
        assert "\x1b[92m+\x1b[0m  y      \x1b[92m1\x1b[0m" in output
        assert "\x1b[93m~\x1b[0m  x      \x1b[93m1  ->  2\x1b[0m" in output
        assert "=  w      3" in lines
        assert "\x1b[2m" not in output

    def test_render_inline_emits_no_differences_and_zero_dim(self, capsys):
        diff_empty = {"added": {}, "removed": {}, "modified": {}, "same": {}}
        _render_inline(diff_empty, use_color=True)
        out_empty = capsys.readouterr().out
        assert "(no differences)" in out_empty.splitlines()
        assert "\x1b[2m" not in out_empty

        diff_same = {"added": {}, "removed": {}, "modified": {}, "same": {"host.os": "Linux"}}
        _render_inline(diff_same, use_color=True)
        out_same = capsys.readouterr().out
        assert "(no differences)" in out_same.splitlines()
        assert "--- Unchanged ---" in out_same
        assert "= host.os: Linux" in out_same
        assert "\x1b[2m" not in out_same

    def test_render_inline_list_diff_minus_before_plus(self, capsys):
        diff = {
            "added": {},
            "removed": {},
            "modified": {
                "python.sys_path": {
                    "type": "list_diff",
                    "added": ["/new"],
                    "removed": ["/old"],
                    "order_changed": False,
                    "old": ["/old", "/keep"],
                    "new": ["/keep", "/new"],
                }
            },
            "same": {},
        }
        for depth in ("standard", "deep"):
            _render_inline(diff, use_color=False, depth=depth)
            out = capsys.readouterr().out
            idx_minus = out.index("    - [-'/old', '/keep']")
            idx_plus = out.index("    + ['/keep', +'/new']")
            assert idx_minus < idx_plus

    def test_render_table_ascii_ellipsis_fallback(self, monkeypatch):
        raw = io.BytesIO()
        ascii_stream = io.TextIOWrapper(raw, encoding="ascii")
        monkeypatch.setattr(sys, "stdout", ascii_stream)
        diff = {"added": {"k" * 60: "val"}, "removed": {}, "modified": {}, "same": {}}
        _render_table(diff, use_color=False)
        ascii_stream.flush()
        text = raw.getvalue().decode("ascii")
        assert ("k" * 45) + "..." in text
        assert "\u2026" not in text

    def test_print_diff_suppresses_ansi_when_piped(self, capsys, monkeypatch):
        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.delenv("FORCE_COLOR", raising=False)
        diff = {"added": {"k": "v"}, "removed": {}, "modified": {}, "same": {}}
        print_diff(diff, no_color=False)
        out = capsys.readouterr().out
        assert "\x1b[" not in out

    def test_format_array_diff_linear_scaling_and_nan(self):
        n = 2000
        common_a = [f"item_{i}" for i in range(n)]
        common_b = list(reversed(common_a))
        t0 = time.perf_counter()
        rendered = _format_array_diff(
            common_a + ["removed_item"],
            False,
            ["added_item"],
            ["removed_item"],
            common_a,
            common_b,
            use_color=False,
        )
        elapsed = time.perf_counter() - t0
        assert elapsed < 2.0, f"_format_array_diff took {elapsed:.2f}s for N={n}"
        assert "-'removed_item'" in rendered
        assert "~'item_0'" in rendered

        nan_val = float("nan")
        nan_out = _format_array_diff(
            [nan_val, "x"], False, [], [], [nan_val, "x"], [nan_val, "x"], use_color=False
        )
        assert "~nan" not in nan_out
        assert "nan" in nan_out

    def test_duplicate_list_diff_marks_excess_once_without_false_reorder(self, capsys):
        from pubrun.analysis.diff import compare_manifests

        old_argv = ["train.py", "-e", "a", "-e", "b"]
        new_argv = ["train.py", "-e", "a", "-e", "b", "-e", "c"]
        rep = compare_manifests({"invocation": {"argv": old_argv}}, {"invocation": {"argv": new_argv}})

        print_diff(rep, no_color=True, depth="standard")
        out = capsys.readouterr().out
        assert "    - ['train.py', '-e', 'a', '-e', 'b']" in out
        assert "    + ['train.py', '-e', 'a', '-e', 'b', +'-e', +'c']" in out
        assert "~'" not in out
        assert out.count("+'-e'") == 1

        # Symmetric removal of a duplicate marks only the excess occurrence as removed.
        rep_rem = compare_manifests({"invocation": {"argv": new_argv}}, {"invocation": {"argv": old_argv}})
        print_diff(rep_rem, no_color=True, depth="standard")
        out_rem = capsys.readouterr().out
        assert "    - ['train.py', '-e', 'a', '-e', 'b', -'-e', -'c']" in out_rem
        assert "    + ['train.py', '-e', 'a', '-e', 'b']" in out_rem
        assert "~'" not in out_rem

    def test_ansi_truncation_leaves_no_severed_escapes_and_resets_before_truncated(self, capsys, monkeypatch):
        import re
        from pubrun.analysis.diff import compare_manifests

        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.setenv("FORCE_COLOR", "1")
        rep = compare_manifests(
            {"invocation": {"argv": ["train.py", "-e", "a"]}},
            {"invocation": {"argv": ["train.py", "-e", "a", "-e", "very_long_argument_value_12345"]}},
        )

        print_diff(rep, no_color=False, max_length=30, wrap=False, depth="standard")
        out = capsys.readouterr().out
        assert "[TRUNCATED]" in out
        # Every ESC byte must belong to a complete SGR sequence (zero severed escapes).
        stripped = re.sub(r"\x1b\[[0-9;]*m", "", out)
        assert "\x1b" not in stripped
        # The truncated colored array line closes ANSI styling before " ... [TRUNCATED]".
        trunc_lines = [ln for ln in out.splitlines() if "[TRUNCATED]" in ln]
        assert trunc_lines
        assert any("\x1b[0m ... [TRUNCATED]" in ln for ln in trunc_lines)

        # With no_color=True, zero ANSI codes are emitted on truncation.
        print_diff(rep, no_color=True, max_length=30, wrap=False, depth="standard")
        plain = capsys.readouterr().out
        assert "[TRUNCATED]" in plain
        assert "\x1b" not in plain


class TestRenderEdgeHardening:
    """Behavior tests for ANSI sanitization, unhashable _tag, and malformed report guards."""

    def test_ansi_osc_csi_and_controls_stripped_inline_and_table(self, capsys):
        osc_title = "\x1b]0;pwned\x07"
        osc_st = "\x1b]8;;https://evil.example\x1b\\click\x1b]8;;\x1b\\"
        csi_red = "\x1b[31m"
        csi_clear = "\x1b[2J"
        ctrl = "\x00\x08\x07"

        diff = {
            "added": {f"add{osc_title}_key": f"{csi_red}val_add{ctrl}"},
            "removed": {f"rem{csi_clear}_key": f"{osc_st}"},
            "modified": {
                f"env{csi_red}.PATH": {
                    "type": "path_split",
                    "added": [f"/opt/{osc_title}new"],
                    "removed": [f"/opt/{csi_red}old"],
                    "order_changed": False,
                    "old": f"/opt/{csi_red}old",
                    "new": f"/opt/{osc_title}new",
                    "note": f"note{csi_clear}_path",
                },
                f"cfg{osc_title}.items": {
                    "type": "list_diff",
                    "added": [f"item{csi_red}_new"],
                    "removed": [f"item{osc_title}_old"],
                    "order_changed": False,
                    "old": [f"item{osc_title}_old"],
                    "new": [f"item{csi_red}_new"],
                    "note": f"note{osc_title}_list",
                },
                f"std{csi_clear}.val": {
                    "type": "standard",
                    "old": f"{csi_red}old_v",
                    "new": f"{osc_title}new_v",
                    "note": f"{csi_red}std_note",
                },
            },
            "same": {f"same{csi_red}_key": f"{osc_title}same_v"},
        }

        for depth in ("basic", "standard"):
            _render_inline(diff, use_color=False, depth=depth)
            out = capsys.readouterr().out
            assert "\x1b" not in out
            assert "\x00" not in out and "\x07" not in out and "\x08" not in out
            assert "add_key" in out and "val_add" in out
            assert "rem_key" in out and "click" in out
            assert "note_path" in out and "note_list" in out and "std_note" in out

            _render_inline(diff, use_color=True, depth=depth)
            out_col = capsys.readouterr().out
            assert "\x1b]0;" not in out_col
            assert "\x1b]8;" not in out_col
            assert "\x1b[31m" not in out_col  # untrusted SGR 31 stripped (pubrun uses 91/92/93)
            assert "\x1b[2J" not in out_col
            assert "\x1b[92m" in out_col  # trusted pubrun color preserved

        _render_table(diff, use_color=False)
        table_out = capsys.readouterr().out
        assert "\x1b" not in table_out
        assert "\x00" not in table_out and "\x07" not in table_out and "\x08" not in table_out
        assert "old_v  ->  new_v [std_note]" in table_out
        assert "add_key" in table_out and "val_add" in table_out

        _render_table(diff, use_color=True)
        table_col = capsys.readouterr().out
        assert "\x1b]0;" not in table_col
        assert "\x1b[31m" not in table_col
        assert "\x1b[2J" not in table_col
        assert "\x1b[93m" in table_col

    def test_fmt_preserves_multiline_json_indentation_and_array_diff_colors(self, capsys):
        from pubrun.analysis.render import _fmt

        formatted_json = _fmt({"outer": {"inner": [1, 2]}}, max_length=300, wrap=True)
        assert '\n  "outer": {\n    "inner": [\n      1,\n      2\n    ]\n  }\n' in formatted_json

        formatted_multiline = _fmt("line1\r\n  \x1b[31mindented\x1b[0m\r    deeper\x07", max_length=300, wrap=True)
        assert formatted_multiline == "line1\n  indented\n    deeper"

        # _format_array_diff trusted SGR colors survive _render_inline(..., depth="standard", use_color=True).
        diff = {
            "added": {},
            "removed": {},
            "modified": {
                "invocation.argv": {
                    "type": "list_diff",
                    "added": ["new_arg"],
                    "removed": ["old_arg"],
                    "order_changed": False,
                    "old": ["keep", "old_arg"],
                    "new": ["keep", "new_arg"],
                }
            },
            "same": {},
        }
        _render_inline(diff, use_color=True, depth="standard")
        out = capsys.readouterr().out
        assert "\033[1m\033[91m-'old_arg'\033[0m" in out
        assert "\033[1m\033[92m+'new_arg'\033[0m" in out

    def test_unhashable_list_of_dict_renders_at_standard_depth(self, capsys):
        from pubrun.analysis.diff import compare_manifests

        a = {"packages": {"records": [{"name": "p", "version": [{"a": 1}, {"b": 2}]}]}}
        b = {"packages": {"records": [{"name": "p", "version": [{"b": 2}, {"c": 3}]}]}}
        rep = compare_manifests(a, b)

        _render_inline(rep, use_color=False, depth="standard")
        out = capsys.readouterr().out
        assert "- [-{'a': 1}, {'b': 2}]" in out
        assert "+ [{'b': 2}, +{'c': 3}]" in out

        _render_inline(rep, use_color=True, depth="deep")
        out_col = capsys.readouterr().out
        assert "\033[1m\033[91m-{'a': 1}\033[0m" in out_col
        assert "\033[1m\033[92m+{'c': 3}\033[0m" in out_col

    def test_malformed_buckets_mod_entries_and_non_list_fields_do_not_crash(self, capsys):
        # None / non-dict top-level buckets.
        bad_buckets = {
            "added": None,
            "removed": ["not", "a", "dict"],
            "modified": "not-a-dict",
            "same": 123,
        }
        _render_inline(bad_buckets, use_color=False, depth="standard")
        out_empty = capsys.readouterr().out
        assert "(no differences)" in out_empty

        _render_table(bad_buckets, use_color=False)
        out_table_empty = capsys.readouterr().out
        assert "(no differences)" in out_table_empty

        # Non-dict mod entries, missing mod["type"], and non-list added/removed/old/new fields.
        bad_mods = {
            "added": {},
            "removed": {},
            "modified": {
                "a_nondict": "raw\x1b[31m_summary",
                "b_missing_type": {"old": "v1", "new": "v2"},
                "c_bad_path_split": {
                    "type": "path_split",
                    "added": "not-a-list",
                    "removed": 42,
                    "old": "/a",
                    "new": "/b",
                },
                "d_bad_list_diff": {
                    "type": "list_diff",
                    "added": None,
                    "removed": {"bad": 1},
                    "old": "not-a-list",
                    "new": 99,
                },
            },
            "same": None,
        }

        for depth in ("basic", "standard"):
            _render_inline(bad_mods, use_color=False, depth=depth)
            out = capsys.readouterr().out
            assert "\x1b" not in out
            assert "raw_summary" in out
            assert "b_missing_type" in out
            assert "v1" in out and "v2" in out

        _render_table(bad_mods, use_color=False)
        t_out = capsys.readouterr().out
        assert "\x1b" not in t_out
        assert "raw_summary" in t_out
        assert "v1  ->  v2" in t_out
        assert "PATH changed" in t_out
        assert "list changed" in t_out

        assert _summarize_change("raw\x1b[31mval", 50) == "rawval"
        assert _summarize_change({"type": "path_split", "added": "bad", "removed": None}, 50) == "PATH changed"
        assert _summarize_change({"type": "list_diff", "added": 123, "removed": "bad"}, 50) == "list changed"
