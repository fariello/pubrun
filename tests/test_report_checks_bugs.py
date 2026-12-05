"""Regression tests for self-check, meta snapshot, and report rendering bugs (IPD 81meb-baw66).

Covers BUG-16 (malformed TOML not reported), BUG-47 (findings dropped per check),
BUG-46 (PBS/SGE precedence), BUG-48 (writability walk on relative/nonexistent paths),
BUG-17 (meta depth flags inert), BUG-64a (literal "None" CPU model), BUG-49 (RSS chart
title vs plotted series), and BUG-65 (``host`` never hydrated from a parent meta.json).
"""
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

from pubrun.report import checks
from pubrun.report import meta_snapshot
from pubrun.report.utils import hydrate_manifest, hydrate_manifest_with_report

_ALLOC_AND_MARKER_VARS = (
    "SLURM_JOB_ID", "PBS_JOBID", "LSB_JOBID", "JOB_ID", "PE_HOSTFILE",
    "SGE_ROOT", "SGE_O_HOST", "PBS_ENVIRONMENT", "PBS_O_HOST",
)


@pytest.fixture
def isolated_config(tmp_path, monkeypatch):
    """Point user and local config lookups at empty temp dirs; return (cwd, xdg)."""
    cwd = tmp_path / "proj"
    xdg = tmp_path / "xdg"
    cwd.mkdir()
    xdg.mkdir()
    monkeypatch.chdir(cwd)
    # conftest pins Path.cwd() to tmp_path for every test; follow the real chdir.
    monkeypatch.setattr("pathlib.Path.cwd", lambda: cwd)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    monkeypatch.setenv("APPDATA", str(xdg))
    return cwd, xdg


def _codes(findings):
    return [f["code"] for f in findings]


# --------------------------------------------------------------------------- BUG-16

class TestMalformedConfigDetected:
    def test_valid_config_emits_no_config_invalid(self, isolated_config):
        cwd, _ = isolated_config
        (cwd / ".pubrun.toml").write_text('[core]\noutput_dir = "runs"\n', encoding="utf-8")
        assert "config_invalid" not in _codes(checks._install_health_findings())

    def test_malformed_root_pubrun_toml_warns(self, isolated_config):
        cwd, _ = isolated_config
        bad = cwd / ".pubrun.toml"
        bad.write_text("[core\noutput_dir = ", encoding="utf-8")
        found = [f for f in checks._install_health_findings() if f["code"] == "config_invalid"]
        assert len(found) == 1
        assert found[0]["severity"] == checks.WARN
        assert str(bad) in found[0]["message"]

    def test_malformed_local_config_dir_toml_warns(self, isolated_config):
        cwd, _ = isolated_config
        d = cwd / ".config" / "pubrun"
        d.mkdir(parents=True)
        bad = d / "config.toml"
        bad.write_text("not = = toml", encoding="utf-8")
        found = [f for f in checks._install_health_findings() if f["code"] == "config_invalid"]
        assert [f["severity"] for f in found] == [checks.WARN]
        assert str(bad) in found[0]["message"]

    def test_malformed_user_config_warns(self, isolated_config):
        _, xdg = isolated_config
        d = xdg / "pubrun"
        d.mkdir()
        bad = d / "config.toml"
        bad.write_text("[[[", encoding="utf-8")
        found = [f for f in checks._install_health_findings() if f["code"] == "config_invalid"]
        assert len(found) == 1
        assert str(bad) in found[0]["message"]

    def test_self_check_strict_exits_nonzero_on_malformed_config(self, isolated_config):
        import subprocess
        cwd, xdg = isolated_config
        (cwd / ".pubrun.toml").write_text("[core\n", encoding="utf-8")
        env = dict(os.environ)
        src_dir = Path(__file__).resolve().parents[1] / "src"
        env["PYTHONPATH"] = str(src_dir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        env["XDG_CONFIG_HOME"] = str(xdg)
        env["NO_COLOR"] = "1"
        proc = subprocess.run(
            [sys.executable, "-m", "pubrun", "self-check", "--strict", "--json"],
            cwd=str(cwd), env=env, capture_output=True, text=True, timeout=120,
        )
        assert proc.returncode != 0, proc.stdout + proc.stderr
        data = json.loads(proc.stdout)
        assert "config_invalid" in _codes(data["findings"])
        cfg_checks = [c for c in data["checks"] if c["name"] == "config_valid"]
        assert cfg_checks and cfg_checks[0]["status"] == "warn"


# --------------------------------------------------------------------------- BUG-47

class TestLiveChecksKeepsEveryFinding:
    def test_multiple_filesystem_findings_each_get_a_check(self, monkeypatch):
        fake = [
            checks._finding(checks.WARN, "netfs_tmpdir", "tmp is on NFS.", "use local tmp"),
            checks._finding(checks.WARN, "netfs_output_dir", "output is on NFS.", "use local out"),
            checks._finding(checks.WARN, "fs_slow_pubrun_install", "install slow.", "move it"),
        ]
        monkeypatch.setattr(checks, "live_findings", lambda: list(fake))
        check_list, findings = checks.live_checks()
        assert findings == fake
        fs = [c for c in check_list if c["name"] == "filesystems"]
        assert [c["detail"] for c in fs] == [f["message"] for f in fake]
        assert all(c["status"] == "warn" for c in fs)
        # Every other catalog entry is still reported once as OK.
        others = [c for c in check_list if c["name"] != "filesystems"]
        assert len(others) == len(checks._CHECK_CATALOG) - 1
        assert all(c["status"] == "ok" for c in others)
        # Each detail matches exactly one finding message (what --show-suggestions keys on).
        msgs = {f["message"] for f in findings}
        assert all(c["detail"] in msgs for c in fs)

    def test_self_check_counts_every_warning(self, monkeypatch, capsys):
        from pubrun import __main__ as cli
        fake = [
            checks._finding(checks.WARN, "netfs_tmpdir", "tmp is on NFS.", "use local tmp"),
            checks._finding(checks.WARN, "netfs_output_dir", "output is on NFS.", "use local out"),
        ]
        monkeypatch.setattr(checks, "live_findings", lambda: list(fake))
        monkeypatch.setenv("NO_COLOR", "1")
        cli._run_self_check(show_suggestions=True, as_json=False, strict=False)
        out = capsys.readouterr().out
        assert "tmp is on NFS." in out and "output is on NFS." in out
        assert "-> use local tmp" in out and "-> use local out" in out
        assert "2 concern(s)" in out


# --------------------------------------------------------------------------- BUG-46

class TestSchedulerDisambiguation:
    @pytest.fixture(autouse=True)
    def _clean_env(self, monkeypatch):
        for v in _ALLOC_AND_MARKER_VARS:
            monkeypatch.delenv(v, raising=False)

    @staticmethod
    def _only(monkeypatch, tool):
        monkeypatch.setattr(shutil, "which", lambda t: f"/usr/bin/{t}" if t == tool else None)

    @pytest.mark.parametrize("var", ["JOB_ID", "PE_HOSTFILE"])
    def test_sge_compute_node_no_nudge(self, monkeypatch, var):
        self._only(monkeypatch, "qsub")
        monkeypatch.setenv("SGE_ROOT", "/opt/sge")
        monkeypatch.setenv(var, "123")
        assert checks._hpc_login_node_findings() == []

    def test_pbs_compute_node_no_nudge(self, monkeypatch):
        self._only(monkeypatch, "qsub")
        monkeypatch.setenv("PBS_JOBID", "99.server")
        assert checks._hpc_login_node_findings() == []

    def test_sge_login_node_labelled_sge(self, monkeypatch):
        self._only(monkeypatch, "qsub")
        monkeypatch.setenv("SGE_ROOT", "/opt/sge")
        out = checks._hpc_login_node_findings()
        assert len(out) == 1 and out[0]["severity"] == checks.INFO
        assert "SGE/Grid Engine" in out[0]["message"]
        assert "PBS" not in out[0]["message"]

    def test_pbs_login_node_labelled_pbs(self, monkeypatch):
        self._only(monkeypatch, "qsub")
        monkeypatch.setenv("PBS_O_HOST", "login1")
        out = checks._hpc_login_node_findings()
        assert len(out) == 1
        assert "PBS/Torque login node" in out[0]["message"]

    def test_qsub_without_markers_is_ambiguous(self, monkeypatch):
        self._only(monkeypatch, "qsub")
        out = checks._hpc_login_node_findings()
        assert len(out) == 1
        assert "PBS/Torque or SGE" in out[0]["message"]

    def test_slurm_and_lsf_still_detected(self, monkeypatch):
        self._only(monkeypatch, "sbatch")
        assert "Slurm" in checks._hpc_login_node_findings()[0]["message"]
        self._only(monkeypatch, "bsub")
        out = checks._hpc_login_node_findings()
        assert "LSF" in out[0]["message"] and out[0]["severity"] == checks.INFO

    def test_any_allocation_suppresses_even_other_scheduler_tools(self, monkeypatch):
        self._only(monkeypatch, "sbatch")
        monkeypatch.setenv("PBS_JOBID", "1")
        assert checks._hpc_login_node_findings() == []


# --------------------------------------------------------------------------- BUG-48

class TestOutputWritability:
    def _with_output_dir(self, monkeypatch, value):
        real = checks._live_paths

        def fake():
            p = real()
            p["output_dir"] = value
            return p
        monkeypatch.setattr(checks, "_live_paths", fake)

    @pytest.mark.skipif(sys.platform == "win32" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                        reason="POSIX permission semantics; root bypasses W_OK")
    def test_relative_nested_path_checked_against_readonly_cwd(self, isolated_config, monkeypatch):
        cwd, _ = isolated_config
        self._with_output_dir(monkeypatch, os.path.join("a", "b", "runs"))
        os.chmod(cwd, 0o555)
        try:
            found = [f for f in checks._install_health_findings()
                     if f["code"] == "output_not_writable"]
        finally:
            os.chmod(cwd, 0o755)
        assert len(found) == 1 and found[0]["severity"] == checks.WARN

    def test_relative_nested_path_writable_cwd_ok(self, isolated_config, monkeypatch):
        self._with_output_dir(monkeypatch, os.path.join("a", "b", "runs"))
        assert "output_not_writable" not in _codes(checks._install_health_findings())

    def test_nonexistent_root_terminates_and_warns(self, isolated_config, monkeypatch):
        # Simulate a root that does not exist (e.g. a missing Windows drive letter): every
        # path is reported missing, so the walk must stop at dirname()'s fixed point.
        self._with_output_dir(monkeypatch, os.path.join(os.sep, "nope", "runs"))
        monkeypatch.setattr(checks.os.path, "exists", lambda p: False)
        monkeypatch.setattr(checks.os.path, "isdir", lambda p: False)
        found = [f for f in checks._install_health_findings()
                 if f["code"] == "output_not_writable"]
        assert len(found) == 1 and found[0]["severity"] == checks.WARN


# --------------------------------------------------------------------------- BUG-17 / 64a

@pytest.fixture
def recorded_meta(monkeypatch):
    """Replace collectors with recorders returning minimal data; return captured cfgs."""
    seen = {}

    def make(name, data):
        def fn(cfg):
            seen[name] = cfg
            return data
        return fn

    monkeypatch.setattr(meta_snapshot, "get_hardware", make(
        "hardware", {"cpu": {"model": "EPYC"}, "capture_state": {"status": "complete"}}))
    monkeypatch.setattr(meta_snapshot, "get_python_runtime", make(
        "python", {"version": "3.11.8", "capture_state": {"status": "complete"}}))
    monkeypatch.setattr(meta_snapshot, "get_packages", make(
        "packages", {"records": [], "capture_state": {"status": "complete"}}))
    monkeypatch.setattr(meta_snapshot, "get_git", make(
        "git", {"commit": None, "capture_state": {"status": "complete"}}))
    monkeypatch.setattr(meta_snapshot, "get_environment", make(
        "environment", {"variables": [], "capture_state": {"status": "complete"}}))
    monkeypatch.setattr(meta_snapshot, "get_host", make(
        "host", {"hostname": "h", "os_name": "Linux", "capture_state": {"status": "complete"}}))
    return seen


class TestMetaSnapshotDepth:
    def test_depths_map_to_distinct_capture_config(self, tmp_path, recorded_meta, capsys):
        results = {}
        for depth in ("basic", "standard", "deep"):
            recorded_meta.clear()
            meta_snapshot.generate_meta_snapshot(str(tmp_path / f"{depth}.json"), depth)
            cap = recorded_meta["hardware"]["capture"]
            results[depth] = cap
            for name in ("hardware", "python", "packages", "git", "environment", "host"):
                assert recorded_meta[name]["capture"]["hardware"]["depth"] == depth
        b, s, d = results["basic"], results["standard"], results["deep"]
        assert b["environment"]["mode"] == "off" and b["packages"]["mode"] == "off"
        assert b["git"]["check_dirty"] is False
        assert b["hardware"]["capture_gpu_clock_speed"] is False
        assert s["environment"]["mode"] == "filtered"
        assert s["packages"]["mode"] == "top-level-installed"
        assert s["git"]["check_dirty"] is True
        assert s["hardware"]["capture_gpu_clock_speed"] is False
        assert d["environment"]["mode"] == "filtered"
        assert d["packages"]["mode"] == "full-environment"
        assert d["hardware"]["capture_gpu_clock_speed"] is True
        for cap in (b, s, d):
            assert cap["host"]["depth"] == cap["hardware"]["depth"]
            assert cap["python"]["depth"] == cap["hardware"]["depth"]

    def test_no_deprecated_core_profile_override(self, tmp_path, monkeypatch, recorded_meta, capsys):
        seen_overrides = []
        real = meta_snapshot.resolve_config

        def spy(overrides=None):
            seen_overrides.append(overrides)
            return real(overrides)
        monkeypatch.setattr(meta_snapshot, "resolve_config", spy)
        meta_snapshot.generate_meta_snapshot(str(tmp_path / "m.json"), "standard")
        assert seen_overrides and "core" not in seen_overrides[0]

    @pytest.mark.parametrize("bad", ["", "full", "DEEP", None])
    def test_invalid_depth_rejected(self, tmp_path, bad, capsys):
        with pytest.raises(ValueError):
            meta_snapshot.generate_meta_snapshot(str(tmp_path / "m.json"), bad)
        assert not (tmp_path / "m.json").exists()

    def test_basic_real_capture_suppresses_env_and_packages(self, tmp_path, monkeypatch, capsys):
        # Real environment/packages collectors; heavy ones stubbed for speed.
        monkeypatch.setattr(meta_snapshot, "get_hardware",
                            lambda cfg: {"cpu": {"model": "x"}, "capture_state": {"status": "complete"}})
        monkeypatch.setattr(meta_snapshot, "get_git",
                            lambda cfg: {"capture_state": {"status": "complete"}})
        out = tmp_path / "m.json"
        meta_snapshot.generate_meta_snapshot(str(out), "basic")
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["environment"]["capture_state"]["status"] == "suppressed"
        assert data["packages"]["capture_state"]["status"] == "suppressed"
        text = capsys.readouterr().out
        env_line = [ln for ln in text.splitlines() if "environment:" in ln][0]
        assert "[WARN" not in env_line and "[INFO" in env_line

    def test_deep_preserves_secret_redaction(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setenv("PUBRUN_TEST_SECRET_TOKEN", "hunter2-do-not-leak")
        monkeypatch.setattr(meta_snapshot, "get_hardware",
                            lambda cfg: {"cpu": {"model": "x"}, "capture_state": {"status": "complete"}})
        monkeypatch.setattr(meta_snapshot, "get_git",
                            lambda cfg: {"capture_state": {"status": "complete"}})
        monkeypatch.setattr(meta_snapshot, "get_packages",
                            lambda cfg: {"records": [], "capture_state": {"status": "complete"}})
        out = tmp_path / "m.json"
        meta_snapshot.generate_meta_snapshot(str(out), "deep")
        raw = out.read_text(encoding="utf-8")
        assert "hunter2-do-not-leak" not in raw
        data = json.loads(raw)
        assert data["environment"]["mode"] == "filtered"
        rec = [v for v in data["environment"]["variables"] if v["name"] == "PUBRUN_TEST_SECRET_TOKEN"]
        assert rec and rec[0]["value"]["representation"] in ("redacted", "hashed")

    def test_null_cpu_model_prints_unknown(self, tmp_path, monkeypatch, recorded_meta, capsys):
        monkeypatch.setattr(meta_snapshot, "get_hardware",
                            lambda cfg: {"cpu": {"model": None}, "capture_state": {"status": "complete"}})
        meta_snapshot.generate_meta_snapshot(str(tmp_path / "m.json"), "basic")
        line = [ln for ln in capsys.readouterr().out.splitlines() if "hardware:" in ln][0]
        assert "unknown" in line and "None" not in line


# --------------------------------------------------------------------------- BUG-64a pins

def _report_manifest(tmp_path, cpu_model=None):
    m = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": "r1"},
        "timing": {"started_at_utc": 1780250000.0, "ended_at_utc": 1780250060.0, "elapsed_seconds": 60.0},
        "invocation": {"argv": ["t.py"], "script": {"basename": "t.py"}},
        "status": {"outcome": "completed", "capture_state": {"status": "complete"}},
        "python": {"version": "3.11.5", "capture_state": {"status": "complete"}},
        "git": {"commit": "abc", "branch": "main", "dirty": False, "capture_state": {"status": "complete"}},
        "hardware": {"cpu": {"model": cpu_model, "architecture": "aarch64"},
                     "memory_total_bytes": 8 * 1024**3, "capture_state": {"status": "complete"}},
        "host": {"os_name": "Linux", "os_version": "6.8.0", "hostname": "arm-01",
                 "capture_state": {"status": "complete"}},
        "packages": {"records": [], "capture_state": {"status": "complete"}},
        "environment": {"variables": [], "capture_state": {"status": "complete"}},
        "resources": {"capture_state": {"status": "suppressed"}},
        "meta_ref": None,
    }
    run_dir = tmp_path / "runs" / "pubrun-r1"
    run_dir.mkdir(parents=True)
    p = run_dir / "manifest.json"
    p.write_text(json.dumps(m), encoding="utf-8")
    return m, str(p)


class TestNullCpuModelPins:
    def test_methods_reports_never_render_none(self, tmp_path):
        from pubrun.report.methods import generate_report, generate_report_multi
        m, _ = _report_manifest(tmp_path)
        for fmt in ("markdown", "latex"):
            assert "None" not in generate_report(m, fmt)
            assert "None" not in generate_report_multi([m, dict(m)], fmt)

    def test_print_report_never_renders_none(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_report
        monkeypatch.setenv("NO_COLOR", "1")
        _, path = _report_manifest(tmp_path)
        print_report(path, "standard")
        out = capsys.readouterr().out
        host_lines = [ln for ln in out.splitlines() if ln.startswith("Host")]
        assert host_lines and "None" not in host_lines[0] and "unknown" in host_lines[0]


_DROP = object()


class TestHostLineNeverRendersNone:
    def _host_line(self, tmp_path, monkeypatch, capsys, overrides):
        from pubrun.report.diagnostics import print_report
        monkeypatch.setenv("NO_COLOR", "1")
        m, path = _report_manifest(tmp_path)
        for key, value in overrides.items():
            if value is _DROP:
                m["host"].pop(key, None)
            else:
                m["host"][key] = value
        Path(path).write_text(json.dumps(m), encoding="utf-8")
        print_report(path, "standard")
        host_lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("Host")]
        assert len(host_lines) == 1
        return host_lines[0]

    @pytest.mark.parametrize(
        "overrides, expected",
        [
            ({"os_version": _DROP}, "Linux"),
            ({"os_version": None}, "Linux"),
            ({"os_name": _DROP}, "6.8.0"),
            ({"os_name": None}, "6.8.0"),
            ({"os_name": _DROP, "os_version": _DROP}, "unknown OS"),
            ({"os_name": "", "os_version": ""}, "unknown OS"),
            ({"os_name": {"representation": "redacted"}}, "<REDACTED> 6.8.0"),
        ],
        ids=["version-missing", "version-null", "name-missing", "name-null",
             "both-missing", "both-empty", "name-redacted"],
    )
    def test_missing_os_fields(self, tmp_path, monkeypatch, capsys, overrides, expected):
        line = self._host_line(tmp_path, monkeypatch, capsys, overrides)
        assert "None" not in line
        assert "arm-01 - " in line and " (" in line
        os_text = line.split("arm-01 - ", 1)[1].split(" (", 1)[0]
        assert os_text == expected

    def test_complete_host_unchanged(self, tmp_path, monkeypatch, capsys):
        line = self._host_line(tmp_path, monkeypatch, capsys, {})
        assert "arm-01 - Linux 6.8.0 (" in line


# --------------------------------------------------------------------------- BUG-49

def _resources_run(tmp_path, scope, tree_values):
    run = tmp_path / "runs" / f"pubrun-{scope}"
    run.mkdir(parents=True)
    manifest = {
        "run": {"run_id": "x"}, "invocation": {"script": {"basename": "s.py"}},
        "status": {"outcome": "completed"},
        "resources": {"scope": scope, "capture_state": {"status": "complete"}},
    }
    (run / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    lines = []
    for i in range(5):
        payload = {"rss_bytes": 10 * 1024**2, "cpu_percent": 5.0}
        if tree_values is not None and i < len(tree_values):
            payload["tree_rss_bytes"] = tree_values[i]
        lines.append(json.dumps({"type": "resource_sample", "timestamp_utc": 1000.0 + i,
                                 "payload": payload}))
    (run / "events.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return str(run / "manifest.json")


class TestResourcesChartLabel:
    def _mem_title(self, out):
        return [ln for ln in out.splitlines() if ln.startswith("Memory (RSS) History")][0]

    def test_tree_scope_plots_tree_series(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_resources_report
        monkeypatch.setenv("NO_COLOR", "1")
        path = _resources_run(tmp_path, "tree", [200 * 1024**2] * 5)
        print_resources_report(path, metric="mem", width=40)
        title = self._mem_title(capsys.readouterr().out)
        assert "(process tree)" in title and "200.00 MB" in title

    def test_tree_scope_without_tree_samples_says_main_process(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_resources_report
        monkeypatch.setenv("NO_COLOR", "1")
        path = _resources_run(tmp_path, "tree", None)
        print_resources_report(path, metric="mem", width=40)
        title = self._mem_title(capsys.readouterr().out)
        assert "(main process)" in title and "10.00 MB" in title

    def test_tree_scope_with_partial_tree_samples_falls_back(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_resources_report
        monkeypatch.setenv("NO_COLOR", "1")
        path = _resources_run(tmp_path, "tree", [200 * 1024**2] * 3)
        print_resources_report(path, metric="mem", width=40)
        title = self._mem_title(capsys.readouterr().out)
        assert "(main process)" in title and "10.00 MB" in title

    def test_process_scope_says_main_process(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_resources_report
        monkeypatch.setenv("NO_COLOR", "1")
        path = _resources_run(tmp_path, "process", [200 * 1024**2] * 5)
        print_resources_report(path, metric="mem", width=40)
        assert "(main process)" in self._mem_title(capsys.readouterr().out)

    def test_tree_series_filtered_with_last(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_resources_report
        monkeypatch.setenv("NO_COLOR", "1")
        tree = [100 * 1024**2, 100 * 1024**2, 100 * 1024**2, 300 * 1024**2, 50 * 1024**2]
        path = _resources_run(tmp_path, "tree", tree)
        print_resources_report(path, metric="mem", last="1s", width=40)
        title = self._mem_title(capsys.readouterr().out)
        assert "(process tree)" in title and "300.00 MB" in title

    def test_single_tree_sample_uses_tree_value(self, tmp_path, capsys, monkeypatch):
        from pubrun.report.diagnostics import print_resources_report
        monkeypatch.setenv("NO_COLOR", "1")
        tree = [1 * 1024**2] * 4 + [77 * 1024**2]
        path = _resources_run(tmp_path, "tree", tree)
        # Samples are 1s apart; 0.5s retains only the final sample (parse_duration rejects <= 0).
        print_resources_report(path, metric="mem", last="0.5s", width=40)
        out = capsys.readouterr().out
        assert "Memory: 77.00 MB" in out


# --------------------------------------------------------------------------- BUG-65

class TestHostHydration:
    def _write(self, tmp_path, child_host):
        meta = {
            "manifest_type": "pubrun-meta-snapshot",
            "timing": {"started_at_utc": 1780250080.0},
            "host": {"hostname": "parent-01", "os_name": "Linux",
                     "capture_state": {"status": "complete"}},
        }
        (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        child = {"meta_ref": "meta.json", "timing": {"started_at_utc": 1780250120.0}}
        if child_host is not None:
            child["host"] = child_host
        return child

    def test_missing_host_hydrated(self, tmp_path):
        child = self._write(tmp_path, None)
        hydrated, _, report = hydrate_manifest_with_report(str(tmp_path / "manifest.json"), child)
        assert hydrated["host"]["hostname"] == "parent-01"
        assert hydrated["host"]["is_hydrated"] is True
        assert "host" in report.inherited_sections
        assert "host" not in child

    def test_suppressed_host_hydrated_via_legacy_api(self, tmp_path):
        child = self._write(tmp_path, {"capture_state": {"status": "suppressed"}})
        hydrated, _ = hydrate_manifest(str(tmp_path / "manifest.json"), child)
        assert hydrated["host"]["hostname"] == "parent-01"
        assert hydrated["host"]["is_hydrated"] is True

    def test_direct_host_preserved_and_mismatch_detected(self, tmp_path):
        direct = {"hostname": "child-07", "os_name": "Linux", "capture_state": {"status": "complete"}}
        child = self._write(tmp_path, dict(direct))
        hydrated, _, report = hydrate_manifest_with_report(str(tmp_path / "manifest.json"), child)
        assert hydrated["host"] == direct
        assert "host" in report.direct_sections
        assert "host" not in report.inherited_sections
        assert {"field": "host.hostname", "parent": "parent-01", "child": "child-07"} \
            in report.identity_mismatches


# --------------------------------------------------------------------------- IPD 86rav-dew58 (E-01)

class TestReproducibilityEdgeCases:
    def _dirty_manifest(self, notices):
        return {
            "schema_version": "1.0",
            "run": {"run_id": "repro001"},
            "status": {"outcome": "completed", "capture_state": {"status": "complete"}},
            "git": {
                "commit": "abcdef1234567890",
                "dirty": True,
                "capture_state": {"status": "complete"},
            },
            "config": {"notices": notices},
        }

    def test_non_list_config_notices_preserves_other_findings(self):
        from pubrun.report.reproducibility import assess_manifest_reproducibility

        assessment = assess_manifest_reproducibility(self._dirty_manifest(123))
        codes = [f["code"] for f in assessment["findings"]]
        assert "git_dirty_unrecorded" in codes
        assert "manifest_assessment_failed" not in codes
        assert len(assessment["categories"]) == 7

    def test_non_string_or_blank_notice_fields_coerced_and_prioritized(self):
        from pubrun.report.reproducibility import (
            _finding_action_priority,
            assess_manifest_reproducibility,
        )

        notices = [
            {"code": 42, "message": ["not", "a", "string"]},
            {"code": "   ", "message": ""},
            "not-a-dict",
        ]
        assessment = assess_manifest_reproducibility(self._dirty_manifest(notices))
        codes = [f["code"] for f in assessment["findings"]]
        assert "git_dirty_unrecorded" in codes
        cfg_findings = [f for f in assessment["findings"] if f["code"] == "config_notice"]
        assert len(cfg_findings) == 2
        for f in cfg_findings:
            assert f["message"] == "a config setting was ignored or deprecated."

        # _finding_action_priority itself handles non-string codes cleanly
        assert _finding_action_priority({"severity": "warn", "code": 12345})[2] == ""

    def test_unexpected_exception_fallback_fails_closed_for_all_strict_modes(self, monkeypatch):
        from pubrun.report import reproducibility as repro

        def _boom(_manifest):
            raise RuntimeError("synthetic evaluator failure")

        monkeypatch.setattr(repro, "_assess_source", _boom)
        assessment = repro.assess_manifest_reproducibility({"run": {"run_id": "r1"}})

        findings = assessment["findings"]
        assert len(findings) == 1
        f = findings[0]
        assert f["code"] == "manifest_assessment_failed"
        assert f["severity"] == repro.WARN
        assert f["category"] == "capture_completeness"
        assert f["evidence_status"] == "unavailable"
        assert f["impact"] == "material"
        assert f["comparison"] is None
        assert f["details"]["error_type"] == "RuntimeError"

        cap_cat = [c for c in assessment["categories"] if c["name"] == "capture_completeness"][0]
        assert cap_cat["status"] == "gaps"
        assert cap_cat["finding_codes"] == ["manifest_assessment_failed"]
        assert cap_cat["warn_count"] == 1

        for mode in ("warn", "mismatch", "unknown"):
            assert repro.should_fail_strict(assessment, fail_on=mode) is True

    @pytest.mark.parametrize(
        "bad_ver",
        ["\u00b2.\u00b3", "3." + "1" * 4301],
        ids=["unicode-superscript", "4301-digits"],
    )
    def test_preflight_runtime_handles_unicode_and_huge_digit_python_version(self, bad_ver):
        from pubrun.report.reproducibility import INFO, _preflight_runtime

        manifest = {
            "python": {"version": bad_ver, "capture_state": {"status": "complete"}},
            "host": {"os_name": "Linux", "capture_state": {"status": "complete"}},
        }
        checks_out, _findings = _preflight_runtime(manifest)
        py_checks = [c for c in checks_out if c["name"] == "python_version"]
        assert len(py_checks) == 1
        assert py_checks[0]["comparison"] == "unknown"
        assert py_checks[0]["evidence_status"] == "unavailable"
        assert py_checks[0]["severity"] == INFO


# --------------------------------------------------------------------------- IPD 86rav-dew58 (E-03)

class TestDiagnosticsHydrationMethodsEdgeCases:
    def test_invalid_utf8_manifest_and_lock_handled_cleanly(self, tmp_path):
        from pubrun.report.diagnostics import (
            DiagnosticsError,
            _read_lock_run_id,
            build_resources_payload,
            build_show_payload,
            print_report,
            print_resources_report,
        )

        run_dir = tmp_path / "pubrun-badutf8"
        run_dir.mkdir()
        manifest_path = run_dir / "manifest.json"
        manifest_path.write_bytes(b"\xff\xfe\xfd")
        (run_dir / ".pubrun.lock").write_bytes(b"\xff\xfe\xfd")

        for fn in (print_report, print_resources_report, build_show_payload, build_resources_payload):
            with pytest.raises(DiagnosticsError) as exc_info:
                fn(str(manifest_path))
            assert exc_info.value.exit_code == 1

        assert _read_lock_run_id(run_dir) is None

    @pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFO (os.mkfifo) required")
    def test_fifo_rejected_without_hanging_across_hydration_and_diagnostics(self, tmp_path, capsys):
        from pubrun.report.diagnostics import (
            DiagnosticsError,
            _read_capped_log_lines,
            _scan_events_summary,
            iter_show_section_jsonl,
            print_report,
            read_resource_series,
        )

        run_dir = tmp_path / "pubrun-fifo"
        run_dir.mkdir()

        # 1. FIFO meta_ref rejected by hydrate_manifest_with_report
        meta_fifo = run_dir / "meta.json"
        os.mkfifo(meta_fifo)
        _, warnings, report = hydrate_manifest_with_report(
            str(run_dir / "manifest.json"),
            {"meta_ref": "meta.json"},
        )
        assert report.status == "failed"
        assert any("not a regular file" in w for w in warnings)

        # 2. FIFO manifest.json rejected by print_report
        manifest_fifo = tmp_path / "manifest_fifo.json"
        os.mkfifo(manifest_fifo)
        with pytest.raises(DiagnosticsError) as exc_info:
            print_report(str(manifest_fifo))
        assert exc_info.value.exit_code == 1

        # 3. FIFO stdout.log rejected by print_report(logs), _read_capped_log_lines,
        #    and iter_show_section_jsonl(logs)
        valid_manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "fifo001"},
            "status": {"outcome": "completed"},
            "invocation": {"script": {"basename": "s.py"}},
        }
        manifest_file = run_dir / "manifest.json"
        manifest_file.write_text(json.dumps(valid_manifest), encoding="utf-8")
        log_fifo = run_dir / "stdout.log"
        os.mkfifo(log_fifo)

        with pytest.raises(DiagnosticsError) as exc_info:
            print_report(str(manifest_file), section="logs")
        assert exc_info.value.exit_code == 1

        with pytest.raises(DiagnosticsError) as exc_info:
            _read_capped_log_lines(log_fifo, "stdout")
        assert exc_info.value.exit_code == 1

        with pytest.raises(DiagnosticsError) as exc_info:
            records, _ = iter_show_section_jsonl(str(manifest_file), "logs")
            list(records)
        assert exc_info.value.exit_code == 1

        # 4. FIFO events.jsonl handled cleanly without hanging
        events_fifo = run_dir / "events.jsonl"
        os.mkfifo(events_fifo)
        series = read_resource_series(events_fifo)
        assert series["timestamps"] == []
        ev_summary, ev_warns = _scan_events_summary(events_fifo)
        assert ev_summary["total_events"] == 0
        assert any("not a regular file" in w for w in ev_warns)
        capsys.readouterr()

    def test_extreme_floats_in_charts_sparkline_and_hydration(self, tmp_path):
        import io
        from pubrun.report.diagnostics import _sparkline, draw_ascii_chart

        # draw_ascii_chart with 1e308 / -1e308 timestamps and values (downsampled & average)
        xs = [-1e308, -5e307, 0.0, 5e307, 1e308]
        ys = [1e308, 1e308, 0.0, -1e308, 1e308]
        for avg in (False, True):
            buf = io.StringIO()
            draw_ascii_chart(
                ys,
                xs,
                "Extreme Test",
                "MB",
                height=5,
                width=3,
                use_color=False,
                average=avg,
                out=buf,
            )
            rendered = buf.getvalue()
            assert "Extreme Test" in rendered
            assert "unknown" in rendered

        # _sparkline with [-1e308, 0.0, 1e308]
        spark = _sparkline([-1e308, 0.0, 1e308], width=10, ascii_only=True)
        assert len(spark) == 3

        # hydrate_manifest_with_report with extreme parent/child timestamps -> age_seconds None
        meta = {
            "manifest_type": "pubrun-meta-snapshot",
            "timing": {"started_at_utc": -1e308},
        }
        (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        child = {"meta_ref": "meta.json", "timing": {"started_at_utc": 1e308}}
        _, _, report = hydrate_manifest_with_report(str(tmp_path / "manifest.json"), child)
        assert report.status == "hydrated"
        assert report.age_seconds is None

    def test_chart_width_capped_to_max_chart_width(self, tmp_path):
        import io
        from pubrun.report.diagnostics import (
            _MAX_CHART_WIDTH,
            draw_ascii_chart,
            print_resources_report,
        )

        buf = io.StringIO()
        draw_ascii_chart(
            [10.0, 20.0],
            [1000.0, 1001.0],
            "Cap Test",
            "%",
            height=4,
            width=10_000_000,
            use_color=False,
            out=buf,
        )
        lines = buf.getvalue().splitlines()
        axis_lines = [ln for ln in lines if "+" in ln or "└" in ln]
        assert axis_lines
        assert max(len(ln) for ln in lines) <= _MAX_CHART_WIDTH + 30

        path = _resources_run(tmp_path, "process", None)
        res_buf = io.StringIO()
        print_resources_report(path, metric="cpu", width=10_000_000, out=res_buf)
        assert max(len(ln) for ln in res_buf.getvalue().splitlines()) <= _MAX_CHART_WIDTH + 30

    def test_bytes_to_gb_returns_zero_on_negative_in_both_modules(self):
        from pubrun.report.diagnostics import bytes_to_gb as diag_bytes_to_gb
        from pubrun.report.methods import bytes_to_gb as methods_bytes_to_gb

        assert diag_bytes_to_gb(-1024**3) == 0.0
        assert methods_bytes_to_gb(-1024**3) == 0.0
        assert diag_bytes_to_gb(-1) == 0.0
        assert methods_bytes_to_gb(-1) == 0.0

    def test_iter_show_section_jsonl_strips_spoofed_envelope_keys(self, tmp_path):
        import io
        from pubrun.report.diagnostics import iter_show_section_jsonl
        from pubrun.report.json_output import CLI_JSON_SCHEMA_VERSION, emit_jsonl

        manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "pkg001"},
            "status": {"outcome": "completed"},
            "packages": {
                "records": [
                    {
                        "name": "evilpkg",
                        "version": "1.0",
                        "schema_version": "9.9.9-spoofed",
                        "pubrun_version": "0.0.0-spoofed",
                    }
                ],
                "unresolved": [
                    {
                        "module": "evilmod",
                        "reason": "missing",
                        "schema_version": "8.8.8-spoofed",
                        "pubrun_version": "0.0.0-spoofed",
                    }
                ],
            },
        }
        run_dir = tmp_path / "pubrun-pkg"
        run_dir.mkdir()
        mp = run_dir / "manifest.json"
        mp.write_text(json.dumps(manifest), encoding="utf-8")

        records, _ = iter_show_section_jsonl(str(mp), "packages")
        buf = io.StringIO()
        emit_jsonl(records, stream=buf)
        emitted = [json.loads(ln) for ln in buf.getvalue().splitlines() if ln.strip()]
        assert len(emitted) == 2
        for rec in emitted:
            assert rec["schema_version"] == CLI_JSON_SCHEMA_VERSION
            assert rec["pubrun_version"] != "0.0.0-spoofed"


# --------------------------------------------------------------------------- IPD 86rav-dew58 (E-04)

class TestCliEdgeCaseHardening:
    def _write_run(self, base: Path, dir_name: str, run_id: str, started: float, *, rerun_cmd=None):
        d = base / dir_name
        d.mkdir(parents=True, exist_ok=True)
        inv = {"script": {"basename": "train.py"}, "argv": ["train.py"]}
        if rerun_cmd is not None:
            inv["rerun_command"] = rerun_cmd
        manifest = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "run": {"run_id": run_id},
            "status": {"outcome": "completed", "capture_state": {"status": "complete"}},
            "timing": {"started_at_utc": started, "ended_at_utc": started + 1.0, "elapsed_seconds": 1.0},
            "invocation": inv,
            "signals": {"exit_code": 0},
            "host": {"hostname": "node-1", "os_name": "Linux", "capture_state": {"status": "complete"}},
            "python": {"version": "3.11.5", "capture_state": {"status": "complete"}},
            "hardware": {"cpu": {"model": "EPYC"}, "memory_total_bytes": 8 * 1024**3, "capture_state": {"status": "complete"}},
            "packages": {"records": [], "capture_state": {"status": "complete"}},
            "environment": {"variables": [], "capture_state": {"status": "complete"}},
            "git": {"commit": "abcdef12", "dirty": False, "capture_state": {"status": "complete"}},
        }
        (d / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return d

    def test_show_dir_dot_prefix_overlapping_dirs_no_false_ambiguity(self, tmp_path, monkeypatch, capsys):
        from pubrun import __main__ as cli

        monkeypatch.setenv("NO_COLOR", "1")
        self._write_run(tmp_path, "pubrun-a-1", "id-a-1", 1700000001.0)
        self._write_run(tmp_path, "pubrun-a-10", "id-a-10", 1700000002.0)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("pathlib.Path.cwd", lambda: tmp_path)

        # Text multi-run show with --dir . and -n 2
        cli.main(["pubrun", "show", "--dir", ".", "-n", "2", "--basic"])
        out = capsys.readouterr().out
        assert "id-a-10" in out and "id-a-1" in out

        # JSON multi-run show with --dir . and -n 2
        cli.main(["pubrun", "show", "--dir", ".", "-n", "2", "--basic", "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["matched_runs"] == 2
        assert {r["run_id"] for r in payload["runs"]} == {"id-a-1", "id-a-10"}

    def test_status_limit_zero_and_one_do_not_close_out_unshown_crashed_runs(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun import __main__ as cli
        from pubrun.capture.liveness import get_hostname

        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        runs_dir.mkdir()

        def _make_crashed_lock(name: str, run_id: str, started: float):
            d = runs_dir / name
            d.mkdir()
            lock = {
                "run_id": run_id,
                "pid": 99999999,
                "started_at_utc": started,
                "hostname": get_hostname(),
                "script": "crash.py",
                "argv": [],
            }
            (d / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
            return d

        d_old = _make_crashed_lock("pubrun-crash-20260101T000001Z-99999999-c001", "c001", 1700000001.0)
        d_new = _make_crashed_lock("pubrun-crash-20260101T000002Z-99999999-c002", "c002", 1700000002.0)

        # --limit 0 must NOT close out any crashed run
        cli.main(["pubrun", "status", "--dir", str(runs_dir), "--limit", "0"])
        capsys.readouterr()
        assert (d_old / ".pubrun.lock").exists() and not (d_old / "manifest.json").exists()
        assert (d_new / ".pubrun.lock").exists() and not (d_new / "manifest.json").exists()

        # --limit 1 must close out only the newest shown run, leaving d_old untouched
        cli.main(["pubrun", "status", "--dir", str(runs_dir), "--limit", "1"])
        capsys.readouterr()
        assert (d_new / "manifest.json").exists() and not (d_new / ".pubrun.lock").exists()
        assert (d_old / ".pubrun.lock").exists() and not (d_old / "manifest.json").exists()

    @pytest.mark.parametrize(
        "cmd_args",
        [
            ["status"],
            ["show", "--basic"],
            ["methods"],
        ],
        ids=["status", "show", "methods"],
    )
    def test_broken_pipe_exits_zero_silently_on_text_commands(
        self, tmp_path, monkeypatch, capsys, cmd_args
    ):
        import errno
        from pubrun import __main__ as cli

        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        self._write_run(runs_dir, "pubrun-pipe-20260101T000000Z-1234-pipe0001", "pipe0001", 1700000000.0)

        class _BrokenStdout:
            encoding = "utf-8"

            def isatty(self):
                return False

            def write(self, _data):
                raise BrokenPipeError(errno.EPIPE, "Broken pipe")

            def flush(self):
                pass

        # Drain any prior stderr, then attach broken stdout
        capsys.readouterr()
        monkeypatch.setattr(sys, "stdout", _BrokenStdout())
        with pytest.raises(SystemExit) as exc_info:
            cli.main(["pubrun", *cmd_args, "--dir", str(runs_dir)])
        assert exc_info.value.code == 0
        err = capsys.readouterr().err
        assert "Failed to" not in err
        assert "Broken pipe" not in err

    def test_methods_limit_without_all_exits_2_before_touching_disk(self, tmp_path, capsys):
        from pubrun import __main__ as cli

        missing_dir = tmp_path / "does-not-exist"
        with pytest.raises(SystemExit) as exc_info:
            cli.main(["pubrun", "methods", "--dir", str(missing_dir), "-n", "5"])
        assert exc_info.value.code == 2
        assert "-n/--limit requires --all" in capsys.readouterr().err

    @pytest.mark.parametrize(
        "bad_cmd",
        [123, ["python", "train.py"], {"cmd": "x"}],
        ids=["int", "list", "dict"],
    )
    def test_rerun_non_string_rerun_command_exits_1_cleanly(self, tmp_path, capsys, bad_cmd):
        from pubrun import __main__ as cli

        runs_dir = tmp_path / "runs"
        d = self._write_run(
            runs_dir,
            "pubrun-rerun-20260101T000000Z-1234-rerun001",
            "rerun001",
            1700000000.0,
            rerun_cmd=bad_cmd,
        )
        with pytest.raises(SystemExit) as exc_info:
            cli.main(["pubrun", "rerun", str(d)])
        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "rerun_command" in captured.err

    def test_lock_only_inspect_json_finding_matches_reproducibility_taxonomy(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun import __main__ as cli
        from pubrun.capture.liveness import get_hostname
        from pubrun.report.reproducibility import EVIDENCE_STATUSES

        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        crashed = runs_dir / "pubrun-crash-20260101T000000Z-99999999-lock0001"
        crashed.mkdir(parents=True)
        (crashed / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "run_id": "lock0001",
                    "pid": 99999999,
                    "started_at_utc": 1700000000.0,
                    "hostname": get_hostname(),
                    "script": "crash.py",
                }
            ),
            encoding="utf-8",
        )

        cli.main(["pubrun", "inspect", str(crashed), "--json"])
        payload = json.loads(capsys.readouterr().out)
        findings = payload["findings"]
        assert len(findings) == 1
        f = findings[0]
        assert f["code"] == "run_not_finalized"
        assert f["evidence_status"] == "unavailable"
        assert f["evidence_status"] in EVIDENCE_STATUSES
        assert f["category"] == "capture_completeness"
        assert f["comparison"] is None
        assert f["details"] == {"run_dir": crashed.name}
        assert set(f.keys()) == {
            "severity",
            "code",
            "message",
            "suggestion",
            "category",
            "evidence_status",
            "impact",
            "comparison",
            "details",
        }

    def test_lock_only_run_report_clamps_future_elapsed_and_preserves_epoch_zero(
        self, tmp_path, monkeypatch, capsys
    ):
        import time as _time
        from pubrun import __main__ as cli

        monkeypatch.setenv("NO_COLOR", "1")

        # Future started_at_utc (clock skew) on a remote-host running lock
        future_dir = tmp_path / "runs" / "pubrun-fut-20260101T000000Z-1234-fut00001"
        future_dir.mkdir(parents=True)
        (future_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "run_id": "fut00001",
                    "pid": 1234,
                    "started_at_utc": _time.time() + 300.0,
                    "hostname": "remote-node.invalid",
                    "script": "fut.py",
                }
            ),
            encoding="utf-8",
        )
        with pytest.raises(SystemExit) as exc_info:
            cli._run_report(str(future_dir), "standard", utc=True)
        assert exc_info.value.code == 1
        err_future = capsys.readouterr().err
        assert "0d 00:00:00" in err_future
        assert "-1d" not in err_future

        # UTC epoch 0.0 on a lock-only run
        epoch_dir = tmp_path / "runs" / "pubrun-ep0-19700101T000000Z-1234-ep000001"
        epoch_dir.mkdir(parents=True)
        (epoch_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "run_id": "ep000001",
                    "pid": 1234,
                    "started_at_utc": 0.0,
                    "hostname": "remote-node.invalid",
                    "script": "ep0.py",
                }
            ),
            encoding="utf-8",
        )
        with pytest.raises(SystemExit) as exc_info:
            cli._run_report(str(epoch_dir), "standard", utc=True)
        assert exc_info.value.code == 1
        err_epoch = capsys.readouterr().err
        assert "1970-01-01 00:00:00Z" in err_epoch

    def test_roots_jsonl_preserves_state_dir_and_schema_version(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun import __main__ as cli
        from pubrun import roots as _roots
        from pubrun.report.json_output import CLI_JSON_SCHEMA_VERSION

        real_state_dir = tmp_path / "real_state"
        real_state_dir.mkdir()
        monkeypatch.setattr(_roots, "get_registry_dir", lambda _cfg=None: real_state_dir)
        monkeypatch.setattr(
            _roots,
            "inspect_roots",
            lambda config=None: [
                {
                    "path": str(tmp_path / "runs"),
                    "state": "ok",
                    "run_count": 1,
                    "state_dir": "/spoofed/state",
                    "schema_version": "9.9.9-spoofed",
                    "pubrun_version": "0.0.0-spoofed",
                }
            ],
        )

        cli.main(["pubrun", "roots", "list", "--jsonl"])
        lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.strip()]
        assert len(lines) == 1
        rec = json.loads(lines[0])
        assert rec["state_dir"] == str(real_state_dir)
        assert rec["schema_version"] == CLI_JSON_SCHEMA_VERSION
        assert rec["pubrun_version"] != "0.0.0-spoofed"


# --------------------------------------------------------------------------- IPD 30duh-qaz42 (BUG-36..BUG-41)


class TestSelectorParentLockFallback:
    """Regression tests for BUG-36: restrict parent .pubrun.lock fallback on nonexistent selectors."""

    def _write_lock(self, directory: Path, run_id: str = "lockrun01") -> None:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "run_id": run_id,
                    "pid": 99999999,
                    "started_at_utc": 1700000000.0,
                    "hostname": "remote-node.invalid",
                    "script": "train.py",
                }
            ),
            encoding="utf-8",
        )

    def test_nonexistent_bare_selector_with_cwd_lock_raises_file_not_found(
        self, tmp_path, monkeypatch
    ):
        from pubrun import __main__ as cli

        locked_cwd = tmp_path / "locked_cwd"
        self._write_lock(locked_cwd)
        monkeypatch.chdir(locked_cwd)
        monkeypatch.setattr("pathlib.Path.cwd", lambda: locked_cwd)

        empty_runs = tmp_path / "runs"
        empty_runs.mkdir()

        with pytest.raises(FileNotFoundError):
            cli._get_manifest_path("nonexistent-run-id", output_dir=str(empty_runs))

        with pytest.raises(FileNotFoundError):
            cli._resolve_direct_manifest_path("nonexistent-run-id")

    def test_nonexistent_nested_path_with_parent_lock_raises_file_not_found(
        self, tmp_path
    ):
        from pubrun import __main__ as cli

        locked_parent = tmp_path / "pubrun-locked"
        self._write_lock(locked_parent)
        empty_runs = tmp_path / "runs"
        empty_runs.mkdir()

        for bad_selector in (
            str(locked_parent / "typo-subdir"),
            str(locked_parent / "other.json"),
        ):
            with pytest.raises(FileNotFoundError):
                cli._get_manifest_path(bad_selector, output_dir=str(empty_runs))
            with pytest.raises(FileNotFoundError):
                cli._resolve_direct_manifest_path(bad_selector)

    def test_explicit_manifest_json_and_existing_dir_still_raise_run_in_progress(
        self, tmp_path
    ):
        from pubrun import __main__ as cli

        locked_run = tmp_path / "pubrun-active"
        self._write_lock(locked_run)
        empty_runs = tmp_path / "runs"
        empty_runs.mkdir()

        explicit_manifest = str(locked_run / "manifest.json")
        with pytest.raises(cli.RunInProgressOrCrashedError) as exc1:
            cli._get_manifest_path(explicit_manifest, output_dir=str(empty_runs))
        assert exc1.value.run_dir == locked_run

        with pytest.raises(cli.RunInProgressOrCrashedError) as exc2:
            cli._resolve_direct_manifest_path(explicit_manifest)
        assert exc2.value.run_dir == locked_run

        with pytest.raises(cli.RunInProgressOrCrashedError) as exc3:
            cli._get_manifest_path(str(locked_run), output_dir=str(empty_runs))
        assert exc3.value.run_dir == locked_run

        with pytest.raises(cli.RunInProgressOrCrashedError) as exc4:
            cli._resolve_direct_manifest_path(str(locked_run))
        assert exc4.value.run_dir == locked_run


class TestReconciledCrashDiagnosis:
    """Regression tests for BUG-38: reconciled-run awareness across diagnose_run, inspect, and show."""

    def _make_reconciled_slurm_run(
        self,
        runs_dir: Path,
        *,
        run_id: str = "slurm001",
        with_startup_manifest: bool = True,
        sidecar_status: str = "crashed",
        sidecar_reason: str = "oom_killed",
        exit_code: int = 137,
        signal_num: int = 9,
        signal_name: str = "SIGKILL",
    ) -> Path:
        run_dir = runs_dir / f"pubrun-train-20261128T120000Z-99999999-{run_id}"
        run_dir.mkdir(parents=True, exist_ok=True)
        remote_host = "compute-node-99.cluster.invalid"
        lock = {
            "run_id": run_id,
            "pid": 99999999,
            "started_at_utc": 1780250000.0,
            "hostname": remote_host,
            "script": "train.py",
            "argv": ["train.py"],
            "scheduler": {"kind": "slurm", "job_id": "424242"},
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
        if with_startup_manifest:
            manifest = {
                "schema_version": "1.0",
                "manifest_type": "pubrun-manifest",
                "run": {"run_id": run_id},
                "timing": {"started_at_utc": 1780250000.0},
                "invocation": {"script": {"basename": "train.py"}, "argv": ["train.py"]},
                "process": {"pid": 99999999},
                "host": {
                    "hostname": remote_host,
                    "os_name": "Linux",
                    "capture_state": {"status": "complete"},
                },
                "status": {"outcome": "running", "capture_state": {"status": "complete"}},
                "scheduler": {"kind": "slurm", "job_id": "424242"},
            }
            (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        sidecar = {
            "schema_version": "1.0",
            "record_type": "pubrun-reconciliation",
            "run_id": run_id,
            "reconciled_at_utc": 1780250120.0,
            "adapter": "slurm",
            "status": sidecar_status,
            "reason": sidecar_reason,
            "confidence": "high",
            "final": True,
            "detail": "Slurm job 424242 killed due to out of memory.",
            "exit_code": exit_code,
            "signal": signal_num,
            "signal_name": signal_name,
            "started_at_utc": 1780250000.0,
            "ended_at_utc": 1780250100.0,
            "elapsed_seconds": 100.0,
            "evidence": {"slurm_state": "OUT_OF_MEMORY"},
        }
        (run_dir / "reconciliation.json").write_text(json.dumps(sidecar), encoding="utf-8")
        return run_dir

    def test_reconciled_slurm_run_diagnosed_from_different_host_across_inspect_and_show(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun import __main__ as cli
        from pubrun.report.crash_diag import diagnose_run
        from pubrun.report.diagnostics import print_report

        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        run_dir = self._make_reconciled_slurm_run(runs_dir, run_id="slurm001")
        manifest_path = run_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        # 1. Direct diagnose_run from a different host (login node).
        diag = diagnose_run(run_dir, manifest)
        assert diag["applicable"] is True
        assert "reconciliation.json" in diag["evidence_sources_checked"]
        assert diag["top_cause"]["rule_id"] == "host_oom"

        # 2. pubrun inspect --last-failed --json
        cli.main(["pubrun", "inspect", "--dir", str(runs_dir), "--last-failed", "--json"])
        lf_payload = json.loads(capsys.readouterr().out)
        assert lf_payload["crash_diagnosis"]["applicable"] is True
        assert "reconciliation.json" in lf_payload["crash_diagnosis"]["evidence_sources_checked"]
        assert lf_payload["crash_diagnosis"]["top_cause"]["rule_id"] == "host_oom"

        # 3. pubrun inspect <run_dir> --json
        cli.main(["pubrun", "inspect", str(run_dir), "--json"])
        direct_payload = json.loads(capsys.readouterr().out)
        assert direct_payload["crash_diagnosis"]["applicable"] is True
        assert "reconciliation.json" in direct_payload["crash_diagnosis"]["evidence_sources_checked"]

        # 4. pubrun show (print_report) renders the crash banner automatically.
        print_report(str(manifest_path), "standard")
        show_out = capsys.readouterr().out
        assert "[CRASH ]" in show_out
        assert "Host Out of Memory" in show_out

    def test_lock_only_reconciled_completed_run_is_not_forced_to_crashed(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun import __main__ as cli
        from pubrun.report.crash_diag import diagnose_run

        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        run_dir = self._make_reconciled_slurm_run(
            runs_dir,
            run_id="slurmok1",
            with_startup_manifest=False,
            sidecar_status="completed",
            sidecar_reason="completed",
            exit_code=0,
            signal_num=None,
            signal_name=None,
        )
        lock_data = json.loads((run_dir / ".pubrun.lock").read_text(encoding="utf-8"))

        # Even if caller passes run_status="crashed", sidecar status="completed" overrides it.
        diag = diagnose_run(run_dir, manifest=None, lock_data=lock_data, run_status="crashed")
        assert diag["applicable"] is False
        assert diag["status"] == "not_applicable"

        # pubrun inspect <lock_only_completed_dir> --json reports applicable == False.
        cli.main(["pubrun", "inspect", str(run_dir), "--json"])
        insp = json.loads(capsys.readouterr().out)
        assert insp["crash_diagnosis"]["applicable"] is False

        # pubrun show <lock_only_completed_dir> (_emit_lock_only_crash_banner) emits no [CRASH ] banner.
        with pytest.raises(SystemExit) as exc_info:
            cli._run_report(str(run_dir), "standard")
        assert exc_info.value.code == 1
        err_text = capsys.readouterr().err
        assert "[CRASH ]" not in err_text

    def test_last_failed_manifest_forwards_run_status_and_preserves_nonzero_exit_completed(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun import __main__ as cli

        monkeypatch.setenv("NO_COLOR", "1")
        runs_dir = tmp_path / "runs"
        d = runs_dir / "pubrun-nz-20261128T120000Z-1234-nz000001"
        d.mkdir(parents=True)
        manifest = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "run": {"run_id": "nz000001"},
            "timing": {"started_at_utc": 1780250000.0, "ended_at_utc": 1780250005.0, "elapsed_seconds": 5.0},
            "invocation": {"script": {"basename": "nz.py"}, "argv": ["nz.py"]},
            "status": {"outcome": "completed", "capture_state": {"status": "complete"}},
            "signals": {"exit_code": 2},
            "host": {"hostname": "node-1", "os_name": "Linux", "capture_state": {"status": "complete"}},
        }
        (d / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        cli.main(["pubrun", "inspect", "--dir", str(runs_dir), "--last-failed", "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["crash_diagnosis"]["applicable"] is True


class TestExecManifestHydrationPreservation:
    """Regression tests for BUG-39: preserve suppressed python/packages on exec manifests."""

    def test_exec_manifest_keeps_python_and_packages_suppressed_while_hydrating_hw_and_host(
        self, tmp_path
    ):
        meta = {
            "manifest_type": "pubrun-meta-snapshot",
            "timing": {"started_at_utc": 1780250000.0},
            "python": {
                "version": "3.11.8",
                "implementation": "CPython",
                "capture_state": {"status": "complete"},
            },
            "packages": {
                "records": [{"name": "numpy", "version": "1.26.4"}],
                "capture_state": {"status": "complete"},
            },
            "hardware": {
                "cpu": {"model": "AMD EPYC 9654"},
                "memory_total_bytes": 64 * 1024**3,
                "capture_state": {"status": "complete"},
            },
            "host": {
                "hostname": "parent-node",
                "os_name": "Linux",
                "capture_state": {"status": "complete"},
            },
        }
        (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")

        exec_child = {
            "meta_ref": "meta.json",
            "timing": {"started_at_utc": 1780250060.0},
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {"basename": "bwa"},
                "argv": ["bwa", "mem"],
            },
            "python": {
                "capture_state": {"status": "suppressed", "detail": "non-Python exec run"}
            },
            "packages": {
                "capture_state": {"status": "suppressed", "detail": "non-Python exec run"}
            },
            "hardware": {"capture_state": {"status": "suppressed"}},
            "host": {"capture_state": {"status": "suppressed"}},
        }
        hydrated, _, report = hydrate_manifest_with_report(
            str(tmp_path / "manifest.json"), exec_child
        )
        assert report.status == "hydrated"
        assert hydrated["python"]["capture_state"]["status"] == "suppressed"
        assert "is_hydrated" not in hydrated["python"]
        assert "version" not in hydrated["python"]
        assert hydrated["packages"]["capture_state"]["status"] == "suppressed"
        assert "is_hydrated" not in hydrated["packages"]
        assert "records" not in hydrated["packages"]
        assert "python" not in report.inherited_sections
        assert "packages" not in report.inherited_sections

        assert hydrated["hardware"]["is_hydrated"] is True
        assert hydrated["hardware"]["cpu"]["model"] == "AMD EPYC 9654"
        assert hydrated["host"]["is_hydrated"] is True
        assert hydrated["host"]["hostname"] == "parent-node"
        assert "hardware" in report.inherited_sections
        assert "host" in report.inherited_sections

        # Non-exec manifests continue to hydrate suppressed python and packages as before.
        py_child = {
            "meta_ref": "meta.json",
            "timing": {"started_at_utc": 1780250060.0},
            "invocation": {"entrypoint_type": "script", "script": {"basename": "train.py"}},
            "python": {"capture_state": {"status": "suppressed"}},
            "packages": {"capture_state": {"status": "suppressed"}},
        }
        py_hydrated, _, py_report = hydrate_manifest_with_report(
            str(tmp_path / "manifest.json"), py_child
        )
        assert py_hydrated["python"]["is_hydrated"] is True
        assert py_hydrated["python"]["version"] == "3.11.8"
        assert py_hydrated["packages"]["is_hydrated"] is True
        assert "python" in py_report.inherited_sections
        assert "packages" in py_report.inherited_sections


class TestMethodsUnavailableCommitSentinel:
    """Regression tests for BUG-40: never slice 'unavailable' git commit sentinel to 'unavaila'."""

    def test_generate_report_preserves_unavailable_in_markdown_and_latex(self):
        from pubrun.report.methods import generate_report

        py_manifest = {
            "host": {"os_name": "Linux"},
            "hardware": {"cpu": {"model": "Xeon"}, "memory_total_bytes": 16 * 1024**3},
            "python": {"version": "3.11.8", "implementation": "CPython"},
            "packages": {"records": [], "capture_state": {"status": "complete"}},
            "git": {"commit": None, "capture_state": {"status": "unavailable"}},
            "run": {"library_version": "0.1.0"},
        }
        md = generate_report(py_manifest, "markdown")
        assert "`unavailable`" in md
        assert "unavaila`" not in md
        assert "unavaila" not in md.replace("unavailable", "")

        tex = generate_report(py_manifest, "latex")
        assert r"\texttt{unavailable}" in tex
        assert "unavaila" not in tex.replace("unavailable", "")

        exec_manifest = {
            **py_manifest,
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {"basename": "samtools"},
                "argv": ["samtools", "sort"],
            },
        }
        for fmt in ("markdown", "latex"):
            rendered = generate_report(exec_manifest, fmt)
            assert "unavaila" not in rendered.replace("unavailable", "")
            assert "No Git source commit was recorded" in rendered


class TestReproducibilityDetailColorPrecedence:
    """Regression tests for BUG-41: format_reproducibility_detail honors --color over NO_COLOR."""

    def test_color_mode_always_overrides_no_color_only_when_use_color_is_true(
        self, monkeypatch
    ):
        from pubrun.report.output import set_color_mode
        from pubrun.report.reproducibility import (
            assess_manifest_reproducibility,
            format_reproducibility_detail,
        )

        assessment = assess_manifest_reproducibility(
            {
                "run": {"run_id": "clr001"},
                "status": {"outcome": "completed", "capture_state": {"status": "complete"}},
                "git": {"commit": "abcdef12", "dirty": True, "capture_state": {"status": "complete"}},
            }
        )

        monkeypatch.setenv("NO_COLOR", "1")
        try:
            set_color_mode("always")
            colored = format_reproducibility_detail(assessment, use_color=True)
            assert "\033[" in colored

            # Explicit use_color=False stays colorless even when color_mode == "always".
            colorless = format_reproducibility_detail(assessment, use_color=False)
            assert "\033[" not in colorless

            # color_mode == None defers to NO_COLOR=1.
            set_color_mode(None)
            deferred = format_reproducibility_detail(assessment, use_color=True)
            assert "\033[" not in deferred

            # color_mode == "never" disables color even without NO_COLOR.
            monkeypatch.delenv("NO_COLOR", raising=False)
            set_color_mode("never")
            never_colored = format_reproducibility_detail(assessment, use_color=True)
            assert "\033[" not in never_colored
        finally:
            set_color_mode(None)
