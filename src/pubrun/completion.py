"""Shell tab-completion script generator and installer for the pubrun CLI.

Introspects the live ``argparse.ArgumentParser`` so generated bash, zsh, fish,
and PowerShell completions stay automatically synchronized with every pubrun
subcommand, flag, and choice list without external dependencies.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

SUPPORTED_SHELLS: Tuple[str, ...] = ("bash", "zsh", "fish", "powershell")
COMMAND_NAMES: Tuple[str, ...] = ("pubrun", "pbr")

# Extra positional keywords accepted by `pubrun show` that are parsed manually
# rather than as argparse subparsers.
_EXTRA_SUBCOMMAND_WORDS: Dict[str, Tuple[str, ...]] = {
    "show": ("logs", "env", "packages", "config", "run", "default"),
    "report": ("logs", "env", "packages", "config", "run", "default"),
}


@dataclass(frozen=True)
class OptionSpec:
    """Metadata for a single CLI option flag."""

    flags: Tuple[str, ...]
    help_text: str = ""
    takes_value: bool = False
    choices: Tuple[str, ...] = ()


@dataclass(frozen=True)
class CommandSpec:
    """Metadata for a CLI subcommand."""

    name: str
    help_text: str = ""
    options: Tuple[OptionSpec, ...] = ()
    subcommands: Tuple[str, ...] = ()
    positional_choices: Tuple[str, ...] = ()


@dataclass(frozen=True)
class CliSpec:
    """Introspected CLI specification extracted from an ArgumentParser."""

    global_options: Tuple[OptionSpec, ...] = field(default_factory=tuple)
    commands: Tuple[CommandSpec, ...] = field(default_factory=tuple)


def _clean_help(text: Optional[str]) -> str:
    if not text or text == argparse.SUPPRESS:
        return ""
    # Normalize whitespace and keep only the first sentence/line for compact menus.
    compact = " ".join(text.split())
    return compact[:120]


def _extract_options(parser: argparse.ArgumentParser) -> Tuple[OptionSpec, ...]:
    specs: List[OptionSpec] = []
    seen_flag_sets: Set[Tuple[str, ...]] = set()
    for action in parser._actions:
        if not action.option_strings:
            continue
        if action.help == argparse.SUPPRESS:
            continue
        flags = tuple(action.option_strings)
        if flags in seen_flag_sets:
            continue
        seen_flag_sets.add(flags)
        takes_value = action.nargs != 0
        raw_choices = getattr(action, "choices", None)
        choices = (
            tuple(str(c) for c in raw_choices)
            if raw_choices is not None
            else ()
        )
        specs.append(
            OptionSpec(
                flags=flags,
                help_text=_clean_help(action.help),
                takes_value=takes_value,
                choices=choices,
            )
        )
    return tuple(specs)


def _extract_nested_subcommands(
    parser: argparse.ArgumentParser, cmd_name: str
) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    nested: List[str] = []
    pos_choices: List[str] = []
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for sub_name in action.choices.keys():
                if sub_name not in nested:
                    nested.append(str(sub_name))
        elif not action.option_strings and action.choices is not None:
            for choice in action.choices:
                s = str(choice)
                if s not in pos_choices:
                    pos_choices.append(s)
    for extra in _EXTRA_SUBCOMMAND_WORDS.get(cmd_name, ()):
        if extra not in nested:
            nested.append(extra)
    return tuple(nested), tuple(pos_choices)


def extract_cli_spec(parser: argparse.ArgumentParser) -> CliSpec:
    """Extract global options and subcommand specs from ``parser``."""
    global_options = _extract_options(parser)
    commands: List[CommandSpec] = []
    help_by_name: Dict[str, str] = {}

    for action in parser._actions:
        if not isinstance(action, argparse._SubParsersAction):
            continue
        for choice_action in getattr(action, "_choices_actions", ()):
            dest = str(getattr(choice_action, "dest", ""))
            chelp = _clean_help(getattr(choice_action, "help", ""))
            if dest:
                help_by_name[dest] = chelp
        for cmd_name, subparser in action.choices.items():
            name_str = str(cmd_name)
            sub_help = help_by_name.get(name_str) or _clean_help(
                subparser.description
            )
            sub_opts = _extract_options(subparser)
            nested_cmds, pos_choices = _extract_nested_subcommands(
                subparser, name_str
            )
            commands.append(
                CommandSpec(
                    name=name_str,
                    help_text=sub_help,
                    options=sub_opts,
                    subcommands=nested_cmds,
                    positional_choices=pos_choices,
                )
            )
    return CliSpec(global_options=global_options, commands=tuple(commands))


def _all_flags(options: Sequence[OptionSpec]) -> List[str]:
    out: List[str] = []
    for opt in options:
        for flag in opt.flags:
            if flag not in out:
                out.append(flag)
    return out


def _escape_single_quoted(text: str) -> str:
    return text.replace("'", "'\\''")


def _escape_zsh_desc(text: str) -> str:
    # Escape backslashes, colons, brackets, and single quotes for zsh _describe.
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("'", "'\\''")
    )


def _escape_fish(text: str) -> str:
    return text.replace("\\", "\\\\").replace("'", "\\'")


def _escape_powershell(text: str) -> str:
    return text.replace("'", "''")


def generate_bash_completion(spec: CliSpec) -> str:
    """Render a standalone bash completion script for ``pubrun`` and ``pbr``."""
    cmd_names = " ".join(c.name for c in spec.commands)
    global_flags = " ".join(_all_flags(spec.global_options))

    case_blocks: List[str] = []
    for cmd in spec.commands:
        words: List[str] = []
        words.extend(cmd.subcommands)
        words.extend(cmd.positional_choices)
        words.extend(_all_flags(cmd.options))
        word_str = " ".join(words)

        choice_cases: List[str] = []
        for opt in cmd.options:
            if opt.choices:
                pat = "|".join(opt.flags)
                vals = " ".join(opt.choices)
                choice_cases.append(
                    f'                {pat})\n'
                    f'                    COMPREPLY=( $(compgen -W "{vals}" -- "${{cur}}") )\n'
                    f'                    return 0\n'
                    f'                    ;;'
                )

        body_lines: List[str] = [f"        {cmd.name})"]
        if choice_cases:
            body_lines.append('            case "${prev}" in')
            body_lines.extend(choice_cases)
            body_lines.append("            esac")
        body_lines.append(
            f'            if [[ "${{cur}}" == -* ]] || [[ -n "{word_str}" ]]; then'
        )
        body_lines.append(
            f'                COMPREPLY=( $(compgen -W "{word_str}" -- "${{cur}}") )'
        )
        body_lines.append("            fi")
        body_lines.append("            return 0")
        body_lines.append("            ;;")
        case_blocks.append("\n".join(body_lines))

    cases_text = "\n".join(case_blocks)
    return (
        "# Bash completion for pubrun (and pbr).\n"
        "# Generated by: pubrun completion bash\n"
        "# Enable in the current shell:  eval \"$(pubrun completion bash)\"\n"
        "\n"
        "_pubrun_completions() {\n"
        "    local cur prev cmd i\n"
        '    cur="${COMP_WORDS[COMP_CWORD]}"\n'
        '    prev=""\n'
        "    if (( COMP_CWORD > 0 )); then\n"
        '        prev="${COMP_WORDS[COMP_CWORD-1]}"\n'
        "    fi\n"
        "\n"
        '    cmd=""\n'
        "    for (( i=1; i<COMP_CWORD; i++ )); do\n"
        '        case "${COMP_WORDS[i]}" in\n'
        "            --)\n"
        "                return 0\n"
        "                ;;\n"
        "            -*)\n"
        "                continue\n"
        "                ;;\n"
        "            *)\n"
        '                cmd="${COMP_WORDS[i]}"\n'
        "                break\n"
        "                ;;\n"
        "        esac\n"
        "    done\n"
        "\n"
        '    if [[ -z "${cmd}" ]]; then\n'
        '        if [[ "${cur}" == -* ]]; then\n'
        f'            COMPREPLY=( $(compgen -W "{global_flags}" -- "${{cur}}") )\n'
        "        else\n"
        f'            COMPREPLY=( $(compgen -W "{cmd_names} {global_flags}" -- "${{cur}}") )\n'
        "        fi\n"
        "        return 0\n"
        "    fi\n"
        "\n"
        '    case "${cmd}" in\n'
        f"{cases_text}\n"
        "    esac\n"
        "    return 0\n"
        "}\n"
        "\n"
        "complete -o default -F _pubrun_completions pubrun pbr\n"
    )


def generate_zsh_completion(spec: CliSpec) -> str:
    """Render a standalone zsh completion script for ``pubrun`` and ``pbr``."""
    cmd_entries: List[str] = []
    for cmd in spec.commands:
        desc = _escape_zsh_desc(cmd.help_text or f"Run pubrun {cmd.name}")
        cmd_entries.append(f"        '{cmd.name}:{desc}'")

    global_specs: List[str] = []
    for opt in spec.global_options:
        desc = _escape_zsh_desc(opt.help_text)
        for flag in opt.flags:
            global_specs.append(f"        '{flag}[{desc}]'")

    case_blocks: List[str] = []
    for cmd in spec.commands:
        arg_lines: List[str] = []
        for opt in cmd.options:
            desc = _escape_zsh_desc(opt.help_text)
            if opt.choices:
                choice_list = " ".join(opt.choices)
                suffix = f":value:({choice_list})"
            elif opt.takes_value:
                suffix = ":value:_files"
            else:
                suffix = ""
            for flag in opt.flags:
                arg_lines.append(f"                '{flag}[{desc}]{suffix}'")
        extra_words = list(cmd.subcommands) + list(cmd.positional_choices)
        if extra_words:
            words_joined = " ".join(extra_words)
            arg_lines.append(f"                '*:argument:({words_joined})'")
        else:
            arg_lines.append("                '*:file:_files'")

        block = (
            f"        {cmd.name})\n"
            "            _arguments -s \\\n"
            + " \\\n".join(arg_lines)
            + "\n            ;;"
        )
        case_blocks.append(block)

    cmds_text = "\n".join(cmd_entries)
    globals_text = " \\\n".join(global_specs)
    cases_text = "\n".join(case_blocks)

    return (
        "#compdef pubrun pbr\n"
        "# Zsh completion for pubrun (and pbr).\n"
        "# Generated by: pubrun completion zsh\n"
        "# Enable in the current shell:  eval \"$(pubrun completion zsh)\"\n"
        "\n"
        "_pubrun() {\n"
        "    local -a commands\n"
        "    commands=(\n"
        f"{cmds_text}\n"
        "    )\n"
        "\n"
        "    local curcontext=\"$curcontext\" state line\n"
        "    typeset -A opt_args\n"
        "\n"
        "    _arguments -C \\\n"
        f"{globals_text} \\\n"
        "        '1:command:->cmds' \\\n"
        "        '*::arg:->args'\n"
        "\n"
        "    case \"$state\" in\n"
        "        cmds)\n"
        "            _describe -t commands 'pubrun command' commands\n"
        "            return\n"
        "            ;;\n"
        "        args)\n"
        "            case \"$line[1]\" in\n"
        f"{cases_text}\n"
        "            esac\n"
        "            ;;\n"
        "    esac\n"
        "}\n"
        "\n"
        "if [ \"$funcstack[1]\" = \"_pubrun\" ]; then\n"
        "    _pubrun \"$@\"\n"
        "elif (( $+functions[compdef] )); then\n"
        "    compdef _pubrun pubrun pbr\n"
        "fi\n"
    )


def generate_fish_completion(spec: CliSpec) -> str:
    """Render a standalone fish completion script for ``pubrun`` and ``pbr``."""
    lines: List[str] = [
        "# Fish completion for pubrun (and pbr).",
        "# Generated by: pubrun completion fish",
        "# Enable in the current shell:  pubrun completion fish | source",
        "",
    ]

    for prog in COMMAND_NAMES:
        lines.append(f"# --- {prog} ---")
        for opt in spec.global_options:
            parts = [f"complete -c {prog} -n '__fish_use_subcommand'"]
            for flag in opt.flags:
                if flag.startswith("--"):
                    parts.append(f"-l '{_escape_fish(flag[2:])}'")
                elif flag.startswith("-") and len(flag) == 2:
                    parts.append(f"-s '{_escape_fish(flag[1:])}'")
            if opt.help_text:
                parts.append(f"-d '{_escape_fish(opt.help_text)}'")
            lines.append(" ".join(parts))

        for cmd in spec.commands:
            desc = _escape_fish(cmd.help_text or f"Run pubrun {cmd.name}")
            lines.append(
                f"complete -c {prog} -n '__fish_use_subcommand' -f -a '{cmd.name}' -d '{desc}'"
            )

        for cmd in spec.commands:
            cond = f"__fish_seen_subcommand_from {cmd.name}"
            for extra in list(cmd.subcommands) + list(cmd.positional_choices):
                lines.append(
                    f"complete -c {prog} -n '{cond}' -f -a '{_escape_fish(extra)}'"
                )
            for opt in cmd.options:
                parts = [f"complete -c {prog} -n '{cond}'"]
                for flag in opt.flags:
                    if flag.startswith("--"):
                        parts.append(f"-l '{_escape_fish(flag[2:])}'")
                    elif flag.startswith("-") and len(flag) == 2:
                        parts.append(f"-s '{_escape_fish(flag[1:])}'")
                if opt.choices:
                    choices_str = _escape_fish(" ".join(opt.choices))
                    parts.append(f"-x -a '{choices_str}'")
                elif opt.takes_value:
                    parts.append("-r")
                if opt.help_text:
                    parts.append(f"-d '{_escape_fish(opt.help_text)}'")
                lines.append(" ".join(parts))
        lines.append("")

    return "\n".join(lines)


def generate_powershell_completion(spec: CliSpec) -> str:
    """Render a standalone PowerShell completion script for ``pubrun`` and ``pbr``."""
    global_items = ", ".join(
        f"'{_escape_powershell(f)}'" for f in _all_flags(spec.global_options)
    )
    cmd_entries: List[str] = []
    for cmd in spec.commands:
        words: List[str] = []
        words.extend(cmd.subcommands)
        words.extend(cmd.positional_choices)
        words.extend(_all_flags(cmd.options))
        words_ps = ", ".join(f"'{_escape_powershell(w)}'" for w in words)

        choice_pairs: List[str] = []
        for opt in cmd.options:
            if opt.choices:
                vals_ps = ", ".join(
                    f"'{_escape_powershell(v)}'" for v in opt.choices
                )
                for flag in opt.flags:
                    choice_pairs.append(
                        f"'{_escape_powershell(flag)}' = @({vals_ps})"
                    )
        choices_map = (
            "@{ " + "; ".join(choice_pairs) + " }" if choice_pairs else "@{}"
        )
        desc = _escape_powershell(cmd.help_text or f"Run pubrun {cmd.name}")
        cmd_entries.append(
            f"    '{_escape_powershell(cmd.name)}' = @{{ "
            f"Description = '{desc}'; "
            f"Words = @({words_ps}); "
            f"Choices = {choices_map} }}"
        )

    cmds_table = "\n".join(cmd_entries)
    return (
        "# PowerShell completion for pubrun (and pbr).\n"
        "# Generated by: pubrun completion powershell\n"
        "# Enable in the current session:  pubrun completion powershell | Out-String | Invoke-Expression\n"
        "\n"
        "$script:__pubrun_global_flags = @(" + global_items + ")\n"
        "$script:__pubrun_commands = @{\n"
        f"{cmds_table}\n"
        "}\n"
        "\n"
        "Register-ArgumentCompleter -Native -CommandName @('pubrun', 'pbr') -ScriptBlock {\n"
        "    param($wordToComplete, $commandAst, $cursorPosition)\n"
        "    $elements = @($commandAst.CommandElements | ForEach-Object { $_.Extent.Text })\n"
        "    $subcmd = $null\n"
        "    for ($i = 1; $i -lt $elements.Count; $i++) {\n"
        "        $tok = $elements[$i]\n"
        "        if ($tok -eq '--') { return }\n"
        "        if ($tok -eq $wordToComplete -and $i -eq ($elements.Count - 1)) { break }\n"
        "        if (-not $tok.StartsWith('-')) {\n"
        "            $subcmd = $tok\n"
        "            break\n"
        "        }\n"
        "    }\n"
        "\n"
        "    if (-not $subcmd) {\n"
        "        $results = @()\n"
        "        foreach ($name in ($script:__pubrun_commands.Keys | Sort-Object)) {\n"
        "            if ($name -like \"$wordToComplete*\") {\n"
        "                $desc = $script:__pubrun_commands[$name].Description\n"
        "                $results += [System.Management.Automation.CompletionResult]::new($name, $name, 'ParameterValue', $desc)\n"
        "            }\n"
        "        }\n"
        "        foreach ($flag in $script:__pubrun_global_flags) {\n"
        "            if ($flag -like \"$wordToComplete*\") {\n"
        "                $results += [System.Management.Automation.CompletionResult]::new($flag, $flag, 'ParameterName', $flag)\n"
        "            }\n"
        "        }\n"
        "        return $results\n"
        "    }\n"
        "\n"
        "    if (-not $script:__pubrun_commands.ContainsKey($subcmd)) { return }\n"
        "    $entry = $script:__pubrun_commands[$subcmd]\n"
        "    $prev = if ($elements.Count -ge 2) {\n"
        "        if ($wordToComplete -ne '') { $elements[$elements.Count - 2] } else { $elements[$elements.Count - 1] }\n"
        "    } else { '' }\n"
        "\n"
        "    if ($entry.Choices.ContainsKey($prev)) {\n"
        "        return $entry.Choices[$prev] | Where-Object { $_ -like \"$wordToComplete*\" } | ForEach-Object {\n"
        "            [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)\n"
        "        }\n"
        "    }\n"
        "\n"
        "    return $entry.Words | Where-Object { $_ -like \"$wordToComplete*\" } | ForEach-Object {\n"
        "        $kind = if ($_.StartsWith('-')) { 'ParameterName' } else { 'ParameterValue' }\n"
        "        [System.Management.Automation.CompletionResult]::new($_, $_, $kind, $_)\n"
        "    }\n"
        "}\n"
    )


def generate_completion_script(
    shell: str, parser: argparse.ArgumentParser
) -> str:
    """Generate a shell completion script for ``shell`` from ``parser``."""
    normalized = shell.strip().lower()
    spec = extract_cli_spec(parser)
    if normalized == "bash":
        return generate_bash_completion(spec)
    if normalized == "zsh":
        return generate_zsh_completion(spec)
    if normalized == "fish":
        return generate_fish_completion(spec)
    if normalized == "powershell":
        return generate_powershell_completion(spec)
    raise ValueError(
        f"Unsupported shell {shell!r}. Expected one of: {', '.join(SUPPORTED_SHELLS)}."
    )


def default_install_path(shell: str) -> Path:
    """Return the standard user-level completion destination path for ``shell``."""
    normalized = shell.strip().lower()
    home = Path.home()
    if normalized == "bash":
        data_home = os.environ.get("XDG_DATA_HOME") or str(home / ".local" / "share")
        return Path(data_home) / "bash-completion" / "completions" / "pubrun"
    if normalized == "zsh":
        data_home = os.environ.get("XDG_DATA_HOME") or str(home / ".local" / "share")
        return Path(data_home) / "zsh" / "site-functions" / "_pubrun"
    if normalized == "fish":
        cfg_home = os.environ.get("XDG_CONFIG_HOME") or str(home / ".config")
        return Path(cfg_home) / "fish" / "completions" / "pubrun.fish"
    if normalized == "powershell":
        if sys.platform == "win32":
            base = os.environ.get("LOCALAPPDATA") or str(home / "AppData" / "Local")
            return Path(base) / "pubrun" / "pubrun-completion.ps1"
        cfg_home = os.environ.get("XDG_CONFIG_HOME") or str(home / ".config")
        return Path(cfg_home) / "pubrun" / "pubrun-completion.ps1"
    raise ValueError(
        f"Unsupported shell {shell!r}. Expected one of: {', '.join(SUPPORTED_SHELLS)}."
    )


def install_completion_script(
    shell: str,
    parser: argparse.ArgumentParser,
    dest: Optional[Path] = None,
) -> Tuple[Path, str]:
    """Atomically write the completion script for ``shell`` and return ``(path, activation_hint)``."""
    normalized = shell.strip().lower()
    script = generate_completion_script(normalized, parser)
    target = Path(dest).expanduser() if dest is not None else default_install_path(normalized)

    if target.is_symlink():
        raise OSError(f"Refusing to overwrite symlink: {target}")
    if target.exists() and target.is_dir():
        raise IsADirectoryError(f"Destination is a directory: {target}")

    parent = target.parent
    parent.mkdir(parents=True, exist_ok=True)
    if parent.is_symlink():
        raise OSError(f"Refusing to write into symlinked directory: {parent}")

    fd, tmp_name = tempfile.mkstemp(prefix=".pubrun-completion-", dir=str(parent))
    tmp_path = Path(tmp_name)
    replaced = False
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(script)
            fh.flush()
        os.replace(str(tmp_path), str(target))
        replaced = True
    finally:
        if not replaced:
            try:
                tmp_path.unlink()
            except OSError:
                pass

    if normalized == "bash":
        hint = (
            "Bash loads this file automatically when bash-completion is enabled "
            f"(otherwise add `source \"{target}\"` to ~/.bashrc)."
        )
    elif normalized == "zsh":
        hint = (
            f"Ensure `{target.parent}` is on your `fpath` before `compinit` in ~/.zshrc "
            f"(for example: `fpath=(\"{target.parent}\" $fpath); autoload -Uz compinit && compinit`)."
        )
    elif normalized == "fish":
        hint = "Fish loads completions from this directory automatically in new shells."
    else:
        hint = f'Add `. "{target}"` to your PowerShell $PROFILE to enable completions automatically.'

    return target, hint
