"""Behavioral unit tests for pubrun.bundle.redact (IPD 89bij-vim89)."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any, Dict

import pytest

from pubrun.bundle import (
    REDACTED,
    IdentityContext,
    check_bundle_members_share_safe,
    check_config_share_safe,
    check_json_document_share_safe,
    check_manifest_share_safe,
    check_text_share_safe,
    redact_config_for_bundle,
    redact_events_jsonl_for_bundle,
    redact_json_document_for_bundle,
    redact_manifest_for_bundle,
    redact_text_for_bundle,
)

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "manifest.schema.json"
_MANIFEST_SCHEMA = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _fake_tok(prefix: str, fill: str = "a", count: int = 24) -> str:
    """Build synthetic credential-shaped strings at runtime without static secret literals."""
    return prefix + (fill * count)


def _win_home(user: str) -> str:
    return "C:\\" + "Users\\" + user


def _linux_home(user: str) -> str:
    return "/" + "home" + "/" + user


def _rich_unredacted_manifest(
    *,
    username: str = "alice",
    hostname: str = "gpu-node-07.hpc.example.edu",
    git_remote: str = "https://github.com/org/science-repo.git",
) -> Dict[str, Any]:
    """Build a richly populated, schema-valid, unredacted manifest covering every section."""
    home = _linux_home(username)
    sk_tok = _fake_tok("sk-")
    ghp_tok = _fake_tok("ghp_")
    glpat_tok = _fake_tok("glpat-")
    aws_tok = _fake_tok("AKIA", "A", 16)
    return {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": "20261128_180000_ab12cd34",
            "run_label": f"training run by {username} on {hostname}",
            "group_id": f"sweep-{username}-v1",
            "library_version": "1.4.0",
            "library_commit": "abcdef1234",
            "capture_state": {
                "status": "complete",
                "detail": f"captured on {hostname}",
                "warnings": [f"notice from {home}/work"],
            },
        },
        "timing": {
            "started_at_utc": 1732795200.5,
            "ended_at_utc": 1732795242.5,
            "elapsed_seconds": 42.0,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "argv": [
                f"{home}/proj/train.py",
                "--api-key",
                sk_tok,
                "--db=postgres://alice:[REDACTED]@db.internal/app",
                "--epochs",
                "10",
            ],
            "command_line": (
                f"python {home}/proj/train.py --password supersecret "
                f"--host {hostname}"
            ),
            "rerun_command": f"python {home}/proj/train.py --token {ghp_tok}",
            "inline_code": f"print('{home}/secret', 'Bearer " + ("b" * 16) + "')",
            "entrypoint_type": "script",
            "script": {
                "path": f"{home}/proj/train.py",
                "real_path": f"{home}/proj/train.py",
                "basename": "train.py",
                "sha256": "1" * 64,
                "size": 2048,
            },
            "working_directory": {
                "path": f"{home}/proj",
                "real_path": f"{home}/proj",
            },
            "inputs": [
                {
                    "arg_index": 1,
                    "path": f"{home}/proj/input.csv",
                    "real_path": f"{home}/proj/input.csv",
                    "size": 1024,
                }
            ],
            "capture_state": {"status": "complete"},
        },
        "capture": {
            "output_base_dir": f"{home}/runs",
            "run_dir": f"{home}/runs/20261128_180000_ab12cd34",
            "console_capture_mode": "standard",
            "capture_state": {"status": "complete"},
        },
        "status": {
            "outcome": "completed",
            "exit_code": 0,
            "capture_state": {"status": "complete"},
        },
        "process": {
            "pid": 4321,
            "ppid": 1001,
            "user": {
                "username": {"representation": "plain", "value": username},
                "uid": 1005,
                "gid": 1005,
            },
            "capture_state": {"status": "complete"},
        },
        "host": {
            "os_name": "Linux",
            "os_release": "6.8.0",
            "hostname": hostname,
            "capture_state": {"status": "complete"},
        },
        "python": {
            "executable": f"{home}/.venv/bin/python",
            "version": "3.12.2",
            "implementation": "CPython",
            "prefix": f"{home}/.venv",
            "base_prefix": "/usr/local",
            "virtual_env": f"{home}/.venv",
            "sys_path": [f"{home}/.venv/lib/python3.12/site-packages", "/usr/lib/python3.12"],
            "environment_kind": "venv",
            "capture_state": {"status": "complete"},
        },
        "packages": {
            "mode": "imported-only",
            "snapshot_stage": "final",
            "records": [
                {
                    "name": "numpy",
                    "version": "2.0.1",
                    "location": f"{home}/.venv/lib/python3.12/site-packages",
                    "source": "imported",
                    "observed_at": "startup",
                }
            ],
            "unresolved": [
                {
                    "module": "local_helper",
                    "reason": "unmapped_site_package",
                    "detail": f"loaded from {home}/proj/local_helper.py on {hostname}",
                }
            ],
            "coverage_notes": [f"scanned venv at {home}/.venv"],
            "capture_state": {"status": "complete"},
        },
        "environment": {
            "mode": "filtered",
            "variables": [
                {
                    "name": "OMP_NUM_THREADS",
                    "value": {"representation": "plain", "value": "8"},
                    "source": "process",
                },
                {
                    "name": "HOME",
                    "value": {"representation": "plain", "value": home},
                    "source": "process",
                },
                {
                    "name": "UserProfile",
                    "value": {"representation": "plain", "value": _win_home(username)},
                    "source": "process",
                },
                {
                    "name": "ComputerName",
                    "value": {"representation": "plain", "value": "WIN-HPC-NODE-4"},
                    "source": "process",
                },
                {
                    "name": "API_TOKEN",
                    "value": {
                        "representation": "hashed",
                        "hash_algorithm": "sha256",
                        "hash_value": "f" * 64,
                    },
                    "source": "process",
                },
                {
                    "name": "DB_PASSWORD",
                    "value": {"representation": "plain", "value": "raw_db_pw_99"},
                    "source": "process",
                },
                {
                    "name": "CUSTOM_NOTE",
                    "value": {
                        "representation": "plain",
                        "value": "postgres://alice:[REDACTED]@db.example/prod",
                    },
                    "source": "process",
                },
            ],
            "capture_state": {"status": "complete"},
        },
        "git": {
            "repo_root": f"{home}/proj",
            "commit": "0123456789abcdef0123456789abcdef01234567",
            "branch": "main",
            "dirty": False,
            "remote_url": {"representation": "plain", "value": git_remote},
            "capture_state": {"status": "complete"},
        },
        "hardware": {
            "cpu": {
                "model": "AMD EPYC 9654",
                "physical_cores": 64,
                "logical_cores": 128,
                "architecture": "x86_64",
            },
            "memory_total_bytes": 274877906944,
            "gpus": [
                {
                    "vendor": "NVIDIA",
                    "model": "NVIDIA H100 80GB HBM3",
                    "memory_total_bytes": 85899345920,
                    "driver_version": "550.54.15",
                }
            ],
            "capture_state": {"status": "complete"},
        },
        "resources": {
            "peak_rss_bytes": 1073741824,
            "end_rss_bytes": 536870912,
            "capture_state": {"status": "complete"},
        },
        "console": {
            "capture_mode": "standard",
            "stdout": {"captured": True, "path": "stdout.log", "lines_captured": 12},
            "stderr": {
                "captured": True,
                "path": "/var/log/pubrun/custom/stderr.log",
                "lines_captured": 2,
            },
            "combined": {"captured": False, "path": None},
            "capture_state": {"status": "complete"},
        },
        "subprocesses": [
            {
                "argv": ["curl", "--token", glpat_tok, "https://api.example/v1"],
                "resolved_executable": f"{home}/bin/curl",
                "cwd": f"{home}/proj",
                "exit_code": 0,
                "error": f"retry failed on {hostname} with cred={sk_tok}",
                "capture_state": {"status": "complete"},
            }
        ],
        "artifacts": [
            {
                "role": "model",
                "path": f"{home}/proj/outputs/model.pt",
                "label": f"{username}-checkpoint",
                "exists": True,
                "size_bytes": 4096,
                "hash": {"algorithm": "sha256", "value": "2" * 64},
            }
        ],
        "data_files": {
            "inputs": [
                {
                    "path": f"{home}/data/train.parquet",
                    "realpath": f"{home}/data/train_real.parquet",
                    "symlink_target": f"{home}/data/train_real.parquet",
                    "label": f"dataset for {username}",
                    "role": "input",
                    "open_disposition": "read",
                    "registration_source": "pubrun.open",
                    "entry_type": "file",
                    "size_bytes": 8192,
                    "sha256": "3" * 64,
                    "hash_status": "completed",
                    "hash_status_detail": f"hashed on {hostname}",
                    "observation_time": "during_stream",
                    "evidence_source": "observed",
                    "evidence_strength": "verified_content",
                    "metadata": {
                        "api_key": "raw_meta_secret",
                        f"{home}/meta": f"owned by {username}",
                    },
                }
            ],
            "outputs": [],
            "mixed": [],
        },
        "filesystem": {
            "run_dir": {
                "path": f"{home}/runs/r1",
                "mount_point": home,
                "fstype": "ext4",
                "is_network": False,
            },
            "tmpdir": {
                "path": "/tmp/pubrun",
                "mount_point": "/tmp",
                "fstype": "tmpfs",
                "is_network": False,
            },
            "capture_state": {"status": "complete"},
        },
        "scheduler": {
            "kind": "slurm",
            "job_id": "5512345",
            "array_job_id": "5512300",
            "job_name": f"train_{username}_on_{hostname}",
            "partition": "gpu",
            "capture_state": {"status": "complete"},
        },
        "config": {
            "resolved_config_path": "config.resolved.json",
            "sources_path": f"{home}/proj/.pubrun.toml",
            "source_files": [{"path": f"{home}/proj/.pubrun.toml"}],
            "notices": [
                {
                    "code": "deprecated_setting",
                    "setting": "core.profile",
                    "value": "deep",
                    "message": f"set in {home}/proj/.pubrun.toml",
                }
            ],
            "capture_state": {"status": "complete"},
        },
        "errors": {
            "records": [
                {
                    "kind": "warning",
                    "type": "UserWarning",
                    "message": f"failed connecting to postgres://alice:[REDACTED]@db on {hostname}",
                    "traceback": (
                        f'File "{home}/proj/train.py", line 42\n'
                        f"RuntimeError: value={ghp_tok}"
                    ),
                }
            ],
            "capture_state": {"status": "complete"},
        },
        "signals": {
            "signals_received": [],
            "exit_code": 0,
            "exit_exception": f"ValueError: bad secret {aws_tok} at {home}/x",
            "capture_state": {"status": "complete"},
        },
        "meta_ref": f"{home}/shared/meta.json",
        "pubrun_imports": {
            "selected_mode": "auto",
            "selected_by": f"{home}/proj/train.py",
            "core_loaded": True,
            "conflicts_detected": 0,
            "requests": [{"caller": f"{home}/proj/train.py"}],
        },
        "extensions": {
            "my_plugin": {
                "api_token": "raw_plugin_token",
                f"{home}/plugin_path": f"value from {hostname}",
            },
            hostname: {"note": f"plugin keyed by {hostname}"},
        },
    }


class TestManifestRedaction:
    def test_rich_manifest_redaction_is_non_mutating_share_safe_schema_valid_and_preserves_provenance(
        self,
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _rich_unredacted_manifest()
        snapshot = copy.deepcopy(raw)
        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)

        # Weakened user config must never disable bundle redaction.
        weak_config = {
            "redaction": {
                "argv_enabled": False,
                "env_enabled": False,
                "representation": "hashed",
                "sensitive_keys_regex": "(?i)(ONLY_THIS_CUSTOM_VAR)",
            }
        }

        redacted, counts = redact_manifest_for_bundle(
            raw, identity=identity, config=weak_config
        )

        # 1. Input manifest is not mutated.
        assert raw == snapshot
        assert counts.get("structural", 0) > 0

        # 2. Output passes share-safety gate cleanly.
        report = check_manifest_share_safe(redacted, identity=identity, config=weak_config)
        assert report.safe is True, report.findings

        # 3. Output validates against schemas/manifest.schema.json.
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)

        # 4. Scientific provenance remains intact.
        assert redacted["hardware"]["cpu"]["model"] == "AMD EPYC 9654"
        assert redacted["hardware"]["gpus"][0]["model"] == "NVIDIA H100 80GB HBM3"
        assert redacted["host"]["os_name"] == "Linux"
        assert redacted["python"]["version"] == "3.12.2"
        assert redacted["packages"]["records"][0]["name"] == "numpy"
        assert redacted["packages"]["records"][0]["version"] == "2.0.1"
        assert redacted["git"]["commit"] == "0123456789abcdef0123456789abcdef01234567"
        assert redacted["git"]["branch"] == "main"
        assert redacted["git"]["dirty"] is False
        assert redacted["git"]["remote_url"] == {
            "representation": "plain",
            "value": "https://github.com/org/science-repo.git",
        }
        assert redacted["timing"]["elapsed_seconds"] == 42.0
        assert redacted["resources"]["peak_rss_bytes"] == 1073741824
        assert redacted["status"]["outcome"] == "completed"
        assert redacted["status"]["exit_code"] == 0
        assert redacted["config"]["resolved_config_path"] == "config.resolved.json"
        assert redacted["console"]["stdout"]["path"] == "stdout.log"
        assert redacted["console"]["stderr"]["path"] == REDACTED
        assert redacted["data_files"]["inputs"][0]["size_bytes"] == 8192
        assert redacted["data_files"]["inputs"][0]["sha256"] == "3" * 64
        assert redacted["data_files"]["inputs"][0]["path"].endswith("train.parquet")
        assert redacted["data_files"]["inputs"][0]["realpath"].endswith("train_real.parquet")
        assert redacted["artifacts"][0]["path"].endswith("model.pt")
        assert redacted["artifacts"][0]["size_bytes"] == 4096
        assert redacted["artifacts"][0]["hash"]["value"] == "2" * 64

        # Half-redacted URI scrubbed to clean marker form.
        env_by_name = {e["name"]: e["value"] for e in redacted["environment"]["variables"]}
        assert env_by_name["OMP_NUM_THREADS"] == {"representation": "plain", "value": "8"}
        assert env_by_name["HOME"] == {"representation": "redacted"}
        assert env_by_name["UserProfile"] == {"representation": "redacted"}
        assert env_by_name["ComputerName"] == {"representation": "redacted"}
        assert env_by_name["API_TOKEN"] == {"representation": "redacted"}
        assert env_by_name["DB_PASSWORD"] == {"representation": "redacted"}
        assert env_by_name["CUSTOM_NOTE"] == {
            "representation": "plain",
            "value": "postgres://<redacted>@db.example/prod",
        }

    def test_capture_time_redacted_git_remote_userinfo_is_replaced_with_redacted_object(
        self,
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _rich_unredacted_manifest(
            git_remote="https://[REDACTED]@github.com/org/private-repo.git"
        )
        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, _counts = redact_manifest_for_bundle(raw, identity=identity)
        assert redacted["git"]["remote_url"] == {"representation": "redacted"}
        assert check_manifest_share_safe(redacted, identity=identity).safe is True
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)

    @pytest.mark.parametrize("username", ["slurm", "script", "ed", "pub", "run"])
    def test_enum_colliding_usernames_produce_schema_valid_share_safe_manifest(
        self, username: str
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _rich_unredacted_manifest(username=username)
        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, _counts = redact_manifest_for_bundle(raw, identity=identity)
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)
        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings
        assert redacted["invocation"]["entrypoint_type"] == "script"
        assert redacted["scheduler"]["kind"] == "slurm"


class TestConfigJsonEventsAndTextRedaction:
    def test_config_generic_json_events_and_text_redaction_pass_bundle_gate(
        self,
    ) -> None:
        home = _linux_home("alice")
        ghp_tok = _fake_tok("ghp_")
        identity = IdentityContext.from_manifest_and_runtime(
            {
                "host": {"hostname": "node-12.hpc.example.edu"},
                "process": {"user": {"username": {"representation": "plain", "value": "alice"}}},
                "capture": {"run_dir": f"{home}/runs/r1"},
            },
            include_runtime=False,
            extra_literals=("ProjectOmega",),
            extra_patterns=(r"GRANT-\d{4}",),
        )

        raw_cfg = {
            "core": {
                "output_dir": f"{home}/runs",
                "meta_ref": "/scratch/alice/meta.json",
                "group": "ProjectOmega",
            },
            "registry": {"state_dir": f"{home}/.local/state/pubrun"},
            "report": {"meta_ref_allowed_dirs": ["/scratch/shared", ""]},
            "redaction": {"sensitive_keys_regex": "(?i)(password|token)"},
            "custom": {"api_key": "raw_cfg_secret"},
        }
        cfg_snapshot = copy.deepcopy(raw_cfg)
        redacted_cfg = redact_config_for_bundle(raw_cfg, identity=identity)
        assert raw_cfg == cfg_snapshot
        assert redacted_cfg["core"]["output_dir"] == REDACTED
        assert redacted_cfg["core"]["meta_ref"] == REDACTED
        assert redacted_cfg["registry"]["state_dir"] == REDACTED
        assert redacted_cfg["report"]["meta_ref_allowed_dirs"] == [REDACTED, ""]
        assert check_config_share_safe(redacted_cfg, identity=identity).safe is True

        raw_recon = {
            "status": "ok",
            "records": [
                {
                    "path": f"{home}/data/out.csv",
                    "note": "verified on node-12 for ProjectOmega GRANT-2026",
                    "api_token": ghp_tok,
                    f"{home}/key": "v",
                }
            ],
        }
        recon_snapshot = copy.deepcopy(raw_recon)
        redacted_recon = redact_json_document_for_bundle(raw_recon, identity=identity)
        assert raw_recon == recon_snapshot
        assert check_json_document_share_safe(redacted_recon, identity=identity).safe is True

        raw_events = (
            json.dumps(
                {
                    "event": "metric",
                    "loss": float("nan"),
                    "acc": float("inf"),
                    "host": "node-12.hpc.example.edu",
                    "path": f"{home}/proj/model.pt",
                    "uri": "postgres://alice:[REDACTED]@db/app",
                }
            )
            + "\n"
            + json.dumps({"event": "note", "text": "ProjectOmega GRANT-1234"})
            + "\n"
        )
        redacted_events = redact_events_jsonl_for_bundle(raw_events, identity=identity)
        parsed_line_0 = json.loads(redacted_events.splitlines()[0])
        assert parsed_line_0["loss"] is None
        assert parsed_line_0["acc"] is None
        assert parsed_line_0["uri"] == "postgres://<redacted>@db/app"

        with pytest.raises(ValueError):
            redact_events_jsonl_for_bundle("{not valid jsonl\n", identity=identity)

        raw_methods = (
            "# Methods\n"
            f"Ran on node-12.hpc.example.edu by alice at {home}/proj.\n"
            "Connected to postgres://alice:[REDACTED]@db.internal/app.\n"
            f"Token {ghp_tok} for ProjectOmega (GRANT-9999).\n"
        )
        redacted_methods = redact_text_for_bundle(raw_methods, identity=identity)
        assert check_text_share_safe(redacted_methods, identity=identity).safe is True

        raw_log = (
            "INFO starting job on node-12 by alice\n"
            "INFO auth: Bearer my_secret_token_xyz\n"
            f"INFO windows path {_win_home('alice')}\\work\n"
        )
        redacted_log = redact_text_for_bundle(raw_log, identity=identity)
        assert check_text_share_safe(redacted_log, identity=identity).safe is True

        members = {
            "runs/r1/config.resolved.json": json.dumps(redacted_cfg, allow_nan=False).encode("utf-8"),
            "runs/r1/reconciliation.json": json.dumps(redacted_recon, allow_nan=False).encode("utf-8"),
            "runs/r1/events.jsonl": redacted_events.encode("utf-8"),
            "runs/r1/methods.md": redacted_methods.encode("utf-8"),
            "runs/r1/stdout.log": redacted_log.encode("utf-8"),
        }
        bundle_rep = check_bundle_members_share_safe(members, identity=identity)
        assert bundle_rep.safe is True, bundle_rep.findings

    def test_extra_literals_and_patterns_preserve_redaction_markers(self) -> None:
        ctx = IdentityContext.from_manifest_and_runtime(
            None,
            include_runtime=False,
            extra_literals=("ed", "REDACTED"),
            extra_patterns=(r"redacted", r"CASE-\d+"),
        )
        text = "already <redacted> and [REDACTED], but redact CASE-77 and redacted word\n"
        out = redact_text_for_bundle(text, identity=ctx)
        assert "<redacted>" in out
        assert "[REDACTED]" in out
        assert "CASE-77" not in out
        assert "redacted word" not in out
        assert "<redacted> and [REDACTED]" in out
        assert check_text_share_safe(out, identity=ctx).safe is True


class TestPemBlockKeyCollisionAndSchemaSafeSecretRegex:
    def test_redact_text_strips_full_pem_and_pgp_private_key_blocks(self) -> None:
        body_a = "A" * 64
        body_b = "B" * 64
        body_c = "C" * 64
        body_d = "D" * 64
        body_e = "E" * 64

        pkcs8 = (
            "before\n"
            + "-----BEGIN " + "PRIVATE KEY-----\n"
            + body_a + "\n"
            + body_b + "\n"
            + "-----END " + "PRIVATE KEY-----\n"
            + "after\n"
        )
        out_pkcs8 = redact_text_for_bundle(pkcs8)
        assert out_pkcs8 == "before\n<redacted>\nafter\n"
        assert body_a not in out_pkcs8
        assert body_b not in out_pkcs8
        assert "END " not in out_pkcs8

        truncated_rsa = (
            "before\n"
            + "-----BEGIN " + "RSA PRIVATE KEY-----\n"
            + "Proc-Type: 4,ENCRYPTED\n"
            + "DEK-Info: AES-128-CBC,0123456789ABCDEF\n\n"
            + body_c
        )
        out_rsa = redact_text_for_bundle(truncated_rsa)
        assert out_rsa == "before\n<redacted>"
        assert body_c not in out_rsa
        assert "Proc-Type" not in out_rsa
        assert "DEK-Info" not in out_rsa

        crlf_block = (
            "before\r\n"
            + "-----BEGIN " + "EC PRIVATE KEY-----\r\n"
            + body_d + "\r\n"
            + "-----END " + "EC PRIVATE KEY-----\r\n"
            + "after\r\n"
        )
        out_crlf = redact_text_for_bundle(crlf_block)
        assert out_crlf == "before\r\n<redacted>\r\nafter\r\n"
        assert body_d not in out_crlf
        assert "END " not in out_crlf

        pgp_block = (
            "before\n"
            + "-----BEGIN " + "PGP PRIVATE KEY BLOCK-----\n"
            + "Version: GnuPG\n\n"
            + body_e + "\n"
            + "-----END " + "PGP PRIVATE KEY BLOCK-----\n"
            + "after\n"
        )
        out_pgp = redact_text_for_bundle(pgp_block)
        assert out_pgp == "before\n<redacted>\nafter\n"
        assert body_e not in out_pgp
        assert "END " not in out_pgp

    def test_redact_json_document_strips_pem_block_in_string(self) -> None:
        body = "M" * 64
        pem = (
            "-----BEGIN " + "PRIVATE KEY-----\n"
            + body + "\n"
            + "-----END " + "PRIVATE KEY-----"
        )
        assert redact_json_document_for_bundle({"log": pem}) == {"log": "<redacted>"}
        assert redact_json_document_for_bundle({"log": "pre\n" + pem + "\npost"}) == {
            "log": "pre\n<redacted>\npost"
        }

    def test_dict_key_collision_preserves_both_values_in_both_orders_and_nested(
        self,
    ) -> None:
        home_key = _linux_home("alice") + "/data"

        res_scrub_first = redact_json_document_for_bundle(
            {home_key: 1, "<redacted>/data": 2}
        )
        assert res_scrub_first == {"<redacted>/data_2": 1, "<redacted>/data": 2}

        res_clean_first = redact_json_document_for_bundle(
            {"<redacted>/data": 2, home_key: 1}
        )
        assert res_clean_first == {"<redacted>/data": 2, "<redacted>/data_2": 1}

        res_nested = redact_json_document_for_bundle(
            {"outer": {home_key: 1, "<redacted>/data": 2}}
        )
        assert res_nested == {"outer": {"<redacted>/data_2": 1, "<redacted>/data": 2}}

    @pytest.mark.parametrize(
        "pattern",
        ["remote_url", "(?i)^value$", "username", "(?i)url"],
    )
    def test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe(
        self, pattern: str
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _rich_unredacted_manifest()
        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        cfg = {"redaction": {"sensitive_keys_regex": pattern}}
        result, _counts = redact_manifest_for_bundle(raw, identity=identity, config=cfg)

        jsonschema.validate(instance=result, schema=_MANIFEST_SCHEMA)
        rep = check_manifest_share_safe(result, identity=identity, config=cfg)
        assert rep.safe is True, rep.findings

        if pattern in ("remote_url", "(?i)url"):
            assert result["git"]["remote_url"] == {"representation": "redacted"}

    def test_default_config_keeps_public_git_remote_and_redacts_freeform_secret_keys(
        self,
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _rich_unredacted_manifest()
        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        result, _counts = redact_manifest_for_bundle(raw, identity=identity)

        jsonschema.validate(instance=result, schema=_MANIFEST_SCHEMA)
        assert check_manifest_share_safe(result, identity=identity).safe is True
        assert result["git"]["remote_url"] == {
            "representation": "plain",
            "value": "https://github.com/org/science-repo.git",
        }
        assert result["data_files"]["inputs"][0]["metadata"]["api_key"] == "[REDACTED]"
        assert result["extensions"]["my_plugin"]["api_token"] == "[REDACTED]"


def _exec_and_dir_fp_unredacted_manifest(
    *,
    username: str = "alice",
    hostname: str = "gpu-node-07.hpc.example.edu",
    invoked: str = "/opt/site/bin/solver",
    shebang: str = "#!/usr/bin/env python3",
    container_image: str = "/opt/site/imgs/app.sif",
    container_image_path: str = "/opt/site/imgs/app.sif",
    dataset_format: str = "parquet",
    on_over_budget: str = "sample_hash",
) -> Dict[str, Any]:
    """Return a schema-valid unredacted manifest with invocation.executable and directory_fingerprint."""
    manifest = _rich_unredacted_manifest(username=username, hostname=hostname)
    manifest["invocation"]["entrypoint_type"] = "exec"
    manifest["invocation"]["executable"] = {
        "invoked": invoked,
        "path": "/opt/site/bin/solver",
        "real_path": "/opt/site/bin/solver-v2",
        "basename": "solver",
        "size_bytes": 65536,
        "mtime": 1732795200.0,
        "ctime": 1732795100.0,
        "sha256": "e" * 64,
        "sha256_skipped": None,
        "format": "script",
        "shebang": shebang,
        "version": "solver 2.1.0",
        "container": {
            "runtime": "apptainer",
            "subcommand": "exec",
            "image": container_image,
            "image_path": container_image_path,
            "image_size_bytes": 131072,
            "image_mtime": 1732795000.0,
            "image_sha256": "d" * 64,
            "image_sha256_skipped": None,
        },
        "capture_state": {"status": "complete"},
    }
    home = _linux_home(username)
    manifest["data_files"]["inputs"].append(
        {
            "path": f"{home}/datasets/features",
            "realpath": f"{home}/datasets/features",
            "role": "input",
            "entry_type": "directory",
            "hash_status": "completed",
            "observation_time": "at_finalization",
            "evidence_source": "observed",
            "evidence_strength": "sampled_content",
            "directory_fingerprint": {
                "algorithm": "dir_fingerprint_v1",
                "dataset_format": dataset_format,
                "excludes_mtime": True,
                "file_count": 4,
                "dir_count": 1,
                "symlink_count": 0,
                "special_count": 0,
                "total_size_bytes": 16384,
                "content_sampled_files": 4,
                "content_bytes_hashed": 16384,
                "max_depth_observed": 2,
                "truncated": False,
                "truncation_reason": None,
                "content_truncated": False,
                "bounds": {
                    "max_entries": 1000,
                    "max_depth": 10,
                    "max_content_files": 50,
                    "max_hash_bytes": 1048576,
                    "max_seconds": 5.0,
                },
            },
        }
    )
    manifest["data_files"]["hashing_summary"] = {
        "max_hash_bytes": 1048576,
        "max_total_hash_bytes": 10485760,
        "max_total_hash_seconds": 10.0,
        "hash_algorithm": "sha256",
        "on_over_budget": on_over_budget,
        "total_bytes_hashed": 24576,
        "total_hash_seconds": 0.25,
        "files_hashed": 1,
        "files_sampled": 0,
        "directories_fingerprinted": 1,
        "files_skipped_over_budget": 0,
        "files_changed": 0,
        "files_failed": 0,
    }
    return manifest


def _collect_all_dict_keys(obj: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                keys.append(k)
            keys.extend(_collect_all_dict_keys(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.extend(_collect_all_dict_keys(item))
    return keys


class TestExecutableAndDirectoryFingerprintRedaction:
    @pytest.mark.parametrize("identity_kind", ["username", "hostname"])
    @pytest.mark.parametrize(
        "collision",
        ["container", "runtime", "bounds", "truncated", "parquet", "sample_hash"],
    )
    def test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety(
        self, identity_kind: str, collision: str
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = (
            _exec_and_dir_fp_unredacted_manifest(username=collision)
            if identity_kind == "username"
            else _exec_and_dir_fp_unredacted_manifest(hostname=collision)
        )
        jsonschema.validate(instance=raw, schema=_MANIFEST_SCHEMA)

        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, _counts = redact_manifest_for_bundle(raw, identity=identity)

        exec_obj = redacted["invocation"]["executable"]
        dir_fp = redacted["data_files"]["inputs"][1]["directory_fingerprint"]
        hashing_summary = redacted["data_files"]["hashing_summary"]

        for section in (exec_obj, dir_fp, hashing_summary):
            assert REDACTED not in _collect_all_dict_keys(section)

        assert dir_fp["dataset_format"] == "parquet"
        assert hashing_summary["on_over_budget"] == "sample_hash"

        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)

    @pytest.mark.parametrize(
        "abs_token",
        [
            "/opt/site/bin/solver",
            "~/bin/x",
            r"C:\tools\x.exe",
            "C:/tools/x.exe",
            "file:///scratch/img.sif",
            "FILE:///scratch/img.sif",
            r"\\server\share\solver.exe",
        ],
    )
    def test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted(
        self, abs_token: str
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _exec_and_dir_fp_unredacted_manifest(
            invoked=abs_token,
            container_image=abs_token,
            container_image_path="/opt/site/imgs/app.sif",
        )
        jsonschema.validate(instance=raw, schema=_MANIFEST_SCHEMA)

        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, counts = redact_manifest_for_bundle(raw, identity=identity)

        exec_obj = redacted["invocation"]["executable"]
        assert exec_obj["path"] == REDACTED
        assert exec_obj["real_path"] == REDACTED
        assert exec_obj["invoked"] == REDACTED
        assert exec_obj["container"]["image"] == REDACTED
        assert exec_obj["container"]["image_path"] == REDACTED
        assert exec_obj["basename"] == "solver"
        assert exec_obj["sha256"] == "e" * 64
        assert counts.get("structural", 0) > 0

        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)

    @pytest.mark.parametrize(
        "kept_invoked,kept_image",
        [
            ("apptainer", "alpine:3.20"),
            ("./run.sh", "ghcr.io/org/img:1.0"),
            ("python3", "docker://alpine:3.20"),
            ("apptainer", "library://lab/col/img:1"),
            ("apptainer", "img.sif"),
        ],
    )
    def test_bare_relative_and_registry_executable_tokens_are_preserved(
        self, kept_invoked: str, kept_image: str
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw = _exec_and_dir_fp_unredacted_manifest(
            invoked=kept_invoked,
            container_image=kept_image,
            container_image_path="/opt/site/imgs/app.sif",
        )
        jsonschema.validate(instance=raw, schema=_MANIFEST_SCHEMA)

        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, _counts = redact_manifest_for_bundle(raw, identity=identity)

        exec_obj = redacted["invocation"]["executable"]
        assert exec_obj["invoked"] == kept_invoked
        assert exec_obj["container"]["image"] == kept_image
        assert exec_obj["path"] == REDACTED
        assert exec_obj["real_path"] == REDACTED
        assert exec_obj["container"]["image_path"] == REDACTED
        assert exec_obj["basename"] == "solver"
        assert exec_obj["sha256"] == "e" * 64

        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)

    def test_shebang_preserved_for_standard_interpreter_and_scrubbed_for_home_path(
        self,
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        raw_std = _exec_and_dir_fp_unredacted_manifest(shebang="#!/usr/bin/env python3")
        jsonschema.validate(instance=raw_std, schema=_MANIFEST_SCHEMA)
        id_std = IdentityContext.from_manifest_and_runtime(raw_std, include_runtime=False)
        red_std, _ = redact_manifest_for_bundle(raw_std, identity=id_std)
        assert red_std["invocation"]["executable"]["shebang"] == "#!/usr/bin/env python3"
        assert check_manifest_share_safe(red_std, identity=id_std).safe is True
        jsonschema.validate(instance=red_std, schema=_MANIFEST_SCHEMA)

        home = _linux_home("alice")
        raw_home = _exec_and_dir_fp_unredacted_manifest(
            username="alice",
            shebang=f"#!{home}/venv/bin/python",
        )
        jsonschema.validate(instance=raw_home, schema=_MANIFEST_SCHEMA)
        id_home = IdentityContext.from_manifest_and_runtime(raw_home, include_runtime=False)
        red_home, _ = redact_manifest_for_bundle(raw_home, identity=id_home)
        assert red_home["invocation"]["executable"]["shebang"] == f"#!{REDACTED}/venv/bin/python"
        assert red_home["invocation"]["executable"]["basename"] == "solver"
        assert red_home["invocation"]["executable"]["sha256"] == "e" * 64
        rep_home = check_manifest_share_safe(red_home, identity=id_home)
        assert rep_home.safe is True, rep_home.findings
        jsonschema.validate(instance=red_home, schema=_MANIFEST_SCHEMA)

    def test_win_home_in_executable_invoked_is_redacted_and_extracted(self) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        win_tool = _win_home("winalice") + "\\bin\\tool.exe"
        raw = _exec_and_dir_fp_unredacted_manifest(
            invoked=win_tool,
            container_image=win_tool,
            container_image_path=win_tool,
        )
        jsonschema.validate(instance=raw, schema=_MANIFEST_SCHEMA)
        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        assert _win_home("winalice") in identity.home_dirs

        redacted, _ = redact_manifest_for_bundle(raw, identity=identity)
        assert redacted["invocation"]["executable"]["invoked"] == REDACTED
        assert redacted["invocation"]["executable"]["container"]["image"] == REDACTED
        assert redacted["invocation"]["executable"]["container"]["image_path"] == REDACTED
        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings
        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)


class TestRedactedValueAllowlistAndLegacyEnvDictRedaction:
    def test_redact_manifest_replaces_extra_key_and_hash_algorithm_redacted_values(
        self,
    ) -> None:
        raw = _rich_unredacted_manifest()
        extra_secret = _fake_tok("raw_", "q", 16)
        raw["process"]["user"]["username"] = {
            "representation": "redacted",
            "raw": extra_secret,
        }
        raw["git"]["remote_url"] = {
            "representation": "redacted",
            "hash_algorithm": "sha256",
        }
        raw["environment"]["variables"].extend(
            [
                {
                    "name": "EXTRA_SECRET_TOKEN",
                    "value": {"representation": "redacted", "raw": extra_secret},
                    "source": "process",
                },
                {
                    "name": "ALG_ONLY_VAR",
                    "value": {
                        "representation": "redacted",
                        "hash_algorithm": "sha256",
                    },
                    "source": "process",
                },
                {
                    "name": "UNAVAIL_VAR",
                    "value": {"representation": "unavailable", "value": None},
                    "source": "process",
                },
            ]
        )

        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, _counts = redact_manifest_for_bundle(raw, identity=identity)

        assert redacted["process"]["user"]["username"] == {"representation": "redacted"}
        assert redacted["git"]["remote_url"] == {"representation": "redacted"}
        env_by_name = {
            e["name"]: e["value"] for e in redacted["environment"]["variables"]
        }
        assert env_by_name["EXTRA_SECRET_TOKEN"] == {"representation": "redacted"}
        assert env_by_name["ALG_ONLY_VAR"] == {"representation": "redacted"}
        assert env_by_name["UNAVAIL_VAR"] == {
            "representation": "unavailable",
            "value": None,
        }
        assert extra_secret not in json.dumps(redacted)

        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings

    def test_redact_manifest_handles_legacy_dict_environment_variables(self) -> None:
        home = _linux_home("legreduser")
        tok = _fake_tok("ghp_", "m", 24)
        raw = _rich_unredacted_manifest(username="legreduser")
        raw["environment"]["variables"] = {
            "HOME": home,
            "USER": "legreduser",
            "API_TOKEN": tok,
            "DB_PASSWORD": {"representation": "redacted", "raw": "leaked_pw"},
            "OMP_NUM_THREADS": "4",
            "CUSTOM_URI": f"postgres://legreduser:pw@db.example/prod {home}/cfg",
            "CUSTOM_PLAIN_OBJ": {
                "representation": "plain",
                "value": f"workdir={home}/exp",
            },
            "CUSTOM_HASHED": {
                "representation": "hashed",
                "hash_algorithm": "sha256",
                "hash_value": "b" * 64,
            },
            "CUSTOM_UNAVAIL": {"representation": "unavailable", "value": None},
            "CUSTOM_INT": 42,
            "CUSTOM_NONE": None,
        }

        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        assert home in identity.home_dirs
        assert "legreduser" in identity.usernames

        redacted, counts = redact_manifest_for_bundle(raw, identity=identity)
        env_vars = redacted["environment"]["variables"]
        assert counts.get("environment", 0) > 0
        assert env_vars["HOME"] == {"representation": "redacted"}
        assert env_vars["USER"] == {"representation": "redacted"}
        assert env_vars["API_TOKEN"] == {"representation": "redacted"}
        assert env_vars["DB_PASSWORD"] == {"representation": "redacted"}
        assert env_vars["OMP_NUM_THREADS"] == "4"
        assert home not in env_vars["CUSTOM_URI"]
        assert "legreduser" not in env_vars["CUSTOM_URI"]
        assert env_vars["CUSTOM_PLAIN_OBJ"] == {
            "representation": "plain",
            "value": f"workdir={REDACTED}/exp",
        }
        assert env_vars["CUSTOM_HASHED"] == {"representation": "redacted"}
        assert env_vars["CUSTOM_UNAVAIL"] == {
            "representation": "unavailable",
            "value": None,
        }
        assert env_vars["CUSTOM_INT"] == {"representation": "redacted"}
        assert env_vars["CUSTOM_NONE"] is None

        rep = check_manifest_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings


class TestTupleRedactionAndStrictJsonlSplitting:
    def test_redact_in_memory_tuples_and_nested_secret_keys(self) -> None:
        home = _linux_home("tupreduser")
        tok = _fake_tok("ghp_", "r", 24)
        identity = IdentityContext(home_dirs=(home,), usernames=("tupreduser",))
        raw_doc: Dict[str, Any] = {
            "entries": (
                f"{home}/work/file.txt",
                ("inner", tok, '{"password": "raw_inline_pw"}', {"api_token": "raw_secret_val"}),
            ),
            "secret_key": (f"{home}/private", "raw"),
        }

        redacted = redact_json_document_for_bundle(raw_doc, identity=identity)
        assert isinstance(redacted["entries"], list)
        assert isinstance(redacted["entries"][1], list)
        assert redacted["entries"][0] == f"{REDACTED}/work/file.txt"
        assert redacted["entries"][1][1] == REDACTED
        assert "raw_inline_pw" not in redacted["entries"][1][2]
        assert redacted["entries"][1][3]["api_token"] == "[REDACTED]"
        assert redacted["secret_key"] == "[REDACTED]"
        serialized = json.dumps(redacted)
        assert home not in serialized
        assert tok not in serialized
        assert "raw_inline_pw" not in serialized
        assert "raw_secret_val" not in serialized

        rep = check_json_document_share_safe(redacted, identity=identity)
        assert rep.safe is True, rep.findings

    def test_redact_events_jsonl_preserves_unicode_line_separators(self) -> None:
        home = _linux_home("jsepreduser")
        tok = _fake_tok("ghp_", "j", 24)
        identity = IdentityContext(home_dirs=(home,), usernames=("jsepreduser",))

        clean_raw = '{"event":"ok","msg":"line1\u2028line2\u2029line3\u0085end"}\r\n'
        clean_out = redact_events_jsonl_for_bundle(clean_raw, identity=identity)
        clean_parsed = json.loads(clean_out.strip())
        assert clean_parsed["msg"] == "line1\u2028line2\u2029line3\u0085end"
        rep_clean = check_bundle_members_share_safe(
            {"runs/r1/events.jsonl": clean_out.encode("utf-8")},
            identity=identity,
        )
        assert rep_clean.safe is True, rep_clean.findings

        leaky_raw = (
            '{"event":"leak","msg":"a\u2028'
            + home
            + '/x\u2029'
            + tok
            + '\u0085b"}\r\n'
        )
        leaky_out = redact_events_jsonl_for_bundle(leaky_raw, identity=identity)
        leaky_parsed = json.loads(leaky_out.strip())
        assert "\u2028" in leaky_parsed["msg"]
        assert "\u2029" in leaky_parsed["msg"]
        assert "\u0085" in leaky_parsed["msg"]
        assert home not in leaky_out
        assert tok not in leaky_out
        rep_leaky = check_bundle_members_share_safe(
            {"runs/r1/events.jsonl": leaky_out.encode("utf-8")},
            identity=identity,
        )
        assert rep_leaky.safe is True, rep_leaky.findings


class TestScrubStringCharacterization:
    """Characterization tests pinning _scrub_string output and counts (IPD 10gah-mar92 E-02)."""

    @pytest.mark.parametrize(
        ("text", "identity_kwargs", "expected_text", "expected_counts"),
        [
            (
                "x a-b-c-d y",
                {"usernames": ("a-b",), "hostnames": ("b-c-d",)},
                "x a-<redacted> y",
                {"identity": 1},
            ),
            (
                "x.ab.cd.ef",
                {"usernames": ("x.ab",), "hostnames": ("ab.cd.ef",)},
                "x.<redacted>",
                {"identity": 1},
            ),
            (
                "<redacted> act [REDACTED]act",
                {"extra_literals": ("act",)},
                "<redacted> <redacted> [REDACTED]<redacted>",
                {"extra_literals": 2},
            ),
            (
                "[REDACTED] redacted REDACTED",
                {"usernames": ("redacted", "REDACTED")},
                "[REDACTED] <redacted> <redacted>",
                {"identity": 2},
            ),
            (
                _linux_home("jdoe") + "/red",
                {"home_dirs": (_linux_home("jdoe"),), "extra_literals": ("red",)},
                "<redacted>/<redacted>",
                {"home_paths": 1, "extra_literals": 1},
            ),
            (
                "user a.b+c on a.b+c.x",
                {"usernames": ("a.b+c",)},
                "user <redacted> on <redacted>.x",
                {"identity": 2},
            ),
            (
                "<redacted>foo bar",
                {"extra_patterns": (re.compile(r"^foo"),)},
                "<redacted><redacted> bar",
                {"extra_patterns": 1},
            ),
            (
                "postgres://alice:[REDACTED]@db/x",
                {"usernames": ("alice",)},
                "postgres://<redacted>@db/x",
                {"uri_credentials": 1},
            ),
            (
                "step=42 loss=0.1234 throughput=128.4 samples/s",
                {"usernames": ("alice",), "hostnames": ("node-01",)},
                "step=42 loss=0.1234 throughput=128.4 samples/s",
                {},
            ),
        ],
        ids=[
            "overlapping_needles_longest_first",
            "dotted_overlapping_needles_longest_first",
            "marker_adjacent_extra_literal",
            "username_matching_marker_word",
            "home_path_then_extra_literal",
            "regex_metacharacters_in_username",
            "anchored_extra_pattern_after_marker",
            "half_redacted_uri_userinfo",
            "clean_string_no_marker_no_needle",
        ],
    )
    def test_scrub_string_and_redact_text_characterization(
        self,
        text: str,
        identity_kwargs: Dict[str, Any],
        expected_text: str,
        expected_counts: Dict[str, int],
    ) -> None:
        from pubrun.bundle import redact as redact_mod

        ctx = IdentityContext(**identity_kwargs)
        counts: Dict[str, int] = {}
        scrubbed = redact_mod._scrub_string(text, identity=ctx, counts=counts)
        assert scrubbed == expected_text
        assert counts == expected_counts
        assert redact_text_for_bundle(text, identity=ctx) == expected_text


class TestHomePathExtendedSegments:
    def test_spaced_windows_home_directory_redacted(self) -> None:
        raw = "results in " + _win_home("John Smith") + "\\Documents\\thesis\n"
        out = redact_text_for_bundle(raw)
        assert "Smith" not in out
        assert out == "results in <redacted>\\Documents\\thesis\n"

    @pytest.mark.parametrize(
        "path,forbidden",
        [
            (_linux_home("josé") + "/proj/x.csv", "é"),
            (_linux_home("alice@corp.example.com") + "/x.csv", "corp.example.com"),
            (_linux_home("alice+lab") + "/x", "+lab"),
        ],
    )
    def test_non_ascii_at_and_plus_home_segments_redacted(
        self, path: str, forbidden: str
    ) -> None:
        out = redact_json_document_for_bundle({"note": path})["note"]
        assert out.startswith("<redacted>/")
        assert forbidden not in out

    def test_bare_home_paths_preserve_trailing_prose(self) -> None:
        assert (
            redact_text_for_bundle("loaded from " + _linux_home("alice") + " and ran on gpu\n")
            == "loaded from <redacted> and ran on gpu\n"
        )
        assert (
            redact_text_for_bundle(_linux_home("alice") + " failed with exit code 1\n")
            == "<redacted> failed with exit code 1\n"
        )
        assert (
            redact_text_for_bundle("cp " + _win_home("alice") + " data/x.csv\n")
            == "cp <redacted> data/x.csv\n"
        )


class TestAuthorizationHeaderBundleRedaction:
    def test_redact_text_for_bundle_redacts_basic_auth_and_keeps_closing_quote(self) -> None:
        cred = "Zm9v" + "OmJhcg=="
        raw = "curl -H 'Authorization: Basic " + cred + "'\n"
        out = redact_text_for_bundle(raw)
        assert cred not in out
        assert out == "curl -H 'Authorization: Basic [REDACTED]'\n"

    def test_scrub_string_redacts_authorization_header_marker_safely(self) -> None:
        from pubrun.bundle import redact as redact_mod

        cred = "Zm9v" + "OmJhcg=="
        counts: Dict[str, int] = {}
        out = redact_mod._scrub_string(
            "curl -H 'Authorization: Basic " + cred + "'",
            identity=None,
            counts=counts,
        )
        assert cred not in out
        assert out == "curl -H 'Authorization: Basic <redacted>'"
        assert counts == {"tokens": 1}


class TestSchemaScopedSkipKeysAndReconciliation:
    def test_freeform_events_reconciliation_evidence_and_extensions_scrub_identity_under_skip_keys(
        self,
    ) -> None:
        ctx = IdentityContext(usernames=("alice",), hostnames=("compute-07",))

        redacted_events = redact_events_jsonl_for_bundle(
            '{"type": "annotation", "name": "note", '
            '"payload": {"source": "alice on compute-07", "kind": "alice"}}\n',
            identity=ctx,
        )
        assert "alice" not in redacted_events
        assert "compute-07" not in redacted_events

        redacted_rec = redact_json_document_for_bundle(
            {
                "schema_version": "1.0",
                "reason": "completed",
                "evidence": {"reason": "held by alice on compute-07"},
            },
            identity=ctx,
            schema_document=True,
        )
        assert redacted_rec["reason"] == "completed"
        assert "alice" not in redacted_rec["evidence"]["reason"]
        assert "compute-07" not in redacted_rec["evidence"]["reason"]

        manifest = _rich_unredacted_manifest()
        manifest["extensions"] = {
            "mylab": {
                "source": "alice@compute-07",
                "mode": "compute-07.hpc.example.edu",
            }
        }
        redacted_manifest, _ = redact_manifest_for_bundle(manifest, identity=ctx)
        ext_json = json.dumps(redacted_manifest["extensions"])
        assert "alice" not in ext_json
        assert "compute-07" not in ext_json

    def test_schema_enum_and_reconciliation_structural_key_collision_guards(self) -> None:
        jsonschema = pytest.importorskip("jsonschema")

        manifest = _rich_unredacted_manifest()
        manifest["packages"]["mode"] = "imported-only"
        imported_ctx = IdentityContext(usernames=("imported",))
        redacted_manifest, _ = redact_manifest_for_bundle(
            manifest, identity=imported_ctx
        )
        assert redacted_manifest["packages"]["mode"] == "imported-only"
        jsonschema.validate(instance=redacted_manifest, schema=_MANIFEST_SCHEMA)
        assert check_manifest_share_safe(redacted_manifest, identity=imported_ctx).safe is True

        rec_ctx = IdentityContext(usernames=("final", "adapter"))
        rec_doc = {
            "schema_version": "1.0",
            "record_type": "pubrun-reconciliation",
            "adapter": "local",
            "confidence": "high",
            "final": True,
            "reconciled_at_utc": 1732800000.0,
            "reason": "completed",
            "evidence": {"note": "by final on adapter"},
        }
        redacted_rec = redact_json_document_for_bundle(
            rec_doc, identity=rec_ctx, schema_document=True
        )
        for key in (
            "record_type",
            "reconciled_at_utc",
            "adapter",
            "confidence",
            "final",
            "evidence",
        ):
            assert key in redacted_rec
        assert "final" not in redacted_rec["evidence"]["note"]
        assert "adapter" not in redacted_rec["evidence"]["note"]


class TestRegisteredMetadataAndSeedsBundleRedaction:
    """Regression tests for bundle redaction of extensions.metadata and determinism.registered_seeds."""

    def test_registered_metadata_and_seeds_redaction_preserves_safe_values_and_scrubs_secrets(
        self,
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        username = "alice"
        home = _linux_home(username)
        ghp_tok = _fake_tok("ghp_")
        raw_secret = "synthetic_meta_secret_98765"

        raw = _rich_unredacted_manifest(username=username)
        raw["extensions"] = {
            "metadata": {
                "experiment": "ablation-v1",
                "lr": 0.01,
                "dataset_path": f"{home}/datasets/train.parquet",
                "api_token": raw_secret,
                "owner_note": f"prepared by {username}",
                "nested": {"cred": ghp_tok},
            }
        }
        raw["determinism"] = {
            "registered_seeds": [
                {"name": "numpy", "value": 42},
                {"name": "data", "value": f"{home}/seeds/data.seed"},
                {"name": "owner_seed", "value": f"seed-for-{username}"},
                {"name": "tok_seed", "value": ghp_tok},
            ],
            "capture_state": {"status": "complete"},
        }

        identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)
        redacted, _counts = redact_manifest_for_bundle(raw, identity=identity)

        jsonschema.validate(instance=redacted, schema=_MANIFEST_SCHEMA)
        safety = check_manifest_share_safe(redacted, identity=identity)
        assert safety.safe is True, safety.findings

        meta_out = redacted["extensions"]["metadata"]
        assert meta_out["experiment"] == "ablation-v1"
        assert meta_out["lr"] == 0.01
        assert meta_out["api_token"] == "[REDACTED]"

        seeds_out = redacted["determinism"]["registered_seeds"]
        assert seeds_out[0] == {"name": "numpy", "value": 42}

        for section_name in ("extensions", "determinism"):
            serialized = json.dumps(redacted[section_name])
            assert raw_secret not in serialized
            assert home not in serialized
            assert username not in serialized
            assert ghp_tok not in serialized

    def test_registered_seeds_redacts_secret_names_json_strings_and_skip_key_dicts(self) -> None:
        username = "seeduser_zyx"
        hostname = "seedhost-99"
        manifest = _rich_unredacted_manifest(username=username)
        identity = IdentityContext(usernames=(username,), hostnames=(hostname,))
        manifest["determinism"] = {
            "registered_seeds": [
                {"name": "numpy", "value": 42},
                {"name": "api_token", "value": "plain-seed-secret-999"},
                {"name": "payload_json", "value": '{"password": "nested-json-secret"}'},
                {"name": "nested_dict", "value": {"mode": f"{username}@{hostname}", "source": hostname}},
            ],
            "capture_state": {"status": "complete"},
        }
        redacted, _counts = redact_manifest_for_bundle(manifest, identity=identity)
        safety = check_manifest_share_safe(redacted, identity=identity)
        assert safety.safe is True, safety.findings

        seeds = redacted["determinism"]["registered_seeds"]
        assert seeds[0] == {"name": "numpy", "value": 42}
        assert seeds[1]["value"] == "<redacted>"
        serialized = json.dumps(redacted["determinism"])
        assert "plain-seed-secret-999" not in serialized
        assert "nested-json-secret" not in serialized
        assert username not in serialized
        assert hostname not in serialized
