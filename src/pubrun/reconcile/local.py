"""Local same-host PID, Linux ``boot_id``/``btime``, and cgroup OOM reconciliation adapter.

Uses only the Python standard library and ``pubrun.capture.liveness``; never
imports ``pubrun.core``, never triggers auto-start hooks, never spawns
subprocesses, and never writes raw host UUIDs or UID-bearing cgroup paths into
emitted observations.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from pubrun.capture.liveness import get_hostname, is_pid_alive, is_same_process
from pubrun.reconcile.base import (
    AdapterBatchResult,
    ReconciliationCandidate,
    ReconciliationObservation,
)

_BOOT_TIME_JITTER_SECONDS: float = 5.0
_SIGKILL_EXIT_CODE: int = 137
_SIGKILL_SIGNAL: int = 9
_SIGKILL_NAME: str = "SIGKILL"


def _valid_pid(pid: Any) -> Optional[int]:
    """Return ``pid`` when it is a positive non-``bool`` integer, else ``None``."""
    if isinstance(pid, int) and not isinstance(pid, bool) and pid > 0:
        return pid
    return None


def _valid_nonneg_int(value: Any) -> Optional[int]:
    """Return ``value`` when it is a non-negative non-``bool`` integer, else ``None``."""
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def _valid_finite_float(value: Any) -> Optional[float]:
    """Return ``float(value)`` when ``value`` is a finite non-``bool`` number, else ``None``."""
    if (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    ):
        return float(value)
    return None


def _clean_str(value: Any) -> Optional[str]:
    """Return stripped non-empty text when ``value`` is a string, else ``None``."""
    if isinstance(value, str):
        stripped = value.strip()
        if stripped:
            return stripped
    return None


def _is_safe_cgroup_rel_path(rel_path: Any) -> bool:
    """Reject non-strings, null bytes, backslashes, and ``..`` path components."""
    if not isinstance(rel_path, str):
        return False
    if "\x00" in rel_path or "\\" in rel_path:
        return False
    return ".." not in rel_path.split("/")


def _resolve_confined_cgroup_dir(root: Path, rel_path: str) -> Optional[Path]:
    """Resolve ``rel_path`` inside ``root`` and enforce mount-root confinement.

    Uses ``os.path.commonpath`` for Python 3.8+ compatibility and returns
    ``None`` on invalid paths, traversal attempts, escapes via symlinks,
    cross-drive paths, missing directories, or ``OSError``.
    """
    if not _is_safe_cgroup_rel_path(rel_path):
        return None
    stripped = rel_path.lstrip("/")
    try:
        root_resolved = root.resolve()
        target_resolved = (root_resolved / stripped).resolve() if stripped else root_resolved
        if os.path.commonpath([str(root_resolved), str(target_resolved)]) != str(root_resolved):
            return None
        if not target_resolved.is_dir():
            return None
        return target_resolved
    except (OSError, ValueError):
        return None


class LocalReconciliationAdapter:
    """Reconcile unfinalized runs executing on the current host.

    Checks Linux host reboot signals (``boot_id`` and ``/proc/stat`` ``btime``)
    before checking local PID liveness to defeat post-reboot PID recycling, then
    inspects Linux cgroup v1/v2 OOM kill counters when a local process is dead
    or recycled. Refuses to guess about runs recorded on a different hostname.
    """

    name: str = "local"
    priority: int = 20

    def __init__(
        self,
        proc_root: Path = Path("/proc"),
        cgroup_v2_root: Path = Path("/sys/fs/cgroup"),
        cgroup_v1_memory_root: Path = Path("/sys/fs/cgroup/memory"),
        hostname_fn: Callable[[], str] = get_hostname,
        is_pid_alive_fn: Callable[[int], bool] = is_pid_alive,
        is_same_process_fn: Callable[..., bool] = is_same_process,
        platform_name: Optional[str] = None,
    ) -> None:
        self._proc_root = Path(proc_root)
        self._cgroup_v2_root = Path(cgroup_v2_root)
        self._cgroup_v1_memory_root = Path(cgroup_v1_memory_root)
        self._hostname_fn = hostname_fn
        self._is_pid_alive_fn = is_pid_alive_fn
        self._is_same_process_fn = is_same_process_fn
        self._platform_name = platform_name

    def _is_linux(self) -> bool:
        plat = self._platform_name if self._platform_name is not None else sys.platform
        return plat == "linux"

    def _get_current_hostname(self) -> str:
        raw = self._hostname_fn()
        return raw.strip() if isinstance(raw, str) else ""

    def _can_handle_with_hostname(
        self, candidate: ReconciliationCandidate, current_hostname: str
    ) -> bool:
        cand_host = candidate.hostname.strip() if isinstance(candidate.hostname, str) else ""
        if cand_host and cand_host != current_hostname:
            return False
        has_pid = _valid_pid(candidate.pid) is not None
        has_boot_id = isinstance(candidate.boot_id, str) and bool(candidate.boot_id.strip())
        return has_pid or has_boot_id

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        """Return True when ``candidate`` belongs to this host and carries a PID or ``boot_id``."""
        return self._can_handle_with_hostname(candidate, self._get_current_hostname())

    def _read_current_boot_id(self) -> Optional[str]:
        """Read Linux ``<proc_root>/sys/kernel/random/boot_id`` without subprocesses."""
        if not self._is_linux():
            return None
        boot_id_path = self._proc_root / "sys" / "kernel" / "random" / "boot_id"
        try:
            if boot_id_path.is_symlink() or not boot_id_path.is_file():
                return None
            text = boot_id_path.read_text(encoding="utf-8", errors="replace").strip()
            return text if text else None
        except OSError:
            return None

    def _read_current_boot_time_utc(self) -> Optional[float]:
        """Scan Linux ``<proc_root>/stat`` for ``btime <seconds>`` as a finite POSIX epoch float."""
        if not self._is_linux():
            return None
        stat_path = self._proc_root / "stat"
        try:
            if stat_path.is_symlink() or not stat_path.is_file():
                return None
            text = stat_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

        for line in text.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] == "btime":
                try:
                    value = float(parts[1])
                except ValueError:
                    return None
                return value if math.isfinite(value) else None
        return None

    @staticmethod
    def _resolve_confined_cgroup_dir(root: Path, rel_path: str) -> Optional[Path]:
        """Resolve ``rel_path`` under ``root`` while guaranteeing confinement inside ``root``."""
        return _resolve_confined_cgroup_dir(root, rel_path)

    def _find_cgroup_mount_from_mountinfo(self, cgroup_version: int) -> Optional[Path]:
        """Locate a cgroup v2 or v1 memory mount point from ``<proc_root>/self/mountinfo``."""
        mountinfo_path = self._proc_root / "self" / "mountinfo"
        try:
            if mountinfo_path.is_symlink() or not mountinfo_path.is_file():
                return None
            text = mountinfo_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

        for line in text.splitlines():
            if " - " not in line:
                continue
            pre, post = line.split(" - ", 1)
            pre_fields = pre.split()
            post_fields = post.split()
            if len(pre_fields) < 5 or len(post_fields) < 3:
                continue
            mount_point = pre_fields[4].replace("\\040", " ")
            fs_type = post_fields[0]
            super_opts = post_fields[2].split(",")
            if cgroup_version == 2 and fs_type == "cgroup2":
                return Path(mount_point)
            if cgroup_version == 1 and fs_type == "cgroup" and "memory" in super_opts:
                return Path(mount_point)
        return None

    def _read_cgroup_oom_counters(
        self,
        cgroup_version: Optional[int],
        cgroup_path: Optional[str],
    ) -> Optional[Dict[str, Optional[int]]]:
        """Read cgroup v2 ``memory.events`` or v1 ``memory.oom_control`` counters safely."""
        if not self._is_linux():
            return None
        if not isinstance(cgroup_path, str) or not cgroup_path:
            return None
        if not _is_safe_cgroup_rel_path(cgroup_path):
            return None
        if isinstance(cgroup_version, bool):
            return None

        if cgroup_version in (2, None):
            effective_version = 2
            default_root = self._cgroup_v2_root
            counter_filename = "memory.events"
            expected_keys: Tuple[str, ...] = ("oom", "oom_kill", "oom_group_kill")
        elif cgroup_version == 1:
            effective_version = 1
            default_root = self._cgroup_v1_memory_root
            counter_filename = "memory.oom_control"
            expected_keys = ("oom_kill",)
        else:
            return None

        for attempt_idx in (0, 1):
            if attempt_idx == 0:
                candidate_root = default_root
            else:
                mount_root = self._find_cgroup_mount_from_mountinfo(effective_version)
                if mount_root is None or mount_root == default_root:
                    break
                candidate_root = mount_root

            cg_dir = self._resolve_confined_cgroup_dir(candidate_root, cgroup_path)
            if cg_dir is None:
                continue

            counter_path = cg_dir / counter_filename
            try:
                if counter_path.is_symlink() or not counter_path.is_file():
                    continue
                root_resolved = candidate_root.resolve()
                counter_resolved = counter_path.resolve()
                if (
                    os.path.commonpath([str(root_resolved), str(counter_resolved)])
                    != str(root_resolved)
                ):
                    continue
                text = counter_path.read_text(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                continue

            counters: Dict[str, Optional[int]] = {key: None for key in expected_keys}
            for line in text.splitlines():
                parts = line.split()
                if len(parts) < 2:
                    continue
                key, raw_val = parts[0], parts[1]
                if key in counters:
                    try:
                        val = int(raw_val)
                    except ValueError:
                        continue
                    if val >= 0:
                        counters[key] = val
            return counters

        return None

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        """Evaluate same-host candidates for reboot, live process, cgroup OOM, or missing PID."""
        if not candidates:
            return AdapterBatchResult()

        current_hostname = self._get_current_hostname()
        eligible: List[ReconciliationCandidate] = [
            cand
            for cand in candidates
            if self._can_handle_with_hostname(cand, current_hostname)
        ]
        if not eligible:
            return AdapterBatchResult()

        current_boot_id = self._read_current_boot_id()
        current_boot_time_utc = self._read_current_boot_time_utc()

        observations: Dict[Path, ReconciliationObservation] = {}
        warnings: List[str] = []

        for candidate in eligible:
            cand_host = _clean_str(candidate.hostname)
            host_matched: Optional[bool] = (
                (cand_host == current_hostname) if cand_host is not None else None
            )
            pid = _valid_pid(candidate.pid)
            cand_boot_id = _clean_str(candidate.boot_id)
            cand_started = _valid_finite_float(candidate.started_at_utc)

            # 1. Host reboot detection before PID liveness (defeats post-reboot PID recycling).
            boot_id_checked = cand_boot_id is not None and current_boot_id is not None
            boot_id_matched: Optional[bool] = (
                (cand_boot_id == current_boot_id) if boot_id_checked else None
            )
            if boot_id_checked and boot_id_matched is False:
                observations[candidate.run_dir] = ReconciliationObservation(
                    adapter=self.name,
                    terminal=True,
                    status="crashed",
                    reason="host_rebooted",
                    confidence="high",
                    detail="Host rebooted since the run started (Linux boot_id changed).",
                    ended_at_utc=None,
                    evidence={
                        "pid": pid,
                        "pid_alive": None,
                        "same_process": None,
                        "host_matched": host_matched,
                        "boot_id_checked": True,
                        "boot_id_matched": False,
                        "boot_time_after_start": None,
                        "cgroup_version": None,
                        "cgroup_oom_checked": False,
                        "cgroup_oom_detected": False,
                        "cgroup_oom_kill_start": None,
                        "cgroup_oom_kill_end": None,
                        "cgroup_oom_kill_delta": None,
                        "cgroup_oom_group_kill_delta": None,
                        "cgroup_shared_caveat": False,
                    },
                )
                continue

            boot_time_after_start: Optional[bool] = None
            if (
                (cand_boot_id is None or current_boot_id is None)
                and current_boot_time_utc is not None
                and cand_started is not None
            ):
                boot_time_after_start = cand_started < (
                    current_boot_time_utc - _BOOT_TIME_JITTER_SECONDS
                )
                if boot_time_after_start:
                    observations[candidate.run_dir] = ReconciliationObservation(
                        adapter=self.name,
                        terminal=True,
                        status="crashed",
                        reason="host_rebooted",
                        confidence="medium",
                        detail=(
                            "Host boot time is later than run start time "
                            "(boot_id comparison unavailable)."
                        ),
                        ended_at_utc=None,
                        evidence={
                            "pid": pid,
                            "pid_alive": None,
                            "same_process": None,
                            "host_matched": host_matched,
                            "boot_id_checked": False,
                            "boot_id_matched": None,
                            "boot_time_after_start": True,
                            "cgroup_version": None,
                            "cgroup_oom_checked": False,
                            "cgroup_oom_detected": False,
                            "cgroup_oom_kill_start": None,
                            "cgroup_oom_kill_end": None,
                            "cgroup_oom_kill_delta": None,
                            "cgroup_oom_group_kill_delta": None,
                            "cgroup_shared_caveat": False,
                        },
                    )
                    continue

            # 2. Same-host PID liveness and PID-recycling check.
            if pid is None:
                run_label = _clean_str(candidate.run_id) or candidate.run_dir.name
                warnings.append(
                    f"Local reconciliation left run {run_label} unresolved: "
                    "no valid positive integer PID recorded and host reboot was not proved."
                )
                continue

            pid_alive = bool(self._is_pid_alive_fn(pid))
            if pid_alive:
                if cand_started is not None:
                    same_process = bool(
                        self._is_same_process_fn(
                            pid,
                            cand_started,
                            expected_script=candidate.raw_script,
                        )
                    )
                else:
                    same_process = True
            else:
                same_process = False

            wrapper_alive_and_same = False
            if not (pid_alive and same_process):
                wrapper_pid = _valid_pid(candidate.wrapper_pid)
                if wrapper_pid is not None and wrapper_pid != pid:
                    wrapper_pid_alive = bool(self._is_pid_alive_fn(wrapper_pid))
                    if wrapper_pid_alive:
                        if cand_started is not None:
                            wrapper_same = bool(
                                self._is_same_process_fn(
                                    wrapper_pid,
                                    cand_started,
                                    expected_script=candidate.raw_script,
                                )
                            )
                        else:
                            wrapper_same = True
                        wrapper_alive_and_same = wrapper_same

            if (pid_alive and same_process) or wrapper_alive_and_same:
                observations[candidate.run_dir] = ReconciliationObservation(
                    adapter=self.name,
                    terminal=False,
                    status="running",
                    reason="process_alive",
                    confidence="high",
                    detail="Local process is still running on this host.",
                    evidence={
                        "pid": pid,
                        "pid_alive": True,
                        "same_process": True,
                        "host_matched": host_matched,
                        "boot_id_checked": boot_id_checked,
                        "boot_id_matched": boot_id_matched,
                        "boot_time_after_start": boot_time_after_start,
                        "cgroup_version": None,
                        "cgroup_oom_checked": False,
                        "cgroup_oom_detected": False,
                        "cgroup_oom_kill_start": None,
                        "cgroup_oom_kill_end": None,
                        "cgroup_oom_kill_delta": None,
                        "cgroup_oom_group_kill_delta": None,
                        "cgroup_shared_caveat": False,
                    },
                )
                continue

            # 3. Dead or recycled PID -> Linux cgroup OOM classification.
            counters: Optional[Dict[str, Optional[int]]] = None
            if self._is_linux() and isinstance(candidate.cgroup_path, str) and candidate.cgroup_path:
                counters = self._read_cgroup_oom_counters(
                    candidate.cgroup_version, candidate.cgroup_path
                )

            start_kill = _valid_nonneg_int(candidate.cgroup_oom_kill_start)
            start_group = _valid_nonneg_int(candidate.cgroup_oom_group_kill_start)
            cgroup_oom_checked = counters is not None
            current_oom_kill = counters.get("oom_kill") if counters is not None else None
            current_oom_group_kill = (
                counters.get("oom_group_kill") if counters is not None else None
            )

            delta_kill: Optional[int] = (
                current_oom_kill - start_kill
                if (start_kill is not None and current_oom_kill is not None)
                else None
            )
            delta_group: Optional[int] = (
                current_oom_group_kill - start_group
                if (start_group is not None and current_oom_group_kill is not None)
                else None
            )

            recorded_cg_version: Optional[int]
            if cgroup_oom_checked:
                recorded_cg_version = (
                    1
                    if (
                        isinstance(candidate.cgroup_version, int)
                        and not isinstance(candidate.cgroup_version, bool)
                        and candidate.cgroup_version == 1
                    )
                    else 2
                )
            elif (
                isinstance(candidate.cgroup_version, int)
                and not isinstance(candidate.cgroup_version, bool)
                and candidate.cgroup_version in (1, 2)
            ):
                recorded_cg_version = candidate.cgroup_version
            else:
                recorded_cg_version = None

            evidence: Dict[str, Any] = {
                "pid": pid,
                "pid_alive": pid_alive,
                "same_process": same_process,
                "host_matched": host_matched,
                "boot_id_checked": boot_id_checked,
                "boot_id_matched": boot_id_matched,
                "boot_time_after_start": boot_time_after_start,
                "cgroup_version": recorded_cg_version,
                "cgroup_oom_checked": cgroup_oom_checked,
                "cgroup_oom_detected": False,
                "cgroup_oom_kill_start": start_kill,
                "cgroup_oom_kill_end": current_oom_kill,
                "cgroup_oom_kill_delta": delta_kill,
                "cgroup_oom_group_kill_delta": delta_group,
                "cgroup_shared_caveat": False,
            }

            if (delta_kill is not None and delta_kill > 0) or (
                delta_group is not None and delta_group > 0
            ):
                evidence["cgroup_oom_detected"] = True
                evidence["cgroup_shared_caveat"] = False
                if delta_kill is not None and delta_kill > 0:
                    detail = (
                        "Linux cgroup OOM kill detected "
                        "(oom_kill counter increased after run start)."
                    )
                else:
                    detail = (
                        "Linux cgroup OOM group kill detected "
                        "(oom_group_kill counter increased after run start)."
                    )
                observations[candidate.run_dir] = ReconciliationObservation(
                    adapter=self.name,
                    terminal=True,
                    status="crashed",
                    reason="oom_killed",
                    confidence="high",
                    detail=detail,
                    exit_code=_SIGKILL_EXIT_CODE,
                    signal=_SIGKILL_SIGNAL,
                    signal_name=_SIGKILL_NAME,
                    ended_at_utc=None,
                    evidence=evidence,
                )
            elif (
                start_kill is None
                and start_group is None
                and (
                    (current_oom_kill is not None and current_oom_kill > 0)
                    or (current_oom_group_kill is not None and current_oom_group_kill > 0)
                )
            ):
                evidence["cgroup_oom_detected"] = True
                evidence["cgroup_shared_caveat"] = True
                observations[candidate.run_dir] = ReconciliationObservation(
                    adapter=self.name,
                    terminal=True,
                    status="crashed",
                    reason="oom_killed",
                    confidence="medium",
                    detail=(
                        "Linux cgroup reports a non-zero OOM kill count, but no startup "
                        "baseline count was recorded so a shared cgroup may reflect an "
                        "earlier OOM event."
                    ),
                    exit_code=None,
                    signal=None,
                    signal_name=None,
                    ended_at_utc=None,
                    evidence=evidence,
                )
            else:
                if pid_alive:
                    detail = (
                        "Local PID now belongs to a different process (PID recycled); "
                        "the original run process is no longer running."
                    )
                else:
                    detail = (
                        "Local process is no longer running "
                        "(PID absent on this host)."
                    )
                observations[candidate.run_dir] = ReconciliationObservation(
                    adapter=self.name,
                    terminal=True,
                    status="crashed",
                    reason="process_missing",
                    confidence="high",
                    detail=detail,
                    exit_code=None,
                    signal=None,
                    signal_name=None,
                    ended_at_utc=None,
                    evidence=evidence,
                )

        return AdapterBatchResult(observations=observations, warnings=tuple(warnings))
