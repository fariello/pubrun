#!/usr/bin/env python3
"""Local, non-publishing scaling benchmark for pubrun (standard library only).

Measures five high-volume scaling scenarios locally on Python 3.8+:

1. ``file_io``: ``pubrun.core.open`` and ``pubrun.core.register_input`` across
   1,000 distinct files (200 with ``--quick``) inside an ephemeral active run
   (``level="stat"``).
2. ``run_scan_lookup``: ``pubrun.status.scan_runs(..., keep_manifest=False)``
   and ``pubrun.status.find_run(..., runs=...)`` across 1,000 synthetic run
   directories (100 with ``--quick``), including manifest parse counts.
3. ``inactive_hot_path``: 10,000 calls each (1,000 with ``--quick``) to
   ``pubrun.core.annotate`` and ``pubrun.core.print`` (redirected to
   ``io.StringIO``) with no active run.
4. ``large_manifest_diff``: ``pubrun.analysis.diff.compare_manifests`` at
   ``"standard"`` and ``"deep"`` depth plus
   ``pubrun.analysis.render._format_array_diff`` on 500 packages, 500
   environment variables, and 1,000-element rearranged arrays (100 and 200 with
   ``--quick``).
5. ``bundle_redact_and_verify``: ``redact_manifest_for_bundle``,
   ``redact_events_jsonl_for_bundle``, ``redact_text_for_bundle``,
   ``check_manifest_share_safe``, and ``check_text_share_safe`` on a synthetic
   manifest (~200 env vars, ~100 packages), 1,000 events (100 with ``--quick``),
   and 5,000 log lines (500 with ``--quick``) under ``few_needles`` and
   ``many_needles`` identity contexts, with SHA-256 output digests.

Strictly local and non-publishing: never invokes ``gh``, ``git push``, or batch
schedulers. Scrubs hostname, username, home directory, ``--workdir``, and
repository root paths from Markdown stdout and optional ``--json-out`` output,
and validates emitted output with ``benchmarks/share_safety.py::check_share_safe_text``
before printing or writing.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import platform
import re
import shutil
import statistics
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
_SRC_ROOT = _REPO_ROOT / "src"

if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if str(_SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRC_ROOT))

# Select minimal mode before importing pubrun.* so this benchmark script never
# auto-starts an implicit tracking session in the repo checkout.
import pubrun.minimal  # noqa: E402, F401
import share_safety as _share_safety  # noqa: E402
import startup_breakdown as _sb  # noqa: E402

SCHEMA_VERSION = "pubrun-scaling-bench/1"
SCENARIO_NAMES: Tuple[str, ...] = (
    "file_io",
    "run_scan_lookup",
    "inactive_hot_path",
    "large_manifest_diff",
    "bundle_redact_and_verify",
)
_REDACTED = "<redacted>"
_PROTECTED_RE = re.compile(
    "(" + re.escape(_REDACTED) + "|" + re.escape(SCHEMA_VERSION) + ")"
)
_SCRUB_SKIP_KEYS = frozenset(
    {
        "schema_version",
        "started_at_utc",
        "finished_at_utc",
        "mode",
        "python_version",
        "python_implementation",
        "architecture",
        "pubrun_version",
        "git_revision",
        "workdir_kind",
        "workdir_fstype",
        "fstype",
        "status",
    }
)


def _median_ms(samples_ms: Sequence[float]) -> float:
    return round(float(statistics.median(samples_ms)), 3) if samples_ms else 0.0


def _total_ms(samples_ms: Sequence[float]) -> float:
    return round(float(sum(samples_ms)), 3)


def _bench_file_io(work_root: Path, file_count: int, rounds: int) -> Dict[str, Any]:
    """Measure pubrun.open and pubrun.register_input on distinct files."""
    from pubrun import core

    data_dir = work_root / "file_io_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    open_paths: List[Path] = []
    reg_paths: List[Path] = []
    for i in range(file_count):
        p_open = data_dir / f"open_{i:04d}.txt"
        p_open.write_text(f"open payload {i}\n", encoding="utf-8")
        open_paths.append(p_open)
        p_reg = data_dir / f"reg_{i:04d}.txt"
        p_reg.write_text(f"reg payload {i}\n", encoding="utf-8")
        reg_paths.append(p_reg)

    base_overrides: Dict[str, Any] = {
        "core": {"artifact_durability": "atomic"},
        "capture": {
            "file_io": {
                "level": "stat",
                "max_tracked_files": max(5000, file_count * 2),
            },
            "hardware": {"depth": "off"},
            "packages": {"mode": "off"},
            "git": {"depth": "off"},
            "environment": {"mode": "off"},
            "resources": {"depth": "off"},
            "subprocesses": {"enabled": False},
            "signals": {"enabled": False},
        },
        "console": {"capture_mode": "off"},
    }

    def _run_open_pass(paths: Sequence[Path], run_out: Path) -> Tuple[float, int]:
        overrides = dict(base_overrides)
        overrides["output_dir"] = str(run_out)
        run = core.start(**overrides)
        try:
            t0 = time.perf_counter()
            for p in paths:
                with core.open(p, "r", encoding="utf-8") as fh:
                    fh.read()
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            data_files = getattr(run, "data_files", None) or {}
            tracked = len(data_files.get("inputs", []))
            return elapsed_ms, tracked
        finally:
            core.stop()

    def _run_register_pass(paths: Sequence[Path], run_out: Path) -> Tuple[float, int]:
        overrides = dict(base_overrides)
        overrides["output_dir"] = str(run_out)
        run = core.start(**overrides)
        try:
            t0 = time.perf_counter()
            for p in paths:
                core.register_input(p, level="stat")
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            data_files = getattr(run, "data_files", None) or {}
            tracked = len(data_files.get("inputs", []))
            return elapsed_ms, tracked
        finally:
            core.stop()

    # Warm-up pass (small subset) to load lazy modules and warm OS page cache.
    warm_n = min(10, file_count)
    _run_open_pass(open_paths[:warm_n], work_root / "file_io_runs_warm_open")
    _run_register_pass(reg_paths[:warm_n], work_root / "file_io_runs_warm_reg")

    open_samples: List[float] = []
    reg_samples: List[float] = []
    open_tracked = 0
    reg_tracked = 0
    for r in range(rounds):
        o_ms, open_tracked = _run_open_pass(
            open_paths, work_root / f"file_io_runs_open_{r}"
        )
        open_samples.append(o_ms)
        r_ms, reg_tracked = _run_register_pass(
            reg_paths, work_root / f"file_io_runs_reg_{r}"
        )
        reg_samples.append(r_ms)

    open_med = _median_ms(open_samples)
    reg_med = _median_ms(reg_samples)
    scale = 1000.0 / float(file_count)
    return {
        "file_count": file_count,
        "rounds": rounds,
        "open_median_ms": open_med,
        "open_elapsed_ms": _total_ms(open_samples),
        "open_ms_per_1000": round(open_med * scale, 3),
        "open_tracked_records": open_tracked,
        "register_input_median_ms": reg_med,
        "register_input_elapsed_ms": _total_ms(reg_samples),
        "register_input_ms_per_1000": round(reg_med * scale, 3),
        "register_input_tracked_records": reg_tracked,
        "total_elapsed_ms": round(open_med + reg_med, 3),
    }


def _bench_run_scan_lookup(work_root: Path, run_count: int, rounds: int) -> Dict[str, Any]:
    """Measure scan_runs(keep_manifest=False) and find_run(..., runs=...)."""
    from pubrun import status as status_mod

    runs_dir = work_root / "synthetic_runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    base_ts = 1790000000.0
    target_id = ""
    for i in range(run_count):
        run_id = f"ab{i:06x}"
        if i == run_count // 2:
            target_id = run_id
        rdir = runs_dir / f"pubrun-bench_script-20261127-120000-{run_id}"
        rdir.mkdir()
        manifest = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "run": {"run_id": run_id},
            "status": {"outcome": "completed"},
            "timing": {
                "started_at_utc": base_ts + float(i),
                "ended_at_utc": base_ts + float(i) + 1.25,
                "elapsed_seconds": 1.25,
                "workload_seconds": 1.25,
                "duration_clock": "monotonic",
                "elapsed_basis": "workload",
            },
            "invocation": {
                "script": {"basename": "bench_script.py"},
                "argv": ["bench_script.py", "--step", str(i)],
            },
            "signals": {"exit_code": 0, "signals_received": []},
            "git": {"commit": "abcdef1234567890"},
            "host": {"hostname": "bench-host"},
            "process": {"pid": 10000 + i},
        }
        (rdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    # Warm-up pass
    warm_runs = status_mod.scan_runs(str(runs_dir), keep_manifest=False)
    status_mod.find_run(target_id, str(runs_dir), runs=warm_runs)
    status_mod.find_run("1", str(runs_dir), runs=warm_runs)
    status_mod.find_run(target_id, str(runs_dir))

    scan_samples: List[float] = []
    find_id_samples: List[float] = []
    find_recency_samples: List[float] = []
    find_direct_samples: List[float] = []
    scanned_count = 0

    for _ in range(rounds):
        t0 = time.perf_counter()
        runs = status_mod.scan_runs(str(runs_dir), keep_manifest=False)
        scan_samples.append((time.perf_counter() - t0) * 1000.0)
        scanned_count = len(runs)

        t1 = time.perf_counter()
        hit_id = status_mod.find_run(target_id, str(runs_dir), runs=runs)
        find_id_samples.append((time.perf_counter() - t1) * 1000.0)
        if hit_id is None or hit_id.run_id != target_id:
            raise RuntimeError("find_run(exact_id, runs=...) failed to locate synthetic run")

        t2 = time.perf_counter()
        hit_rec = status_mod.find_run("1", str(runs_dir), runs=runs)
        find_recency_samples.append((time.perf_counter() - t2) * 1000.0)
        if hit_rec is None:
            raise RuntimeError("find_run('1', runs=...) failed to locate most recent run")

        t3 = time.perf_counter()
        hit_direct = status_mod.find_run(target_id, str(runs_dir))
        find_direct_samples.append((time.perf_counter() - t3) * 1000.0)
        if hit_direct is None or hit_direct.run_id != target_id:
            raise RuntimeError("find_run(exact_id) fast path failed to locate synthetic run")

    # Dedicated instrumented pass (outside timed loops) to count manifest parses.
    orig_json_load = status_mod.json.load
    parse_counter = [0]

    def _counting_load(*args: Any, **kwargs: Any) -> Any:
        parse_counter[0] += 1
        return orig_json_load(*args, **kwargs)

    status_mod.json.load = _counting_load  # type: ignore[assignment]
    try:
        parse_counter[0] = 0
        counted_runs = status_mod.scan_runs(str(runs_dir), keep_manifest=False)
        scan_parses = parse_counter[0]

        parse_counter[0] = 0
        status_mod.find_run(target_id, str(runs_dir), runs=counted_runs)
        status_mod.find_run("1", str(runs_dir), runs=counted_runs)
        find_with_runs_parses = parse_counter[0]

        parse_counter[0] = 0
        status_mod.find_run(target_id, str(runs_dir))
        find_direct_parses = parse_counter[0]
    finally:
        status_mod.json.load = orig_json_load  # type: ignore[assignment]

    scan_med = _median_ms(scan_samples)
    find_id_med = _median_ms(find_id_samples)
    find_rec_med = _median_ms(find_recency_samples)
    find_direct_med = _median_ms(find_direct_samples)
    return {
        "run_count": run_count,
        "scanned_count": scanned_count,
        "rounds": rounds,
        "scan_median_ms": scan_med,
        "scan_elapsed_ms": _total_ms(scan_samples),
        "scan_ms_per_1000": round(scan_med * (1000.0 / float(run_count)), 3),
        "find_exact_id_with_runs_median_ms": find_id_med,
        "find_recency_with_runs_median_ms": find_rec_med,
        "find_exact_id_direct_median_ms": find_direct_med,
        "scan_manifest_parses": scan_parses,
        "find_with_runs_manifest_parses": find_with_runs_parses,
        "find_direct_manifest_parses": find_direct_parses,
    }


def _bench_inactive_hot_path(call_count: int, rounds: int) -> Dict[str, Any]:
    """Measure inactive pubrun.annotate and pubrun.print calls with no active run."""
    from pubrun import core

    if core.get_current_run() is not None:
        core.stop()

    # Warm-up
    warm_buf = io.StringIO()
    for i in range(min(50, call_count)):
        core.annotate("warmup", step=i)
        core.print("warmup", i, file=warm_buf)

    annotate_samples: List[float] = []
    print_samples: List[float] = []

    for _ in range(rounds):
        t0 = time.perf_counter()
        for i in range(call_count):
            core.annotate("bench_step", step=i)
        annotate_samples.append((time.perf_counter() - t0) * 1000.0)

        buf = io.StringIO()
        t1 = time.perf_counter()
        for i in range(call_count):
            core.print("bench_line", i, file=buf)
        print_samples.append((time.perf_counter() - t1) * 1000.0)

    ann_med = _median_ms(annotate_samples)
    prt_med = _median_ms(print_samples)
    return {
        "call_count": call_count,
        "rounds": rounds,
        "annotate_median_ms": ann_med,
        "annotate_elapsed_ms": _total_ms(annotate_samples),
        "annotate_us_per_call": round((ann_med * 1000.0) / float(call_count), 3),
        "print_median_ms": prt_med,
        "print_elapsed_ms": _total_ms(print_samples),
        "print_us_per_call": round((prt_med * 1000.0) / float(call_count), 3),
    }


def _bench_large_manifest_diff(
    pkg_count: int, env_count: int, array_len: int, rounds: int
) -> Dict[str, Any]:
    """Measure compare_manifests (standard & deep) and _format_array_diff."""
    from pubrun.analysis.diff import compare_manifests
    from pubrun.analysis.render import _format_array_diff
    from pubrun.config import load_default_config

    defaults = load_default_config()
    standard_ignores = list((defaults.get("diff") or {}).get("ignore_standard") or [])

    pkgs_a = [
        {"name": f"pkg-{i:04d}", "version": f"1.{i % 20}.0"}
        for i in range(pkg_count)
    ]
    pkgs_b = [
        {
            "name": f"pkg-{i:04d}",
            "version": f"1.{i % 20}.{1 if i % 10 == 0 else 0}",
        }
        for i in range(pkg_count)
    ]
    pkgs_b.append({"name": "pkg-added-extra", "version": "2.0.0"})

    env_a = [
        {"name": f"BENCH_VAR_{i:04d}", "value": f"val-{i}"}
        for i in range(env_count)
    ]
    env_b = [
        {
            "name": f"BENCH_VAR_{i:04d}",
            "value": f"val-{i}-changed" if i % 15 == 0 else f"val-{i}",
        }
        for i in range(env_count)
    ]

    arr_a = [f"item-{i:04d}" for i in range(array_len)]
    # Rearrange blocks, remove a few, and add a few items.
    pivot = array_len // 2
    arr_b = arr_a[pivot:] + arr_a[:pivot]
    if len(arr_b) >= 4:
        arr_b = arr_b[2:] + ["item-added-1", "item-added-2"]

    manifest_a: Dict[str, Any] = {
        "schema_version": "1.0",
        "run": {"run_id": "aaaa0001"},
        "host": {"os_name": "Linux", "hostname": "bench-a"},
        "timing": {"started_at_utc": 1790000000.0, "elapsed_seconds": 12.3},
        "invocation": {
            "script": {"basename": "train.py"},
            "argv": ["train.py", "--epochs", "10"],
        },
        "packages": {"records": pkgs_a},
        "environment": {"variables": env_a},
        "custom": {"array": arr_a},
    }
    manifest_b: Dict[str, Any] = {
        "schema_version": "1.0",
        "run": {"run_id": "bbbb0002"},
        "host": {"os_name": "Linux", "hostname": "bench-b"},
        "timing": {"started_at_utc": 1790000100.0, "elapsed_seconds": 12.8},
        "invocation": {
            "script": {"basename": "train.py"},
            "argv": ["train.py", "--epochs", "20"],
        },
        "packages": {"records": pkgs_b},
        "environment": {"variables": env_b},
        "custom": {"array": arr_b},
    }

    set_a = set(arr_a)
    set_b = set(arr_b)
    added_items = [x for x in arr_b if x not in set_a]
    removed_items = [x for x in arr_a if x not in set_b]
    common_a = [x for x in arr_a if x in set_b]
    common_b = [x for x in arr_b if x in set_a]

    # Warm-up
    compare_manifests(manifest_a, manifest_b, ignores=standard_ignores, depth="standard")
    compare_manifests(manifest_a, manifest_b, ignores=[], depth="deep")
    _format_array_diff(arr_b, True, added_items, removed_items, common_a, common_b, False)

    std_samples: List[float] = []
    deep_samples: List[float] = []
    arr_samples: List[float] = []
    std_changes = 0
    deep_changes = 0

    for _ in range(rounds):
        t0 = time.perf_counter()
        diff_std = compare_manifests(
            manifest_a, manifest_b, ignores=standard_ignores, depth="standard"
        )
        std_samples.append((time.perf_counter() - t0) * 1000.0)
        std_changes = (
            len(diff_std["added"]) + len(diff_std["removed"]) + len(diff_std["modified"])
        )

        t1 = time.perf_counter()
        diff_deep = compare_manifests(manifest_a, manifest_b, ignores=[], depth="deep")
        deep_samples.append((time.perf_counter() - t1) * 1000.0)
        deep_changes = (
            len(diff_deep["added"]) + len(diff_deep["removed"]) + len(diff_deep["modified"])
        )

        t2 = time.perf_counter()
        _format_array_diff(arr_b, True, added_items, removed_items, common_a, common_b, False)
        arr_samples.append((time.perf_counter() - t2) * 1000.0)

    std_med = _median_ms(std_samples)
    deep_med = _median_ms(deep_samples)
    arr_med = _median_ms(arr_samples)
    return {
        "package_count": pkg_count,
        "env_count": env_count,
        "array_length": array_len,
        "rounds": rounds,
        "standard_diff_median_ms": std_med,
        "standard_diff_elapsed_ms": _total_ms(std_samples),
        "standard_diff_changes": std_changes,
        "deep_diff_median_ms": deep_med,
        "deep_diff_elapsed_ms": _total_ms(deep_samples),
        "deep_diff_changes": deep_changes,
        "array_diff_median_ms": arr_med,
        "array_diff_elapsed_ms": _total_ms(arr_samples),
        "array_diff_us_per_element": round((arr_med * 1000.0) / float(array_len), 3),
    }


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _bench_bundle_redact_and_verify(
    line_count: int, event_count: int, rounds: int
) -> Dict[str, Any]:
    """Measure bundle redaction and share-safety scanning under few and many identity needles."""
    from pubrun.bundle.redact import (
        redact_events_jsonl_for_bundle,
        redact_manifest_for_bundle,
        redact_text_for_bundle,
    )
    from pubrun.bundle.share_safety import (
        IdentityContext,
        check_manifest_share_safe,
        check_text_share_safe,
    )

    def _synth_home(user: str) -> str:
        return "/" + "home" + "/" + user

    def _synth_tok(prefix: str, fill: str, count: int = 24) -> str:
        return prefix + (fill * count)

    base_user = "benchuser00"
    base_hosts = (
        "hpcnode00.cluster.invalid",
        "hpcnode00",
        "login01.cluster.invalid",
    )
    base_homes = (
        _synth_home(base_user),
        "/" + "Users" + "/" + base_user,
        "C:\\" + "Users\\" + base_user,
    )
    extra_lit = "proj-secret-literal-9942"

    extra_users = tuple(f"benchuser{i:02d}" for i in range(1, 21))
    extra_hosts = tuple(
        f"hpcnode{i:02d}.cluster.invalid" if i % 2 == 0 else f"hpcnode{i:02d}"
        for i in range(1, 41)
    )
    extra_homes = tuple(_synth_home(f"benchuser{i:02d}") for i in range(1, 21))

    few_ctx = IdentityContext(
        home_dirs=base_homes,
        usernames=(base_user,),
        hostnames=base_hosts,
        extra_literals=(extra_lit,),
    )
    many_ctx = IdentityContext(
        home_dirs=base_homes + extra_homes,
        usernames=(base_user,) + extra_users,
        hostnames=base_hosts + extra_hosts,
        extra_literals=(extra_lit,),
    )

    tok_ghp = _synth_tok("ghp_", "a", 24)
    tok_sk = _synth_tok("sk-", "b", 24)
    base_home = base_homes[0]
    base_host = base_hosts[0]

    env_vars: List[Dict[str, Any]] = [
        {"name": "HOME", "value": {"representation": "plain", "value": base_home}},
        {"name": "USER", "value": {"representation": "plain", "value": base_user}},
        {"name": "HOSTNAME", "value": {"representation": "plain", "value": base_host}},
        {"name": "API_TOKEN", "value": {"representation": "plain", "value": tok_sk}},
    ]
    for i in range(196):
        val = f"val-{i:04d}-alpha"
        if i == 17:
            val = f"data at {base_home}/datasets/d{i}"
        elif i == 53:
            val = f"tag-{extra_lit}-ok"
        env_vars.append(
            {
                "name": f"BENCH_ENV_{i:03d}",
                "value": {"representation": "plain", "value": val},
            }
        )

    pkg_records = [
        {
            "name": f"synth-pkg-{i:03d}",
            "version": f"1.{i % 20}.{i % 5}",
            "location": f"{base_home}/venv/lib/python3.12/site-packages",
        }
        for i in range(100)
    ]

    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": "20261128_120000_abcd1234",
            "run_label": f"training run by {base_user} on {base_host}",
            "group_id": "perf-study-01",
            "library_version": "1.4.0",
            "capture_state": {"status": "complete"},
        },
        "timing": {
            "started_at_utc": 1732795200.0,
            "ended_at_utc": 1732795242.0,
            "elapsed_seconds": 42.0,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
            "capture_state": {"status": "complete"},
        },
        "host": {
            "os_name": "Linux",
            "hostname": base_host,
            "capture_state": {"status": "complete"},
        },
        "process": {
            "pid": 12345,
            "ppid": 1000,
            "user": {
                "username": {"representation": "plain", "value": base_user},
                "uid": 1000,
                "gid": 1000,
            },
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "argv": [
                f"{base_home}/proj/train.py",
                "--epochs",
                "10",
                "--host",
                base_host,
            ],
            "command_line": (
                f"python {base_home}/proj/train.py --epochs 10 --host {base_host}"
            ),
            "entrypoint_type": "script",
            "script": {
                "path": f"{base_home}/proj/train.py",
                "real_path": f"{base_home}/proj/train.py",
                "basename": "train.py",
            },
            "working_directory": {
                "path": f"{base_home}/proj",
                "real_path": f"{base_home}/proj",
            },
            "capture_state": {"status": "complete"},
        },
        "capture": {
            "output_base_dir": f"{base_home}/runs",
            "run_dir": f"{base_home}/runs/run-01",
            "console_capture_mode": "standard",
            "capture_state": {"status": "complete"},
        },
        "status": {
            "outcome": "completed",
            "exit_code": 0,
            "capture_state": {"status": "complete"},
        },
        "environment": {"variables": env_vars},
        "packages": {"records": pkg_records},
    }

    event_lines: List[str] = []
    for i in range(event_count):
        if i % 100 == 0:
            msg = f"checkpoint saved to {base_home}/ckpt/step_{i:04d}.pt by {base_user}"
        elif i % 100 == 50:
            msg = f"worker {base_host} synced token {tok_ghp} literal {extra_lit}"
        else:
            msg = f"step={i:04d} loss={0.5 / (1 + i):.6f} lr=0.0010 batch=64"
        event_lines.append(
            json.dumps(
                {
                    "event": "annotate",
                    "seq": i,
                    "ts": 1732795200.0 + float(i) * 0.01,
                    "data": {"step": i, "message": msg},
                },
                sort_keys=True,
            )
        )
    events_jsonl = "\n".join(event_lines) + "\n"

    log_lines: List[str] = []
    for i in range(line_count):
        mod = i % 100
        if mod == 0:
            rem = (i // 100) % 4
            if rem == 0:
                line = f"2026-11-28T12:00:{i % 60:02d}Z INFO owner={base_user} step={i:05d}"
            elif rem == 1:
                line = f"2026-11-28T12:00:{i % 60:02d}Z INFO host={base_host} step={i:05d}"
            elif rem == 2:
                line = f"2026-11-28T12:00:{i % 60:02d}Z INFO checkpoint={base_home}/ckpt/s{i:05d}.pt"
            else:
                line = f"2026-11-28T12:00:{i % 60:02d}Z INFO auth={tok_ghp} step={i:05d}"
        else:
            line = (
                f"2026-11-28T12:00:{i % 60:02d}Z INFO step={i:05d} "
                f"loss={0.5 / (1 + i):.6f} lr=0.0010 batch=64 throughput=128.4 samples/s"
            )
        log_lines.append(line)
    log_text = "\n".join(log_lines) + "\n"

    def _run_context(ctx: IdentityContext) -> Dict[str, Any]:
        # Warm-up pass
        warm_man, _ = redact_manifest_for_bundle(manifest, identity=ctx)
        redact_events_jsonl_for_bundle(events_jsonl, identity=ctx)
        warm_log = redact_text_for_bundle(log_text, identity=ctx)
        check_manifest_share_safe(warm_man, identity=ctx)
        check_text_share_safe(warm_log, identity=ctx)

        rm_samples: List[float] = []
        re_samples: List[float] = []
        rt_samples: List[float] = []
        cm_samples: List[float] = []
        ct_samples: List[float] = []

        red_man: Dict[str, Any] = {}
        man_counts: Dict[str, int] = {}
        red_events = ""
        red_log = ""
        man_rep = None
        txt_rep = None

        for _ in range(rounds):
            t0 = time.perf_counter()
            red_man, man_counts = redact_manifest_for_bundle(manifest, identity=ctx)
            rm_samples.append((time.perf_counter() - t0) * 1000.0)

            t1 = time.perf_counter()
            red_events = redact_events_jsonl_for_bundle(events_jsonl, identity=ctx)
            re_samples.append((time.perf_counter() - t1) * 1000.0)

            t2 = time.perf_counter()
            red_log = redact_text_for_bundle(log_text, identity=ctx)
            rt_samples.append((time.perf_counter() - t2) * 1000.0)

            t3 = time.perf_counter()
            man_rep = check_manifest_share_safe(red_man, identity=ctx)
            cm_samples.append((time.perf_counter() - t3) * 1000.0)

            t4 = time.perf_counter()
            txt_rep = check_text_share_safe(red_log, identity=ctx)
            ct_samples.append((time.perf_counter() - t4) * 1000.0)

        assert man_rep is not None and txt_rep is not None
        if not man_rep.safe:
            raise RuntimeError(
                f"check_manifest_share_safe failed in benchmark: {man_rep.findings[:3]}"
            )
        if not txt_rep.safe:
            raise RuntimeError(
                f"check_text_share_safe failed in benchmark: {txt_rep.findings[:3]}"
            )

        man_digest = _sha256_text(
            json.dumps({"manifest": red_man, "counts": man_counts}, sort_keys=True)
        )
        events_digest = _sha256_text(red_events)
        text_digest = _sha256_text(red_log)
        cm_digest = _sha256_text(
            json.dumps(
                {
                    "safe": man_rep.safe,
                    "findings": [
                        [f.location, f.rule_id, f.message] for f in man_rep.findings
                    ],
                },
                sort_keys=True,
            )
        )
        ct_digest = _sha256_text(
            json.dumps(
                {
                    "safe": txt_rep.safe,
                    "findings": [
                        [f.location, f.rule_id, f.message] for f in txt_rep.findings
                    ],
                },
                sort_keys=True,
            )
        )

        return {
            "username_count": len(ctx.usernames),
            "hostname_count": len(ctx.hostnames),
            "home_dir_count": len(ctx.home_dirs),
            "extra_literal_count": len(ctx.extra_literals),
            "redact_manifest_median_ms": _median_ms(rm_samples),
            "redact_manifest_elapsed_ms": _total_ms(rm_samples),
            "redact_manifest_digest": man_digest,
            "redact_events_median_ms": _median_ms(re_samples),
            "redact_events_elapsed_ms": _total_ms(re_samples),
            "redact_events_digest": events_digest,
            "redact_text_median_ms": _median_ms(rt_samples),
            "redact_text_elapsed_ms": _total_ms(rt_samples),
            "redact_text_digest": text_digest,
            "check_manifest_median_ms": _median_ms(cm_samples),
            "check_manifest_elapsed_ms": _total_ms(cm_samples),
            "check_manifest_safe": bool(man_rep.safe),
            "check_manifest_digest": cm_digest,
            "check_text_median_ms": _median_ms(ct_samples),
            "check_text_elapsed_ms": _total_ms(ct_samples),
            "check_text_safe": bool(txt_rep.safe),
            "check_text_digest": ct_digest,
        }

    return {
        "line_count": line_count,
        "event_count": event_count,
        "rounds": rounds,
        "contexts": {
            "few_needles": _run_context(few_ctx),
            "many_needles": _run_context(many_ctx),
        },
    }


def _scrub_string(text: str, needles: Sequence[str]) -> str:
    parts = _PROTECTED_RE.split(text)
    return "".join(
        part if idx % 2 else _sb._scrub_segment(part, needles)
        for idx, part in enumerate(parts)
    )


def _scrub_obj(obj: Any, needles: Sequence[str]) -> Any:
    if isinstance(obj, dict):
        return {
            k: (v if k in _SCRUB_SKIP_KEYS and isinstance(v, str) else _scrub_obj(v, needles))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_scrub_obj(x, needles) for x in obj]
    if isinstance(obj, str):
        return _scrub_string(obj, needles)
    return obj


def _needles_found(text: str, needles: Sequence[str]) -> bool:
    segments = _PROTECTED_RE.split(text)[::2]
    for needle in needles:
        pattern = _sb._needle_pattern(needle)
        if any(pattern.search(seg) for seg in segments):
            return True
    return False


def _json_needle_leak(
    obj: Any, needles: Sequence[str], path_needles: Sequence[str]
) -> bool:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and _needles_found(k, path_needles):
                return True
            if k in _SCRUB_SKIP_KEYS and isinstance(v, str):
                continue
            if _json_needle_leak(v, needles, path_needles):
                return True
        return False
    if isinstance(obj, list):
        return any(_json_needle_leak(x, needles, path_needles) for x in obj)
    if isinstance(obj, str):
        return _needles_found(obj, needles)
    return False


def _workdir_extra_needles(workdir: Optional[str]) -> List[str]:
    extra_needles: List[str] = []
    if workdir:
        if "/" in workdir or "\\" in workdir:
            extra_needles.append(workdir)
        extra_needles.append(str(Path(workdir).resolve()))
    return extra_needles


def _validate_share_safety(
    result: Dict[str, Any],
    json_text: str,
    md_text: str,
    extra_needles: Sequence[str] = (),
) -> Tuple[bool, List[str]]:
    issues: List[str] = []

    ok_json, reasons_json = _share_safety.check_share_safe_text(json_text)
    if not ok_json:
        issues.extend(f"json: {r}" for r in reasons_json)

    ok_md, reasons_md = _share_safety.check_share_safe_text(json.dumps({"stdout": md_text}))
    if not ok_md:
        issues.extend(f"stdout: {r}" for r in reasons_md)

    needles = [
        n
        for n in _sb._collect_redaction_needles(extra_needles)
        if _sb._is_path_needle(n) or len(n) >= 3
    ]
    path_needles = [n for n in needles if _sb._is_path_needle(n)]
    if _json_needle_leak(result, needles, path_needles):
        issues.append("identifying substring remains in JSON payload")
    if _needles_found(md_text, needles):
        issues.append("identifying substring remains in Markdown output")

    return (len(issues) == 0, issues)


def run_benchmark(
    quick: bool = False,
    workdir: Optional[str] = None,
    only: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Run all five (or the selected `--only`) scaling scenarios and return the structured result dict."""
    if only is None:
        selected = list(SCENARIO_NAMES)
    else:
        seen: Set[str] = set()
        selected = []
        for name in only:
            if name not in SCENARIO_NAMES:
                raise ValueError(
                    f"unknown scenario {name!r}; expected one of {', '.join(SCENARIO_NAMES)}"
                )
            if name not in seen:
                seen.add(name)
                selected.append(name)

    if quick:
        file_count = 200
        run_count = 100
        call_count = 1000
        pkg_count = 100
        env_count = 100
        array_len = 200
        line_count = 500
        event_count = 100
        rounds = 3
    else:
        file_count = 1000
        run_count = 1000
        call_count = 10000
        pkg_count = 500
        env_count = 500
        array_len = 1000
        line_count = 5000
        event_count = 1000
        rounds = 3

    if workdir:
        parent = Path(workdir)
        parent.mkdir(parents=True, exist_ok=True)
        ephemeral = Path(tempfile.mkdtemp(prefix="pubrun-scaling-", dir=str(parent)))
        workdir_kind = "user-supplied"
    else:
        ephemeral = Path(tempfile.mkdtemp(prefix="pubrun-scaling-"))
        workdir_kind = "temporary"

    started = datetime.now(timezone.utc)
    try:
        fs_summary = _sb._capture_filesystem_summary(ephemeral)
        scenarios: Dict[str, Any] = {}
        for name in selected:
            if name == "file_io":
                scenarios[name] = _bench_file_io(
                    ephemeral, file_count=file_count, rounds=rounds
                )
            elif name == "run_scan_lookup":
                scenarios[name] = _bench_run_scan_lookup(
                    ephemeral, run_count=run_count, rounds=rounds
                )
            elif name == "inactive_hot_path":
                scenarios[name] = _bench_inactive_hot_path(
                    call_count=call_count, rounds=rounds
                )
            elif name == "large_manifest_diff":
                scenarios[name] = _bench_large_manifest_diff(
                    pkg_count=pkg_count,
                    env_count=env_count,
                    array_len=array_len,
                    rounds=rounds,
                )
            elif name == "bundle_redact_and_verify":
                scenarios[name] = _bench_bundle_redact_and_verify(
                    line_count=line_count,
                    event_count=event_count,
                    rounds=rounds,
                )
    finally:
        shutil.rmtree(str(ephemeral), ignore_errors=True)

    finished = datetime.now(timezone.utc)
    sha = _sb._git_head_sha(_REPO_ROOT)
    workdir_fs = fs_summary.get("workdir", {})
    return {
        "schema_version": SCHEMA_VERSION,
        "mode": "quick" if quick else "full",
        "started_at_utc": started.isoformat(),
        "finished_at_utc": finished.isoformat(),
        "environment": {
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "platform": f"{platform.system()} {platform.release()}",
            "cpu": _sb._capture_cpu_summary(),
            "pubrun_version": _sb._capture_pubrun_version(),
        },
        "git_revision": sha[:12] if sha else None,
        "workdir_fstype": workdir_fs.get("fstype", "unknown"),
        "workdir_is_network": bool(workdir_fs.get("is_network", False)),
        "workdir_kind": workdir_kind,
        "scenarios": scenarios,
    }


def format_markdown(result: Dict[str, Any]) -> str:
    env = result["environment"]
    sc = result["scenarios"]
    lines = [
        f"# pubrun scaling benchmark ({result['mode']}, local, single machine)",
        "",
        f"- Schema: {result['schema_version']}",
        f"- Python: {env['python_implementation']} {env['python_version']}",
        f"- Platform: {env['platform']}",
        f"- CPU: {env['cpu'].get('model')} ({env['cpu'].get('logical_cores')} logical cores)",
        f"- Git revision: {result.get('git_revision') or 'unknown'}",
        f"- Workdir filesystem: {result['workdir_fstype']}"
        f" (network: {'yes' if result['workdir_is_network'] else 'no'},"
        f" {result['workdir_kind']})",
        "",
        "| scenario | scale | median (ms) | throughput / detail |",
        "|---|---|---|---|",
    ]
    if "file_io" in sc:
        fio = sc["file_io"]
        lines.append(
            f"| file_io (open) | {fio['file_count']} files (stat) | "
            f"{fio['open_median_ms']:.3f} | {fio['open_ms_per_1000']:.3f} ms / 1,000 files |"
        )
        lines.append(
            f"| file_io (register_input) | {fio['file_count']} files (stat) | "
            f"{fio['register_input_median_ms']:.3f} | "
            f"{fio['register_input_ms_per_1000']:.3f} ms / 1,000 files |"
        )
    if "run_scan_lookup" in sc:
        rsl = sc["run_scan_lookup"]
        lines.append(
            f"| run_scan_lookup (scan_runs) | {rsl['run_count']} runs | "
            f"{rsl['scan_median_ms']:.3f} | "
            f"{rsl['scan_ms_per_1000']:.3f} ms / 1,000 runs "
            f"(parses: {rsl['scan_manifest_parses']}) |"
        )
        lines.append(
            f"| run_scan_lookup (find_run) | {rsl['run_count']} runs | "
            f"{rsl['find_exact_id_with_runs_median_ms']:.3f} | "
            f"recency={rsl['find_recency_with_runs_median_ms']:.3f} ms, "
            f"direct={rsl['find_exact_id_direct_median_ms']:.3f} ms "
            f"(parses: cached={rsl['find_with_runs_manifest_parses']}, "
            f"direct={rsl['find_direct_manifest_parses']}) |"
        )
    if "inactive_hot_path" in sc:
        ihp = sc["inactive_hot_path"]
        lines.append(
            f"| inactive_hot_path (annotate) | {ihp['call_count']} calls | "
            f"{ihp['annotate_median_ms']:.3f} | {ihp['annotate_us_per_call']:.3f} us / call |"
        )
        lines.append(
            f"| inactive_hot_path (print) | {ihp['call_count']} calls | "
            f"{ihp['print_median_ms']:.3f} | {ihp['print_us_per_call']:.3f} us / call |"
        )
    if "large_manifest_diff" in sc:
        lmd = sc["large_manifest_diff"]
        lines.append(
            f"| large_manifest_diff (standard) | {lmd['package_count']} pkgs, "
            f"{lmd['env_count']} env, {lmd['array_length']} array | "
            f"{lmd['standard_diff_median_ms']:.3f} | "
            f"changes={lmd['standard_diff_changes']} |"
        )
        lines.append(
            f"| large_manifest_diff (deep) | {lmd['package_count']} pkgs, "
            f"{lmd['env_count']} env, {lmd['array_length']} array | "
            f"{lmd['deep_diff_median_ms']:.3f} | changes={lmd['deep_diff_changes']} |"
        )
        lines.append(
            f"| large_manifest_diff (_format_array_diff) | {lmd['array_length']} elems | "
            f"{lmd['array_diff_median_ms']:.3f} | "
            f"{lmd['array_diff_us_per_element']:.3f} us / elem |"
        )
    if "bundle_redact_and_verify" in sc:
        brv = sc["bundle_redact_and_verify"]
        line_ct = brv["line_count"]
        evt_ct = brv["event_count"]
        for ctx_name, ctx_data in brv["contexts"].items():
            lines.append(
                f"| bundle_redact_and_verify ({ctx_name}, redact_manifest) | "
                f"1 manifest | {ctx_data['redact_manifest_median_ms']:.3f} | "
                f"digest={ctx_data['redact_manifest_digest'][:12]} |"
            )
            lines.append(
                f"| bundle_redact_and_verify ({ctx_name}, redact_events) | "
                f"{evt_ct} events | {ctx_data['redact_events_median_ms']:.3f} | "
                f"digest={ctx_data['redact_events_digest'][:12]} |"
            )
            lines.append(
                f"| bundle_redact_and_verify ({ctx_name}, redact_text) | "
                f"{line_ct} lines | {ctx_data['redact_text_median_ms']:.3f} | "
                f"digest={ctx_data['redact_text_digest'][:12]} |"
            )
            lines.append(
                f"| bundle_redact_and_verify ({ctx_name}, check_manifest) | "
                f"1 manifest | {ctx_data['check_manifest_median_ms']:.3f} | "
                f"safe={ctx_data['check_manifest_safe']}, "
                f"digest={ctx_data['check_manifest_digest'][:12]} |"
            )
            lines.append(
                f"| bundle_redact_and_verify ({ctx_name}, check_text) | "
                f"{line_ct} lines | {ctx_data['check_text_median_ms']:.3f} | "
                f"safe={ctx_data['check_text_safe']}, "
                f"digest={ctx_data['check_text_digest'][:12]} |"
            )
    return "\n".join(lines)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description=(
            "Local, non-publishing scaling benchmark for pubrun "
            "(file_io, run scanning/lookup, inactive hot paths, large manifest diffs, "
            "bundle redaction and share-safety scanning)."
        )
    )
    ap.add_argument(
        "--quick",
        action="store_true",
        help="Use scaled-down counts for a fast local smoke run.",
    )
    ap.add_argument(
        "--workdir",
        type=str,
        default=None,
        help=(
            "Optional parent directory for ephemeral benchmark files. Only a dedicated "
            "subdirectory is created and removed on exit; --workdir and siblings stay intact."
        ),
    )
    ap.add_argument(
        "--json-out",
        type=str,
        default=None,
        help="Optional local path for the redacted JSON result (schema pubrun-scaling-bench/1).",
    )
    ap.add_argument(
        "--only",
        action="append",
        choices=list(SCENARIO_NAMES),
        default=None,
        metavar="NAME",
        help=(
            "Run only the named scenario (may be repeated). Choices: "
            + ", ".join(SCENARIO_NAMES)
            + "."
        ),
    )
    return ap.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        if args.only is not None:
            result = run_benchmark(
                quick=args.quick, workdir=args.workdir, only=args.only
            )
        else:
            result = run_benchmark(quick=args.quick, workdir=args.workdir)
    except Exception as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    extra_needles = _workdir_extra_needles(args.workdir)

    needles = _sb._collect_redaction_needles(extra_needles)
    redacted = _scrub_obj(_sb._redact_keys_recursive(result), needles)
    redacted["schema_version"] = SCHEMA_VERSION
    md_text = _scrub_string(format_markdown(redacted), needles)
    json_text = json.dumps(redacted, indent=2) + "\n"

    ok, reasons = _validate_share_safety(
        redacted, json_text, md_text, extra_needles=extra_needles
    )
    if not ok:
        print(
            "error: share-safety check failed; refusing to emit output: " + "; ".join(reasons),
            file=sys.stderr,
        )
        return 1

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json_text, encoding="utf-8")

    sys.stdout.write(md_text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
