"""
pubrun.noconsole - Auto-start tracking while forbidding console stream wrapping.

Usage::

    import pubrun.noconsole as pubrun

    # Telemetry tracking starts automatically; stdout and stderr stay unwrapped.
    pubrun.print("Logged explicitly to stdout.log without wrapping sys.stdout")

Starts tracking automatically on import with subprocess interception, signal
handlers, and background resource monitoring active, while forbidding console
stream wrapping regardless of ``[console].capture_mode``.

How ``noconsole`` compares with the other import modes:

- ``auto`` (default ``import pubrun``): auto-starts and permits console stream
  wrapping when ``[console].capture_mode`` is configured.
- ``full``: auto-starts and forces console stream wrapping on.
- ``noauto``: loads the API without auto-starting; permits console wrapping once
  ``pubrun.start()`` is called.
- ``nopatch``: auto-starts while skipping both subprocess and console patches
  (keeps signal handlers active).
- ``minimal``: disables auto-start, subprocess, console, and signal hooks.

Even though ``sys.stdout`` and ``sys.stderr`` are never wrapped in this mode,
``pubrun.print()`` still appends to ``stdout.log`` in the active run directory.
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
_behavior = select_mode("noconsole", "pubrun.noconsole", "explicit")

# Import the full public API (must match the top-level `import pubrun` surface,
# so `import pubrun.noconsole as pubrun` exposes the same names).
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
)
from pubrun.core import _execute_boot_sequence as _boot  # noqa: E402

# Execute boot — since auto_start is True for noconsole, it will auto-start tracking
_boot(selected_by="pubrun.noconsole")
del _boot, _behavior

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
