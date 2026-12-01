"""End-to-end behavioral tests for run_label parity and TUI rerun, bundle, and details parity."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

import pubrun
from pubrun.exec_wrapper.runner import run_exec
from pubrun.status import (
    RunInfo,
    filter_runs,
    render_inspect,
    render_verbose_list,
)
from pubrun.tui.widgets.actions import _build_rerun_command


_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


def _validate_manifest_schema(manifest: Dict[str, Any]) -> None:
    """Validate a manifest dictionary against schemas/manifest.schema.json."""
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=manifest, schema=schema)


def _fast_capture_overrides(output_dir: Path, **extra: Any) -> Dict[str, Any]:
    """Return minimal capture overrides for fast, deterministic Python API tests."""
    opts: Dict[str, Any] = {
        "output_dir": str(output_dir),
        "console": {"capture_mode": "off"},
        "capture": {
            "packages": {"mode": "off"},
            "hardware": {"depth": "minimal"},
            "git": {"enabled": False},
            "subprocesses": {"enabled": False},
        },
    }
    opts.update(extra)
    return opts


def _write_manifest_run(
    runs_dir: Path,
    run_id: str,
    *,
    script: str = "train.py",
    outcome: str = "completed",
    run_label: Optional[str] = None,
    parent_run_id: Optional[str] = None,
    entrypoint_type: str = "script",
    executable: Optional[Dict[str, Any]] = None,
    env_vars: Optional[List[Dict[str, Any]]] = None,
    hostname: str = "localhost",
    lock_data: Optional[Dict[str, Any]] = None,
    reconciliation: Optional[Dict[str, Any]] = None,
    extra_files: Optional[Dict[str, str]] = None,
) -> Path:
    """Create a synthetic run directory on disk for status/TUI tests."""
    run_dir = runs_dir / f"pubrun-{script.replace('.py', '')}-20261128T120000Z-100-{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    now = time.time() - 60.0

    run_sec: Dict[str, Any] = {
        "run_id": run_id,
        "library_version": pubrun.__version__,
        "capture_state": {"status": "complete"},
    }
    if run_label is not None:
        run_sec["run_label"] = run_label
    if parent_run_id is not None:
        run_sec["parent_run_id"] = parent_run_id

    inv_sec: Dict[str, Any] = {
        "entrypoint_type": entrypoint_type,
        "script": {"basename": script} if entrypoint_type != "exec" else {},
        "argv": [script, "--epochs", "5"],
        "rerun_command": f"python {script} --epochs 5",
        "capture_state": {"status": "complete"},
    }
    if executable is not None:
        inv_sec["executable"] = executable

    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": run_sec,
        "timing": {
            "started_at_utc": now,
            "ended_at_utc": now + 2.5 if outcome != "running" else None,
            "elapsed_seconds": 2.5 if outcome != "running" else None,
            "workload_seconds": 2.5 if outcome != "running" else None,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
        },
        "invocation": inv_sec,
        "capture": {"capture_state": {"status": "complete"}},
        "status": {
            "outcome": outcome,
            "exit_code": 0 if outcome == "completed" else None,
        },
        "host": {
            "hostname": hostname,
            "os_name": "Linux",
            "os_release": "6.8",
            "capture_state": {"status": "complete"},
        },
        "environment": {
            "variables": env_vars or [],
            "capture_state": {"status": "complete"},
        },
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if lock_data is not None:
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_data, indent=2), encoding="utf-8")

    if reconciliation is not None:
        (run_dir / "reconciliation.json").write_text(
            json.dumps(reconciliation, indent=2), encoding="utf-8"
        )

    for rel_name, content in (extra_files or {}).items():
        fp = run_dir / rel_name
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")

    return run_dir


# --------------------------------------------------------------------------- #
# E-01 / V-01: Python API + PUBRUN_LABEL -> manifest.json and .pubrun.lock
# --------------------------------------------------------------------------- #


class TestPythonRunLabelParity:
    def test_start_label_noauto_writes_manifest_and_lock_without_warnings(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        runs = tmp_path / "runs"
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            run = pubrun.start(**_fast_capture_overrides(runs, label="  baseline-lr1e-3  "))
            assert run.run_label == "baseline-lr1e-3"

            lock_path = run.run_dir / ".pubrun.lock"
            assert lock_path.is_file()
            lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
            assert lock_data.get("run_label") == "baseline-lr1e-3"

            pubrun.stop()

        assert not any("unrecognized config key" in rec.message for rec in caplog.records)
        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["run"]["run_label"] == "baseline-lr1e-3"
        _validate_manifest_schema(manifest)

    def test_start_label_on_already_active_auto_run_updates_lock_and_manifest(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        runs = tmp_path / "runs"
        # Simulate an auto-started run (started before caller invokes pubrun.start(label=...)).
        initial_run = pubrun.start(**_fast_capture_overrides(runs))
        assert initial_run.run_label is None
        lock_before = json.loads((initial_run.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
        assert "run_label" not in lock_before

        with caplog.at_level(logging.WARNING, logger="pubrun"):
            merged_run = pubrun.start(label="  auto-mode-label  ")
            assert merged_run is initial_run
            assert merged_run.run_label == "auto-mode-label"

            lock_after = json.loads(
                (merged_run.run_dir / ".pubrun.lock").read_text(encoding="utf-8")
            )
            assert lock_after.get("run_label") == "auto-mode-label"

            pubrun.stop()
            pubrun.stop()

        assert not any("unrecognized config key" in rec.message for rec in caplog.records)
        manifest = json.loads((initial_run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["run"]["run_label"] == "auto-mode-label"
        _validate_manifest_schema(manifest)

    def test_tracked_run_label_writes_manifest_and_lock(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        runs = tmp_path / "runs"
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            with pubrun.tracked_run(**_fast_capture_overrides(runs, label="ablation-seed42")) as ctx:
                assert ctx.run_dir is not None
                lock_data = json.loads((ctx.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
                assert lock_data.get("run_label") == "ablation-seed42"
                run_dir = ctx.run_dir

        assert not any("unrecognized config key" in rec.message for rec in caplog.records)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["run"]["run_label"] == "ablation-seed42"
        _validate_manifest_schema(manifest)

    def test_pubrun_label_env_api_precedence_and_sanitization(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        runs = tmp_path / "runs"

        # 1. PUBRUN_LABEL environment variable populates lock + manifest.
        monkeypatch.setenv("PUBRUN_LABEL", "  ablation-no-norm  ")
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            run_env = pubrun.start(**_fast_capture_overrides(runs))
            lock_env = json.loads((run_env.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
            assert lock_env.get("run_label") == "ablation-no-norm"
            pubrun.stop()

        manifest_env = json.loads((run_env.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest_env["run"]["run_label"] == "ablation-no-norm"
        _validate_manifest_schema(manifest_env)

        # 2. Explicit API label overrides PUBRUN_LABEL and sanitizes ANSI/control chars.
        run_api = pubrun.start(
            **_fast_capture_overrides(runs, label="\x1b[31m  api-wins\nline2  \x1b[0m")
        )
        lock_api = json.loads((run_api.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
        assert lock_api.get("run_label") == "api-wins line2"
        pubrun.stop()

        manifest_api = json.loads((run_api.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest_api["run"]["run_label"] == "api-wins line2"
        _validate_manifest_schema(manifest_api)

        # 3. Whitespace-only label is omitted from both lock and manifest.
        monkeypatch.delenv("PUBRUN_LABEL", raising=False)
        run_blank = pubrun.start(**_fast_capture_overrides(runs, label="   \t\n  "))
        lock_blank = json.loads((run_blank.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
        assert "run_label" not in lock_blank
        pubrun.stop()

        manifest_blank = json.loads((run_blank.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert "run_label" not in manifest_blank["run"]
        _validate_manifest_schema(manifest_blank)

        assert not any("unrecognized config key" in rec.message for rec in caplog.records)


# --------------------------------------------------------------------------- #
# E-02 / V-02: pubrun status -f / -F / --json / --jsonl / -i / -v label parity
# --------------------------------------------------------------------------- #


class TestStatusLabelParity:
    def test_status_filter_not_filter_json_inspect_and_verbose_labels(
        self, tmp_path: Path
    ) -> None:
        runs = tmp_path / "runs"
        py_dir = _write_manifest_run(runs, "pylbl001", script="train.py", run_label="baseline-lr1e-3")
        exec_dir = _write_manifest_run(
            runs,
            "exlbl002",
            script="solver",
            entrypoint_type="exec",
            executable={
                "path": "/opt/bin/solver",
                "basename": "solver",
                "sha256": "a" * 64,
                "capture_state": {"status": "complete"},
            },
            run_label="exec-solver-v2",
        )
        ansi_dir = _write_manifest_run(
            runs,
            "anlbl003",
            script="eval.py",
            run_label="tag-\x1b[31mred\x1b[0m\nnext",
        )
        unlabeled_dir = _write_manifest_run(runs, "nolbl004", script="plain.py")

        # Lock-only run carrying run_label in .pubrun.lock (no manifest.json)
        lock_only_dir = runs / "pubrun-worker-20261128T120000Z-999999-lklbl005"
        lock_only_dir.mkdir(parents=True)
        (lock_only_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "started_at_utc": time.time() - 300.0,
                    "script": "worker.py",
                    "run_id": "lklbl005",
                    "hostname": "other-host-remote",
                    "run_label": "lock-only-tag",
                }
            ),
            encoding="utf-8",
        )

        # Direct RunInfo + filter_runs checks
        infos = [
            RunInfo(py_dir),
            RunInfo(exec_dir),
            RunInfo(ansi_dir),
            RunInfo(unlabeled_dir),
            RunInfo(lock_only_dir),
        ]
        assert infos[0].run_label == "baseline-lr1e-3"
        assert infos[1].run_label == "exec-solver-v2"
        assert infos[3].run_label is None
        assert infos[4].run_label == "lock-only-tag"

        assert [r.run_id for r in filter_runs(infos, filter_str="baseline-lr1e-3")] == ["pylbl001"]
        assert [r.run_id for r in filter_runs(infos, filter_str="exec-solver")] == ["exlbl002"]
        assert [r.run_id for r in filter_runs(infos, filter_str="lock-only-tag")] == ["lklbl005"]
        assert sorted(
            r.run_id or "" for r in filter_runs(infos, filter_str="baseline|exec-solver")
        ) == ["exlbl002", "pylbl001"]
        excluded_ids = {r.run_id for r in filter_runs(infos, not_filter_str="baseline-lr1e-3")}
        assert "pylbl001" not in excluded_ids
        assert {"exlbl002", "anlbl003", "nolbl004", "lklbl005"} == excluded_ids

        # Sanitized Label: in render_inspect and render_verbose_list
        inspect_ansi = render_inspect(infos[2])
        assert "Label:" in inspect_ansi
        assert "tag-red next" in inspect_ansi
        assert "\x1b[31m" not in inspect_ansi

        verbose_out = render_verbose_list([infos[0], infos[2], infos[3]])
        assert "Label:" in verbose_out
        assert "baseline-lr1e-3" in verbose_out
        assert "tag-red next" in verbose_out
        assert "\x1b[31m" not in verbose_out

        # Subprocess CLI checks for status -f, -F, --json, --jsonl, -i, -v
        env = dict(os.environ)
        env["NO_COLOR"] = "1"

        res_f = subprocess.run(
            [sys.executable, "-m", "pubrun", "status", "--dir", str(runs), "-f", "baseline-lr1e-3", "--json"],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        payload_f = json.loads(res_f.stdout)
        assert [r["run_id"] for r in payload_f["runs"]] == ["pylbl001"]
        assert payload_f["runs"][0]["run_label"] == "baseline-lr1e-3"

        res_nf = subprocess.run(
            [sys.executable, "-m", "pubrun", "status", "--dir", str(runs), "-F", "baseline-lr1e-3", "--json"],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        payload_nf = json.loads(res_nf.stdout)
        by_id = {r["run_id"]: r for r in payload_nf["runs"]}
        assert "pylbl001" not in by_id
        assert by_id["exlbl002"]["run_label"] == "exec-solver-v2"
        assert by_id["lklbl005"]["run_label"] == "lock-only-tag"
        assert "run_label" not in by_id["nolbl004"]

        res_jsonl = subprocess.run(
            [sys.executable, "-m", "pubrun", "status", "--dir", str(runs), "--jsonl"],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        jsonl_rows = [json.loads(line) for line in res_jsonl.stdout.splitlines() if line.strip()]
        jsonl_by_id = {row["run_id"]: row for row in jsonl_rows if row.get("record_type") == "run"}
        assert jsonl_by_id["pylbl001"]["run_label"] == "baseline-lr1e-3"
        assert "run_label" not in jsonl_by_id["nolbl004"]

        res_inspect = subprocess.run(
            [sys.executable, "-m", "pubrun", "status", "--dir", str(runs), "anlbl003"],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        assert "Label:" in res_inspect.stdout
        assert "tag-red next" in res_inspect.stdout
        assert "\x1b" not in res_inspect.stdout

        res_verbose = subprocess.run(
            [sys.executable, "-m", "pubrun", "status", "--dir", str(runs), "-v", "-f", "exec-solver-v2"],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        assert "Label:" in res_verbose.stdout
        assert "exec-solver-v2" in res_verbose.stdout


# --------------------------------------------------------------------------- #
# E-03 / V-03: TUI _build_rerun_command for exec_wrapper vs Python lock files
# --------------------------------------------------------------------------- #


class TestTuiRerunCommandExecParity:
    def test_build_rerun_command_exec_wrapper_omits_python_and_preserves_python_locks(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        exec_lock = {
            "exec_wrapper": True,
            "sys_argv": ["./target/release/solver", "--iters", "100"],
        }
        cmd = _build_rerun_command(exec_lock)
        assert isinstance(cmd, str)
        assert cmd == "./target/release/solver --iters 100"
        assert not cmd.startswith("python ")

        exec_lock_cwd = {
            "exec_wrapper": True,
            "sys_argv": ["./target/release/solver", "--iters", "100"],
            "cwd": "/work/project",
        }
        monkeypatch.setattr(sys, "platform", "linux")
        cmd_posix = _build_rerun_command(exec_lock_cwd)
        assert cmd_posix == "cd /work/project && ./target/release/solver --iters 100"

        monkeypatch.setattr(sys, "platform", "win32")
        cmd_win = _build_rerun_command(exec_lock_cwd)
        assert cmd_win == "cd /work/project\n./target/release/solver --iters 100"

        monkeypatch.setattr(sys, "platform", "linux")
        exec_no_sys_argv = {
            "exec_wrapper": True,
            "script": "./target/release/solver",
            "argv": ["--iters", "100"],
        }
        assert _build_rerun_command(exec_no_sys_argv) == "./target/release/solver --iters 100"
        assert _build_rerun_command({"exec_wrapper": True}) == "-"

        py_lock = {
            "script": "train.py",
            "sys_argv": ["train.py", "--lr", "1e-3"],
            "argv": ["--lr", "1e-3"],
        }
        py_cmd = _build_rerun_command(py_lock)
        assert isinstance(py_cmd, str)
        assert py_cmd == "python train.py --lr 1e-3"


# --------------------------------------------------------------------------- #
# E-04 / V-04: TUI archive warning, share-safe bundle export, and details view
# --------------------------------------------------------------------------- #


class TestTuiArchiveBundleAndDetailsParity:
    def test_tui_archive_button_and_unredacted_warning(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        pytest.importorskip("textual")
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run_dir = _write_manifest_run(runs, "archu001", extra_files={"console.log": "hi\n"})

        async def _drive() -> None:
            app = PubrunTUIApp(output_dir=str(runs))
            notes: List[Tuple[str, str]] = []

            def _capture_notify(message: str, *args: Any, **kwargs: Any) -> None:
                notes.append((str(message), str(kwargs.get("severity", "information"))))

            monkeypatch.setattr(app, "notify", _capture_notify)

            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                btn = panel.query_one("#btn-archive-run", Button)
                assert str(btn.label) == "Archive Local Copy (Unredacted)"
                dest_text = str(panel.query_one("#lbl-archive-dest").render())
                assert "<output_dir>/archive/<run_id>.zip" in dest_text
                assert "unredacted" in dest_text.lower()

                panel.display_run(RunInfo(run_dir))
                await pilot.pause()
                notes.clear()
                btn.press()
                await pilot.pause()
                await pilot.pause()

                assert len(notes) == 1
                msg, sev = notes[0]
                assert sev == "information"
                assert "unredacted" in msg.lower()
                assert "not share-safe" in msg.lower()
                assert "archu001.zip" in msg
                assert (runs / "archive" / "archu001.zip").is_file()

        asyncio.run(_drive())

    def test_tui_export_bundle_redacts_secrets_handles_guards_and_duplicates(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        pytest.importorskip("textual")
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        secret_token = "sk-proj-supersecretvalue1234567890"
        run_dir = _write_manifest_run(
            runs,
            "bndl0001",
            run_label="bundle-me",
            env_vars=[
                {"name": "OPENAI_API_KEY", "value": secret_token},
                {"name": "PUBRUN_DEMO", "value": "visible"},
            ],
        )
        lock_only_dir = runs / "pubrun-lockonly-20261128T120000Z-111111-lockonly"
        lock_only_dir.mkdir(parents=True)
        (lock_only_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 111111,
                    "started_at_utc": time.time() - 10.0,
                    "script": "train.py",
                    "run_id": "lockonly",
                    "hostname": "other-host",
                }
            ),
            encoding="utf-8",
        )

        async def _drive() -> None:
            app = PubrunTUIApp(output_dir=str(runs))
            notes: List[Tuple[str, str]] = []

            def _capture_notify(message: str, *args: Any, **kwargs: Any) -> None:
                notes.append((str(message), str(kwargs.get("severity", "information"))))

            monkeypatch.setattr(app, "notify", _capture_notify)

            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                btn = panel.query_one("#btn-export-bundle", Button)
                assert str(btn.label) == "Export Share-Safe Bundle"

                # 1. No run selected -> guarded cleanly
                panel.display_run(None)
                await pilot.pause()
                notes.clear()
                btn.press()
                await pilot.pause()
                assert notes == [("Please select a run first.", "error")]
                assert not (runs / "bundles").exists()

                # 2. Lock-only run lacking regular manifest.json -> rejected cleanly
                panel.display_run(RunInfo(lock_only_dir))
                await pilot.pause()
                notes.clear()
                btn.press()
                await pilot.pause()
                assert len(notes) == 1
                assert notes[0][1] == "error"
                assert "manifest.json" in notes[0][0]
                assert not (runs / "bundles").exists()

                # 3. Completed run with path-traversal run_id -> confined under <output_dir>/bundles/
                # and sensitive environment variables redacted inside the exported zip.
                info = RunInfo(run_dir)
                info.run_id = "../../tricky"
                panel.display_run(info)
                await pilot.pause()
                notes.clear()
                btn.press()
                await pilot.pause()
                await pilot.pause()

                expected_bundle = runs / "bundles" / "tricky.pubrun-bundle.zip"
                assert expected_bundle.is_file()
                assert not (runs / "tricky.pubrun-bundle.zip").exists()
                assert not (tmp_path / "tricky.pubrun-bundle.zip").exists()
                assert len(notes) == 1
                assert notes[0][1] == "information"
                assert "tricky.pubrun-bundle.zip" in notes[0][0]
                assert "files" in notes[0][0]

                with zipfile.ZipFile(expected_bundle) as zf:
                    member_names = zf.namelist()
                    assert any(name.endswith("manifest.json") for name in member_names)
                    for name in member_names:
                        raw_text = zf.read(name).decode("utf-8", errors="replace")
                        assert secret_token not in raw_text

                # 4. Duplicate export hits FileExistsError -> clean error toast without crash
                notes.clear()
                btn.press()
                await pilot.pause()
                assert len(notes) == 1
                assert notes[0][1] == "error"
                assert "already exists" in notes[0][0]

        asyncio.run(_drive())

    def test_tui_export_bundle_fail_closed_on_share_safety_error_never_echoes_secrets(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        pytest.importorskip("textual")
        from textual.widgets import Button
        from pubrun.bundle import export as bundle_export_mod
        from pubrun.bundle.export import BundleShareSafetyError
        from pubrun.bundle.share_safety import ShareSafetyFinding, ShareSafetyReport
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run_dir = _write_manifest_run(runs, "safe0001")

        canary_secret = "CANARY_SECRET_TOKEN_987654"
        canary_path = "/".join(("", "home", "secret_researcher", "private"))
        canary_host = "secret-compute-node.internal"

        def _fake_export_bundle(*_args: Any, **_kwargs: Any) -> Any:
            report = ShareSafetyReport(
                safe=False,
                version=1,
                findings=(
                    ShareSafetyFinding(
                        rule_id="secret_token",
                        member="runs/safe0001/manifest.json",
                        location="environment",
                        message=f"Leaked token {canary_secret}",
                    ),
                    ShareSafetyFinding(
                        rule_id="home_path",
                        member="runs/safe0001/manifest.json",
                        location="host",
                        message=f"Leaked path {canary_path} on {canary_host}",
                    ),
                ),
            )
            raise BundleShareSafetyError(
                report,
                message=f"DO NOT ECHO {canary_secret} {canary_path} {canary_host}",
            )

        monkeypatch.setattr(bundle_export_mod, "export_bundle", _fake_export_bundle)

        async def _drive() -> None:
            app = PubrunTUIApp(output_dir=str(runs))
            notes: List[Tuple[str, str]] = []

            def _capture_notify(message: str, *args: Any, **kwargs: Any) -> None:
                notes.append((str(message), str(kwargs.get("severity", "information"))))

            monkeypatch.setattr(app, "notify", _capture_notify)

            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(run_dir))
                await pilot.pause()
                notes.clear()
                panel.query_one("#btn-export-bundle", Button).press()
                await pilot.pause()

                bundles_dir = runs / "bundles"
                if bundles_dir.exists():
                    assert list(bundles_dir.iterdir()) == []

                assert len(notes) == 1
                msg, sev = notes[0]
                assert sev == "error"
                assert "2 finding(s)" in msg
                assert "home_path" in msg
                assert "secret_token" in msg
                assert canary_secret not in msg
                assert canary_path not in msg
                assert canary_host not in msg

        asyncio.run(_drive())

    def test_tui_details_renders_label_parent_executable_and_reconciliation_safely(
        self, tmp_path: Path
    ) -> None:
        pytest.importorskip("textual")
        from textual.widgets import Static
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        runs = tmp_path / "runs"
        run_dir = _write_manifest_run(
            runs,
            "det00001",
            script="solver",
            outcome="running",
            hostname="remote-hpc-node-77",
            run_label="exp-[bold]alpha[/bold]\x1b[31m",
            parent_run_id="parent-[red]999[/red]\x1b[0m",
            entrypoint_type="exec",
            executable={
                "path": "/opt/bin/solver-v2",
                "basename": "solver-alias",
                "sha256": "deadbeef12345678" * 4,
                "format": "elf",
                "capture_state": {"status": "complete"},
            },
            lock_data={
                "pid": 54321,
                "started_at_utc": time.time() - 120.0,
                "script": "solver",
                "run_id": "det00001",
                "hostname": "remote-hpc-node-77",
                "exec_wrapper": True,
            },
            reconciliation={
                "record_type": "pubrun-reconciliation",
                "schema_version": "1.0",
                "run_id": "det00001",
                "final": True,
                "status": "crashed",
                "adapter": "slurm",
                "reason": "oom_killed",
                "confidence": "high",
                "reconciled_at_utc": 1764333000.0,
                "detail": "Killed by [bold]cgroup[/bold]\x1b[33m",
            },
        )

        async def _drive() -> None:
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(notifications=True) as pilot:
                details = app.query_one("#details-view", RunDetailsView)
                details.display_run(RunInfo(run_dir))
                await pilot.pause()

                rendered = str(details.query_one("#lbl-general-info", Static).render())
                assert "Label:" in rendered
                assert "exp-[bold]alpha[/bold]" in rendered
                assert "Parent Run:" in rendered
                assert "parent-[red]999[/red]" in rendered
                assert "=== EXECUTABLE ===" in rendered
                assert "/opt/bin/solver-v2" in rendered
                assert "solver-alias" in rendered
                assert "deadbeef1234" in rendered
                assert "=== RECONCILIATION ===" in rendered
                assert "oom_killed" in rendered
                assert "Killed by [bold]cgroup[/bold]" in rendered
                assert "\x1b" not in rendered

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# Exec run_label config precedence, .pubrun.lock parity, and TUI banner
# --------------------------------------------------------------------------- #


def _build_lock_capture_command(tmp_path: Path, runs_dir: Path, dest: Path) -> List[str]:
    """Write a standalone Python child script that copies .pubrun.lock before exit."""
    script_path = tmp_path / "capture_exec_lock.py"
    script_path.write_text(
        "\n".join(
            [
                "import os",
                "import sys",
                "import time",
                "from pathlib import Path",
                "",
                "runs_dir = Path(sys.argv[1])",
                "dest_path = Path(sys.argv[2])",
                "run_id = os.environ.get('PUBRUN_PARENT_RUN_ID', '').strip()",
                "if not run_id:",
                "    sys.stderr.write('PUBRUN_PARENT_RUN_ID not set\\n')",
                "    sys.exit(2)",
                "",
                "deadline = time.monotonic() + 10.0",
                "pattern = f'*{run_id}/.pubrun.lock'",
                "while time.monotonic() < deadline:",
                "    matches = list(runs_dir.glob(pattern))",
                "    if matches:",
                "        dest_path.write_text(matches[0].read_text(encoding='utf-8'), encoding='utf-8')",
                "        sys.exit(0)",
                "    time.sleep(0.02)",
                "",
                "sys.stderr.write(f'Timed out waiting for lock matching {pattern}\\n')",
                "sys.exit(1)",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return [sys.executable, str(script_path), str(runs_dir), str(dest)]


def _clear_exec_label_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear ambient exec and label environment variables before each test."""
    for name in ("PUBRUN_PARENT_RUN_ID", "PUBRUN_ALLOW_NESTED", "PUBRUN_LABEL"):
        monkeypatch.delenv(name, raising=False)


def _load_validated_exec_manifest(runs_dir: Path, run_id: str) -> Dict[str, Any]:
    """Load the finalized manifest.json for ``run_id`` and validate it against the schema."""
    matches = list(runs_dir.glob(f"*{run_id}/manifest.json"))
    assert len(matches) == 1, f"Expected 1 manifest for {run_id}, found {matches}"
    manifest: Dict[str, Any] = json.loads(matches[0].read_text(encoding="utf-8"))
    _validate_manifest_schema(manifest)
    return manifest


class TestExecRunLabelParity:
    def test_exec_pubrun_label_only(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _clear_exec_label_env(monkeypatch)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PUBRUN_LABEL", "  env-label  ")

        runs = tmp_path / "runs"
        lock_copy = tmp_path / "captured.lock.json"
        cmd = _build_lock_capture_command(tmp_path, runs, lock_copy)

        rc = run_exec(cmd, output_dir=str(runs), quiet=True)
        assert rc == 0

        lock_data = json.loads(lock_copy.read_text(encoding="utf-8"))
        manifest = _load_validated_exec_manifest(runs, lock_data["run_id"])
        assert manifest["run"].get("run_label") == "env-label"
        assert lock_data.get("run_label") == "env-label"

    def test_exec_label_flag_beats_pubrun_label_and_sanitizes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _clear_exec_label_env(monkeypatch)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PUBRUN_LABEL", "env-label")

        runs = tmp_path / "runs"
        lock_copy = tmp_path / "captured.lock.json"
        cmd = _build_lock_capture_command(tmp_path, runs, lock_copy)

        rc = run_exec(
            cmd,
            output_dir=str(runs),
            label="\x1b[31m  cli-label\nline2  \x1b[0m",
            quiet=True,
        )
        assert rc == 0

        lock_data = json.loads(lock_copy.read_text(encoding="utf-8"))
        manifest = _load_validated_exec_manifest(runs, lock_data["run_id"])
        assert manifest["run"].get("run_label") == "cli-label line2"
        assert lock_data.get("run_label") == "cli-label line2"

    def test_exec_core_label_from_toml_and_env_override(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _clear_exec_label_env(monkeypatch)
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".pubrun.toml").write_text(
            '[core]\nlabel = "toml-label"\n',
            encoding="utf-8",
        )

        runs_toml = tmp_path / "runs-toml"
        lock_toml_path = tmp_path / "lock-toml.json"
        rc_toml = run_exec(
            _build_lock_capture_command(tmp_path, runs_toml, lock_toml_path),
            output_dir=str(runs_toml),
            quiet=True,
        )
        assert rc_toml == 0

        lock_toml = json.loads(lock_toml_path.read_text(encoding="utf-8"))
        manifest_toml = _load_validated_exec_manifest(runs_toml, lock_toml["run_id"])
        assert manifest_toml["run"].get("run_label") == "toml-label"
        assert lock_toml.get("run_label") == "toml-label"

        monkeypatch.setenv("PUBRUN_LABEL", "env-wins")
        runs_env = tmp_path / "runs-env"
        lock_env_path = tmp_path / "lock-env.json"
        rc_env = run_exec(
            _build_lock_capture_command(tmp_path, runs_env, lock_env_path),
            output_dir=str(runs_env),
            quiet=True,
        )
        assert rc_env == 0

        lock_env = json.loads(lock_env_path.read_text(encoding="utf-8"))
        manifest_env = _load_validated_exec_manifest(runs_env, lock_env["run_id"])
        assert manifest_env["run"].get("run_label") == "env-wins"
        assert lock_env.get("run_label") == "env-wins"

    def test_exec_no_label_omits_run_label(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _clear_exec_label_env(monkeypatch)
        monkeypatch.chdir(tmp_path)

        runs = tmp_path / "runs"
        lock_copy = tmp_path / "captured.lock.json"
        rc = run_exec(
            _build_lock_capture_command(tmp_path, runs, lock_copy),
            output_dir=str(runs),
            quiet=True,
        )
        assert rc == 0

        lock_data = json.loads(lock_copy.read_text(encoding="utf-8"))
        manifest = _load_validated_exec_manifest(runs, lock_data["run_id"])
        assert "run_label" not in manifest["run"]
        assert "run_label" not in lock_data

    def test_exec_lock_only_status_reads_run_label(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _clear_exec_label_env(monkeypatch)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("PUBRUN_LABEL", "  env-label  ")

        runs = tmp_path / "runs"
        lock_copy = tmp_path / "captured.lock.json"
        rc = run_exec(
            _build_lock_capture_command(tmp_path, runs, lock_copy),
            output_dir=str(runs),
            quiet=True,
        )
        assert rc == 0

        lock_data = json.loads(lock_copy.read_text(encoding="utf-8"))
        lock_data["hostname"] = "other-host-remote"
        lock_data["pid"] = 999999

        lock_only_dir = (
            tmp_path
            / "lock-only-runs"
            / f"pubrun-exec-20261130T120000Z-999999-{lock_data['run_id']}"
        )
        lock_only_dir.mkdir(parents=True)
        (lock_only_dir / ".pubrun.lock").write_text(
            json.dumps(lock_data, indent=2),
            encoding="utf-8",
        )

        assert RunInfo(lock_only_dir).run_label == "env-label"

    def test_exec_cli_honors_pubrun_label(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _clear_exec_label_env(monkeypatch)
        monkeypatch.chdir(tmp_path)

        runs = tmp_path / "runs"
        lock_copy = tmp_path / "captured.lock.json"
        capture_cmd = _build_lock_capture_command(tmp_path, runs, lock_copy)

        env = dict(os.environ)
        env["PUBRUN_LABEL"] = "cli-env-label"
        res = subprocess.run(
            [
                sys.executable,
                "-m",
                "pubrun",
                "exec",
                "--dir",
                str(runs),
                "-q",
                "--",
                *capture_cmd,
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert res.returncode == 0, res.stderr

        lock_data = json.loads(lock_copy.read_text(encoding="utf-8"))
        manifest = _load_validated_exec_manifest(runs, lock_data["run_id"])
        assert manifest["run"].get("run_label") == "cli-env-label"
        assert lock_data.get("run_label") == "cli-env-label"

    def test_tui_config_env_banner_shows_pubrun_label(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        pytest.importorskip("textual")
        from textual.widgets import Static, TabbedContent
        from pubrun.tui.app import PubrunTUIApp

        _clear_exec_label_env(monkeypatch)
        monkeypatch.setenv("PUBRUN_LABEL", "tui-label")
        monkeypatch.chdir(tmp_path)

        runs = tmp_path / "runs"
        runs.mkdir()

        async def _drive() -> None:
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(notifications=True) as pilot:
                app.query_one("#workspace-tabs", TabbedContent).active = "tab-config"
                await pilot.pause()
                await pilot.pause()
                notice_text = str(app.query_one("#cfg-env-notice", Static).render())
                assert "PUBRUN_LABEL (core.label=tui-label)" in notice_text

        asyncio.run(_drive())
