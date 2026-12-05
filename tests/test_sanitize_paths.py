"""Tests for scripts/sanitize_paths.py.

The sanitizer's whole job is correct match/replace PLUS the hard invariant that a
`/home/<user>`-anchored rule NEVER touches an author name or email (those are public
identity in pyproject.toml / CITATION.cff and must be preserved). These tests guard
that invariant and the ruleset behavior. See IPD 20260720-pathguard-01.
"""
import importlib.util
import os
import sys
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sanitize_paths.py"
sp = None


@pytest.fixture(scope="module", autouse=True)
def _load_sanitize_paths_module():
    global sp
    if not _SCRIPT.is_file():
        pytest.skip("checkout-only scripts/sanitize_paths.py not present")
    before_modules = dict(sys.modules)
    added_keys = []
    overwritten = {}
    spec = importlib.util.spec_from_file_location("sanitize_paths", _SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sanitize_paths"] = mod  # register so dataclass annotation resolution works
    try:
        spec.loader.exec_module(mod)
        added_keys = [name for name in sys.modules if name not in before_modules]
        overwritten = {
            name: prev
            for name, prev in before_modules.items()
            if sys.modules.get(name) is not prev
        }
        sp = mod
        yield mod
    finally:
        sp = None
        if not added_keys and not overwritten:
            added_keys = [name for name in sys.modules if name not in before_modules]
            overwritten = {
                name: prev
                for name, prev in before_modules.items()
                if sys.modules.get(name) is not prev
            }
        for name in added_keys:
            sys.modules.pop(name, None)
        for name, prev in overwritten.items():
            sys.modules[name] = prev


def _rules(enabled, ip_enabled=False, whitelist=None, blacklist=None):
    cfg = sp.Config(
        enabled=list(enabled),
        ip_enabled=ip_enabled,
        whitelist=whitelist or [],
        blacklist=blacklist or [],
    )
    return cfg, sp.build_rules(cfg)


def _scan(text, enabled=("home-any",), **kw):
    cfg, rules = _rules(enabled, **kw)
    return sp.scan_text(text, "x.md", rules, cfg)


# ---- home-any -------------------------------------------------------------

def test_home_any_rewrites_generic_home_path():
    findings, new = _scan("see /home/alice/project/foo.py now", enabled=("home-any",))
    assert findings
    assert "/home/alice" not in new
    assert "~/project/foo.py" in new


def test_home_any_catches_file_uri_form():
    findings, new = _scan("[x](file:///home/bob/VC/repo/a.py)", enabled=("home-any",))
    assert findings
    assert "/home/bob" not in new


def test_macos_users_path():
    findings, new = _scan("/Users/carol/dev/x.py", enabled=("home-any",))
    assert findings
    assert "/Users/carol" not in new


# ---- home-user (current user) --------------------------------------------

def test_home_user_rewrites_current_home(monkeypatch):
    monkeypatch.setenv("HOME", "/home/tester")
    cfg, rules = _rules(("home-user",))
    findings, new = sp.scan_text("cd /home/tester/VC/pubrun && x", "x", rules, cfg)
    assert findings
    assert "/home/tester" not in new
    assert "~/VC/pubrun" in new


# ---- THE HARD INVARIANT: never touch author identity ----------------------

def test_author_name_and_email_are_never_matched():
    """A /home/<user>-anchored rule must not touch the author name or email even when
    the username token appears inside them (this is the identity-preservation invariant)."""
    identity = 'author = { name = "Gabriele Fariello", email = "gfariello@fariel.com" }'
    for enabled in (("home-user",), ("home-any",), ("home-user", "home-any", "hostname")):
        os.environ.setdefault("HOME", "~")
        cfg, rules = _rules(enabled)
        findings, new = sp.scan_text(identity, "pyproject.toml", rules, cfg)
        assert new == identity, f"identity mutated under {enabled}: {new!r}"
        assert findings == []


def test_bare_username_without_home_prefix_is_untouched(monkeypatch):
    monkeypatch.setenv("HOME", "~")
    cfg, rules = _rules(("home-user", "home-any"))
    text = "Contact gfariello for details; see gfariello@fariel.com"
    findings, new = sp.scan_text(text, "x", rules, cfg)
    assert new == text
    assert findings == []


# ---- ip ruleset: inert unless enabled ------------------------------------

def test_ip_rule_inert_unless_enabled():
    text = "connect to 203.0.113.7 on startup"
    _, new_off = _scan(text, enabled=("ip",), ip_enabled=False)
    assert new_off == text  # ruleset present but gated off -> no change
    findings_on, new_on = _scan(text, enabled=("ip",), ip_enabled=True)
    assert findings_on
    assert "203.0.113.7" not in new_on


def test_ip_does_not_fire_when_not_in_enabled_list():
    # Even with ip_enabled True, if 'ip' is not in enabled, no IP rule is built.
    _, new = _scan("10.0.0.1", enabled=("home-any",), ip_enabled=True)
    assert new == "10.0.0.1"


# ---- whitelist / blacklist (glob, regex, literal) -------------------------

def test_whitelist_glob_suppresses_match():
    wl = [("glob", "/home/alice*")]
    findings, new = _scan("/home/alice/x", enabled=("home-any",), whitelist=wl)
    assert findings == []
    assert new == "/home/alice/x"


def test_whitelist_regex_suppresses_match():
    wl = [("regex", r"/home/[a-z]+/docs")]
    findings, new = _scan("/home/alice/docs", enabled=("home-any",), whitelist=wl)
    assert findings == []


def test_whitelist_literal_suppresses_match():
    wl = [("literal", "/home/example")]
    findings, new = _scan("/home/example/readme", enabled=("home-any",), whitelist=wl)
    assert findings == []


def test_blacklist_adds_extra_needle():
    bl = [("literal", "SEKRET-BOX", "<host>")]
    findings, new = _scan("host SEKRET-BOX ready", enabled=("home-any",), blacklist=bl)
    assert findings
    assert "SEKRET-BOX" not in new
    assert "<host>" in new


# ---- config loading -------------------------------------------------------

def test_missing_config_uses_defaults(tmp_path):
    cfg = sp.load_config(tmp_path)  # no .sanitize-local.toml present
    assert cfg.enabled == list(sp.DEFAULT_RULESETS)
    assert cfg.ip_enabled is False


def test_config_toggles_ip_and_lists(tmp_path):
    assert sp._toml is not None, "tomllib/tomli is a declared dependency and must import"
    (tmp_path / ".sanitize-local.toml").write_text(
        '[rules]\nenabled = ["home-any"]\n'
        '[ip]\nenabled = true\n'
        '[[whitelist]]\ntype = "glob"\npattern = "/home/ci*"\n',
        encoding="utf-8",
    )
    cfg = sp.load_config(tmp_path)
    assert cfg.enabled == ["home-any"]
    assert cfg.ip_enabled is True
    assert cfg.whitelist and cfg.whitelist[0][0] == "glob"


# ---- exit-code / mode semantics via main() --------------------------------

def test_check_exit_nonzero_on_match(tmp_path, monkeypatch):
    f = tmp_path / "a.md"
    f.write_text("path /home/alice/x\n", encoding="utf-8")
    rc = sp.main(["--check", "--scrub", "home-any", str(f)])
    assert rc == 1
    assert f.read_text(encoding="utf-8") == "path /home/alice/x\n"  # unchanged


def test_check_exit_zero_when_clean(tmp_path):
    f = tmp_path / "a.md"
    f.write_text("nothing to see\n", encoding="utf-8")
    assert sp.main(["--check", "--scrub", "home-any", str(f)]) == 0


def test_fix_rewrites_and_exits_zero(tmp_path):
    f = tmp_path / "a.md"
    f.write_text("path /home/alice/x\n", encoding="utf-8")
    rc = sp.main(["--fix", "--scrub", "home-any", str(f)])
    assert rc == 0
    assert "/home/alice" not in f.read_text(encoding="utf-8")


def test_dry_run_mutates_nothing(tmp_path):
    f = tmp_path / "a.md"
    original = "path /home/alice/x\n"
    f.write_text(original, encoding="utf-8")
    rc = sp.main(["--fix", "--dry-run", "--scrub", "home-any", str(f)])
    assert rc == 0
    assert f.read_text(encoding="utf-8") == original


def test_custom_match_replace(tmp_path):
    f = tmp_path / "a.md"
    f.write_text("build 12345 done\n", encoding="utf-8")
    rc = sp.main(["--fix", "--match", r"\d{5}", "--replace", "<n>", str(f)])
    assert rc == 0
    assert f.read_text(encoding="utf-8") == "build <n> done\n"


def test_load_config_warns_when_toml_unavailable(tmp_path, monkeypatch, capsys):
    (tmp_path / ".sanitize-allow.toml").write_text('whitelist = ["ok"]\n', encoding="utf-8")
    monkeypatch.setattr(sp, "_toml", None)
    cfg = sp.load_config(tmp_path)
    assert cfg.whitelist == []
    err = capsys.readouterr().err
    assert ".sanitize-allow.toml" in err
    assert "TOML parser" in err


# ---- EC-66 / EC-67 hardening regressions (E-03) ---------------------------

def _init_git_repo(repo_dir: Path) -> None:
    import subprocess

    def _git(*args: str) -> None:
        subprocess.run(
            ["git", *args],
            cwd=repo_dir,
            check=True,
            capture_output=True,
        )

    _git("init")
    _git("config", "user.email", "test@example.com")
    _git("config", "user.name", "Test User")
    _git("config", "core.quotePath", "true")


def test_non_ascii_filename_scanned_under_quotepath_and_c_locale(tmp_path, monkeypatch):
    import subprocess

    _init_git_repo(tmp_path)
    cafe = tmp_path / "caf\u00e9.txt"
    cafe.write_text("leaked /home/alice/secret\n", encoding="utf-8")
    subprocess.run(["git", "add", "--", str(cafe.name)], cwd=tmp_path, check=True)

    monkeypatch.setenv("LC_ALL", "C")
    rc_staged = sp.main(["--check", "--scrub", "home-any", "--repo-root", str(tmp_path)])
    assert rc_staged == 1

    rc_all = sp.main(["--check", "--all", "--scrub", "home-any", "--repo-root", str(tmp_path)])
    assert rc_all == 1

    rc_fix = sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(tmp_path)])
    assert rc_fix == 0
    assert cafe.read_text(encoding="utf-8") == "leaked ~/secret\n"


def test_git_failure_fails_closed_nonzero(tmp_path, monkeypatch, capsys):
    # Non-git directory fails closed for both staged and --all modes.
    rc_staged = sp.main(["--check", "--scrub", "home-any", "--repo-root", str(tmp_path)])
    assert rc_staged != 0
    assert "sanitize-paths:" in capsys.readouterr().err

    rc_all = sp.main(["--check", "--all", "--scrub", "home-any", "--repo-root", str(tmp_path)])
    assert rc_all != 0
    assert "sanitize-paths:" in capsys.readouterr().err

    # OSError launching git also fails closed.
    import subprocess

    def _raise_oserror(*a, **kw):
        raise OSError("git executable missing")

    monkeypatch.setattr(subprocess, "run", _raise_oserror)
    rc_err = sp.main(["--check", "--scrub", "home-any", "--repo-root", str(tmp_path)])
    assert rc_err != 0
    assert "git" in capsys.readouterr().err.lower()


def test_fix_preserves_latin1_file_untouched(tmp_path):
    latin1_path = tmp_path / "latin1.txt"
    raw = b"caf\xe9 at /home/alice/data\n"
    latin1_path.write_bytes(raw)

    rc = sp.main(["--fix", "--scrub", "home-any", str(latin1_path)])
    assert rc == 0
    assert latin1_path.read_bytes() == raw


def test_fix_skips_working_tree_symlink_and_refuses_staged_symlink(tmp_path):
    import subprocess

    target = tmp_path / "target.txt"
    original = "see /home/alice/secret\n"
    target.write_text(original, encoding="utf-8")
    link = tmp_path / "link.txt"
    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not supported in this environment")

    # Direct file arg: working-tree symlink skipped, target untouched.
    rc_wt = sp.main(["--fix", "--scrub", "home-any", str(link)])
    assert rc_wt == 0
    assert link.is_symlink()
    assert target.read_text(encoding="utf-8") == original

    # Staged symlink whose target string itself matches /home/<user>: flagged and left unfixed.
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    staged_link = repo / "leak_link"
    staged_link.symlink_to("/home/alice/secret")
    subprocess.run(["git", "add", "--", "leak_link"], cwd=repo, check=True)

    rc_staged_fix = sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(repo)])
    assert rc_staged_fix == 1
    assert staged_link.is_symlink()
    assert os.readlink(staged_link) == "/home/alice/secret"


def test_build_rules_uidless_container_safe_when_home_and_user_fail(monkeypatch):
    import getpass

    monkeypatch.delenv("HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: (_ for _ in ()).throw(RuntimeError("no home"))))
    monkeypatch.setattr(getpass, "getuser", lambda: (_ for _ in ()).throw(KeyError("no uid")))

    cfg = sp.Config(enabled=["home-user", "home-any"])
    rules = sp.build_rules(cfg)
    assert any(r.name == "home-any" for r in rules)
    findings, new = sp.scan_text("at /home/alice/x", "a.txt", rules, cfg)
    assert findings and new == "at ~/x"


def test_backslash_replacements_literal_glob_regex_and_custom_match(tmp_path):
    # Literal and glob blacklist entries keep backslashes verbatim (no \n/\t or \1 expansion).
    bl_lit = [("literal", "SECRET_WIN", r"C:\new\tab\1")]
    findings, new = _scan("path SECRET_WIN end", enabled=(), blacklist=bl_lit)
    assert findings
    assert new == r"path C:\new\tab\1 end"

    bl_glob = [("glob", "TOK_*", r"\1\new")]
    findings_g, new_g = _scan("val TOK_123 end", enabled=(), blacklist=bl_glob)
    assert findings_g
    assert new_g == r"val \1\new end"

    # Regex blacklist: valid group expands; invalid backreference or escape falls back to literal.
    bl_rx_ok = [("regex", r"id=(\d+)", r"id:[\1]")]
    _, new_rx_ok = _scan("id=42", enabled=(), blacklist=bl_rx_ok)
    assert new_rx_ok == "id:[42]"

    bl_rx_bad_group = [("regex", r"SECRET", r"\1")]
    _, new_rx_bad_group = _scan("SECRET", enabled=(), blacklist=bl_rx_bad_group)
    assert new_rx_bad_group == r"\1"

    bl_rx_bad_esc = [("regex", r"SECRET", r"C:\users\redacted")]
    _, new_rx_bad_esc = _scan("SECRET", enabled=(), blacklist=bl_rx_bad_esc)
    assert new_rx_bad_esc == r"C:\users\redacted"

    # --match custom rule falls back cleanly on invalid backreference.
    f = tmp_path / "custom.txt"
    f.write_text("SECRET\n", encoding="utf-8")
    rc = sp.main(["--fix", "--match", "SECRET", "--replace", r"\1", str(f)])
    assert rc == 0
    assert f.read_text(encoding="utf-8") == "\\1\n"


@pytest.mark.parametrize(
    "toml_body",
    [
        '[rules]\nenabled = "home-any"\n',
        '[rules]\nenabled = ["home-any", 42]\n',
        'rules = "bad"\n',
        'ip = true\n',
    ],
)
def test_load_config_and_main_fail_closed_on_invalid_config(tmp_path, capsys, toml_body):
    (tmp_path / ".sanitize-local.toml").write_text(toml_body, encoding="utf-8")
    with pytest.raises(ValueError):
        sp.load_config(tmp_path)

    sample = tmp_path / "clean.txt"
    sample.write_text("hello\n", encoding="utf-8")
    rc = sp.main(["--check", "--repo-root", str(tmp_path), str(sample)])
    assert rc == 1
    assert "config error" in capsys.readouterr().err


# ---- BUG-32: byte-for-byte line-ending preservation (E-02) ----------------

def test_fix_preserves_crlf_line_endings(tmp_path):
    f = tmp_path / "crlf.txt"
    f.write_bytes(b"line one\r\nsee /home/alice/data\r\nline three\r\n")
    rc = sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(tmp_path), str(f)])
    assert rc == 0
    assert f.read_bytes() == b"line one\r\nsee ~/data\r\nline three\r\n"


def test_fix_preserves_mixed_line_endings(tmp_path):
    f = tmp_path / "mixed.txt"
    f.write_bytes(b"a\r\nsee /home/alice/x\nb\r\n")
    rc = sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(tmp_path), str(f)])
    assert rc == 0
    assert f.read_bytes() == b"a\r\nsee ~/x\nb\r\n"


def test_fix_staged_mode_preserves_crlf_line_endings(tmp_path):
    import subprocess

    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=repo, check=True)
    f = repo / "crlf.txt"
    f.write_bytes(b"line one\r\nsee /home/alice/data\r\nline three\r\n")
    subprocess.run(["git", "add", "--", "crlf.txt"], cwd=repo, check=True)

    rc = sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(repo)])
    assert rc == 0
    expected = b"line one\r\nsee ~/data\r\nline three\r\n"
    assert f.read_bytes() == expected
    staged = subprocess.run(
        ["git", "show", ":crlf.txt"], cwd=repo, check=True, capture_output=True
    ).stdout
    assert staged == expected


# ---- BUG-33: boundary anchoring for home-any, home-user, hostname (E-03) --

def test_home_any_does_not_match_inside_urls_or_deeper_paths():
    text = "Docs: https://example.org/Users/carol/install and /srv/home/bob/x"
    findings, new = _scan(text, enabled=("home-any",))
    assert findings == []
    assert new == text


def test_home_any_matches_parenthesized_and_backticked_paths():
    findings_paren, new_paren = _scan("(/home/bob/x)", enabled=("home-any",))
    assert len(findings_paren) == 1
    assert new_paren == "(~/x)"

    findings_tick, new_tick = _scan("`/home/bob`", enabled=("home-any",))
    assert len(findings_tick) == 1
    assert new_tick == "`~`"


def test_home_user_boundary_rejects_urls_and_deeper_paths_but_keeps_valid_forms(monkeypatch):
    monkeypatch.setenv("HOME", "/home/tester")
    cfg, rules = _rules(("home-user",))

    neg = "Docs: https://example.org/home/tester/install and /srv/home/tester/x"
    findings_neg, new_neg = sp.scan_text(neg, "x.md", rules, cfg)
    assert findings_neg == []
    assert new_neg == neg

    findings_paren, new_paren = sp.scan_text("(/home/tester/x)", "x.md", rules, cfg)
    assert len(findings_paren) == 1
    assert new_paren == "(~/x)"

    findings_uri, new_uri = sp.scan_text("file:///home/tester/x", "x.md", rules, cfg)
    assert len(findings_uri) == 1
    assert new_uri == "file://~/x"


def test_hostname_boundary_avoids_partial_words_hyphens_and_prefixes(monkeypatch):
    monkeypatch.setattr(sp, "_hostname_needles", lambda: ["build"])
    cfg, rules = _rules(("hostname",))
    text = "Run the build step, then rebuild: buildkite, pre-build, build-server"
    findings, new = sp.scan_text(text, "x.md", rules, cfg)
    assert len(findings) == 1
    assert new == "Run the <host> step, then rebuild: buildkite, pre-build, build-server"

    monkeypatch.setattr(sp, "_hostname_needles", lambda: ["node1.example.org", "node1"])
    cfg2, rules2 = _rules(("hostname",))
    findings_fqdn, new_fqdn = sp.scan_text("ssh user@node1.example.org.", "x.md", rules2, cfg2)
    assert len(findings_fqdn) == 1
    assert new_fqdn == "ssh user@<host>."

    findings_num, new_num = sp.scan_text("node10", "x.md", rules2, cfg2)
    assert findings_num == []
    assert new_num == "node10"
