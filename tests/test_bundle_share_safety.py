"""Behavioral unit tests for pubrun.bundle.share_safety (IPD 89bij-vim89)."""
from __future__ import annotations

import json
import re
from typing import Any, Dict

import pytest

from pubrun.bundle import (
    BUNDLE_SHARE_SAFETY_VERSION,
    REDACTED,
    IdentityContext,
    ShareSafetyReport,
    check_bundle_members_share_safe,
    check_config_share_safe,
    check_json_document_share_safe,
    check_manifest_share_safe,
    check_text_share_safe,
)
from pubrun.bundle import share_safety as ss_mod


def _fake_tok(prefix: str, fill: str = "a", count: int = 24) -> str:
    """Build synthetic credential-shaped strings at runtime without static secret literals."""
    return prefix + (fill * count)


def _fake_jwt() -> str:
    return ".".join(["eyJ" + ("a" * 14), "eyJ" + ("b" * 14), "c" * 16])


def _win_home(user: str, sep: str = "\\") -> str:
    return f"C:{sep}Users{sep}{user}"


def _mac_home(user: str) -> str:
    return "/" + "Users" + "/" + user


def _linux_home(user: str) -> str:
    return "/" + "home" + "/" + user


def _safe_manifest() -> Dict[str, Any]:
    """Return a clean, schema-valid, structurally redacted run manifest."""
    return {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": "20261128_120000_abcd1234",
            "run_label": "baseline-experiment",
            "group_id": "study-a",
            "library_version": "1.4.0",
            "capture_state": {"status": "complete"},
        },
        "timing": {
            "started_at_utc": 1732795200.0,
            "ended_at_utc": 1732795210.0,
            "elapsed_seconds": 10.0,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "argv": ["train.py", "--epochs", "5"],
            "command_line": "train.py --epochs 5",
            "entrypoint_type": "script",
            "script": {"path": "train.py", "real_path": "train.py", "basename": "train.py"},
            "working_directory": {"path": REDACTED, "real_path": REDACTED},
            "capture_state": {"status": "complete"},
        },
        "capture": {
            "output_base_dir": REDACTED,
            "run_dir": REDACTED,
            "console_capture_mode": "standard",
            "capture_state": {"status": "complete"},
        },
        "status": {
            "outcome": "completed",
            "exit_code": 0,
            "capture_state": {"status": "complete"},
        },
        "process": {
            "pid": 12345,
            "ppid": 1000,
            "user": {
                "username": {"representation": "redacted"},
                "uid": None,
                "gid": None,
            },
            "capture_state": {"status": "complete"},
        },
        "host": {
            "os_name": "Linux",
            "hostname": REDACTED,
            "capture_state": {"status": "complete"},
        },
        "python": {
            "executable": REDACTED,
            "version": "3.12.2",
            "implementation": "CPython",
            "prefix": REDACTED,
            "base_prefix": REDACTED,
            "virtual_env": REDACTED,
            "sys_path": [REDACTED, REDACTED],
            "environment_kind": "venv",
            "capture_state": {"status": "complete"},
        },
        "packages": {
            "mode": "imported-only",
            "snapshot_stage": "final",
            "records": [
                {
                    "name": "numpy",
                    "version": "2.0.0",
                    "location": REDACTED,
                    "source": "imported",
                    "observed_at": "startup",
                }
            ],
            "capture_state": {"status": "complete"},
        },
        "environment": {
            "mode": "filtered",
            "variables": [
                {
                    "name": "OMP_NUM_THREADS",
                    "value": {"representation": "plain", "value": "4"},
                    "source": "process",
                },
                {
                    "name": "HOME",
                    "value": {"representation": "redacted"},
                    "source": "process",
                },
                {
                    "name": "API_TOKEN",
                    "value": {"representation": "redacted"},
                    "source": "process",
                },
            ],
            "capture_state": {"status": "complete"},
        },
        "git": {
            "repo_root": REDACTED,
            "commit": "0123456789abcdef",
            "branch": "main",
            "dirty": False,
            "remote_url": {
                "representation": "plain",
                "value": "https://github.com/org/repo.git",
            },
            "capture_state": {"status": "complete"},
        },
        "console": {
            "capture_mode": "standard",
            "stdout": {"captured": True, "path": "stdout.log"},
            "stderr": {"captured": True, "path": "stderr.log"},
            "combined": {"captured": False, "path": None},
            "capture_state": {"status": "complete"},
        },
        "subprocesses": [
            {
                "argv": ["echo", "ok"],
                "resolved_executable": "echo",
                "cwd": REDACTED,
                "exit_code": 0,
                "capture_state": {"status": "complete"},
            }
        ],
        "config": {
            "resolved_config_path": "config.resolved.json",
            "sources_path": REDACTED,
            "source_files": [{"path": REDACTED}],
            "capture_state": {"status": "complete"},
        },
        "filesystem": {
            "run_dir": {"path": REDACTED, "mount_point": REDACTED, "fstype": "ext4"},
            "tmpdir": {"path": REDACTED, "mount_point": REDACTED, "fstype": "tmpfs"},
            "capture_state": {"status": "complete"},
        },
        "scheduler": {
            "kind": "slurm",
            "job_id": REDACTED,
            "array_job_id": REDACTED,
            "partition": "gpu",
            "capture_state": {"status": "complete"},
        },
        "meta_ref": REDACTED,
        "extensions": {},
    }


def _assert_no_raw_echo(report: ShareSafetyReport, *raw_needles: str) -> None:
    serialized = json.dumps(report.to_dict())
    for needle in raw_needles:
        assert needle not in serialized, f"raw needle {needle!r} echoed in {serialized}"
        for finding in report.findings:
            assert needle not in finding.message
            assert needle not in finding.location
            assert needle not in finding.rule_id


class TestRequiredRedactedManifestFields:
    def test_clean_manifest_passes(self) -> None:
        report = check_manifest_share_safe(_safe_manifest())
        assert report.safe is True
        assert report.version == BUNDLE_SHARE_SAFETY_VERSION
        assert report.findings == ()

    @pytest.mark.parametrize(
        "mutator,raw_value,expected_loc",
        [
            (lambda m: m["host"].__setitem__("hostname", "node-07.cluster.edu"), "node-07.cluster.edu", "host.hostname"),
            (lambda m: m["process"]["user"].__setitem__("username", {"representation": "plain", "value": "alice_u"}), "alice_u", "process.user.username"),
            (lambda m: m["process"]["user"].__setitem__("username", {"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "a" * 64}), "a" * 64, "process.user.username"),
            (lambda m: m["process"]["user"].__setitem__("username", {"representation": "redacted", "value": "leaked_user_val"}), "leaked_user_val", "process.user.username"),
            (lambda m: m["process"]["user"].__setitem__("username", {"representation": "redacted", "hash_value": "deadbeef" * 8}), "deadbeef" * 8, "process.user.username"),
            (lambda m: m["process"]["user"].__setitem__("uid", 1042), "1042", "process.user.uid"),
            (lambda m: m["process"]["user"].__setitem__("gid", 0), "gid_sentinel_none", "process.user.gid"),
            (lambda m: m["python"].__setitem__("executable", "/opt/py/bin/python"), "/opt/py/bin/python", "python.executable"),
            (lambda m: m["python"].__setitem__("prefix", "/opt/venv"), "/opt/venv", "python.prefix"),
            (lambda m: m["python"].__setitem__("base_prefix", "/usr/local"), "/usr/local", "python.base_prefix"),
            (lambda m: m["python"].__setitem__("virtual_env", "/srv/myenv"), "/srv/myenv", "python.virtual_env"),
            (lambda m: m["python"].__setitem__("sys_path", [REDACTED, "/srv/site-packages"]), "/srv/site-packages", "python.sys_path[1]"),
            (lambda m: m["capture"].__setitem__("output_base_dir", "/scratch/runs"), "/scratch/runs", "capture.output_base_dir"),
            (lambda m: m["capture"].__setitem__("run_dir", "/scratch/runs/r1"), "/scratch/runs/r1", "capture.run_dir"),
            (lambda m: m["invocation"]["working_directory"].__setitem__("path", "/work/proj"), "/work/proj", "invocation.working_directory.path"),
            (lambda m: m["invocation"]["working_directory"].__setitem__("real_path", "/real/proj"), "/real/proj", "invocation.working_directory.real_path"),
            (lambda m: m["git"].__setitem__("repo_root", "/src/myrepo"), "/src/myrepo", "git.repo_root"),
            (lambda m: m.__setitem__("meta_ref", "/scratch/meta.json"), "/scratch/meta.json", "meta_ref"),
            (lambda m: m["filesystem"]["run_dir"].__setitem__("path", "/mnt/lustre/r1"), "/mnt/lustre/r1", "filesystem.run_dir.path"),
            (lambda m: m["filesystem"]["tmpdir"].__setitem__("mount_point", "/mnt/nvme0"), "/mnt/nvme0", "filesystem.tmpdir.mount_point"),
            (lambda m: m["config"].__setitem__("resolved_config_path", "/tmp/config.resolved.json"), "/tmp/config.resolved.json", "config.resolved_config_path"),
            (lambda m: m["config"].__setitem__("sources_path", "/tmp/sources.json"), "/tmp/sources.json", "config.sources_path"),
            (lambda m: m["config"]["source_files"][0].__setitem__("path", "/etc/pubrun.toml"), "/etc/pubrun.toml", "config.source_files[0].path"),
            (lambda m: m["packages"]["records"][0].__setitem__("location", "/usr/lib/python/site-packages"), "/usr/lib/python/site-packages", "packages.records[0].location"),
            (lambda m: m["subprocesses"][0].__setitem__("cwd", "/work/sub"), "/work/sub", "subprocesses[0].cwd"),
            (lambda m: m["console"]["stdout"].__setitem__("path", "/var/log/stdout.log"), "/var/log/stdout.log", "console.stdout.path"),
            (lambda m: m["console"]["stderr"].__setitem__("path", "custom_err.log"), "custom_err.log", "console.stderr.path"),
            (lambda m: m["scheduler"].__setitem__("job_id", "9876543"), "9876543", "scheduler.job_id"),
            (lambda m: m["scheduler"].__setitem__("array_job_id", "9876500"), "9876500", "scheduler.array_job_id"),
        ],
    )
    def test_unredacted_manifest_field_rejected_without_echo(
        self, mutator: Any, raw_value: str, expected_loc: str
    ) -> None:
        m = _safe_manifest()
        mutator(m)
        report = check_manifest_share_safe(m)
        assert report.safe is False
        assert any(f.location == expected_loc for f in report.findings)
        _assert_no_raw_echo(report, raw_value)

    @pytest.mark.parametrize(
        "env_entry,raw_secret",
        [
            ({"name": "API_TOKEN", "value": {"representation": "plain", "value": "tok_secret_99"}}, "tok_secret_99"),
            ({"name": "API_TOKEN", "value": {"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "b" * 64}}, "b" * 64),
            ({"name": "API_TOKEN", "value": {"representation": "redacted", "value": "stale_secret_val"}}, "stale_secret_val"),
            ({"name": "HOME", "value": {"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "c" * 64}}, "c" * 64),
            ({"name": "UserProfile", "value": {"representation": "plain", "value": _win_home("winuser")}}, "winuser"),
            ({"name": "ComputerName", "value": {"representation": "plain", "value": "WIN-WORKSTATION-9"}}, "WIN-WORKSTATION-9"),
            ({"name": "SLURM_JOB_USER", "value": {"representation": "plain", "value": "hpc_alice"}}, "hpc_alice"),
        ],
    )
    def test_sensitive_and_identifying_env_vars_rejected(
        self, env_entry: Dict[str, Any], raw_secret: str
    ) -> None:
        m = _safe_manifest()
        m["environment"]["variables"].append(env_entry)
        report = check_manifest_share_safe(m)
        assert report.safe is False
        assert any(f.rule_id == "unredacted_env_var" for f in report.findings)
        _assert_no_raw_echo(report, raw_secret)

    @pytest.mark.parametrize(
        "remote_obj",
        [
            {"representation": "redacted"},
            {"representation": "suppressed"},
            {"representation": "plain", "value": "https://github.com/org/repo.git"},
            {"representation": "plain", "value": "git@github.com:org/repo.git"},
        ],
    )
    def test_safe_git_remote_urls_accepted(self, remote_obj: Dict[str, Any]) -> None:
        m = _safe_manifest()
        m["git"]["remote_url"] = remote_obj
        report = check_manifest_share_safe(m)
        assert report.safe is True, report.findings

    @pytest.mark.parametrize(
        "remote_obj,raw_leak",
        [
            ({"representation": "plain", "value": "https://alice:pw123@github.com/org/repo.git"}, "pw123"),
            ({"representation": "plain", "value": "https://[REDACTED]@github.com/org/repo.git"}, "https://[REDACTED]@"),
            ({"representation": "plain", "value": f"https://{_fake_tok('ghp_')}@github.com/org/repo.git"}, _fake_tok("ghp_")),
            ({"representation": "plain", "value": "alice@github.com:org/repo.git"}, "alice@github.com"),
            ({"representation": "plain", "value": "file:///srv/repos/project"}, "/srv/repos/project"),
            ({"representation": "plain", "value": "/srv/repos/project"}, "/srv/repos/project"),
            ({"representation": "plain", "value": r"C:\repos\project"}, r"C:\repos\project"),
            ({"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "d" * 64}, "d" * 64),
        ],
    )
    def test_unsafe_git_remote_urls_rejected(
        self, remote_obj: Dict[str, Any], raw_leak: str
    ) -> None:
        m = _safe_manifest()
        m["git"]["remote_url"] = remote_obj
        report = check_manifest_share_safe(m)
        assert report.safe is False
        assert any(f.rule_id == "unsafe_git_remote_url" for f in report.findings)
        _assert_no_raw_echo(report, raw_leak)


class TestConfigChecksAndRouting:
    def test_config_structural_fields_checked(self) -> None:
        clean_cfg = {
            "core": {"output_dir": "", "meta_ref": REDACTED},
            "registry": {"state_dir": "[REDACTED]"},
            "report": {"meta_ref_allowed_dirs": [REDACTED, ""]},
            "redaction": {"sensitive_keys_regex": "[REDACTED]"},
        }
        assert check_config_share_safe(clean_cfg).safe is True

        for bad_cfg, raw, loc in [
            ({"core": {"output_dir": "/scratch/out"}}, "/scratch/out", "core.output_dir"),
            ({"core": {"meta_ref": "/scratch/meta.json"}}, "/scratch/meta.json", "core.meta_ref"),
            ({"registry": {"state_dir": "/var/lib/pubrun"}}, "/var/lib/pubrun", "registry.state_dir"),
            ({"report": {"meta_ref_allowed_dirs": ["/shared/meta"]}}, "/shared/meta", "report.meta_ref_allowed_dirs[0]"),
        ]:
            rep = check_config_share_safe(bad_cfg)
            assert rep.safe is False
            assert any(f.location == loc for f in rep.findings)
            _assert_no_raw_echo(rep, raw)

    def test_exact_posix_basename_routing(self) -> None:
        # bundle_manifest.json is generic JSON, NOT a run manifest.
        bundle_manifest = {
            "schema_version": "1.0",
            "bundle_type": "pubrun-bundle",
            "host": {"hostname": "not-checked-as-run-manifest"},
        }
        members = {
            "bundle_manifest.json": json.dumps(bundle_manifest).encode("utf-8"),
            "runs/r1/manifest.json": json.dumps(_safe_manifest()).encode("utf-8"),
            "runs/r1/config.resolved.json": json.dumps(
                {"core": {"output_dir": REDACTED}}
            ).encode("utf-8"),
        }
        assert check_bundle_members_share_safe(members).safe is True

        # Unredacted nested runs/r1/manifest.json and runs/r1/config.resolved.json MUST route
        # to the manifest and config structural validators respectively.
        bad_manifest = _safe_manifest()
        bad_manifest["host"]["hostname"] = "leaked-host-42"
        bad_members = {
            "runs/r1/manifest.json": json.dumps(bad_manifest).encode("utf-8"),
            "runs/r1/config.resolved.json": json.dumps(
                {"core": {"output_dir": "/srv/leaked_out"}}
            ).encode("utf-8"),
        }
        rep = check_bundle_members_share_safe(bad_members)
        assert rep.safe is False
        assert any(f.member == "runs/r1/manifest.json" and f.location == "host.hostname" for f in rep.findings)
        assert any(f.member == "runs/r1/config.resolved.json" and f.location == "core.output_dir" for f in rep.findings)
        _assert_no_raw_echo(rep, "leaked-host-42", "/srv/leaked_out")

    def test_case_insensitive_posix_basename_routing(self) -> None:
        bad_manifest = _safe_manifest()
        bad_manifest["host"]["hostname"] = "leaked-host-upper"
        bad_cfg = {"core": {"output_dir": "/srv/leaked_upper_out"}}

        lower_rep = check_bundle_members_share_safe(
            {
                "runs/r1/manifest.json": json.dumps(bad_manifest).encode("utf-8"),
                "runs/r1/config.resolved.json": json.dumps(bad_cfg).encode("utf-8"),
            }
        )
        upper_rep = check_bundle_members_share_safe(
            {
                "runs/r1/MANIFEST.JSON": json.dumps(bad_manifest).encode("utf-8"),
                "runs/r1/Config.Resolved.JSON": json.dumps(bad_cfg).encode("utf-8"),
            }
        )
        assert upper_rep.safe is False
        lower_sig = sorted((f.location, f.rule_id) for f in lower_rep.findings)
        upper_sig = sorted((f.location, f.rule_id) for f in upper_rep.findings)
        assert upper_sig == lower_sig
        assert any(
            f.member == "runs/r1/MANIFEST.JSON" and f.location == "host.hostname"
            for f in upper_rep.findings
        )
        assert any(
            f.member == "runs/r1/Config.Resolved.JSON" and f.location == "core.output_dir"
            for f in upper_rep.findings
        )
        _assert_no_raw_echo(upper_rep, "leaked-host-upper", "/srv/leaked_upper_out")

    def test_non_secret_hashed_env_var_rejected(self) -> None:
        assert check_manifest_share_safe(_safe_manifest()).safe is True

        m = _safe_manifest()
        digest = "sha256:" + "a" * 64
        m["environment"]["variables"].append(
            {
                "name": "MY_CUSTOM",
                "value": {"representation": "hashed", "hash": digest},
                "source": "process",
            }
        )
        rep = check_manifest_share_safe(m)
        assert rep.safe is False
        assert any(f.rule_id == "unredacted_env_var" for f in rep.findings)
        _assert_no_raw_echo(rep, digest, "MY_CUSTOM")


class TestConfigHardening:
    def test_narrower_config_never_disables_default_secrets(self) -> None:
        weak_cfg = {
            "redaction": {
                "env_enabled": False,
                "argv_enabled": False,
                "representation": "hashed",
                "sensitive_keys_regex": "(?i)(CUSTOM_INTERNAL_SECRET)",
            }
        }
        m = _safe_manifest()
        m["environment"]["variables"].append(
            {"name": "DB_PASSWORD", "value": {"representation": "plain", "value": "pw_val_1"}}
        )
        rep_default = check_manifest_share_safe(m, config=weak_cfg)
        assert rep_default.safe is False
        _assert_no_raw_echo(rep_default, "pw_val_1")

        # Custom pattern also widens detection.
        m2 = _safe_manifest()
        m2["extensions"] = {"ns": {"CUSTOM_INTERNAL_SECRET": "custom_secret_val"}}
        rep_custom = check_manifest_share_safe(m2, config=weak_cfg)
        assert rep_custom.safe is False
        assert any(f.rule_id == "unredacted_secret_key" for f in rep_custom.findings)
        _assert_no_raw_echo(rep_custom, "custom_secret_val")


class TestHomePathsTokensAndKeys:
    @pytest.mark.parametrize(
        "payload",
        [
            _linux_home("alice") + "/project/data.csv",
            _mac_home("bob") + "/Documents/run.py",
            _win_home("alice", "\\") + "\\work\\run.py",
            _win_home("alice", "\\\\") + "\\\\work\\\\run.py",
            _win_home("bob", "/") + "/work/run.py",
        ],
    )
    def test_home_paths_detected_in_json_and_text(self, payload: str) -> None:
        rep_json = check_json_document_share_safe({"note": payload})
        assert rep_json.safe is False
        assert any(f.rule_id == "home_path" for f in rep_json.findings)
        _assert_no_raw_echo(rep_json, payload, "alice", "bob")

        rep_txt = check_text_share_safe(f"loaded from {payload}\n")
        assert rep_txt.safe is False
        assert any(f.rule_id == "home_path" for f in rep_txt.findings)
        _assert_no_raw_echo(rep_txt, payload, "alice", "bob")

    @pytest.mark.parametrize(
        "secret_text,expected_rule",
        [
            ("Authorization: Bearer " + ("x" * 20), "bearer_token"),
            ("val=" + _fake_tok("sk-"), "openai_key"),
            ("val=" + _fake_tok("sk-proj-"), "prefixed_key"),
            ("val=" + _fake_tok("ghp_"), "github_token"),
            ("val=" + _fake_tok("github_pat_"), "github_pat"),
            ("val=" + _fake_tok("glpat-"), "gitlab_pat"),
            ("val=" + _fake_tok("AKIA", "A", 16), "aws_access_key"),
            ("val=" + _fake_tok("hf_"), "huggingface_token"),
            ("val=" + _fake_tok("xoxb-", "1", 14), "slack_token"),
            ("-----BEGIN " + "RSA PRIVATE KEY-----", "pem_private_key"),
            (_fake_jwt(), "jwt_token"),
            ("postgres://alice:superpass@db.internal/app", "uri_credentials"),
            ("postgres://alice:[REDACTED]@db.internal/app", "uri_credentials"),
            ("https://rawtoken99@git.example.com/org/repo", "uri_credentials"),
        ],
    )
    def test_tokens_and_uri_credentials_detected(
        self, secret_text: str, expected_rule: str
    ) -> None:
        rep = check_text_share_safe(secret_text)
        assert rep.safe is False
        assert any(f.rule_id == expected_rule for f in rep.findings)
        _assert_no_raw_echo(rep, secret_text)

    def test_fully_redacted_uri_credentials_allowed_in_non_git_strings(self) -> None:
        rep = check_text_share_safe(
            "connected to postgres://<redacted>@db.example/app and https://[REDACTED]@host.example/api\n"
        )
        assert rep.safe is True, rep.findings

        rep_json = check_json_document_share_safe(
            {"url1": "postgres://<redacted>@db/app", "url2": "https://[REDACTED]@host/api"}
        )
        assert rep_json.safe is True, rep_json.findings

    def test_pem_end_pgp_and_benign_pem_markers(self) -> None:
        end_priv = ("A" * 64) + "\n-----END " + "PRIVATE KEY-----"
        end_rsa = "-----END " + "RSA PRIVATE KEY-----"
        begin_pgp = "-----BEGIN " + "PGP PRIVATE KEY BLOCK-----"

        for payload in (end_priv, end_rsa, begin_pgp):
            rep = check_text_share_safe(payload)
            assert rep.safe is False, payload
            assert any(f.rule_id == "pem_private_key" for f in rep.findings)
            _assert_no_raw_echo(rep, payload)

        for benign in (
            "-----BEGIN " + "PUBLIC KEY-----",
            "-----END " + "CERTIFICATE-----",
            "Proc-Type: 4,ENCRYPTED",
        ):
            rep_safe = check_text_share_safe(benign)
            assert rep_safe.safe is True, (benign, rep_safe.findings)

    def test_empty_password_uri_credentials_detected_and_redacted_marker_allowed(
        self,
    ) -> None:
        for raw_uri in (
            "see https://plainsecret99:@git.example.com/x",
            "see https://token:@github.com/x",
        ):
            rep = check_text_share_safe(raw_uri)
            assert rep.safe is False, raw_uri
            assert any(f.rule_id == "uri_credentials" for f in rep.findings)
            _assert_no_raw_echo(rep, raw_uri, "plainsecret99", "token:@")

        rep_allowed = check_text_share_safe("see https://[REDACTED]:@h/x\n")
        assert rep_allowed.safe is True, rep_allowed.findings

    def test_secret_keys_and_unsafe_dict_keys_use_redacted_key_location(self) -> None:
        raw_secret = _fake_tok("ghp_")
        raw_path_key = _linux_home("alice") + "/secret_dir"
        doc = {
            "api_key": "raw_api_value_99",
            "safe_token": "[REDACTED]",
            "null_password": None,
            "redacted_secret": {"representation": "redacted"},
            raw_path_key: "normal_value",
            f"key_{raw_secret}": "normal_value",
        }
        rep = check_json_document_share_safe(doc)
        assert rep.safe is False
        assert any(f.location == "api_key" and f.rule_id == "unredacted_secret_key" for f in rep.findings)
        assert any("<redacted-key>" in f.location and f.rule_id == "key_home_path" for f in rep.findings)
        assert any("<redacted-key>" in f.location and f.rule_id == "key_github_token" for f in rep.findings)
        _assert_no_raw_echo(rep, raw_secret, raw_path_key, "raw_api_value_99", "alice")


class TestIdentityContextAndFalsePositiveGuards:
    def test_identity_extraction_merge_and_degenerate_filtering(self) -> None:
        raw_manifest = {
            "host": {"hostname": "compute-09.hpc.example.edu"},
            "process": {"user": {"username": {"representation": "plain", "value": "unknown"}}},
            "capture": {"run_dir": _linux_home("researcher1") + "/runs/r1"},
            "invocation": {"working_directory": {"path": _win_home("WinAlice") + "\\proj"}},
            "environment": {
                "variables": [
                    {"name": "HOME", "value": {"representation": "plain", "value": "/"}},
                    {"name": "USERPROFILE", "value": {"representation": "plain", "value": "~"}},
                    {"name": "SLURM_JOB_USER", "value": {"representation": "plain", "value": "researcher1"}},
                    {"name": "SLURMD_NODENAME", "value": {"representation": "plain", "value": "gpu-node-03.cluster"}},
                    {"name": "HOST", "value": {"representation": "plain", "value": "localhost"}},
                ]
            },
        }
        ctx1 = IdentityContext.from_manifest_and_runtime(
            raw_manifest,
            include_runtime=False,
            extra_literals=("", "<redacted>", "[REDACTED]", "ProjectX", "ProjectX-Long"),
            extra_patterns=(r"GRANT-\d{4}",),
        )
        assert _linux_home("researcher1") in ctx1.home_dirs
        assert _win_home("WinAlice", "\\") in ctx1.home_dirs
        assert _win_home("WinAlice", "/") in ctx1.home_dirs
        assert "/" not in ctx1.home_dirs
        assert "~" not in ctx1.home_dirs
        assert "unknown" not in ctx1.usernames
        assert "researcher1" in ctx1.usernames
        assert "localhost" not in ctx1.hostnames
        assert "compute-09.hpc.example.edu" in ctx1.hostnames
        assert "compute-09" in ctx1.hostnames
        assert "gpu-node-03.cluster" in ctx1.hostnames
        assert "gpu-node-03" in ctx1.hostnames
        assert ctx1.extra_literals == ("ProjectX-Long", "ProjectX")

        ctx2 = IdentityContext.from_manifest_and_runtime(
            {"host": {"hostname": "login-02.hpc.example.edu"}},
            include_runtime=False,
            extra_patterns=(r"GRANT-\d{4}", r"CASE-[A-Z]+"),
        )
        merged = IdentityContext.merge([ctx1, ctx2])
        assert "compute-09" in merged.hostnames
        assert "login-02" in merged.hostnames
        assert len(merged.extra_patterns) == 2

    @pytest.mark.parametrize("bad_pattern", ["[unclosed", "", ".*", "a*", "^"])
    def test_invalid_or_empty_matching_extra_patterns_raise_value_error(
        self, bad_pattern: str
    ) -> None:
        with pytest.raises(ValueError):
            IdentityContext.from_manifest_and_runtime(
                None, include_runtime=False, extra_patterns=(bad_pattern,)
            )

    def test_identity_detected_across_all_member_types(self) -> None:
        ctx = IdentityContext.from_manifest_and_runtime(
            {
                "host": {"hostname": "node-alpha.lab.internal"},
                "process": {"user": {"username": {"representation": "plain", "value": "jdoe"}}},
            },
            include_runtime=False,
            extra_literals=("SecretGrant42",),
            extra_patterns=(r"INTERNAL-\d+",),
        )
        m = _safe_manifest()
        m["run"]["run_label"] = "run on node-alpha"
        members = {
            "runs/r1/manifest.json": json.dumps(m).encode("utf-8"),
            "runs/r1/events.jsonl": (
                json.dumps({"event": "note", "detail": "user jdoe ran SecretGrant42"}) + "\n"
            ).encode("utf-8"),
            "runs/r1/config.resolved.json": json.dumps(
                {"core": {"group": "INTERNAL-999"}}
            ).encode("utf-8"),
            "runs/r1/stdout.log": b"connected to node-alpha.lab.internal\n",
        }
        rep = check_bundle_members_share_safe(members, identity=ctx)
        assert rep.safe is False
        members_hit = {f.member for f in rep.findings}
        assert members_hit == {
            "runs/r1/manifest.json",
            "runs/r1/events.jsonl",
            "runs/r1/config.resolved.json",
            "runs/r1/stdout.log",
        }
        _assert_no_raw_echo(
            rep, "node-alpha", "jdoe", "SecretGrant42", "INTERNAL-999"
        )

    @pytest.mark.parametrize("username", ["ed", "pub", "run", "slurm", "script"])
    def test_short_or_enum_colliding_usernames_do_not_false_positive(
        self, username: str
    ) -> None:
        ctx = IdentityContext(usernames=(username,))
        m = _safe_manifest()
        rep = check_manifest_share_safe(m, identity=ctx)
        assert rep.safe is True, f"false positive for username={username!r}: {rep.findings}"


class TestFailClosedErrorPaths:
    def test_fail_closed_on_invalid_inputs_and_binary_members(self) -> None:
        members = {
            "runs/r1/bad_utf8.log": b"\xff\xfe\xfd",
            "runs/r1/manifest.json": b"{not valid json",
            "runs/r2/manifest.json": b"[1, 2, 3]",
            "runs/r1/events.jsonl": b'{"ok": 1}\n{bad jsonl\n',
            "runs/r1/nan.json": b'{"val": NaN}',
            "runs/r1/inf.jsonl": b'{"val": Infinity}\n',
            "runs/r1/profile.prof": b"\x00\x01\x02binary",
        }
        rep = check_bundle_members_share_safe(members)
        assert rep.safe is False
        rules_by_member = {f.member: f.rule_id for f in rep.findings}
        assert rules_by_member["runs/r1/bad_utf8.log"] == "invalid_utf8"
        assert rules_by_member["runs/r1/manifest.json"] == "invalid_json"
        assert rules_by_member["runs/r2/manifest.json"] == "invalid_manifest_type"
        assert rules_by_member["runs/r1/events.jsonl"] == "invalid_jsonl"
        assert rules_by_member["runs/r1/nan.json"] == "invalid_json"
        assert rules_by_member["runs/r1/inf.jsonl"] == "invalid_jsonl"
        assert rules_by_member["runs/r1/profile.prof"] == "disallowed_member_type"

    def test_non_dict_manifest_and_in_memory_nan_rejected(self) -> None:
        rep_list = check_manifest_share_safe(["not", "a", "dict"])
        assert rep_list.safe is False
        assert rep_list.findings[0].rule_id == "invalid_manifest_type"

        rep_nan = check_json_document_share_safe({"metric": float("nan")})
        assert rep_nan.safe is False
        assert any(f.rule_id == "non_finite_number" for f in rep_nan.findings)

    def test_internal_exception_fails_closed_without_echoing_secret(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fake_secret = _fake_tok("ghp_", "z", 24)

        def _boom(*args: Any, **kwargs: Any) -> Any:
            raise RuntimeError(f"unexpected failure with {fake_secret}")

        monkeypatch.setattr(ss_mod, "_check_manifest_structural", _boom)
        rep = check_manifest_share_safe(_safe_manifest())
        assert rep.safe is False
        assert len(rep.findings) == 1
        assert rep.findings[0].rule_id == "validator_error"
        assert "RuntimeError" in rep.findings[0].message
        _assert_no_raw_echo(rep, fake_secret)


def _safe_exec_and_dir_fp_manifest() -> Dict[str, Any]:
    """Return a share-safe manifest containing invocation.executable and directory_fingerprint."""
    manifest = _safe_manifest()
    manifest["invocation"]["entrypoint_type"] = "exec"
    manifest["invocation"]["executable"] = {
        "invoked": "apptainer",
        "path": REDACTED,
        "real_path": REDACTED,
        "basename": "apptainer",
        "size_bytes": 1024,
        "mtime": 1732795200.0,
        "ctime": 1732795100.0,
        "sha256": "a" * 64,
        "sha256_skipped": None,
        "format": "elf",
        "shebang": "#!/usr/bin/env python3",
        "version": "apptainer version 1.3.0",
        "container": {
            "runtime": "apptainer",
            "subcommand": "exec",
            "image": "docker://alpine:3.20",
            "image_path": REDACTED,
            "image_size_bytes": 4096,
            "image_mtime": 1732795000.0,
            "image_sha256": "b" * 64,
            "image_sha256_skipped": None,
        },
        "capture_state": {"status": "complete"},
    }
    manifest["data_files"] = {
        "inputs": [
            {
                "path": "data/dataset",
                "realpath": "data/dataset",
                "role": "input",
                "entry_type": "directory",
                "directory_fingerprint": {
                    "algorithm": "dir_fingerprint_v1",
                    "dataset_format": "parquet",
                    "excludes_mtime": True,
                    "file_count": 3,
                    "dir_count": 1,
                    "symlink_count": 0,
                    "special_count": 0,
                    "total_size_bytes": 4096,
                    "content_sampled_files": 3,
                    "content_bytes_hashed": 4096,
                    "max_depth_observed": 1,
                    "truncated": False,
                    "truncation_reason": None,
                    "content_truncated": False,
                    "bounds": {
                        "max_entries": 1000,
                        "max_depth": 10,
                        "max_content_files": 100,
                        "max_hash_bytes": 1048576,
                        "max_seconds": 5.0,
                    },
                },
            }
        ],
        "outputs": [],
        "mixed": [],
        "hashing_summary": {
            "max_hash_bytes": 1048576,
            "max_total_hash_bytes": 10485760,
            "max_total_hash_seconds": 10.0,
            "hash_algorithm": "sha256",
            "on_over_budget": "sample_hash",
            "total_bytes_hashed": 4096,
            "total_hash_seconds": 0.1,
            "files_hashed": 1,
            "files_sampled": 0,
            "directories_fingerprinted": 1,
            "files_skipped_over_budget": 0,
            "files_changed": 0,
            "files_failed": 0,
        },
    }
    return manifest


class TestExecutableAndDirectoryFingerprintShareSafety:
    @pytest.mark.parametrize(
        "field_path,raw_value,expected_home",
        [
            ("path", _linux_home("execuser1") + "/bin/solver", _linux_home("execuser1")),
            ("real_path", _mac_home("execuser2") + "/opt/solver", _mac_home("execuser2")),
            ("invoked", _win_home("execuser3") + "\\bin\\solver.exe", _win_home("execuser3")),
            ("shebang", "#!" + _linux_home("execuser4") + "/venv/bin/python", _linux_home("execuser4")),
            ("container.image", "file://" + _linux_home("execuser5") + "/imgs/app.sif", _linux_home("execuser5")),
            ("container.image_path", _linux_home("execuser6") + "/imgs/app.sif", _linux_home("execuser6")),
        ],
        ids=["path", "real_path", "invoked", "shebang", "container.image", "container.image_path"],
    )
    def test_identity_context_extracts_home_prefix_from_executable_fields(
        self, field_path: str, raw_value: str, expected_home: str
    ) -> None:
        executable: Dict[str, Any] = {"capture_state": {"status": "complete"}}
        if field_path.startswith("container."):
            subkey = field_path.split(".", 1)[1]
            executable["container"] = {subkey: raw_value}
        else:
            executable[field_path] = raw_value
        manifest = {"invocation": {"executable": executable}}

        ctx = IdentityContext.from_manifest_and_runtime(manifest, include_runtime=False)
        assert expected_home in ctx.home_dirs

    def test_identity_context_tolerates_absent_and_null_executable_or_container(self) -> None:
        for manifest in (
            {"invocation": {}},
            {"invocation": {"executable": None}},
            {"invocation": {"executable": {"container": None}}},
        ):
            ctx = IdentityContext.from_manifest_and_runtime(manifest, include_runtime=False)
            assert ctx.home_dirs == ()

    @pytest.mark.parametrize(
        "mutator,raw_value,expected_loc",
        [
            (
                lambda m: m["invocation"]["executable"].__setitem__("path", "/opt/site/bin/tool"),
                "/opt/site/bin/tool",
                "invocation.executable.path",
            ),
            (
                lambda m: m["invocation"]["executable"].__setitem__("real_path", "/opt/site/bin/tool.real"),
                "/opt/site/bin/tool.real",
                "invocation.executable.real_path",
            ),
            (
                lambda m: m["invocation"]["executable"]["container"].__setitem__("image_path", "/opt/site/imgs/app.sif"),
                "/opt/site/imgs/app.sif",
                "invocation.executable.container.image_path",
            ),
        ],
        ids=["executable.path", "executable.real_path", "executable.container.image_path"],
    )
    def test_unredacted_executable_host_paths_rejected_without_echo(
        self, mutator: Any, raw_value: str, expected_loc: str
    ) -> None:
        manifest = _safe_exec_and_dir_fp_manifest()
        mutator(manifest)
        rep = check_manifest_share_safe(manifest)
        assert rep.safe is False
        assert any(
            f.location == expected_loc and f.rule_id == "unredacted_manifest_field"
            for f in rep.findings
        )
        _assert_no_raw_echo(rep, raw_value)

    def test_executable_absent_null_container_and_redacted_fields_pass(self) -> None:
        # Absent executable passes.
        absent = _safe_manifest()
        assert "executable" not in absent["invocation"]
        assert check_manifest_share_safe(absent).safe is True

        # Null container with redacted path/real_path passes.
        null_container = _safe_exec_and_dir_fp_manifest()
        null_container["invocation"]["executable"]["container"] = None
        rep_null = check_manifest_share_safe(null_container)
        assert rep_null.safe is True, rep_null.findings

        # All three host-path fields equal to REDACTED pass.
        redacted_all = _safe_exec_and_dir_fp_manifest()
        rep_redacted = check_manifest_share_safe(redacted_all)
        assert rep_redacted.safe is True, rep_redacted.findings

        # Null host-path fields also pass.
        null_fields = _safe_exec_and_dir_fp_manifest()
        null_fields["invocation"]["executable"]["path"] = None
        null_fields["invocation"]["executable"]["real_path"] = None
        null_fields["invocation"]["executable"]["container"]["image_path"] = None
        rep_null_fields = check_manifest_share_safe(null_fields)
        assert rep_null_fields.safe is True, rep_null_fields.findings

    @pytest.mark.parametrize("identity_kind", ["username", "hostname"])
    @pytest.mark.parametrize(
        "key_needle",
        ["container", "runtime", "image", "bounds", "truncated"],
    )
    def test_schema_key_colliding_identity_produces_no_key_findings(
        self, identity_kind: str, key_needle: str
    ) -> None:
        manifest = _safe_exec_and_dir_fp_manifest()
        ctx = (
            IdentityContext(usernames=(key_needle,))
            if identity_kind == "username"
            else IdentityContext(hostnames=(key_needle,))
        )
        rep = check_manifest_share_safe(manifest, identity=ctx)
        assert rep.safe is True, f"false positive for {identity_kind}={key_needle!r}: {rep.findings}"
        assert not any(
            f.rule_id in ("key_identity_username", "key_identity_hostname")
            for f in rep.findings
        )

    @pytest.mark.parametrize(
        "target_field,enum_value",
        [
            ("dataset_format", "parquet"),
            ("on_over_budget", "sample_hash"),
            ("on_over_budget", "skip"),
        ],
    )
    def test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget(
        self, target_field: str, enum_value: str
    ) -> None:
        manifest = _safe_exec_and_dir_fp_manifest()
        if target_field == "dataset_format":
            manifest["data_files"]["inputs"][0]["directory_fingerprint"]["dataset_format"] = enum_value
        else:
            manifest["data_files"]["hashing_summary"]["on_over_budget"] = enum_value
        ctx = IdentityContext(usernames=(enum_value,))
        rep = check_manifest_share_safe(manifest, identity=ctx)
        assert rep.safe is True, f"false positive for {target_field}={enum_value!r}: {rep.findings}"
        assert not any(f.rule_id == "identity_username" for f in rep.findings)


class TestRedactedValueAllowlistAndLegacyEnvDict:
    def test_is_safe_redacted_value_strict_allowlist_and_null_fields(self) -> None:
        assert ss_mod._is_safe_redacted_value({"representation": "redacted"}) is True
        assert (
            ss_mod._is_safe_redacted_value(
                {"representation": "unavailable", "value": None}
            )
            is True
        )
        assert (
            ss_mod._is_safe_redacted_value(
                {
                    "representation": "suppressed",
                    "value": None,
                    "hash": None,
                    "hash_algorithm": None,
                    "hash_value": None,
                }
            )
            is True
        )
        assert (
            ss_mod._is_safe_redacted_value(
                {"representation": "redacted", "raw": "secret"}
            )
            is False
        )
        assert (
            ss_mod._is_safe_redacted_value(
                {"representation": "redacted", "hash_algorithm": "sha256"}
            )
            is False
        )

    def test_manifest_rejects_extra_key_and_hash_algorithm_and_accepts_unavailable(
        self,
    ) -> None:
        # {"representation": "unavailable", "value": None} is accepted.
        m_ok = _safe_manifest()
        m_ok["process"]["user"]["username"] = {
            "representation": "unavailable",
            "value": None,
        }
        rep_ok = check_manifest_share_safe(m_ok)
        assert rep_ok.safe is True, rep_ok.findings

        # Extra key {"representation": "redacted", "raw": "secret"} rejected without echo.
        secret_val = _fake_tok("sec_", "x", 12)
        m_extra = _safe_manifest()
        m_extra["process"]["user"]["username"] = {
            "representation": "redacted",
            "raw": secret_val,
        }
        rep_extra = check_manifest_share_safe(m_extra)
        assert rep_extra.safe is False
        assert any(
            f.location == "process.user.username"
            and f.rule_id == "unredacted_manifest_field"
            for f in rep_extra.findings
        )
        _assert_no_raw_echo(rep_extra, secret_val)

        # Non-null hash_algorithm rejected without echo.
        m_alg = _safe_manifest()
        m_alg["process"]["user"]["username"] = {
            "representation": "redacted",
            "hash_algorithm": "sha256",
        }
        rep_alg = check_manifest_share_safe(m_alg)
        assert rep_alg.safe is False
        assert any(
            f.location == "process.user.username"
            and f.rule_id == "unredacted_manifest_field"
            for f in rep_alg.findings
        )
        _assert_no_raw_echo(rep_alg, "sha256")

    def test_identity_context_extracts_from_legacy_dict_environment_variables(
        self,
    ) -> None:
        lin_home = _linux_home("leguser1")
        win_home = _win_home("leguser2")
        manifest: Dict[str, Any] = {
            "environment": {
                "variables": {
                    "HOME": lin_home,
                    "USER": "leguser1",
                    "HOSTNAME": "leg-node-01.cluster.example",
                    "USERPROFILE": {"representation": "plain", "value": win_home},
                    "LOGNAME": {"representation": "plain", "value": "leguser2"},
                    "SLURM_SUBMIT_HOST": {
                        "representation": "plain",
                        "value": "submit-02.cluster.example",
                    },
                    "API_TOKEN": {"representation": "redacted"},
                }
            }
        }
        ctx = IdentityContext.from_manifest_and_runtime(manifest, include_runtime=False)
        assert lin_home in ctx.home_dirs
        assert win_home in ctx.home_dirs
        assert "leguser1" in ctx.usernames
        assert "leguser2" in ctx.usernames
        assert "leg-node-01.cluster.example" in ctx.hostnames
        assert "leg-node-01" in ctx.hostnames
        assert "submit-02.cluster.example" in ctx.hostnames
        assert "submit-02" in ctx.hostnames

    def test_legacy_dict_environment_variables_structural_validation_no_echo(
        self,
    ) -> None:
        # Clean legacy dict passes.
        m_clean = _safe_manifest()
        m_clean["environment"]["variables"] = {
            "OMP_NUM_THREADS": "4",
            "CUSTOM_PLAIN": {"representation": "plain", "value": "ok"},
            "HOME": {"representation": "redacted"},
            "API_TOKEN": {"representation": "unavailable", "value": None},
        }
        rep_clean = check_manifest_share_safe(m_clean)
        assert rep_clean.safe is True, rep_clean.findings

        # Unredacted secret, identifying var, hashed var, non-null hash_algorithm,
        # and unsafe key name all fail closed without echoing raw values or unsafe keys.
        home_val = _linux_home("dictuser9")
        tok_val = _fake_tok("ghp_", "z", 22)
        unsafe_key = f"API_TOKEN_{home_val}"
        identity = IdentityContext(
            home_dirs=(home_val,),
            usernames=("dictuser9",),
        )
        m_bad = _safe_manifest()
        m_bad["environment"]["variables"] = {
            "HOME": home_val,
            "API_TOKEN": {"representation": "redacted", "raw": tok_val},
            "MY_HASHED": {
                "representation": "hashed",
                "hash_algorithm": "sha256",
                "hash_value": "a" * 64,
            },
            "MY_ALG": {
                "representation": "plain",
                "value": "1",
                "hash_algorithm": "sha256",
            },
            unsafe_key: tok_val,
        }
        rep_bad = check_manifest_share_safe(m_bad, identity=identity)
        assert rep_bad.safe is False
        locs = {
            f.location
            for f in rep_bad.findings
            if f.rule_id == "unredacted_env_var"
        }
        assert "environment.variables.HOME" in locs
        assert "environment.variables.API_TOKEN" in locs
        assert "environment.variables.MY_HASHED" in locs
        assert "environment.variables.MY_ALG" in locs
        assert "environment.variables.<redacted-key>" in locs
        _assert_no_raw_echo(rep_bad, home_val, tok_val, unsafe_key, "dictuser9")


class TestTupleTraversalAndStrictJsonlSplitting:
    def test_in_memory_tuple_and_nested_secret_key_tuple_detected_without_echo(
        self,
    ) -> None:
        home_val = _linux_home("tupuser")
        tok_val = _fake_tok("ghp_", "t", 24)
        identity = IdentityContext(home_dirs=(home_val,), usernames=("tupuser",))
        doc: Dict[str, Any] = {
            "items": (f"{home_val}/data.csv", ("nested", tok_val)),
            "api_key": ({f"path_{home_val}": "v"}, f"{home_val}/secret"),
        }
        rep = check_json_document_share_safe(doc, identity=identity)
        assert rep.safe is False
        rules = {f.rule_id for f in rep.findings}
        assert "home_path" in rules
        assert "github_token" in rules
        assert "unredacted_secret_key" in rules
        assert "key_home_path" in rules
        assert any(f.location == "items[0]" for f in rep.findings)
        assert any(f.location == "items[1][1]" for f in rep.findings)
        assert any(f.location == "api_key[0].<redacted-key>" for f in rep.findings)
        _assert_no_raw_echo(rep, home_val, tok_val, "tupuser")

    def test_jsonl_strict_newline_splitting_preserves_unicode_line_separators(
        self,
    ) -> None:
        clean_line = '{"event":"note","text":"a\u2028b\u2029c\u0085d"}\r\n'
        rep_clean = check_bundle_members_share_safe(
            {"runs/r1/events.jsonl": clean_line.encode("utf-8")}
        )
        assert rep_clean.safe is True, rep_clean.findings

        home_val = _linux_home("u2028user")
        tok_val = _fake_tok("ghp_", "u", 24)
        leaky_line = (
            '{"event":"note","text":"prefix\u2028'
            + home_val
            + '/f\u2029'
            + tok_val
            + '\u0085suffix"}\r\n'
        )
        rep_leaky = check_bundle_members_share_safe(
            {"runs/r1/events.jsonl": leaky_line.encode("utf-8")},
            identity=IdentityContext(home_dirs=(home_val,), usernames=("u2028user",)),
        )
        assert rep_leaky.safe is False
        rules = {f.rule_id for f in rep_leaky.findings}
        assert "invalid_jsonl" not in rules
        assert "home_path" in rules
        assert "github_token" in rules
        assert all(f.location.startswith("line:1:") for f in rep_leaky.findings)
        _assert_no_raw_echo(rep_leaky, home_val, tok_val, "u2028user")


class TestIdentityMatcherCharacterization:
    """Characterization tests pinning share-safety identity matching (IPD 10gah-mar92 E-01)."""

    def test_username_takes_precedence_over_hostname(self) -> None:
        ctx = IdentityContext(usernames=("jdoe",), hostnames=("node-alpha",))
        rep = check_text_share_safe("host node-alpha by jdoe", identity=ctx)
        assert rep.safe is False
        assert [f.rule_id for f in rep.findings] == ["identity_username"]

    def test_hostname_reported_when_no_username_matches(self) -> None:
        ctx = IdentityContext(usernames=("jdoe",), hostnames=("node-alpha",))
        rep = check_text_share_safe("host node-alpha", identity=ctx)
        assert rep.safe is False
        assert [f.rule_id for f in rep.findings] == ["identity_hostname"]

    def test_extra_pattern_anchored_after_redaction_marker(self) -> None:
        ctx = IdentityContext(extra_patterns=(re.compile(r"^foo"),))
        rep = check_text_share_safe("<redacted>foo", identity=ctx)
        assert rep.safe is False
        assert [f.rule_id for f in rep.findings] == ["extra_pattern_leak"]

    def test_half_redacted_uri_reports_uri_credentials_and_username(self) -> None:
        ctx = IdentityContext(usernames=("alice",))
        rep = check_text_share_safe("postgres://alice:[REDACTED]@db/x", identity=ctx)
        assert rep.safe is False
        assert [f.rule_id for f in rep.findings] == [
            "uri_credentials",
            "identity_username",
        ]

    def test_token_and_overlapping_extra_literal_both_reported(self) -> None:
        ctx = IdentityContext(extra_literals=(24 * "q",))
        rep = check_text_share_safe(
            "key " + _fake_tok("ghp_", "q") + " end", identity=ctx
        )
        assert rep.safe is False
        assert [f.rule_id for f in rep.findings] == [
            "github_token",
            "extra_literal_leak",
        ]

    def test_regex_metacharacters_in_username_escaped(self) -> None:
        ctx = IdentityContext(usernames=("a.b+c",))
        rep_hit = check_text_share_safe("user a.b+c here", identity=ctx)
        assert rep_hit.safe is False
        assert [f.rule_id for f in rep_hit.findings] == ["identity_username"]

        rep_miss = check_text_share_safe("user aXb+c here", identity=ctx)
        assert rep_miss.safe is True
        assert rep_miss.findings == ()

    def test_many_needles_matches_last_hostname_and_respects_boundaries(self) -> None:
        usernames = tuple(f"user{i:02d}" for i in range(20))
        hostnames = tuple(f"node{i:02d}" for i in range(40))
        ctx = IdentityContext(usernames=usernames, hostnames=hostnames)

        rep_hit = check_text_share_safe(f"ran on {hostnames[-1]} ok", identity=ctx)
        assert rep_hit.safe is False
        assert [f.rule_id for f in rep_hit.findings] == ["identity_hostname"]

        rep_miss = check_text_share_safe("ran on xnode07x ok", identity=ctx)
        assert rep_miss.safe is True
        assert rep_miss.findings == ()

    @pytest.mark.parametrize(
        "payload",
        [
            "postgres://<redacted>@tP4ss@db/x",
            "postgres://admin:[REDACTED]@tP4ss@db/x",
            "postgres://<redacted>@foo:bar@db/x",
            "postgres://[REDACTED]@foo:bar@db/x",
        ],
    )
    def test_half_redacted_uri_leftovers_rejected_by_gate(self, payload: str) -> None:
        rep = check_text_share_safe(payload)
        assert rep.safe is False
        assert "uri_credentials" in [f.rule_id for f in rep.findings]

    def test_identity_extraction_preserves_non_ascii_home_dir(self) -> None:
        m = _safe_manifest()
        m["invocation"]["working_directory"]["path"] = _linux_home("josé") + "/proj"
        ctx = IdentityContext.from_manifest_and_runtime(m, include_runtime=False)
        assert _linux_home("josé") in ctx.home_dirs

    def test_authorization_basic_header_detected_and_redacted_marker_allowed(self) -> None:
        cred = "Zm9v" + "OmJhcg=="
        rep = check_text_share_safe("curl -H 'Authorization: Basic " + cred + "'")
        assert rep.safe is False
        assert "bearer_token" in [f.rule_id for f in rep.findings]
        _assert_no_raw_echo(rep, cred)

        clean = check_text_share_safe("Authorization: Basic [REDACTED]")
        assert clean.safe is True
        assert clean.findings == ()

    def test_freeform_skip_key_rejected_and_reconciliation_schema_keys_allowed(self) -> None:
        ctx = IdentityContext(usernames=("alice",), hostnames=("compute-07",))
        rep = check_json_document_share_safe(
            {"payload": {"source": "alice on compute-07"}}, identity=ctx
        )
        assert rep.safe is False
        assert any(
            f.rule_id in ("identity_username", "identity_hostname")
            for f in rep.findings
        )
        _assert_no_raw_echo(rep, "alice", "compute-07")

        rec_ctx = IdentityContext(usernames=("final", "adapter"))
        rec_doc = {
            "schema_version": "1.0",
            "record_type": "pubrun-reconciliation",
            "run_id": "20261130_120000_abcd1234",
            "reconciled_at_utc": 1732800000.0,
            "adapter": "local",
            "status": "completed",
            "reason": "completed",
            "confidence": "high",
            "final": True,
            "detail": "reconciled cleanly",
            "evidence": {"note": "clean evidence"},
        }
        member_rep = check_bundle_members_share_safe(
            {"runs/r1/reconciliation.json": json.dumps(rec_doc).encode("utf-8")},
            identity=rec_ctx,
        )
        assert member_rep.safe is True, member_rep.findings

    def test_registered_seeds_secret_name_and_skip_key_identity_rejected(self) -> None:
        ctx = IdentityContext(usernames=("alice",), hostnames=("compute-07",))
        manifest = _safe_exec_and_dir_fp_manifest()
        manifest["determinism"] = {
            "registered_seeds": [
                {"name": "api_token", "value": "leaked-seed-value"},
                {"name": "cfg", "value": {"mode": "alice on compute-07"}},
            ],
            "capture_state": {"status": "complete"},
        }
        rep = check_manifest_share_safe(manifest, identity=ctx)
        assert rep.safe is False
        rule_ids = {f.rule_id for f in rep.findings}
        assert "unredacted_secret_key" in rule_ids
        assert "identity_username" in rule_ids or "identity_hostname" in rule_ids
        _assert_no_raw_echo(rep, "leaked-seed-value", "alice", "compute-07")
