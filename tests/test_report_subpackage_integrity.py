"""Regression tests for the `pubrun.report` callable-subpackage collision, and a
generalized guard against a whole CLASS of bugs: an import-mode module shadowing a
pubrun *subpackage* by binding a same-named attribute on the top-level package.

The specific bug: every mode module (auto/noauto/full/nopatch/noconsole/minimal) and
the deferred `__init__` used to do `pubrun.report = report`, overwriting the
`pubrun.report` CallableModule subpackage with the plain report() function. After that,
`import pubrun.report.diagnostics` (and .output/.checks) raised ImportError, because the
`pubrun.report` attribute was a function, not the subpackage. `pubrun.report` is designed
to be BOTH: callable as the report() API *and* a subpackage exposing submodules.

Each test runs in a fresh subprocess so import-mode selection (which is process-global
and first-wins) is isolated per mode.
"""
import os
from pathlib import Path
import subprocess
import sys

import pytest

_SRC_DIR = str(Path(__file__).resolve().parent.parent / "src")

# The public capture-related submodules that must remain importable regardless of mode.
_REPORT_SUBMODULES = [
    "output",
    "checks",
    "crash_diag",
    "diagnostics",
    "json_output",
    "methods",
    "utils",
    "reproducibility",
]

# Report-time engines that tracked scripts must never pay for at import time.
_REPORT_ONLY_MODULES = [
    "pubrun.report.checks",
    "pubrun.report.crash_diag",
    "pubrun.report.json_output",
    "pubrun.report.reproducibility",
    "pubrun.reconcile",
]

_MODES = ["auto", "noauto", "full", "nopatch", "noconsole", "minimal"]


def _run(code: str, cwd=None) -> subprocess.CompletedProcess:
    clean_env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
    existing_pp = clean_env.get("PYTHONPATH", "")
    clean_env["PYTHONPATH"] = f"{_SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else _SRC_DIR
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=cwd,
        env=clean_env,
        capture_output=True, text=True, timeout=120,
    )


@pytest.mark.parametrize("mode", _MODES)
def test_report_is_callable_and_subpackage_under_every_mode(mode, tmp_path):
    """After `import pubrun.<mode>`, `pubrun.report` must be callable AND every
    report submodule must still import."""
    submods = ", ".join(f"'{s}'" for s in _REPORT_SUBMODULES)
    report_only = ", ".join(f"'{m}'" for m in _REPORT_ONLY_MODULES)
    code = f"""
import importlib, sys
import pubrun.{mode} as pubrun
import pubrun as base

# 0. Selecting a mode does not load the report-time assessment engines.
_loaded = [m for m in [{report_only}] if m in sys.modules]
assert not _loaded, "report-only modules loaded at import under mode {mode}: " + repr(_loaded)

# 1. Callable report() API still works.
assert callable(base.report), "pubrun.report is not callable under mode {mode}"

# 2. The subpackage and its submodules still import (the shadowing regression).
for name in [{submods}]:
    importlib.import_module("pubrun.report." + name)

# 3. A live run does not corrupt subpackage access afterwards.
assert hasattr(pubrun, "start") and hasattr(pubrun, "stop")
t = pubrun.start()
assert t is not None
pubrun.stop()
importlib.import_module("pubrun.report.diagnostics")
print("OK")
"""
    r = _run(code, cwd=tmp_path)
    assert r.returncode == 0, f"mode {mode} failed:\nSTDOUT:{r.stdout}\nSTDERR:{r.stderr}"
    assert "OK" in r.stdout


@pytest.mark.parametrize("mode", _MODES)
def test_no_mode_module_shadows_a_pubrun_subpackage(mode, tmp_path):
    """Generalized guard: after selecting a mode, no top-level `pubrun` attribute that
    shares a name with a real subpackage may be a non-module that hides it.

    Catches the whole bug class (not just `report`): if a future mode module does
    `pubrun.<name> = <func>` where `pubrun.<name>` is also a subpackage, the subpackage
    becomes unimportable. We assert every actual subpackage remains importable as a module.
    """
    code = f"""
import importlib, pkgutil, types
import pubrun.{mode} as _mode
import pubrun

# Discover real subpackages/submodules shipped under pubrun/.
subpkgs = [m.name for m in pkgutil.iter_modules(pubrun.__path__)]
broken = []
for name in subpkgs:
    try:
        mod = importlib.import_module("pubrun." + name)
        if not isinstance(mod, types.ModuleType):
            broken.append((name, "not-a-module"))
    except Exception as e:
        broken.append((name, repr(e)))
assert not broken, "shadowed/broken subpackages under mode {mode}: " + repr(broken)
print("OK")
"""
    r = _run(code, cwd=tmp_path)
    assert r.returncode == 0, f"mode {mode} failed:\nSTDOUT:{r.stdout}\nSTDERR:{r.stderr}"
    assert "OK" in r.stdout


def test_bare_import_pubrun_isolates_report_only_modules(tmp_path):
    """Bare ``import pubrun`` (the root-import branch in ``pubrun/__init__.py``)
    must not eagerly load report-only modules while keeping ``pubrun.report``
    callable and its submodules importable."""
    submods = ", ".join(f"'{s}'" for s in _REPORT_SUBMODULES)
    report_only = ", ".join(f"'{m}'" for m in _REPORT_ONLY_MODULES)
    code = f"""
import importlib, sys
import pubrun

_loaded = [m for m in [{report_only}] if m in sys.modules]
assert not _loaded, "report-only modules loaded on bare import pubrun: " + repr(_loaded)
assert callable(pubrun.report), "pubrun.report is not callable after bare import pubrun"

for name in [{submods}]:
    importlib.import_module("pubrun.report." + name)

if pubrun.get_current_run() is not None:
    pubrun.stop()
print("OK")
"""
    r = _run(code, cwd=tmp_path)
    assert r.returncode == 0, f"bare import pubrun failed:\nSTDOUT:{r.stdout}\nSTDERR:{r.stderr}"
    assert "OK" in r.stdout


def test_report_call_and_submodule_coexist_same_process(tmp_path):
    """In one process: call pubrun.report() AND import a report submodule, in both
    orders, to prove they coexist (the exact interaction the regression broke)."""
    code = """
import pubrun.noauto as pubrun
# submodule first, then call
import pubrun.report.output  # noqa
import pubrun as base
t = pubrun.start()
base.report("metric", {"acc": 0.9})
pubrun.stop()
# submodule import AGAIN after a full run cycle
import importlib
importlib.import_module("pubrun.report.diagnostics")
importlib.import_module("pubrun.report.checks")
json_out = importlib.import_module("pubrun.report.json_output")
assert callable(json_out.emit_json)
repro = importlib.import_module("pubrun.report.reproducibility")
assert callable(repro.assess_run)
print("OK")
"""
    r = _run(code, cwd=tmp_path)
    assert r.returncode == 0, f"failed:\nSTDOUT:{r.stdout}\nSTDERR:{r.stderr}"
    assert "OK" in r.stdout
