"""Behavioral tests for `pubrun completion` across bash, zsh, fish, and PowerShell."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pubrun.completion import SUPPORTED_SHELLS, default_install_path


def _run_pubrun(*args: str, env_overrides: dict | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PUBRUN_AUTO_START"] = "false"
    if env_overrides:
        env.update(env_overrides)
    return subprocess.run(
        [sys.executable, "-m", "pubrun", *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class TestCompletionGeneration:
    """Verify generated scripts cover commands, aliases, options, and choices."""

    @pytest.mark.parametrize("shell", SUPPORTED_SHELLS)
    def test_stdout_generation_contains_core_commands_and_flags(self, shell: str):
        proc = _run_pubrun("completion", shell)
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout
        assert out.strip()
        # Registers both pubrun and pbr aliases.
        assert "pubrun" in out
        assert "pbr" in out
        # Covers representative core subcommands and flags dynamically from argparse.
        reconcile_tok = "-l 'reconcile'" if shell == "fish" else "--reconcile"
        file_level_tok = "-l 'file-level'" if shell == "fish" else "--file-level"
        for token in (
            "status",
            "show",
            "diff",
            "exec",
            "bundle",
            "roots",
            "bench",
            "completion",
            reconcile_tok,
            file_level_tok,
            "sample_hash",
            "powershell",
        ):
            assert token in out, f"missing {token!r} in {shell} completion output"
        # Hidden deprecated flag must stay omitted.
        assert "show-config" not in out

    def test_bash_completion_passes_bash_syntax_check_and_runs(self):
        bash_exe = shutil.which("bash")
        if not bash_exe:
            pytest.skip("bash not available")
        proc = _run_pubrun("completion", "bash")
        assert proc.returncode == 0
        # 1. Valid bash syntax.
        syntax = subprocess.run(
            [bash_exe, "-n"],
            input=proc.stdout,
            capture_output=True,
            text=True,
            check=False,
        )
        assert syntax.returncode == 0, syntax.stderr
        # 2. Exercises _pubrun_completions dynamically for top-level, flags, and choices.
        probe = (
            proc.stdout
            + "\n"
            + 'COMP_WORDS=(pubrun st); COMP_CWORD=1; _pubrun_completions; echo "TOP:${COMPREPLY[*]}"\n'
            + 'COMP_WORDS=(pubrun status --rec); COMP_CWORD=2; _pubrun_completions; echo "FLAG:${COMPREPLY[*]}"\n'
            + 'COMP_WORDS=(pubrun completion b); COMP_CWORD=2; _pubrun_completions; echo "POS:${COMPREPLY[*]}"\n'
            + 'COMP_WORDS=(pubrun cite --style bib); COMP_CWORD=3; _pubrun_completions; echo "CHOICE:${COMPREPLY[*]}"\n'
        )
        run = subprocess.run(
            [bash_exe, "-c", probe],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run.returncode == 0, run.stderr
        assert "TOP:status" in run.stdout
        assert "FLAG:--reconcile" in run.stdout
        assert "POS:bash" in run.stdout
        assert "CHOICE:bibtex" in run.stdout

    def test_zsh_completion_has_compdef_and_function_guard(self):
        proc = _run_pubrun("completion", "zsh")
        assert proc.returncode == 0
        assert proc.stdout.startswith("#compdef pubrun pbr\n")
        assert "compdef _pubrun pubrun pbr" in proc.stdout
        assert "eval \"$(pubrun completion zsh)\"" in proc.stdout

    def test_fish_completion_registers_both_commands_and_subcommands(self):
        proc = _run_pubrun("completion", "fish")
        assert proc.returncode == 0
        assert "complete -c pubrun -n '__fish_use_subcommand'" in proc.stdout
        assert "complete -c pbr -n '__fish_use_subcommand'" in proc.stdout
        assert "__fish_seen_subcommand_from roots" in proc.stdout

    def test_powershell_completion_registers_native_completer(self):
        proc = _run_pubrun("completion", "powershell")
        assert proc.returncode == 0
        assert "Register-ArgumentCompleter -Native -CommandName @('pubrun', 'pbr')" in proc.stdout
        assert "'completion'" in proc.stdout


class TestCompletionInstallAndErrors:
    """Verify --install, --dest, symlink/directory safety, and CLI error exits."""

    @pytest.mark.parametrize("shell", SUPPORTED_SHELLS)
    def test_install_writes_to_isolated_user_directory(self, tmp_path: Path, shell: str):
        xdg_data = tmp_path / "xdg_data"
        xdg_cfg = tmp_path / "xdg_cfg"
        local_app = tmp_path / "localappdata"
        env = {
            "XDG_DATA_HOME": str(xdg_data),
            "XDG_CONFIG_HOME": str(xdg_cfg),
            "LOCALAPPDATA": str(local_app),
        }
        proc = _run_pubrun("completion", shell, "--install", env_overrides=env)
        assert proc.returncode == 0, proc.stderr
        assert f"Installed {shell} completion to " in proc.stdout

        # Confirm the exact file was written and matches stdout generation.
        gen = _run_pubrun("completion", shell)
        assert gen.returncode == 0
        old_env = {k: os.environ.get(k) for k in env}
        try:
            os.environ.update(env)
            expected = default_install_path(shell)
        finally:
            for k, v in old_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        assert expected.is_file()
        assert expected.read_text(encoding="utf-8") == gen.stdout

    def test_install_with_custom_dest_and_refuses_symlinks_and_dirs(self, tmp_path: Path):
        custom = tmp_path / "custom" / "pubrun.bash"
        proc = _run_pubrun("completion", "bash", "--install", "--dest", str(custom))
        assert proc.returncode == 0, proc.stderr
        assert custom.is_file()
        assert "_pubrun_completions" in custom.read_text(encoding="utf-8")

        # Directory destination fails cleanly with exit 1.
        dir_dest = tmp_path / "a_dir"
        dir_dest.mkdir()
        proc_dir = _run_pubrun("completion", "bash", "--install", "--dest", str(dir_dest))
        assert proc_dir.returncode == 1
        assert "directory" in proc_dir.stderr.lower()

        # Symlink destination is refused without mutating the target.
        real_target = tmp_path / "keep.txt"
        real_target.write_text("unchanged", encoding="utf-8")
        sym_dest = tmp_path / "link.bash"
        try:
            sym_dest.symlink_to(real_target)
        except (OSError, NotImplementedError):
            return
        proc_sym = _run_pubrun("completion", "bash", "--install", "--dest", str(sym_dest))
        assert proc_sym.returncode == 1
        assert "symlink" in proc_sym.stderr.lower()
        assert real_target.read_text(encoding="utf-8") == "unchanged"

    def test_dest_without_install_exits_2(self, tmp_path: Path):
        proc = _run_pubrun("completion", "bash", "--dest", str(tmp_path / "out.sh"))
        assert proc.returncode == 2
        assert "--dest requires --install" in proc.stderr

    def test_unknown_shell_exits_2(self):
        proc = _run_pubrun("completion", "tcsh")
        assert proc.returncode == 2

    def test_top_level_help_lists_completion(self):
        proc = _run_pubrun("-h")
        assert proc.returncode == 0
        assert "completion" in proc.stdout
