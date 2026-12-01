"""Behavioral unit and formatter tests for pubrun.report.crash_diag and show banner."""

import io
import json
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional

import pytest

from pubrun.report import output as _out
from pubrun.report.crash_diag import (
    CONFIDENCE_LEVELS,
    CRASH_DIAG_SCHEMA_VERSION,
    EVIDENCE_BASES,
    RULE_IDS,
    _MAX_LOG_TAIL_BYTES,
    _read_event_crash_context,
    _read_log_tail,
    diagnose_run,
    format_crash_banner,
    format_crash_diagnosis_detail,
    format_crash_diagnosis_terse,
    is_crash_diagnostic_applicable,
)
from pubrun.report.diagnostics import print_report


def _base_manifest(
    *,
    run_id: str = "diag0001",
    outcome: str = "failed",
    exit_code: Optional[int] = 1,
    exit_exception: Optional[str] = None,
    signals_received: Optional[List[Dict[str, Any]]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": run_id},
        "status": {"outcome": outcome},
        "invocation": {
            "argv": ["train.py"],
            "script": {"basename": "train.py"},
        },
        "timing": {
            "started_at_utc": time.time() - 10.0,
            "ended_at_utc": time.time(),
            "elapsed_seconds": 10.0,
        },
        "signals": {
            "exit_code": exit_code,
            "exit_exception": exit_exception,
            "signals_received": signals_received or [],
        },
        "python": {"version": "3.12.0", "executable": "/usr/bin/python3"},
        "host": {"hostname": "node01", "os_name": "Linux", "os_version": "6.8"},
    }
    if extra:
        manifest.update(extra)
    return manifest


def _write_run(
    tmp_path: Path,
    manifest: Optional[Dict[str, Any]] = None,
    *,
    stderr_text: Optional[str] = None,
    stdout_text: Optional[str] = None,
    console_text: Optional[str] = None,
    events: Optional[List[Any]] = None,
    name: str = "pubrun-diag0001",
) -> Path:
    run_dir = tmp_path / name
    run_dir.mkdir(parents=True, exist_ok=True)
    if manifest is not None:
        (run_dir / "manifest.json").write_text(
            json.dumps(manifest), encoding="utf-8"
        )
    if stderr_text is not None:
        (run_dir / "stderr.log").write_text(stderr_text, encoding="utf-8")
    if stdout_text is not None:
        (run_dir / "stdout.log").write_text(stdout_text, encoding="utf-8")
    if console_text is not None:
        (run_dir / "console.log").write_text(console_text, encoding="utf-8")
    if events is not None:
        lines = [
            ev if isinstance(ev, str) else json.dumps(ev) for ev in events
        ]
        (run_dir / "events.jsonl").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
    return run_dir


def _assert_rfc8259_json_safe(payload: Dict[str, Any]) -> None:
    dumped = json.dumps(payload, allow_nan=False)
    loaded = json.loads(dumped)
    assert loaded["schema_version"] == CRASH_DIAG_SCHEMA_VERSION
    assert loaded["status"] in ("not_applicable", "diagnosed", "inconclusive")
    for cand in loaded["candidates"]:
        assert cand["rule_id"] in RULE_IDS
        assert cand["confidence"] in CONFIDENCE_LEVELS
        assert cand["evidence_basis"] in EVIDENCE_BASES


class TestGpuOomRule:
    """Tests for gpu_oom detection, VRAM enrichment, and precedence."""

    def test_cuda_oom_in_stderr_with_gpu_vram_enrichment(self, tmp_path: Path) -> None:
        manifest = _base_manifest(
            exit_code=1,
            exit_exception="RuntimeError: CUDA out of memory. Tried to allocate 4.00 GiB",
            extra={
                "hardware": {
                    "gpus": [
                        {
                            "vendor": "NVIDIA",
                            "model": "NVIDIA A100-SXM4-80GB",
                            "memory_total_bytes": 80 * 1024**3,
                        },
                        {
                            "vendor": "NVIDIA",
                            "model": "BadVRAM",
                            "memory_total_bytes": float("nan"),
                        },
                    ]
                }
            },
        )
        run_dir = _write_run(
            tmp_path,
            manifest,
            stderr_text="torch.cuda.OutOfMemoryError: CUDA out of memory.\n",
        )
        diag = diagnose_run(run_dir, manifest)
        _assert_rfc8259_json_safe(diag)

        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert diag["top_cause"]["rule_id"] == "gpu_oom"
        assert diag["top_cause"]["confidence"] == "high"
        assert diag["top_cause"]["evidence_basis"] == "observed"
        assert "NVIDIA A100-SXM4-80GB" in diag["top_cause"]["summary"]
        assert "80.0 GiB VRAM" in diag["top_cause"]["summary"]
        # Generic python_exception must not appear when a primary rule matched.
        assert all(c["rule_id"] != "python_exception" for c in diag["candidates"])

    def test_torch_oom_error_in_errors_records(self, tmp_path: Path) -> None:
        manifest = _base_manifest(
            exit_code=1,
            extra={
                "errors": {
                    "records": [
                        {
                            "kind": "exception",
                            "type": "torch.OutOfMemoryError",
                            "message": "Tried to allocate 2.00 GiB",
                        }
                    ]
                }
            },
        )
        run_dir = _write_run(tmp_path, manifest)
        diag = diagnose_run(run_dir, manifest)
        _assert_rfc8259_json_safe(diag)
        assert diag["top_cause"]["rule_id"] == "gpu_oom"
        # Must not misclassify torch.OutOfMemoryError as host MemoryError.
        assert all(c["rule_id"] != "host_oom" for c in diag["candidates"])

    def test_xla_resource_exhausted_requires_gpu_or_xla_context(
        self, tmp_path: Path
    ) -> None:
        manifest_xla = _base_manifest(exit_code=1)
        run_xla = _write_run(
            tmp_path,
            manifest_xla,
            stderr_text="jaxlib.xla_extension.XlaRuntimeError: RESOURCE_EXHAUSTED: Out of memory allocating tensor\n",
            name="pubrun-xla",
        )
        diag_xla = diagnose_run(run_xla, manifest_xla)
        assert diag_xla["top_cause"]["rule_id"] == "gpu_oom"

        # Without GPU/CUDA/XLA/tensor context, bare RESOURCE_EXHAUSTED should not trigger gpu_oom.
        manifest_plain = _base_manifest(exit_code=1)
        run_plain = _write_run(
            tmp_path,
            manifest_plain,
            stderr_text="gRPC error: RESOURCE_EXHAUSTED: rate limit reached\n",
            name="pubrun-grpc",
        )
        diag_plain = diagnose_run(run_plain, manifest_plain)
        assert all(c["rule_id"] != "gpu_oom" for c in diag_plain["candidates"])


class TestHostOomRule:
    """Tests for host_oom observed, inferred high/medium, Slurm ceiling, and dead-PID."""

    def test_observed_memory_error_and_slurm_oom_kill(self, tmp_path: Path) -> None:
        m_mem = _base_manifest(exit_code=1, exit_exception="MemoryError: unable to allocate array")
        diag_mem = diagnose_run(_write_run(tmp_path, m_mem, name="pubrun-memerr"), m_mem)
        assert diag_mem["top_cause"]["rule_id"] == "host_oom"
        assert diag_mem["top_cause"]["confidence"] == "high"
        assert diag_mem["top_cause"]["evidence_basis"] == "observed"

        m_slurm = _base_manifest(outcome="crashed", exit_code=137)
        run_slurm = _write_run(
            tmp_path,
            m_slurm,
            stderr_text="slurmstepd: error: Detected 1 oom-kill event in StepId=12345.batch.\n",
            name="pubrun-slurmoom",
        )
        diag_slurm = diagnose_run(run_slurm, m_slurm)
        assert diag_slurm["top_cause"]["rule_id"] == "host_oom"
        assert diag_slurm["top_cause"]["evidence_basis"] == "observed"
        assert diag_slurm["candidates"][0]["rule_id"] == "host_oom"
        assert diag_slurm["candidates"][1]["rule_id"] == "signal_abort"

    def test_inferred_high_exit_137_peak_rss_and_slurm_mem_per_node(
        self, tmp_path: Path
    ) -> None:
        # Host has 256 GiB, but SLURM_MEM_PER_NODE is 16384 (16 GiB MiB). Peak RSS 14.5 GiB >= 85% of 16 GiB.
        manifest = _base_manifest(
            outcome="crashed",
            exit_code=137,
            extra={
                "hardware": {"memory_total_bytes": 256 * 1024**3},
                "environment": {
                    "variables": [
                        {
                            "name": "SLURM_MEM_PER_NODE",
                            "value": {"representation": "plain", "value": "16384"},
                        }
                    ]
                },
                "resources": {"peak_rss_bytes": int(14.5 * 1024**3)},
            },
        )
        diag = diagnose_run(_write_run(tmp_path, manifest, name="pubrun-s1"), manifest)
        _assert_rfc8259_json_safe(diag)
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "high"
        assert diag["top_cause"]["evidence_basis"] == "inferred"
        assert any("SLURM_MEM_PER_NODE" in e["detail"] for e in diag["top_cause"]["evidence"])

        # SLURM_MEM_PER_NODE with G suffix.
        manifest_g = _base_manifest(
            outcome="crashed",
            exit_code=137,
            extra={
                "hardware": {"memory_total_bytes": 256 * 1024**3},
                "environment": {
                    "variables": [
                        {
                            "name": "SLURM_MEM_PER_NODE",
                            "value": {"representation": "plain", "value": "16G"},
                        }
                    ]
                },
                "resources": {"peak_tree_rss_bytes": int(14.0 * 1024**3)},
            },
        )
        diag_g = diagnose_run(_write_run(tmp_path, manifest_g, name="pubrun-sg"), manifest_g)
        assert diag_g["top_cause"]["rule_id"] == "host_oom"
        assert diag_g["top_cause"]["confidence"] == "high"

        # SLURM_MEM_PER_NODE="0" (all node memory) is ignored; falls back to host RAM (256 GiB).
        manifest_zero = _base_manifest(
            outcome="crashed",
            exit_code=137,
            extra={
                "hardware": {"memory_total_bytes": 256 * 1024**3},
                "environment": {
                    "variables": [
                        {
                            "name": "SLURM_MEM_PER_NODE",
                            "value": {"representation": "plain", "value": "0"},
                        }
                    ]
                },
                "resources": {"peak_rss_bytes": int(14.5 * 1024**3)},
            },
        )
        diag_zero = diagnose_run(
            _write_run(tmp_path, manifest_zero, name="pubrun-s0"), manifest_zero
        )
        assert all(c["rule_id"] != "host_oom" for c in diag_zero["candidates"])
        assert diag_zero["top_cause"]["rule_id"] == "signal_abort"

    def test_inferred_high_system_memory_min_available(self, tmp_path: Path) -> None:
        manifest = _base_manifest(
            outcome="crashed",
            exit_code=137,
            extra={
                "resources": {
                    "system_memory": {
                        "min_available": {
                            "total_bytes": 64 * 1024**3,
                            "available_bytes": 2 * 1024**3,  # 3.1% <= 5%
                        }
                    }
                }
            },
        )
        diag = diagnose_run(_write_run(tmp_path, manifest), manifest)
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "high"
        assert diag["top_cause"]["evidence_basis"] == "inferred"

    def test_inferred_medium_rising_rss_trajectory_ignores_zero_polls(
        self, tmp_path: Path
    ) -> None:
        # 10 GiB host RAM; RSS climbs 5.0 -> 6.0 -> 7.2 GiB (1.44x >= 1.25x, 72% >= 70%),
        # with interleaved 0 / negative / bool / NaN polls ignored.
        manifest = _base_manifest(
            outcome="crashed",
            exit_code=137,
            extra={
                "hardware": {"memory_total_bytes": 10 * 1024**3},
                "resources": {"peak_rss_bytes": int(7.2 * 1024**3)},
            },
        )
        events = [
            {"type": "resource_sample", "payload": {"rss_bytes": 0}},
            {"type": "resource_sample", "payload": {"rss_bytes": -100}},
            {"type": "resource_sample", "payload": {"rss_bytes": True}},
            {"type": "resource_sample", "payload": {"rss_bytes": int(5.0 * 1024**3)}},
            {"type": "resource_sample", "payload": {"rss_bytes": 0}},
            {"type": "resource_sample", "payload": {"rss_bytes": int(6.0 * 1024**3)}},
            {
                "type": "resource_sample",
                "payload": {
                    "rss_bytes": int(6.5 * 1024**3),
                    "tree_rss_bytes": int(7.2 * 1024**3),
                },
            },
        ]
        run_dir = _write_run(tmp_path, manifest, events=events)
        diag = diagnose_run(run_dir, manifest)
        _assert_rfc8259_json_safe(diag)
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "medium"
        assert diag["top_cause"]["evidence_basis"] == "inferred"
        assert diag["candidates"][1]["rule_id"] == "signal_abort"

    def test_dead_pid_unfinalized_running_manifest_triggers_abrupt_host_oom(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import pubrun.capture.liveness as liveness

        monkeypatch.setattr(liveness, "get_hostname", lambda: "node01")
        monkeypatch.setattr(liveness, "is_same_process", lambda *a, **kw: False)

        manifest = _base_manifest(
            outcome="running",
            exit_code=None,
            extra={
                "process": {"pid": 999999},
                "host": {"hostname": "node01"},
                "hardware": {"memory_total_bytes": 16 * 1024**3},
                "resources": {"peak_rss_bytes": int(14.5 * 1024**3)},
            },
        )
        assert is_crash_diagnostic_applicable(manifest) is True
        diag = diagnose_run(_write_run(tmp_path, manifest), manifest)
        assert diag["applicable"] is True
        assert diag["top_cause"]["rule_id"] == "host_oom"
        assert diag["top_cause"]["confidence"] == "high"
        assert diag["top_cause"]["evidence_basis"] == "inferred"


class TestDiskSpaceTimeoutSignalNetworkRules:
    """Tests for disk_space_or_quota, timeout, signal_abort, and network_iowait."""

    def test_disk_space_enospc_edquot_and_capture_error(self, tmp_path: Path) -> None:
        m_enospc = _base_manifest(
            exit_code=1,
            exit_exception="OSError: [Errno 28] No space left on device",
            extra={
                "filesystem": {
                    "run_dir": {"mount_point": "/scratch", "fstype": "xfs", "is_network": False},
                    "tmpdir": {"mount_point": "/tmp", "fstype": "tmpfs", "is_network": False},
                }
            },
        )
        d_enospc = diagnose_run(_write_run(tmp_path, m_enospc, name="pubrun-enospc"), m_enospc)
        assert d_enospc["top_cause"]["rule_id"] == "disk_space_or_quota"
        assert d_enospc["top_cause"]["confidence"] == "high"
        assert any("/scratch" in s and "/tmp" in s for s in d_enospc["top_cause"]["suggestions"])

        m_edquot = _base_manifest(exit_code=1)
        run_edquot = _write_run(
            tmp_path,
            m_edquot,
            stderr_text="OSError: [Errno 122] Disk quota exceeded: '/home/user/out.bin'\n",
            name="pubrun-edquot",
        )
        d_edquot = diagnose_run(run_edquot, m_edquot)
        assert d_edquot["top_cause"]["rule_id"] == "disk_space_or_quota"

        m_caperr = _base_manifest(
            outcome="crashed",
            exit_code=1,
            extra={
                "errors": {
                    "records": [
                        {
                            "kind": "capture-error",
                            "section": "manifest",
                            "message": "ENOSPC while writing manifest.json",
                        }
                    ]
                }
            },
        )
        d_caperr = diagnose_run(_write_run(tmp_path, m_caperr, name="pubrun-caperr"), m_caperr)
        assert d_caperr["top_cause"]["rule_id"] == "disk_space_or_quota"

    def test_timeout_variants_and_precedence_over_sigterm(self, tmp_path: Path) -> None:
        # Slurm DUE TO TIME LIMIT + SIGTERM -> timeout rank 1, signal_abort rank 2.
        m_slurm = _base_manifest(
            outcome="interrupted",
            exit_code=143,
            signals_received=[{"signal": 15, "signal_name": "SIGTERM", "timestamp_utc": 100.0}],
            extra={"scheduler": {"kind": "slurm", "job_id": "55512"}},
        )
        run_slurm = _write_run(
            tmp_path,
            m_slurm,
            stderr_text="slurmstepd: error: *** JOB 55512 ON node01 CANCELLED AT 2026-11-28 DUE TO TIME LIMIT ***\n",
            name="pubrun-t-slurm",
        )
        d_slurm = diagnose_run(run_slurm, m_slurm)
        assert d_slurm["candidates"][0]["rule_id"] == "timeout"
        assert d_slurm["candidates"][0]["evidence_basis"] == "observed"
        assert d_slurm["candidates"][1]["rule_id"] == "signal_abort"

        # TimeoutError
        m_pyto = _base_manifest(exit_code=1, exit_exception="TimeoutError: timed out waiting")
        assert diagnose_run(_write_run(tmp_path, m_pyto, name="pubrun-t-py"), m_pyto)["top_cause"]["rule_id"] == "timeout"

        # GNU timeout exit 124
        m_124 = _base_manifest(exit_code=124)
        assert diagnose_run(_write_run(tmp_path, m_124, name="pubrun-t-124"), m_124)["top_cause"]["rule_id"] == "timeout"

        # SIGXCPU / 152 and SIGALRM / 142
        m_xcpu = _base_manifest(exit_code=152)
        assert diagnose_run(_write_run(tmp_path, m_xcpu, name="pubrun-t-152"), m_xcpu)["top_cause"]["rule_id"] == "timeout"
        m_alrm = _base_manifest(exit_code=142)
        assert diagnose_run(_write_run(tmp_path, m_alrm, name="pubrun-t-142"), m_alrm)["top_cause"]["rule_id"] == "timeout"

        # SIGUSR1 preceding SIGTERM (inferred medium) outranks SIGTERM signal_abort.
        m_usr = _base_manifest(
            outcome="interrupted",
            exit_code=143,
            signals_received=[
                {"signal": 10, "signal_name": "SIGUSR1", "timestamp_utc": 90.0},
                {"signal": 15, "signal_name": "SIGTERM", "timestamp_utc": 100.0},
            ],
        )
        d_usr = diagnose_run(_write_run(tmp_path, m_usr, name="pubrun-t-usr"), m_usr)
        assert d_usr["candidates"][0]["rule_id"] == "timeout"
        assert d_usr["candidates"][0]["confidence"] == "medium"
        assert d_usr["candidates"][0]["evidence_basis"] == "inferred"
        assert d_usr["candidates"][1]["rule_id"] == "signal_abort"

        # Wrong order (SIGTERM before SIGUSR1) without Slurm does not infer timeout.
        m_rev = _base_manifest(
            outcome="interrupted",
            exit_code=143,
            signals_received=[
                {"signal": 15, "signal_name": "SIGTERM", "timestamp_utc": 90.0},
                {"signal": 10, "signal_name": "SIGUSR1", "timestamp_utc": 100.0},
            ],
        )
        d_rev = diagnose_run(_write_run(tmp_path, m_rev, name="pubrun-t-rev"), m_rev)
        assert d_rev["top_cause"]["rule_id"] == "signal_abort"

    def test_signal_abort_tiers_fallbacks_and_child_subprocess(
        self, tmp_path: Path
    ) -> None:
        for code in (139, 134, 135):
            m = _base_manifest(outcome="crashed", exit_code=code)
            d = diagnose_run(_write_run(tmp_path, m, name=f"pubrun-sig-{code}"), m)
            assert d["top_cause"]["rule_id"] == "signal_abort"
            assert d["top_cause"]["confidence"] == "high"
            assert "native crash" in d["top_cause"]["summary"].lower()

        # SIGPIPE summary names downstream pipe
        m_pipe = _base_manifest(outcome="completed", exit_code=141)
        d_pipe = diagnose_run(_write_run(tmp_path, m_pipe, name="pubrun-sigpipe"), m_pipe)
        assert d_pipe["top_cause"]["rule_id"] == "signal_abort"
        assert "pipe" in d_pipe["top_cause"]["summary"].lower()

        # SIGBREAK on Windows
        m_brk = _base_manifest(
            outcome="interrupted",
            exit_code=None,
            signals_received=[{"signal": 21, "signal_name": "SIGBREAK", "timestamp_utc": 10.0}],
        )
        d_brk = diagnose_run(_write_run(tmp_path, m_brk, name="pubrun-sigbrk"), m_brk)
        assert d_brk["top_cause"]["rule_id"] == "signal_abort"

        # Native crash log text with generic exit_code=1
        m_log = _base_manifest(outcome="crashed", exit_code=1)
        run_log = _write_run(
            tmp_path,
            m_log,
            stderr_text="Fatal Python error: Segmentation fault\n",
            name="pubrun-seglog",
        )
        assert diagnose_run(run_log, m_log)["top_cause"]["rule_id"] == "signal_abort"

        # Fallback to status.exit_code / status.signal when signals section is absent
        m_legacy = {
            "run": {"run_id": "legsig"},
            "status": {"outcome": "crashed", "signal": 11, "exit_code": 139},
        }
        d_legacy = diagnose_run(_write_run(tmp_path, m_legacy, name="pubrun-legsig"), m_legacy)
        assert d_legacy["top_cause"]["rule_id"] == "signal_abort"
        assert "SIGSEGV" in d_legacy["top_cause"]["summary"]

        # Child subprocess fatal signal attribution with sanitized argv[0]
        m_sub = _base_manifest(
            outcome="failed",
            exit_code=1,
            extra={
                "subprocesses": [
                    {
                        "argv": ["\x1b[31mfast_aligner\x1b[0m", "--threads", "8"],
                        "exit_code": -11,
                    }
                ]
            },
        )
        d_sub = diagnose_run(_write_run(tmp_path, m_sub, name="pubrun-subp"), m_sub)
        assert d_sub["top_cause"]["rule_id"] == "signal_abort"
        assert d_sub["top_cause"]["confidence"] == "medium"
        assert "fast_aligner" in d_sub["top_cause"]["summary"]
        assert "\x1b[" not in d_sub["top_cause"]["summary"]

    def test_network_iowait_observed_and_inferred_with_honesty_caveat(
        self, tmp_path: Path
    ) -> None:
        # Observed ESTALE / Stale file handle
        m_estale = _base_manifest(
            exit_code=1,
            extra={
                "filesystem": {
                    "run_dir": {"mount_point": "/mnt/nfs", "fstype": "nfs4", "is_network": True}
                }
            },
        )
        run_estale = _write_run(
            tmp_path,
            m_estale,
            stderr_text="OSError: [Errno 116] Stale file handle: '/mnt/nfs/data.bin'\n",
            name="pubrun-estale",
        )
        d_estale = diagnose_run(run_estale, m_estale)
        assert d_estale["top_cause"]["rule_id"] == "network_iowait"
        assert d_estale["top_cause"]["confidence"] == "high"
        assert d_estale["top_cause"]["evidence_basis"] == "observed"

        # Inferred medium: system_iowait_pct >= 20 with network mount
        m_med = _base_manifest(
            outcome="crashed",
            exit_code=1,
            extra={
                "filesystem": {
                    "output_dir": {"mount_point": "/gpfs/work", "fstype": "gpfs", "is_network": True}
                },
                "resources": {"system_iowait_pct": {"max": 22.5, "last": 18.0}},
            },
        )
        d_med = diagnose_run(_write_run(tmp_path, m_med, name="pubrun-iom"), m_med)
        assert d_med["top_cause"]["rule_id"] == "network_iowait"
        assert d_med["top_cause"]["confidence"] == "medium"
        assert d_med["top_cause"]["evidence_basis"] == "inferred"
        assert "node-wide" in d_med["top_cause"]["summary"].lower()
        assert "indicative only" in d_med["top_cause"]["summary"].lower()

        # Inferred low: system_iowait_pct >= 25 alone without network mount markers
        m_low = _base_manifest(
            outcome="crashed",
            exit_code=1,
            extra={
                "resources": {"system_iowait_pct": {"max": 12.0, "last": 28.4}},
            },
        )
        d_low = diagnose_run(_write_run(tmp_path, m_low, name="pubrun-iol"), m_low)
        assert d_low["top_cause"]["rule_id"] == "network_iowait"
        assert d_low["top_cause"]["confidence"] == "low"
        assert d_low["top_cause"]["evidence_basis"] == "inferred"
        assert "node-wide" in d_low["top_cause"]["summary"].lower()
        assert "indicative only" in d_low["top_cause"]["summary"].lower()

        # Input/output error triggers network_iowait ONLY when a network mount is recorded
        m_eio_net = _base_manifest(
            exit_code=1,
            extra={
                "filesystem": {
                    "run_dir": {"mount_point": "/mnt/lustre", "fstype": "lustre", "is_network": True}
                }
            },
        )
        r_eio_net = _write_run(
            tmp_path, m_eio_net, console_text="OSError: [Errno 5] Input/output error\n", name="pubrun-eio-net"
        )
        assert diagnose_run(r_eio_net, m_eio_net)["top_cause"]["rule_id"] == "network_iowait"

        m_eio_local = _base_manifest(
            exit_code=1,
            extra={
                "filesystem": {
                    "run_dir": {"mount_point": "/data", "fstype": "ext4", "is_network": False}
                }
            },
        )
        r_eio_local = _write_run(
            tmp_path, m_eio_local, console_text="OSError: [Errno 5] Input/output error\n", name="pubrun-eio-loc"
        )
        assert all(c["rule_id"] != "network_iowait" for c in diagnose_run(r_eio_local, m_eio_local)["candidates"])

        # git.capture_state.status == "timeout" + iowait >= 20 -> medium inferred
        m_git_io = _base_manifest(
            outcome="crashed",
            exit_code=1,
            extra={
                "git": {"capture_state": {"status": "timeout"}},
                "resources": {"system_iowait_pct": {"max": 21.0}},
            },
        )
        d_git_io = diagnose_run(_write_run(tmp_path, m_git_io, name="pubrun-gitio"), m_git_io)
        assert d_git_io["top_cause"]["rule_id"] == "network_iowait"
        assert d_git_io["top_cause"]["confidence"] == "medium"
        assert "node-wide" in d_git_io["top_cause"]["summary"].lower()

    def test_phase_end_with_error_and_slurm_sigterm_inferred_timeout(
        self, tmp_path: Path
    ) -> None:
        m_slurm_term = _base_manifest(
            outcome="interrupted",
            exit_code=143,
            signals_received=[{"signal": 15, "signal_name": "SIGTERM", "timestamp_utc": 100.0}],
            extra={"scheduler": {"kind": "slurm", "job_id": "777"}},
        )
        run_dir = _write_run(
            tmp_path,
            m_slurm_term,
            events=[
                {"type": "phase_start", "name": "eval_step"},
                {"type": "phase_end", "name": "eval_step", "payload": {"error": "SystemExit"}},
            ],
            name="pubrun-slurmterm",
        )
        diag = diagnose_run(run_dir, m_slurm_term)
        _assert_rfc8259_json_safe(diag)
        assert diag["active_phase"] == "eval_step"
        assert diag["candidates"][0]["rule_id"] == "timeout"
        assert diag["candidates"][0]["confidence"] == "medium"
        assert diag["candidates"][0]["evidence_basis"] == "inferred"
        assert diag["candidates"][1]["rule_id"] == "signal_abort"


class TestFallbacksLockOnlyAndSecurity:
    """Tests for python_exception, unknown_crash, lock-only crashes, bounded I/O, symlinks, and redaction."""

    def test_python_exception_fallback_excludes_capture_error(self, tmp_path: Path) -> None:
        m_exc = _base_manifest(
            exit_code=1,
            exit_exception="ValueError: invalid shape (3, 4)",
        )
        d_exc = diagnose_run(_write_run(tmp_path, m_exc, name="pubrun-pyexc"), m_exc)
        assert d_exc["status"] == "diagnosed"
        assert d_exc["top_cause"]["rule_id"] == "python_exception"
        assert d_exc["top_cause"]["confidence"] == "high"
        assert "ValueError" in d_exc["top_cause"]["summary"]

        # capture-error only must NOT trigger python_exception fallback -> falls back to unknown_crash.
        m_cap = _base_manifest(
            outcome="crashed",
            exit_code=1,
            extra={
                "errors": {
                    "records": [
                        {
                            "kind": "capture-error",
                            "section": "git",
                            "type": "RuntimeError",
                            "message": "git status failed",
                        }
                    ]
                }
            },
        )
        d_cap = diagnose_run(_write_run(tmp_path, m_cap, name="pubrun-caponly"), m_cap)
        assert d_cap["status"] == "inconclusive"
        assert d_cap["top_cause"]["rule_id"] == "unknown_crash"
        assert d_cap["missing_evidence"]
        assert any("capture_mode" in s for s in d_cap["top_cause"]["suggestions"])

    def test_lock_only_crashed_run_with_events_and_scheduler(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import pubrun.capture.liveness as liveness

        monkeypatch.setattr(liveness, "get_hostname", lambda: "node01")
        monkeypatch.setattr(liveness, "is_same_process", lambda *a, **kw: False)

        run_dir = _write_run(
            tmp_path,
            manifest=None,
            stderr_text="slurmstepd: error: *** JOB 999 CANCELLED DUE TO TIME LIMIT ***\n",
            events=[
                {"type": "phase_start", "name": "outer"},
                {"type": "phase_start", "name": "train_epoch_3"},
                "{corrupt-json-line",
                "[1, 2, 3]",
            ],
            name="pubrun-lockonly",
        )
        lock_data = {
            "pid": 888888,
            "hostname": "node01",
            "started_at_utc": time.time() - 3600.0,
            "scheduler": {"kind": "slurm", "job_id": "999"},
        }
        diag = diagnose_run(run_dir, manifest=None, lock_data=lock_data)
        _assert_rfc8259_json_safe(diag)
        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert diag["active_phase"] == "train_epoch_3"
        assert diag["top_cause"]["rule_id"] == "timeout"
        assert "lock_file" in diag["evidence_sources_checked"]
        assert "no finalized manifest.json" in diag["missing_evidence"]

    def test_bounded_tail_read_on_multimegabyte_log_and_symlink_rejection(
        self, tmp_path: Path
    ) -> None:
        run_dir = tmp_path / "pubrun-biglog"
        run_dir.mkdir(parents=True)
        big_log = run_dir / "stderr.log"
        # Put a misleading signature at the beginning (> 1 MiB before tail) and the real crash at the tail.
        padding = ("normal training step log line\n" * 45_000)  # > 1.3 MiB
        assert len(padding.encode("utf-8")) > 1024 * 1024
        big_log.write_text(
            "No space left on device\n" + padding + "CUDA out of memory. Tried to allocate 1.00 GiB\n",
            encoding="utf-8",
        )
        tail = _read_log_tail(big_log)
        assert len(tail.encode("utf-8")) <= _MAX_LOG_TAIL_BYTES
        assert "CUDA out of memory" in tail
        assert "No space left on device" not in tail

        manifest = _base_manifest(outcome="failed", exit_code=1)
        diag = diagnose_run(run_dir, manifest)
        assert diag["top_cause"]["rule_id"] == "gpu_oom"
        assert all(c["rule_id"] != "disk_space_or_quota" for c in diag["candidates"])

        # Symlink rejection on stderr.log and events.jsonl
        sym_dir = tmp_path / "pubrun-symlink"
        sym_dir.mkdir(parents=True)
        outside_log = tmp_path / "outside.log"
        outside_log.write_text("CUDA out of memory\n", encoding="utf-8")
        outside_events = tmp_path / "outside.jsonl"
        outside_events.write_text(
            json.dumps({"type": "phase_start", "name": "secret_phase"}) + "\n",
            encoding="utf-8",
        )
        try:
            (sym_dir / "stderr.log").symlink_to(outside_log)
            (sym_dir / "events.jsonl").symlink_to(outside_events)
        except OSError:
            pytest.skip("symlinks unavailable in this environment")

        assert _read_log_tail(sym_dir / "stderr.log") == ""
        ev_ctx = _read_event_crash_context(sym_dir / "events.jsonl")
        assert ev_ctx["exists"] is False
        assert ev_ctx["active_phase"] is None

        diag_sym = diagnose_run(sym_dir, manifest)
        assert all(c["rule_id"] != "gpu_oom" for c in diag_sym["candidates"])
        assert diag_sym["active_phase"] is None

    def test_secret_and_ansi_redaction_in_excerpts_and_formatters(
        self, tmp_path: Path
    ) -> None:
        fake_sk = "sk-" + "test0000" * 2 + "abcd"
        fake_jwt = "eyJ" + "aaaa" * 4 + ".bbb.ccc"
        secret_line = (
            "\x1b[31mCUDA out of memory\x1b[0m \x1b]0;badtitle\x07 "
            "api_key: supersecret123 password=my_top_secret "
            f"token={fake_sk} Bearer {fake_jwt}\n"
        )
        manifest = _base_manifest(outcome="failed", exit_code=1)
        run_dir = _write_run(
            tmp_path,
            manifest,
            stderr_text=secret_line,
            events=[
                {
                    "type": "phase_start",
                    "name": "load\x1b[31m_data password=phase_secret",
                }
            ],
            name="pubrun-redact",
        )
        diag = diagnose_run(run_dir, manifest)
        _assert_rfc8259_json_safe(diag)

        rendered_all = "\n".join(
            [
                json.dumps(diag, allow_nan=False),
                format_crash_diagnosis_terse(diag, use_color=False),
                format_crash_diagnosis_detail(diag, use_color=False),
                format_crash_banner(
                    diag,
                    run_ref="run-\x1b[31m123 password=ref_secret",
                    use_color=False,
                ),
            ]
        )
        for leaked in (
            "supersecret123",
            "my_top_secret",
            fake_sk,
            fake_jwt,
            "phase_secret",
            "ref_secret",
            "\x1b[",
            "\x1b]",
        ):
            assert leaked not in rendered_all

    def test_malformed_manifest_never_raises_and_stays_rfc8259_safe(
        self, tmp_path: Path
    ) -> None:
        malformed: Dict[str, Any] = {
            "status": {"outcome": "crashed", "exit_code": True},
            "signals": {"exit_code": True, "signals_received": ["bad", None]},
            "hardware": {"memory_total_bytes": float("nan"), "gpus": "not-a-list"},
            "resources": {
                "peak_rss_bytes": float("inf"),
                "system_memory": {"min_available": {"available_bytes": float("nan")}},
                "system_iowait_pct": {"max": float("inf"), "last": True},
            },
            "filesystem": {"run_dir": "not-a-dict"},
            "subprocesses": ["not-a-dict", {"exit_code": True}],
        }
        diag = diagnose_run(tmp_path / "missing-dir", malformed)
        _assert_rfc8259_json_safe(diag)
        assert diag["applicable"] is True


class TestNonApplicability:
    """Tests ensuring healthy, ghost, and live/unverified running runs produce no crash diagnosis."""

    def test_completed_ghost_and_running_status_not_applicable(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        m_ok = _base_manifest(outcome="completed", exit_code=0)
        assert is_crash_diagnostic_applicable(m_ok) is False
        diag_ok = diagnose_run(_write_run(tmp_path, m_ok, name="pubrun-ok"), m_ok)
        assert diag_ok["applicable"] is False
        assert diag_ok["status"] == "not_applicable"
        assert diag_ok["candidates"] == []
        assert format_crash_banner(diag_ok) == ""
        assert format_crash_diagnosis_terse(diag_ok) == ""
        assert format_crash_diagnosis_detail(diag_ok) == ""

        # Clean SystemExit(0) and SystemExit(None) remain non-applicable.
        for clean_exc in ("SystemExit(0)", "SystemExit(None)"):
            m_clean = _base_manifest(outcome="completed", exit_code=0, exit_exception=clean_exc)
            assert is_crash_diagnostic_applicable(m_clean) is False

        # Boolean exit_code=True is ignored.
        m_bool = _base_manifest(outcome="completed", exit_code=True)  # type: ignore[arg-type]
        assert is_crash_diagnostic_applicable(m_bool) is False

        # Ghost run and explicit run_status="running" / "ghost"
        m_ghost = _base_manifest(outcome="ghost", exit_code=None)
        assert is_crash_diagnostic_applicable(m_ghost) is False
        assert is_crash_diagnostic_applicable(m_ok, run_status="running") is False
        assert is_crash_diagnostic_applicable(m_ok, run_status="ghost") is False

        # Live local PID with outcome="running" (using os.getpid())
        import pubrun.capture.liveness as liveness

        m_live: Dict[str, Any] = {
            "status": {"outcome": "running"},
            "process": {"pid": os.getpid()},
            "host": {"hostname": liveness.get_hostname()},
            "timing": {"started_at_utc": time.time()},
        }
        assert is_crash_diagnostic_applicable(m_live) is False

        # Live local lock-only run (using os.getpid())
        lock_live = {
            "pid": os.getpid(),
            "hostname": liveness.get_hostname(),
            "started_at_utc": time.time(),
        }
        assert is_crash_diagnostic_applicable(None, lock_data=lock_live) is False

        # Unverified remote host with outcome="running" or missing PID
        m_remote: Dict[str, Any] = {
            "status": {"outcome": "running"},
            "process": {"pid": 12345},
            "host": {"hostname": "some-other-cluster-host.invalid"},
            "timing": {"started_at_utc": time.time()},
        }
        assert is_crash_diagnostic_applicable(m_remote) is False

        m_nopid: Dict[str, Any] = {
            "status": {"outcome": "running"},
            "process": {"pid": None},
            "host": {"hostname": liveness.get_hostname()},
        }
        assert is_crash_diagnostic_applicable(m_nopid) is False


class TestPrintReportCrashBanner:
    """Tests for compact crash banner integration inside print_report."""

    @pytest.mark.parametrize("depth", ["basic", "standard", "deep"])
    def test_banner_present_on_failed_run_before_basic_info(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, depth: str
    ) -> None:
        monkeypatch.setenv("NO_COLOR", "1")
        manifest = _base_manifest(
            run_id="fail42",
            outcome="failed",
            exit_code=1,
            exit_exception="RuntimeError: CUDA out of memory",
        )
        run_dir = _write_run(
            tmp_path,
            manifest,
            events=[{"type": "phase_start", "name": "train_step"}],
            name="pubrun-fail42",
        )
        buf = io.StringIO()
        print_report(str(run_dir / "manifest.json"), depth=depth, out=buf)
        rendered = buf.getvalue()

        assert "[CRASH ]" in rendered
        assert "[HIGH]" in rendered
        assert "GPU Out of Memory" in rendered
        assert "Active phase: train_step" in rendered
        assert "pubrun inspect fail42 -v" in rendered
        assert rendered.index("[CRASH ]") < rendered.index("--- Basic Information ---")
        assert "\x1b[" not in rendered

    def test_banner_present_on_dead_pid_running_manifest_and_utf8_ascii_streams(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import pubrun.capture.liveness as liveness

        monkeypatch.setattr(liveness, "get_hostname", lambda: "node01")
        monkeypatch.setattr(liveness, "is_same_process", lambda *a, **kw: False)
        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.setenv("FORCE_COLOR", "1")

        manifest = _base_manifest(
            run_id="dead99",
            outcome="running",
            exit_code=None,
            extra={
                "process": {"pid": 999999},
                "host": {"hostname": "node01"},
                "hardware": {"memory_total_bytes": 8 * 1024**3},
                "resources": {"peak_rss_bytes": int(7.5 * 1024**3)},
            },
        )
        run_dir = _write_run(tmp_path, manifest, name="pubrun-dead99")

        # ASCII stream with FORCE_COLOR=1
        ascii_raw = io.BytesIO()
        ascii_out = io.TextIOWrapper(ascii_raw, encoding="ascii")
        print_report(str(run_dir / "manifest.json"), depth="basic", out=ascii_out)
        ascii_out.flush()
        ascii_text = ascii_raw.getvalue().decode("ascii")
        assert "[CRASH ]" in ascii_text
        assert "Host Out of Memory" in ascii_text
        assert "\x1b[2m" not in ascii_text

        # UTF-8 stream with FORCE_COLOR=1
        utf8_raw = io.BytesIO()
        utf8_out = io.TextIOWrapper(utf8_raw, encoding="utf-8")
        print_report(str(run_dir / "manifest.json"), depth="basic", out=utf8_out)
        utf8_out.flush()
        utf8_text = utf8_raw.getvalue().decode("utf-8")
        assert "[CRASH ]" in utf8_text
        assert "Host Out of Memory" in utf8_text
        assert "\x1b[2m" not in utf8_text

    def test_banner_absent_on_completed_runs_and_section_extracts(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("NO_COLOR", "1")

        # Healthy completed run -> zero crash banner lines.
        m_ok = _base_manifest(run_id="ok01", outcome="completed", exit_code=0)
        ok_dir = _write_run(tmp_path, m_ok, name="pubrun-ok01")
        ok_buf = io.StringIO()
        print_report(str(ok_dir / "manifest.json"), depth="standard", out=ok_buf)
        assert "[CRASH ]" not in ok_buf.getvalue()

        # Failed run with section="logs"|"env"|"packages" -> zero crash banner lines.
        m_fail = _base_manifest(
            run_id="failsec",
            outcome="failed",
            exit_code=1,
            exit_exception="RuntimeError: CUDA out of memory",
            extra={
                "environment": {
                    "variables": [
                        {"name": "FOO", "value": {"representation": "plain", "value": "bar"}}
                    ]
                },
                "packages": {"records": [{"name": "numpy", "version": "1.26.0"}]},
            },
        )
        fail_dir = _write_run(
            tmp_path, m_fail, stdout_text="hello\n", stderr_text="CUDA out of memory\n", name="pubrun-failsec"
        )
        for sec in ("logs", "env", "packages"):
            sec_buf = io.StringIO()
            print_report(str(fail_dir / "manifest.json"), section=sec, out=sec_buf)
            assert "[CRASH ]" not in sec_buf.getvalue()

    def test_formatters_honor_no_color_and_color_mode_override_without_dim(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        manifest = _base_manifest(exit_code=1, exit_exception="MemoryError: OOM")
        diag = diagnose_run(_write_run(tmp_path, manifest, name="pubrun-clr"), manifest)

        monkeypatch.setenv("NO_COLOR", "1")
        _out.set_color_mode(None)
        try:
            for fn in (
                lambda: format_crash_banner(diag, run_ref="clr1", use_color=True),
                lambda: format_crash_diagnosis_terse(diag, use_color=True),
                lambda: format_crash_diagnosis_detail(diag, use_color=True),
            ):
                txt = fn()
                assert "\x1b[" not in txt
                assert "[CRASH ]" in txt
                assert "[HIGH]" in txt

            # get_color_mode() == "always" overrides NO_COLOR, still emitting zero DIM (\x1b[2m).
            _out.set_color_mode("always")
            for fn in (
                lambda: format_crash_banner(diag, run_ref="clr1", use_color=True),
                lambda: format_crash_diagnosis_terse(diag, use_color=True),
                lambda: format_crash_diagnosis_detail(diag, use_color=True),
            ):
                txt = fn()
                assert "\x1b[" in txt
                assert "\x1b[2m" not in txt
        finally:
            _out.set_color_mode(None)

    def test_exec_wrapper_alive_via_wrapper_pid_not_applicable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import pubrun.capture.liveness as liveness

        monkeypatch.setattr(liveness, "get_hostname", lambda: "node01")
        monkeypatch.setattr(
            liveness,
            "is_same_process",
            lambda pid, *a, **kw: pid == 8887,
        )

        lock_data = {
            "pid": 8888,
            "wrapper_pid": 8887,
            "exec_wrapper": True,
            "hostname": "node01",
            "started_at_utc": time.time() - 5.0,
            "script": "run_model.sh",
        }
        assert is_crash_diagnostic_applicable(None, lock_data=lock_data) is False

        running_exec_manifest = _base_manifest(
            outcome="running",
            exit_code=None,
            extra={
                "process": {"pid": 8888},
                "host": {"hostname": "node01"},
                "invocation": {
                    "entrypoint_type": "exec",
                    "argv": ["run_model.sh"],
                    "script": {},
                    "executable": {"basename": "run_model.sh"},
                },
            },
        )
        assert (
            is_crash_diagnostic_applicable(running_exec_manifest, lock_data=lock_data)
            is False
        )


class TestNegativeTopLevelExitCodeBug27:
    """Regression tests for BUG-27: negative top-level exit codes are not signals."""

    @pytest.mark.parametrize("code", [-1, -11, -15, -24])
    def test_negative_top_level_exit_codes_not_diagnosed_as_signals(
        self, tmp_path: Path, code: int
    ) -> None:
        manifest = _base_manifest(outcome="failed", exit_code=code)
        diag = diagnose_run(
            _write_run(tmp_path, manifest, name=f"pubrun-neg-{abs(code)}"),
            manifest,
        )
        _assert_rfc8259_json_safe(diag)
        assert diag["top_cause"]["rule_id"] not in {"signal_abort", "timeout"}
        for cand in diag["candidates"]:
            for ev in cand["evidence"]:
                assert ev["signal"].lower() not in {
                    "sighup",
                    "sigsegv",
                    "sigterm",
                    "sigxcpu",
                }

    def test_negative_9_with_high_rss_does_not_trigger_host_oom_or_sigkill(
        self, tmp_path: Path
    ) -> None:
        extra = {
            "hardware": {"memory_total_bytes": 16 * 1024**3},
            "resources": {"peak_rss_bytes": int(14.5 * 1024**3)},
        }
        # Control: positive 137 with the same high RSS telemetry triggers host_oom.
        m_137 = _base_manifest(outcome="failed", exit_code=137, extra=extra)
        diag_137 = diagnose_run(
            _write_run(tmp_path, m_137, name="pubrun-pos-137"), m_137
        )
        _assert_rfc8259_json_safe(diag_137)
        assert diag_137["top_cause"]["rule_id"] == "host_oom"

        # Negative -9 must not set is_abrupt_death or map to SIGKILL.
        m_neg9 = _base_manifest(outcome="failed", exit_code=-9, extra=extra)
        diag_neg9 = diagnose_run(
            _write_run(tmp_path, m_neg9, name="pubrun-neg-9"), m_neg9
        )
        _assert_rfc8259_json_safe(diag_neg9)
        assert diag_neg9["top_cause"]["rule_id"] not in {
            "signal_abort",
            "timeout",
            "host_oom",
        }
        for cand in diag_neg9["candidates"]:
            for ev in cand["evidence"]:
                assert ev["signal"].lower() != "sigkill"

    def test_positive_128_plus_n_signal_codes_still_diagnosed(
        self, tmp_path: Path
    ) -> None:
        m_term = _base_manifest(outcome="failed", exit_code=143)
        diag_term = diagnose_run(
            _write_run(tmp_path, m_term, name="pubrun-pos-143"), m_term
        )
        _assert_rfc8259_json_safe(diag_term)
        assert diag_term["top_cause"]["rule_id"] == "signal_abort"
        assert "SIGTERM" in diag_term["top_cause"]["summary"]

        m_segv = _base_manifest(outcome="failed", exit_code=139)
        diag_segv = diagnose_run(
            _write_run(tmp_path, m_segv, name="pubrun-pos-139"), m_segv
        )
        _assert_rfc8259_json_safe(diag_segv)
        assert diag_segv["top_cause"]["rule_id"] == "signal_abort"
        assert "SIGSEGV" in diag_segv["top_cause"]["summary"]
