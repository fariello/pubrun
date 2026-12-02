"""
pubrun.full — Capture everything, including console output, on import.

Usage::

    import pubrun.full as pubrun

Equivalent to the default ``import pubrun`` (auto-start, subprocess spy, signal
handlers, resource monitoring) PLUS it FORCES the console tee on — stdout/stderr
are wrapped and copied to the run directory even though the default
``[console].capture_mode`` is ``"off"``. It is the one-import "capture
everything" preset and the mirror image of ``pubrun.noconsole``.

The import mode is an absolute imperative: ``full`` forces console capture on
regardless of any ``capture_mode`` in a config file or environment variable
(only ``pubrun run --mode ...`` at launch can override the in-code import). The
Jupyter and non-TTY safety guards still apply — in a Jupyter kernel the tee
auto-disables (double-wrapping the notebook's stdout is broken), and a
``non_tty_mode`` override is still honored.
"""
from typing import Any as _Any, List as _List, Optional as _Optional, TYPE_CHECKING
from pubrun._bootstrap import select_mode

if TYPE_CHECKING:
    __version__: str
    __commit__: _Optional[str]

__all__ = [
    "start",
    "stop",
    "annotate",
    "phase",
    "paused",
    "diff",
    "audit_run",
    "tracked_run",
    "get_current_run",
    "report",
    "artifact",
    "print",
    "open",
    "register_file",
    "register_input",
    "register_output",
    "register_metadata",
    "register_seed",
    "subprocess",
    "popen",
    "__version__",
    "__commit__",
]

# Select mode before importing core
_behavior = select_mode("full", "pubrun.full", "explicit")

# Import the full public API
from pubrun.core import (  # noqa: F401, E402
    start,
    stop,
    annotate,
    phase,
    paused,
    diff,
    audit_run,
    tracked_run,
    get_current_run,
    report,
    artifact,
    print,
    open,
    register_file,
    register_input,
    register_output,
    register_metadata,
    register_seed,
    subprocess,
    popen,
    _run_lock,
    _execute_boot_sequence,
)

# Execute boot (auto-start since "full" has auto_start=True)
_execute_boot_sequence(selected_by="pubrun.full")
del _execute_boot_sequence, _behavior

# Populate the parent pubrun namespace
import pubrun as _pkg_module  # noqa: E402
_pkg: _Any = _pkg_module
_pkg.start = start
_pkg.stop = stop
_pkg.annotate = annotate
_pkg.phase = phase
_pkg.paused = paused
_pkg.diff = diff
_pkg.audit_run = audit_run
_pkg.tracked_run = tracked_run
_pkg.get_current_run = get_current_run
# `pubrun.report` is a CallableModule (see pubrun/report/__init__.py): BOTH callable as
# the report() API AND a subpackage exposing pubrun.report.output/checks/diagnostics.
# Import the subpackage so `pubrun.report` resolves to that CallableModule (callable
# and submodule-bearing). Do NOT do `_pkg.report = report` — assigning the plain
# function shadows the subpackage and breaks `import pubrun.report.<submodule>`.
import pubrun.report  # noqa: E402,F401
_pkg.artifact = artifact
_pkg.print = print
_pkg.open = open
_pkg.register_file = register_file
_pkg.register_input = register_input
_pkg.register_output = register_output
_pkg.register_metadata = register_metadata
_pkg.register_seed = register_seed
_pkg.subprocess = subprocess
_pkg.popen = popen
_pkg._run_lock = _run_lock
del _pkg, _pkg_module


def __getattr__(name: str) -> _Any:
    if name in ("__version__", "__commit__"):
        import pubrun as _pkg_root
        return _pkg_root.__getattr__(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> _List[str]:
    return sorted(set(globals()) | set(__all__))
