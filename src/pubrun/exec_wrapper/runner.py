"""Execution runner engine for ``pubrun exec``.

Orchestrates preflight executable resolution, ``PUBRUN_PARENT_RUN_ID``
double-tracking protection, static metadata capture, ``--input`` and deferred
``--output`` file registration, optional deadlock-free console teeing,
TTY-safe signal forwarding, target-PID process-tree resource monitoring,
POSIX ``wait4`` ``rusage`` floor recording, and atomic manifest finalization.
"""
import codecs
from datetime import datetime, timezone
import hashlib
import logging
import math
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Sequence, TextIO
import uuid

from pubrun.capture.console import resolve_console_mode
from pubrun.capture.environment import get_environment
from pubrun.capture.file_io import (
    finalize_pending_registrations,
    register_file_provenance,
)
from pubrun.capture.filesystem import get_filesystem
from pubrun.capture.git import get_git
from pubrun.capture.hardware import get_hardware
from pubrun.capture.host import get_host
from pubrun.capture.process import get_process_info
from pubrun.capture.redaction import format_safe_error_detail
from pubrun.capture.resources import ResourceWatcher
from pubrun.capture.scheduler import get_scheduler_info
from pubrun.config import _section, profile_deprecation_notice, resolve_config
from pubrun.events import EventStream
from pubrun.exec_wrapper.identity import (
    build_exec_invocation,
    inspect_executable,
    resolve_executable,
)
from pubrun.exec_wrapper.signals import ExecSignalForwarder
from pubrun.report import output as cli_output
from pubrun.roots import register_root
from pubrun.tracker import _read_linux_lock_identity, _sanitize_run_label
from pubrun.writer import ArtifactWriter, _atomic_json_write

logger = logging.getLogger("pubrun")

_NESTED_TRUTHY_VALUES = frozenset({"1", "true", "yes", "on"})
_TEE_READ_CHUNK_BYTES = 8192
_TEE_MAX_LINE_BUFFER_CHARS = 65536
_TEE_JOIN_TIMEOUT_SECONDS = 5.0
_CHILD_CLEANUP_GRACE_TIMEOUT_SECONDS = 2.0


def _sanitize_run_dir_name(raw_name: str) -> str:
    """Sanitize an executable basename for use inside a ``pubrun-*`` run directory name."""
    cleaned = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", raw_name or "exec")
    if not cleaned or not cleaned.strip("._-"):
        cleaned = "exec"
    if len(cleaned) > 80:
        digest = hashlib.sha256(
            raw_name.encode("utf-8", errors="replace")
        ).hexdigest()[:8]
        return f"{cleaned[:71]}-{digest}"
    return cleaned


def _format_utc_line_prefix() -> str:
    """Return a UTC millisecond timestamp prefix matching ``TqdmSafeTee``."""
    return f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z] "


class _PipeTeeThread(threading.Thread):
    """Drain a child byte pipe into both the parent stream and a log file without deadlocking."""

    def __init__(
        self,
        pipe: Any,
        passthrough_stream: TextIO,
        log_file: Optional[TextIO],
        *,
        timestamped: bool,
        name: str,
    ) -> None:
        super().__init__(name=name, daemon=True)
        self._pipe = pipe
        self._passthrough = passthrough_stream
        self._log_file = log_file
        self._log_lock = threading.Lock()
        self._timestamped = timestamped
        self.lines_captured: int = 0
        self.log_failed: bool = False
        self._line_buffer: str = ""
        self._pending_cr: str = ""

    def detach_log_file(self) -> None:
        """Flush best-effort and detach the log handle so closing cannot race writes."""
        with self._log_lock:
            fh = self._log_file
            try:
                if fh is not None and not self.log_failed:
                    fh.flush()
            except Exception:
                self.log_failed = True
            finally:
                self._log_file = None

    def _emit_log_line(self, line: str) -> None:
        """Write one completed line to the log file, degrading without stopping pipe drain."""
        with self._log_lock:
            if self._log_file is None or self.log_failed:
                return
            try:
                if self._timestamped:
                    self._log_file.write(_format_utc_line_prefix() + line + "\n")
                else:
                    self._log_file.write(line + "\n")
                self.lines_captured += 1
            except Exception:
                self.log_failed = True

    def _process_decoded_text(self, text: str) -> None:
        """Split decoded text into lines and write each completed line to the log file."""
        if not text:
            return
        if self._pending_cr:
            text = self._pending_cr + text
            self._pending_cr = ""
        if text.endswith("\r"):
            self._pending_cr = "\r"
            text = text[:-1]
            if not text:
                return
        normalized = text.replace("\r\n", "\n")
        if "\n" not in normalized:
            self._line_buffer += normalized
            if len(self._line_buffer) >= _TEE_MAX_LINE_BUFFER_CHARS:
                self._emit_log_line(self._line_buffer)
                self._line_buffer = ""
            return

        parts = normalized.split("\n")
        last_idx = len(parts) - 1
        for idx, segment in enumerate(parts):
            if idx < last_idx:
                self._emit_log_line(self._line_buffer + segment)
                self._line_buffer = ""
            elif segment:
                self._line_buffer = segment
                if len(self._line_buffer) >= _TEE_MAX_LINE_BUFFER_CHARS:
                    self._emit_log_line(self._line_buffer)
                    self._line_buffer = ""

    def _write_passthrough(self, chunk: bytes) -> None:
        """Forward raw bytes to the parent stdout/stderr stream best-effort."""
        try:
            buf = getattr(self._passthrough, "buffer", None)
            if buf is not None:
                buf.write(chunk)
                buf.flush()
            else:
                self._passthrough.write(chunk.decode("utf-8", errors="replace"))
                self._passthrough.flush()
        except (BrokenPipeError, OSError, ValueError):
            pass

    def _read_chunk(self) -> bytes:
        """Read one available chunk without blocking to fill the full buffer."""
        read1 = getattr(self._pipe, "read1", None)
        if callable(read1):
            data = read1(_TEE_READ_CHUNK_BYTES)
            return data if isinstance(data, bytes) else b""
        try:
            fd = self._pipe.fileno()
            if isinstance(fd, int) and not isinstance(fd, bool):
                return os.read(fd, _TEE_READ_CHUNK_BYTES)
        except Exception:
            pass
        data = self._pipe.read(_TEE_READ_CHUNK_BYTES)
        return data if isinstance(data, bytes) else b""

    def run(self) -> None:
        decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        try:
            while True:
                try:
                    chunk = self._read_chunk()
                except (OSError, ValueError):
                    break
                if not chunk:
                    break
                self._write_passthrough(chunk)
                decoded = decoder.decode(chunk, final=False)
                if decoded:
                    self._process_decoded_text(decoded)

            tail = decoder.decode(b"", final=True)
            if tail:
                self._process_decoded_text(tail)
            if self._pending_cr:
                self._line_buffer += self._pending_cr
                self._pending_cr = ""
            if self._line_buffer:
                self._emit_log_line(self._line_buffer)
                self._line_buffer = ""
            with self._log_lock:
                if self._log_file is not None and not self.log_failed:
                    try:
                        self._log_file.flush()
                    except Exception:
                        self.log_failed = True
        finally:
            try:
                self._pipe.close()
            except Exception:
                pass


class _ExecRunRecord:
    """Lightweight run record compatible with ``ArtifactWriter``, ``ResourceWatcher``, and ``file_io``.

    Keeps ``self.pid = os.getpid()`` (the wrapper process PID) so
    ``ArtifactWriter.write_artifacts()`` satisfies its fork guard, while storing
    the wrapped child's PID separately in ``self.child_pid`` for
    ``manifest["process"]["pid"]`` and ``.pubrun.lock``.
    """

    LOCK_FILENAME = ".pubrun.lock"

    def __init__(
        self,
        *,
        run_id: str,
        run_dir: Path,
        output_base_dir: Path,
        config: Dict[str, Any],
        started_at_utc: float,
        start_mono: float,
        group_id: Optional[str],
        run_label: Optional[str],
        parent_run_id: Optional[str],
        effective_console_mode: str,
        config_notices: List[Dict[str, Any]],
    ) -> None:
        self.run_id: str = run_id
        self.pid: int = os.getpid()
        self.child_pid: Optional[int] = None
        self.run_dir: Path = run_dir
        self.output_base_dir: Path = output_base_dir
        self.config: Dict[str, Any] = config
        self.config_notices: List[Dict[str, Any]] = config_notices

        self.started_at_utc: float = started_at_utc
        self._start_mono: float = start_mono
        self.workload_started_at_utc: Optional[float] = None
        self._workload_start_mono: Optional[float] = None
        self.ended_at_utc: Optional[float] = None
        self._workload_end_mono: Optional[float] = None
        self.finalized_at_utc: Optional[float] = None
        self._finalize_end_mono: Optional[float] = None
        self._cpu_time_seconds: Optional[float] = None
        self._manifest_timing_frozen: bool = False
        self._frozen_timing_dict: Optional[Dict[str, Any]] = None

        self.group_id: Optional[str] = group_id
        self.run_label: Optional[str] = run_label
        self.parent_run_id: Optional[str] = parent_run_id
        self.effective_console_mode: str = effective_console_mode

        self._finalized: bool = False
        self.writer_overhead_seconds: float = 0.0
        self._outcome: str = "running"
        self._exit_code: Optional[int] = None
        self._terminating_signal: Optional[int] = None

        self.data_files: Dict[str, Any] = {"inputs": [], "outputs": [], "mixed": []}
        self._data_files_lock: threading.Lock = threading.Lock()
        self._file_io_budget: Optional[Any] = None
        self._pending_file_registrations: List[Any] = []
        self._pending_file_index: Dict[Any, Any] = {}
        self.event_stream: Optional[EventStream] = None
        self.resource_watcher: Optional[ResourceWatcher] = None

        self._capture_errors: List[Dict[str, Any]] = []
        self._failed_sections: set = set()

        self.invocation_data: Dict[str, Any] = {
            "argv": [],
            "capture_state": {"status": "suppressed"},
        }
        self.git_data: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        self.scheduler_data: Optional[Dict[str, Any]] = None
        self.environment_data: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        self.host_data: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        self.hardware_data: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        self.process_data: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        self.filesystem_data: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        self.python_data: Dict[str, Any] = {
            "capture_state": {
                "status": "suppressed",
                "detail": "non-Python exec wrapper",
            }
        }
        self.packages_data: Dict[str, Any] = {
            "capture_state": {
                "status": "suppressed",
                "detail": "non-Python exec wrapper",
            }
        }
        self.console_data: Dict[str, Any] = {
            "capture_mode": "off",
            "capture_state": {"status": "suppressed"},
        }
        self.resources_data: Optional[Dict[str, Any]] = None
        self.signals_data: Dict[str, Any] = {
            "signals_received": [],
            "exit_code": None,
            "exit_exception": None,
            "capture_state": {"status": "complete"},
        }

    def record_capture_error(self, section: str, stage: str, exc: BaseException) -> str:
        """Record a bounded redacted capture error without failing the wrapped command."""
        detail = format_safe_error_detail(exc, self.config)
        self._failed_sections.add(section)
        if len(self._capture_errors) < 50:
            self._capture_errors.append(
                {
                    "kind": "capture-error",
                    "type": type(exc).__name__,
                    "message": detail,
                    "traceback": None,
                    "section": section,
                    "stage": stage,
                }
            )
        return detail

    def _finalize_state(self) -> None:
        """Mark the record finalized for ``ArtifactWriter.write_artifacts()``."""
        self._finalized = True

    def _mark_finalization_end(self) -> None:
        """Record finalization timestamp anchor ``t3`` right before freezing timing."""
        if self._workload_end_mono is not None and not self._manifest_timing_frozen:
            self._finalize_end_mono = time.perf_counter()
            self.finalized_at_utc = time.time()

    def _remove_lock_file(self) -> None:
        """Remove ``.pubrun.lock`` best-effort from the wrapper process."""
        if os.getpid() != self.pid:
            return
        try:
            lock_path = self.run_dir / self.LOCK_FILENAME
            if lock_path.exists():
                lock_path.unlink()
        except OSError:
            pass

    def _build_timing_dict(self) -> Dict[str, Any]:
        """Build a schema-valid ``timing`` section from monotonic deltas and UTC anchors."""
        startup_overhead: Optional[float] = None
        if self._workload_start_mono is not None:
            startup_overhead = max(0.0, self._workload_start_mono - self._start_mono)

        workload_seconds: Optional[float] = None
        if self._workload_start_mono is not None and self._workload_end_mono is not None:
            workload_seconds = max(0.0, self._workload_end_mono - self._workload_start_mono)

        finalization_overhead: Optional[float] = None
        if self._workload_end_mono is not None and self._finalize_end_mono is not None:
            finalization_overhead = max(0.0, self._finalize_end_mono - self._workload_end_mono)

        session_seconds: Optional[float] = None
        if self._finalize_end_mono is not None:
            session_seconds = max(0.0, self._finalize_end_mono - self._start_mono)

        if (
            self._finalized
            and self._workload_start_mono is not None
            and self._workload_end_mono is not None
            and self._finalize_end_mono is not None
        ):
            capture_state: Dict[str, Any] = {"status": "complete"}
            elapsed_seconds: Optional[float] = workload_seconds
        else:
            capture_state = {"status": "partial"}
            elapsed_seconds = None

        return {
            "started_at_utc": self.started_at_utc,
            "workload_started_at_utc": self.workload_started_at_utc,
            "ended_at_utc": self.ended_at_utc,
            "finalized_at_utc": self.finalized_at_utc,
            "elapsed_seconds": elapsed_seconds,
            "workload_seconds": workload_seconds,
            "startup_overhead_seconds": startup_overhead,
            "finalization_overhead_seconds": finalization_overhead,
            "session_seconds": session_seconds,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
            "cpu_time_seconds": self._cpu_time_seconds,
            "capture_state": capture_state,
        }

    def to_manifest_dict(self) -> Dict[str, Any]:
        """Serialize the complete schema-valid ``manifest.json`` dictionary."""
        if self._finalized:
            if self._frozen_timing_dict is None:
                self._frozen_timing_dict = self._build_timing_dict()
                self._manifest_timing_frozen = True
            timing_dict = dict(self._frozen_timing_dict)
            if isinstance(timing_dict.get("capture_state"), dict):
                timing_dict["capture_state"] = dict(timing_dict["capture_state"])
        else:
            timing_dict = self._build_timing_dict()

        try:
            from pubrun import __commit__ as pkg_commit, __version__ as pkg_version
        except ImportError:
            pkg_version = "0.0.0+unknown"
            pkg_commit = None

        with self._data_files_lock:
            data_files_snapshot: Dict[str, Any] = {
                "inputs": list(self.data_files.get("inputs", [])),
                "outputs": list(self.data_files.get("outputs", [])),
                "mixed": list(self.data_files.get("mixed", [])),
            }
            truncated = self.data_files.get("records_truncated", 0)
        if isinstance(truncated, int) and not isinstance(truncated, bool) and truncated > 0:
            data_files_snapshot["records_truncated"] = int(truncated)
        if self._file_io_budget is not None:
            try:
                data_files_snapshot["hashing_summary"] = (
                    self._file_io_budget.to_summary_dict()
                )
            except Exception:
                pass

        if self.resources_data is not None:
            resources_section = self.resources_data
        elif self.resource_watcher is not None:
            try:
                resources_section = self.resource_watcher.to_manifest_dict()
            except Exception as exc:
                detail = self.record_capture_error("resources", "runtime", exc)
                resources_section = {"capture_state": {"status": "failed", "detail": detail}}
        else:
            resources_section = {"capture_state": {"status": "suppressed"}}

        all_failed = set(self._failed_sections)
        for sec_name, sec_val in (
            ("invocation", self.invocation_data),
            ("console", self.console_data),
            ("process", self.process_data),
            ("python", self.python_data),
            ("packages", self.packages_data),
            ("environment", self.environment_data),
            ("git", self.git_data),
            ("hardware", self.hardware_data),
            ("host", self.host_data),
            ("filesystem", self.filesystem_data),
            ("resources", resources_section),
            ("signals", self.signals_data),
        ):
            if isinstance(sec_val, dict):
                cs = sec_val.get("capture_state")
                if isinstance(cs, dict) and cs.get("status") == "failed":
                    all_failed.add(sec_name)

        if all_failed:
            overall_capture_state: Dict[str, Any] = {
                "status": "partial",
                "detail": f"capture degraded in: {', '.join(sorted(all_failed))}",
            }
        else:
            overall_capture_state = {"status": "complete"}

        run_section: Dict[str, Any] = {
            "run_id": self.run_id,
            "library_version": pkg_version,
            "library_commit": pkg_commit,
            "capture_state": {"status": "complete"},
        }
        if self.parent_run_id:
            run_section["parent_run_id"] = self.parent_run_id
        if self.group_id:
            run_section["group_id"] = self.group_id
        if self.run_label:
            run_section["run_label"] = self.run_label

        core_cfg = _section(self.config, "core")
        manifest: Dict[str, Any] = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "meta_ref": core_cfg.get("meta_ref", None),
            "run": run_section,
            "timing": timing_dict,
            "invocation": self.invocation_data,
            "console": self.console_data,
            "subprocesses": [],
            "process": self.process_data,
            "python": self.python_data,
            "packages": self.packages_data,
            "environment": self.environment_data,
            "git": self.git_data,
            "errors": {
                "records": [dict(rec) for rec in self._capture_errors],
                "capture_state": {"status": "complete"},
            },
            "config": {
                "resolved_config_path": "config.resolved.json",
                "sources_path": None,
                "source_files": [],
                "notices": list(self.config_notices),
                "capture_state": {"status": "complete"},
            },
            "hardware": self.hardware_data,
            "host": self.host_data,
            "filesystem": self.filesystem_data,
            "resources": resources_section,
            "capture": {
                "output_base_dir": str(self.output_base_dir),
                "run_dir": str(self.run_dir),
                "event_stream_enabled": self.event_stream is not None,
                "console_capture_mode": self.effective_console_mode,
                "subprocesses_enabled": False,
                "file_provenance_available": True,
                "capture_state": overall_capture_state,
            },
            "signals": self.signals_data,
            "data_files": data_files_snapshot,
            "status": {
                "outcome": self._outcome,
                "exit_code": self._exit_code,
                "signal": self._terminating_signal,
                "capture_state": {"status": "complete"},
            },
        }
        if isinstance(self.scheduler_data, dict):
            manifest["scheduler"] = self.scheduler_data
        return manifest


def _passthrough_exec(command_args: Sequence[str]) -> int:
    """Execute ``command_args`` directly through ``ExecSignalForwarder`` without creating a run."""
    forwarder = ExecSignalForwarder()
    forwarder.install()
    try:
        try:
            proc = forwarder.spawn(command_args)
        except PermissionError as exc:
            cli_output.error(f"permission denied executing {command_args[0]}: {exc}")
            return 126
        except FileNotFoundError as exc:
            cli_output.error(f"executable not found: {command_args[0]} ({exc})")
            return 127
        except OSError as exc:
            cli_output.error(f"failed to execute {command_args[0]}: {exc}")
            return 126
        wait_res = forwarder.wait_child(proc)
        return wait_res.exit_code
    finally:
        forwarder.restore()


def _safe_capture(
    run_rec: _ExecRunRecord,
    section: str,
    fn: Any,
    *args: Any,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Call a static capture engine, isolating failures to a schema-valid failed section."""
    try:
        result = fn(*args, **kwargs)
        if isinstance(result, dict):
            return result
        return {"capture_state": {"status": "failed", "detail": "invalid section payload"}}
    except Exception as exc:
        detail = run_rec.record_capture_error(section, "startup", exc)
        return {"capture_state": {"status": "failed", "detail": detail}}


def _write_exec_lock_file(
    run_rec: _ExecRunRecord,
    executable_info: Dict[str, Any],
    sanitized_exe: str,
) -> None:
    """Write ``.pubrun.lock`` atomically with every field expected by ``RunInfo._load_from_lock``."""
    try:
        redacted_argv = list(run_rec.invocation_data.get("argv", []))
        cwd_str = ""
        wd = run_rec.invocation_data.get("working_directory")
        if isinstance(wd, dict) and isinstance(wd.get("path"), str):
            cwd_str = wd["path"]
        git_commit = (
            run_rec.git_data.get("commit")
            if isinstance(run_rec.git_data, dict)
            else None
        )
        script_name = executable_info.get("basename") or sanitized_exe

        lock_data: Dict[str, Any] = {
            "pid": run_rec.child_pid,
            "wrapper_pid": run_rec.pid,
            "started_at_utc": run_rec.started_at_utc,
            "script": script_name,
            "run_id": run_rec.run_id,
            "hostname": platform.node(),
            "git_commit": git_commit,
            "cwd": cwd_str,
            "argv": redacted_argv[1:] if len(redacted_argv) > 1 else [],
            "sys_argv": redacted_argv,
            "exec_wrapper": True,
        }
        if isinstance(run_rec.scheduler_data, dict):
            sched_subset: Dict[str, Any] = {}
            for skey in ("kind", "job_id", "array_job_id", "array_task_id", "job_name"):
                sval = run_rec.scheduler_data.get(skey)
                if isinstance(sval, str) and sval:
                    sched_subset[skey] = sval
            if sched_subset:
                lock_data["scheduler"] = sched_subset
        if run_rec.group_id:
            lock_data["group_id"] = run_rec.group_id
        if run_rec.run_label:
            lock_data["run_label"] = run_rec.run_label
        if run_rec.parent_run_id:
            lock_data["parent_run_id"] = run_rec.parent_run_id

        linux_identity = _read_linux_lock_identity()
        if linux_identity:
            lock_data.update(linux_identity)

        _atomic_json_write(
            run_rec.run_dir / _ExecRunRecord.LOCK_FILENAME,
            lock_data,
            durability="atomic",
        )
    except Exception:
        pass


def _parse_positive_float(raw: Any, default: float) -> float:
    """Parse a finite positive float configuration value with safe fallback."""
    if raw is None or isinstance(raw, bool):
        return default
    if isinstance(raw, (int, float)) and math.isfinite(raw) and raw > 0:
        return float(raw)
    return default


def _parse_positive_int(raw: Any, default: int) -> int:
    """Parse a positive integer configuration value with safe fallback."""
    if raw is None or isinstance(raw, bool):
        return default
    if isinstance(raw, int) and raw > 0:
        return raw
    return default


def _terminate_and_reap_unawaited_child(
    proc: Any,
    forwarder: ExecSignalForwarder,
    *,
    grace_timeout: float = _CHILD_CLEANUP_GRACE_TIMEOUT_SECONDS,
) -> None:
    """Terminate and reap a spawned child when an exception aborts before wait_child()."""
    if getattr(proc, "returncode", None) is not None:
        return

    raw_pid = getattr(proc, "pid", None)
    pgid: Optional[int] = (
        raw_pid
        if isinstance(raw_pid, int) and not isinstance(raw_pid, bool) and raw_pid > 0
        else None
    )
    use_pg = (
        sys.platform != "win32"
        and bool(getattr(forwarder, "use_new_session", False))
        and hasattr(os, "killpg")
        and pgid is not None
    )
    sigterm = getattr(signal, "SIGTERM", None)
    sigkill = getattr(signal, "SIGKILL", None)

    sent_term = False
    if sys.platform != "win32" and use_pg and pgid is not None and sigterm is not None:
        try:
            os.killpg(pgid, sigterm)
            sent_term = True
        except OSError:
            sent_term = False
    if not sent_term:
        try:
            proc.terminate()
        except Exception:
            pass

    exited = False
    try:
        proc.wait(timeout=grace_timeout)
        exited = True
    except subprocess.TimeoutExpired:
        exited = False
    except TypeError:
        try:
            proc.wait()
            exited = True
        except Exception:
            exited = False
    except Exception:
        exited = getattr(proc, "returncode", None) is not None

    if exited or getattr(proc, "returncode", None) is not None:
        return

    sent_kill = False
    if sys.platform != "win32" and use_pg and pgid is not None and sigkill is not None:
        try:
            os.killpg(pgid, sigkill)
            sent_kill = True
        except OSError:
            sent_kill = False
    if not sent_kill:
        try:
            proc.kill()
        except Exception:
            pass

    try:
        proc.wait(timeout=grace_timeout)
    except TypeError:
        try:
            proc.wait()
        except Exception:
            pass
    except Exception:
        pass


def run_exec(
    command_args: Sequence[str],
    *,
    inputs: Sequence[str] = (),
    outputs: Sequence[str] = (),
    output_dir: Optional[str] = None,
    group: Optional[str] = None,
    label: Optional[str] = None,
    console_mode: Optional[str] = None,
    resource_scope: str = "tree",
    sample_interval: Optional[float] = None,
    file_level: Optional[str] = None,
    nested: bool = False,
    probe_version: bool = True,
    quiet: bool = False,
) -> int:
    """Run an arbitrary executable under ``pubrun`` provenance tracking and return its exit code.

    Validates executable resolvability before creating any run directory, enforces
    the ``PUBRUN_PARENT_RUN_ID`` double-tracking guard, degrades to Ghost Mode on
    unwritable output directories, monitors the target process tree with
    ``ResourceWatcher``, forwards signals with TTY-safe session semantics, and
    writes a schema-valid ``manifest.json``.
    """
    started_at_utc = time.time()
    start_mono = time.perf_counter()

    cmd_list = [str(a) for a in command_args]
    if not cmd_list:
        cli_output.error("No command specified for pubrun exec.")
        return 127

    resolved_path, err_code, err_msg = resolve_executable(cmd_list[0])
    if err_code is not None or resolved_path is None:
        cli_output.error(err_msg or f"Cannot execute command: {cmd_list[0]}")
        return err_code if err_code is not None else 127

    parent_run_id = os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip() or None
    allow_nested_env = (
        os.environ.get("PUBRUN_ALLOW_NESTED", "").strip().lower()
        in _NESTED_TRUTHY_VALUES
    )
    if parent_run_id is not None and not nested and not allow_nested_env:
        if not quiet:
            cli_output.warn(
                f"PUBRUN_PARENT_RUN_ID={parent_run_id} is active; running command "
                "without creating a duplicate run (pass --nested or set "
                "PUBRUN_ALLOW_NESTED=1 to record a linked child run)."
            )
        return _passthrough_exec(cmd_list)

    # Build explicit config overrides while respecting config file values when
    # optional arguments are omitted.
    overrides: Dict[str, Any] = {}
    core_ov: Dict[str, Any] = {}
    if output_dir is not None:
        core_ov["output_dir"] = output_dir
    if group is not None:
        core_ov["group"] = group
    if label is not None:
        core_ov["label"] = label
    if core_ov:
        overrides["core"] = core_ov

    if console_mode is not None:
        overrides["console"] = {"capture_mode": console_mode}

    capture_ov: Dict[str, Any] = {}
    res_ov: Dict[str, Any] = {"scope": resource_scope or "tree"}
    if sample_interval is not None:
        res_ov["sample_interval_seconds"] = sample_interval
    capture_ov["resources"] = res_ov

    if file_level is not None:
        capture_ov["file_io"] = {"level": file_level}

    if not probe_version:
        capture_ov["exec"] = {"probe_version": False}

    overrides["capture"] = capture_ov

    config = resolve_config(overrides)

    config_notices: List[Dict[str, Any]] = []
    try:
        profile_notice = profile_deprecation_notice(config)
        if profile_notice:
            config_notices.append(profile_notice)
    except Exception:
        pass

    executable_info = inspect_executable(
        cmd_list, config, probe_version=probe_version
    )
    invocation_data = build_exec_invocation(cmd_list, executable_info, config)

    raw_exe_name = (
        executable_info.get("basename")
        or Path(resolved_path).name
        or "exec"
    )
    sanitized_exe = _sanitize_run_dir_name(str(raw_exe_name))
    run_id = uuid.uuid4().hex[:8]
    wrapper_pid = os.getpid()
    timestamp_str = datetime.fromtimestamp(
        started_at_utc, tz=timezone.utc
    ).strftime("%Y%m%dT%H%M%SZ")

    core_cfg = _section(config, "core")
    base_dir_str = core_cfg.get("output_dir", "")
    try:
        base_dir = Path(base_dir_str) if base_dir_str else Path.cwd() / "runs"
        run_dir = base_dir / f"pubrun-{sanitized_exe}-{timestamp_str}-{wrapper_pid}-{run_id}"
        run_dir.parent.mkdir(parents=True, exist_ok=True)
        run_dir.mkdir(mode=0o700, exist_ok=True)
        if sys.platform != "win32":
            try:
                os.chmod(run_dir, 0o700)
            except OSError:
                pass
        # Probe writability before spawning so a read-only output directory
        # degrades cleanly into Ghost Mode before launching the child.
        probe_path = run_dir / f".pubrun.probe.{wrapper_pid}.{run_id}"
        with open(probe_path, "wb"):
            pass
        probe_path.unlink()
    except (OSError, TypeError, ValueError) as exc:
        safe_detail = format_safe_error_detail(exc, config)
        cli_output.warn(
            f"Unable to create writable run directory ({safe_detail}). "
            "Running in Ghost Mode without recording artifacts."
        )
        return _passthrough_exec(cmd_list)

    raw_group = core_cfg.get("group")
    group_id = (
        raw_group.strip()
        if isinstance(raw_group, str) and raw_group.strip()
        else None
    )
    run_label = _sanitize_run_label(core_cfg.get("label"))
    effective_console_mode = resolve_console_mode(config)

    run_rec = _ExecRunRecord(
        run_id=run_id,
        run_dir=run_dir,
        output_base_dir=base_dir,
        config=config,
        started_at_utc=started_at_utc,
        start_mono=start_mono,
        group_id=group_id,
        run_label=run_label,
        parent_run_id=parent_run_id,
        effective_console_mode=effective_console_mode,
        config_notices=config_notices,
    )
    run_rec.invocation_data = invocation_data

    # Capture static metadata reusing existing isolated capture engines.
    run_rec.git_data = _safe_capture(run_rec, "git", get_git, config)
    try:
        run_rec.scheduler_data = get_scheduler_info(config)
    except Exception as exc:
        run_rec.record_capture_error("scheduler", "startup", exc)
        run_rec.scheduler_data = None
    run_rec.environment_data = _safe_capture(
        run_rec, "environment", get_environment, config
    )
    run_rec.host_data = _safe_capture(run_rec, "host", get_host, config)
    run_rec.hardware_data = _safe_capture(run_rec, "hardware", get_hardware, config)
    run_rec.process_data = _safe_capture(run_rec, "process", get_process_info, config)
    run_rec.filesystem_data = _safe_capture(
        run_rec,
        "filesystem",
        get_filesystem,
        config,
        {
            "run_dir": str(run_dir),
            "output_dir": str(base_dir),
            "tmpdir": tempfile.gettempdir(),
        },
    )

    capture_console = effective_console_mode in ("basic", "standard", "deep")
    line_timestamps = effective_console_mode in ("standard", "deep")
    stdout_log_fh: Optional[TextIO] = None
    stderr_log_fh: Optional[TextIO] = None
    stdout_tee_thread: Optional[_PipeTeeThread] = None
    stderr_tee_thread: Optional[_PipeTeeThread] = None

    writer = ArtifactWriter(run_rec)
    forwarder = ExecSignalForwarder()
    watcher: Optional[ResourceWatcher] = None
    proc: Optional[Any] = None
    wait_res: Optional[Any] = None
    spawn_failed: bool = False
    stdout_lingering: bool = False
    stderr_lingering: bool = False

    try:
        events_cfg = _section(config, "events")
        if events_cfg.get("enabled", True):
            try:
                run_rec.event_stream = EventStream(run_dir, config)
            except Exception as exc:
                run_rec.record_capture_error("events", "startup", exc)
                run_rec.event_stream = None

        # Register explicit --input and deferred --output paths before spawning.
        for in_path in inputs:
            try:
                register_file_provenance(
                    run_rec,
                    in_path,
                    role="input",
                    level=file_level,
                    registration_source="register_input",
                )
            except Exception as exc:
                run_rec.record_capture_error("data_files", "startup", exc)

        for out_path in outputs:
            try:
                register_file_provenance(
                    run_rec,
                    out_path,
                    role="output",
                    defer=True,
                    level=file_level,
                    registration_source="register_output",
                )
            except Exception as exc:
                run_rec.record_capture_error("data_files", "startup", exc)

        # Prepare optional console tee logs.
        if capture_console:
            try:
                stdout_log_fh = open(
                    run_dir / "stdout.log",
                    "w",
                    encoding="utf-8",
                    errors="backslashreplace",
                )
                stderr_log_fh = open(
                    run_dir / "stderr.log",
                    "w",
                    encoding="utf-8",
                    errors="backslashreplace",
                )
                run_rec.console_data = {
                    "capture_mode": effective_console_mode,
                    "stdout": {
                        "captured": True,
                        "path": "stdout.log",
                        "encoding": "utf-8",
                        "line_timestamps": line_timestamps,
                        "lines_captured": 0,
                    },
                    "stderr": {
                        "captured": True,
                        "path": "stderr.log",
                        "encoding": "utf-8",
                        "line_timestamps": line_timestamps,
                        "lines_captured": 0,
                    },
                    "combined": {"captured": False, "path": None, "lines_captured": None},
                    "capture_state": {"status": "complete"},
                }
            except OSError as exc:
                detail = run_rec.record_capture_error("console", "startup", exc)
                for fh in (stdout_log_fh, stderr_log_fh):
                    if fh is not None:
                        try:
                            fh.close()
                        except Exception:
                            pass
                stdout_log_fh = None
                stderr_log_fh = None
                capture_console = False
                run_rec.console_data = {
                    "capture_mode": effective_console_mode,
                    "stdout": {"captured": False, "path": None, "lines_captured": None},
                    "stderr": {"captured": False, "path": None, "lines_captured": None},
                    "combined": {"captured": False, "path": None, "lines_captured": None},
                    "capture_state": {"status": "failed", "detail": detail},
                }
        else:
            run_rec.console_data = {
                "capture_mode": "off",
                "capture_state": {"status": "suppressed"},
            }

        # Propagate PUBRUN_PARENT_RUN_ID to child without mutating wrapper os.environ.
        child_env = dict(os.environ)
        child_env["PUBRUN_PARENT_RUN_ID"] = run_rec.run_id

        forwarder.install()

        run_rec._workload_start_mono = time.perf_counter()
        run_rec.workload_started_at_utc = time.time()

        try:
            proc = forwarder.spawn(
                cmd_list,
                env=child_env,
                stdin=None,
                stdout=subprocess.PIPE if capture_console else None,
                stderr=subprocess.PIPE if capture_console else None,
            )
        except PermissionError as exc:
            spawn_failed = True
            cli_output.error(f"permission denied executing {cmd_list[0]}: {exc}")
            return 126
        except FileNotFoundError as exc:
            spawn_failed = True
            cli_output.error(f"executable not found: {cmd_list[0]} ({exc})")
            return 127
        except OSError as exc:
            spawn_failed = True
            cli_output.error(f"failed to execute {cmd_list[0]}: {exc}")
            return 126

        run_rec.child_pid = int(proc.pid)
        proc_cs = run_rec.process_data.get("capture_state")
        if not (isinstance(proc_cs, dict) and proc_cs.get("status") == "suppressed"):
            run_rec.process_data["pid"] = run_rec.child_pid
            run_rec.process_data["ppid"] = wrapper_pid

        # Start both pipe-draining tee threads immediately after spawn to prevent
        # pipe-buffer deadlocks on high-volume output.
        if capture_console:
            if proc.stdout is not None:
                stdout_tee_thread = _PipeTeeThread(
                    proc.stdout,
                    sys.stdout,
                    stdout_log_fh,
                    timestamped=line_timestamps,
                    name="pubrun-exec-stdout",
                )
                stdout_tee_thread.start()
            if proc.stderr is not None:
                stderr_tee_thread = _PipeTeeThread(
                    proc.stderr,
                    sys.stderr,
                    stderr_log_fh,
                    timestamped=line_timestamps,
                    name="pubrun-exec-stderr",
                )
                stderr_tee_thread.start()

        _write_exec_lock_file(run_rec, executable_info, sanitized_exe)
        writer.write_startup_manifest()

        try:
            register_root(base_dir, source="auto", config=config)
        except Exception:
            pass

        res_cfg = _section(_section(config, "capture"), "resources")
        if res_cfg.get("depth") == "off":
            run_rec.resources_data = {"capture_state": {"status": "suppressed"}}
        else:
            interval = _parse_positive_float(
                res_cfg.get("sample_interval_seconds"), 15.0
            )
            max_failures = _parse_positive_int(
                res_cfg.get("max_consecutive_failures"), 3
            )
            raw_scope = res_cfg.get("scope", "tree")
            eff_scope = raw_scope if raw_scope in ("process", "tree") else "tree"
            sys_metrics = bool(res_cfg.get("system_metrics", True))
            try:
                watcher = ResourceWatcher(
                    run_rec,
                    interval_seconds=interval,
                    max_failures=max_failures,
                    scope=eff_scope,
                    system_metrics=sys_metrics,
                    root_pid=run_rec.child_pid,
                )
                run_rec.resource_watcher = watcher
                watcher.start()
            except Exception as exc:
                detail = run_rec.record_capture_error("resources", "startup", exc)
                run_rec.resources_data = {
                    "capture_state": {"status": "failed", "detail": detail}
                }
                watcher = None

        wait_res = forwarder.wait_child(proc)
        run_rec._workload_end_mono = time.perf_counter()
        run_rec.ended_at_utc = time.time()
        run_rec._cpu_time_seconds = wait_res.cpu_time_seconds
        run_rec._outcome = wait_res.outcome
        run_rec._exit_code = wait_res.exit_code
        run_rec._terminating_signal = wait_res.terminating_signal
        run_rec.signals_data = forwarder.to_signals_section(
            exit_code=wait_res.exit_code
        )
    finally:
        forwarder.restore()

        if watcher is not None:
            try:
                watcher.stop()
            except Exception:
                pass

        if (
            proc is not None
            and wait_res is None
            and getattr(proc, "returncode", None) is None
        ):
            _terminate_and_reap_unawaited_child(proc, forwarder)

        for tee_thread in (stdout_tee_thread, stderr_tee_thread):
            if tee_thread is not None:
                try:
                    tee_thread.join(timeout=_TEE_JOIN_TIMEOUT_SECONDS)
                except Exception:
                    pass

        stdout_lingering = (
            stdout_tee_thread is not None and stdout_tee_thread.is_alive()
        )
        stderr_lingering = (
            stderr_tee_thread is not None and stderr_tee_thread.is_alive()
        )

        # Do not close a pipe whose tee thread is still blocked in read1():
        # io.BufferedReader.close() waits for the reader lock until the
        # background process closes the inherited pipe. For a lingering stream,
        # let the tee thread (or process exit) close the pipe, and detach+close
        # or flush the log handle so buffered output is preserved.
        for pipe, tee_thread, fh, lingering in (
            (
                proc.stdout if proc is not None else None,
                stdout_tee_thread,
                stdout_log_fh,
                stdout_lingering,
            ),
            (
                proc.stderr if proc is not None else None,
                stderr_tee_thread,
                stderr_log_fh,
                stderr_lingering,
            ),
        ):
            if lingering:
                if fh is not None:
                    detach = getattr(tee_thread, "detach_log_file", None)
                    if callable(detach):
                        try:
                            detach()
                        except Exception:
                            pass
                        try:
                            fh.close()
                        except Exception:
                            pass
                    else:
                        try:
                            fh.flush()
                        except Exception:
                            pass
            else:
                if pipe is not None:
                    try:
                        pipe.close()
                    except Exception:
                        pass
                if fh is not None:
                    if tee_thread is not None:
                        detach = getattr(tee_thread, "detach_log_file", None)
                        if callable(detach):
                            try:
                                detach()
                            except Exception:
                                pass
                    try:
                        fh.close()
                    except Exception:
                        pass

        if wait_res is None:
            if run_rec.event_stream is not None:
                try:
                    run_rec.event_stream.close()
                except Exception:
                    pass
            run_rec._remove_lock_file()

        if spawn_failed:
            for filename in (
                "stdout.log",
                "stderr.log",
                "events.jsonl",
                _ExecRunRecord.LOCK_FILENAME,
            ):
                try:
                    (run_dir / filename).unlink(missing_ok=True)
                except OSError as exc:
                    logger.debug(
                        "Failed to remove %s during spawn failure cleanup: %s",
                        run_dir / filename,
                        exc,
                    )
            try:
                run_dir.rmdir()
            except OSError as exc:
                logger.debug(
                    "Failed to remove orphan run directory %s after spawn failure: %s",
                    run_dir,
                    exc,
                )

    try:
        if watcher is not None:
            try:
                watcher.record_rusage_floor(max_rss_bytes=wait_res.max_rss_bytes)
                run_rec.resources_data = watcher.to_manifest_dict()
            except Exception as exc:
                detail = run_rec.record_capture_error("resources", "finalization", exc)
                run_rec.resources_data = {
                    "capture_state": {"status": "failed", "detail": detail}
                }

        if capture_console:
            out_lines = stdout_tee_thread.lines_captured if stdout_tee_thread is not None else 0
            err_lines = stderr_tee_thread.lines_captured if stderr_tee_thread is not None else 0
            out_failed = bool(stdout_tee_thread.log_failed) if stdout_tee_thread is not None else False
            err_failed = bool(stderr_tee_thread.log_failed) if stderr_tee_thread is not None else False
            partial_reasons: List[str] = []
            if out_failed or err_failed:
                partial_reasons.append("console log write failed during execution")
            if stdout_lingering or stderr_lingering:
                partial_reasons.append(
                    "console capture stopped before a background process closed stdout or stderr"
                )
            console_cs: Dict[str, Any] = (
                {
                    "status": "partial",
                    "detail": "; ".join(partial_reasons),
                }
                if partial_reasons
                else {"status": "complete"}
            )
            run_rec.console_data = {
                "capture_mode": effective_console_mode,
                "stdout": {
                    "captured": True,
                    "path": "stdout.log",
                    "encoding": "utf-8",
                    "line_timestamps": line_timestamps,
                    "lines_captured": out_lines,
                },
                "stderr": {
                    "captured": True,
                    "path": "stderr.log",
                    "encoding": "utf-8",
                    "line_timestamps": line_timestamps,
                    "lines_captured": err_lines,
                },
                "combined": {"captured": False, "path": None, "lines_captured": None},
                "capture_state": console_cs,
            }

        try:
            finalize_pending_registrations(run_rec)
        except Exception as exc:
            run_rec.record_capture_error("data_files", "finalization", exc)

        if run_rec.event_stream is not None:
            try:
                run_rec.event_stream.close()
            except Exception:
                pass

        writer.write_artifacts()
    finally:
        if run_rec.event_stream is not None:
            try:
                run_rec.event_stream.close()
            except Exception:
                pass
        run_rec._remove_lock_file()

    return wait_res.exit_code
