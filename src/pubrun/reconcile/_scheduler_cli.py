"""Shared standard-library helpers for PBS, LSF, and SGE reconciliation adapters.

Provides input validation, bounded identifier batching, safe subprocess
execution with Coordinated Universal Time (UTC) and C locale settings,
text sanitizing, bounded warnings, locale-independent timestamp, duration,
memory, and signal parsing, a job-ID reuse guard, and candidate identifier
extraction for Portable Batch System (PBS), Load Sharing Facility (LSF),
and Sun Grid Engine (SGE) Command-Line Interface (CLI) adapters.

Uses only the Python standard library and never imports ``pubrun.core`` or
``pubrun.capture.subprocesses``.
"""
from __future__ import annotations

import math
import os
import re
import shutil
import signal
import sys
from datetime import datetime, timezone
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    FrozenSet,
    List,
    Mapping,
    Optional,
    Sequence,
    Set,
    Tuple,
)

if TYPE_CHECKING:
    from pubrun.reconcile.base import ReconciliationCandidate

__all__ = [
    "SCHED_MAX_BATCH_SIZE",
    "SCHED_DEFAULT_TIMEOUT_SECONDS",
    "MAX_WARNINGS_PER_TOOL",
    "STDERR_SNIPPET_LIMIT",
    "START_SKEW_SECONDS",
    "validate_batch_size",
    "validate_timeout_seconds",
    "chunk_ids",
    "resolve_binary",
    "build_scheduler_env",
    "run_scheduler_cmd",
    "sanitize_text",
    "truncate_snippet",
    "BoundedWarnings",
    "parse_scheduler_timestamp_utc",
    "parse_duration_seconds",
    "parse_memory_bytes",
    "resolve_signal_name",
    "signal_exit_fields",
    "start_time_matches",
    "scheduler_ids",
]

SCHED_MAX_BATCH_SIZE: int = 200
SCHED_DEFAULT_TIMEOUT_SECONDS: float = 15.0
MAX_WARNINGS_PER_TOOL: int = 5
STDERR_SNIPPET_LIMIT: int = 200
START_SKEW_SECONDS: float = 300.0

# American National Standards Institute (ANSI) CSI and OSC escape sequences.
_ANSI_ESC_RE = re.compile(
    r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))"
)

_UTC_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

_WEEKDAYS: FrozenSet[str] = frozenset(
    ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
)

_MONTHS: Dict[str, int] = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

_EMPTY_TIMESTAMP_TOKENS: FrozenSet[str] = frozenset(
    ("-", "-/-", "n/a", "unknown")
)

# C ctime form: "Www Mmm D HH:MM:SS YYYY" (PBS and Son of Grid Engine).
_CTIME_TS_RE = re.compile(
    r"\A([A-Za-z]{3}) ([A-Za-z]{3}) ([0-9]{1,2}) "
    r"([0-9]{2}):([0-9]{2}):([0-9]{2}) ([0-9]{4})\Z"
)

# LSF forms with exactly one four-digit year:
# "Mmm D HH:MM[:SS] YYYY" or "Mmm D YYYY HH:MM[:SS]".
_LSF_TS_TIME_YEAR_RE = re.compile(
    r"\A([A-Za-z]{3}) ([0-9]{1,2}) "
    r"([0-9]{2}):([0-9]{2})(?::([0-9]{2}))? ([0-9]{4})\Z"
)
_LSF_TS_YEAR_TIME_RE = re.compile(
    r"\A([A-Za-z]{3}) ([0-9]{1,2}) ([0-9]{4}) "
    r"([0-9]{2}):([0-9]{2})(?::([0-9]{2}))?\Z"
)

# Univa and Altair Grid Engine form: "MM/DD/YYYY HH:MM:SS[.fff]".
_UGE_TS_RE = re.compile(
    r"\A([0-9]{2})/([0-9]{2})/([0-9]{4}) "
    r"([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.([0-9]+))?\Z"
)

_HMS_DURATION_RE = re.compile(r"\A([0-9]+):([0-9]{2}):([0-9]{2})\Z")
_SEC_DURATION_RE = re.compile(
    r"\A([0-9]+(?:\.[0-9]+)?)(?:\s*(?:second\(s\)|s))?\Z",
    re.IGNORECASE,
)

_MEMORY_RE = re.compile(r"\A([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]*)\Z")
_MEMORY_UNIT_MULTIPLIERS: Dict[str, int] = {
    "": 1,
    "b": 1,
    "k": 1024,
    "kb": 1024,
    "kib": 1024,
    "kbytes": 1024,
    "m": 1024 ** 2,
    "mb": 1024 ** 2,
    "mib": 1024 ** 2,
    "mbytes": 1024 ** 2,
    "g": 1024 ** 3,
    "gb": 1024 ** 3,
    "gib": 1024 ** 3,
    "gbytes": 1024 ** 3,
    "t": 1024 ** 4,
    "tb": 1024 ** 4,
    "tib": 1024 ** 4,
    "tbytes": 1024 ** 4,
}

# Fallback Portable Operating System Interface (POSIX) signal names for hosts
# (such as Windows) whose signal.Signals enum omits Linux signals.
_POSIX_SIGNAL_NAMES: Dict[int, str] = {
    1: "SIGHUP",
    2: "SIGINT",
    3: "SIGQUIT",
    4: "SIGILL",
    5: "SIGTRAP",
    6: "SIGABRT",
    7: "SIGBUS",
    8: "SIGFPE",
    9: "SIGKILL",
    10: "SIGUSR1",
    11: "SIGSEGV",
    12: "SIGUSR2",
    13: "SIGPIPE",
    14: "SIGALRM",
    15: "SIGTERM",
    24: "SIGXCPU",
    25: "SIGXFSZ",
}


def validate_batch_size(value: Any, maximum: int = SCHED_MAX_BATCH_SIZE) -> int:
    """Validate that ``value`` is a non-boolean integer from 1 to ``maximum``."""
    if isinstance(maximum, bool) or not isinstance(maximum, int) or maximum < 1:
        raise ValueError(
            f"maximum must be a positive int, got {maximum!r}"
        )
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value < 1
        or value > maximum
    ):
        raise ValueError(
            f"batch_size must be an int between 1 and {maximum}, got {value!r}"
        )
    return value


def validate_timeout_seconds(value: Any) -> float:
    """Validate that ``value`` is a positive, finite, non-boolean number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"timeout_seconds must be a positive finite number, got {value!r}"
        )
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(
            f"timeout_seconds must be a positive finite number, got {value!r}"
        ) from exc
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(
            f"timeout_seconds must be a positive finite number, got {value!r}"
        )
    return result


def chunk_ids(ids: Sequence[str], batch_size: int) -> List[List[str]]:
    """Deduplicate ``ids`` in first-seen order and split into bounded chunks."""
    size = validate_batch_size(batch_size)
    unique: List[str] = []
    seen: Set[str] = set()
    for item in ids:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return [unique[idx : idx + size] for idx in range(0, len(unique), size)]


def resolve_binary(configured: Optional[str], default_name: str) -> Optional[str]:
    """Resolve a configured binary path or search ``PATH`` for ``default_name``.

    Returns ``None`` without searching ``PATH`` when ``configured`` is empty or
    whitespace-only.
    """
    if configured is None:
        return shutil.which(default_name)
    stripped = configured.strip()
    return stripped if stripped else None


def build_scheduler_env(
    *,
    strip_prefixes: Sequence[str] = (),
    strip_names: Sequence[str] = (),
    overrides: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Build a subprocess environment with ``TZ=UTC`` and ``LC_ALL=C``.

    Copies ``os.environ`` without mutating it, removes any variable whose name
    starts with a non-empty entry in ``strip_prefixes`` or equals an entry in
    ``strip_names``, forces ``TZ=UTC`` and ``LC_ALL=C``, and applies
    ``overrides``.
    """
    prefixes = tuple(prefix for prefix in strip_prefixes if prefix)
    names = set(strip_names)
    env: Dict[str, str] = {}
    for key, val in os.environ.items():
        if key in names or (prefixes and key.startswith(prefixes)):
            continue
        env[key] = val
    env["TZ"] = "UTC"
    env["LC_ALL"] = "C"
    if overrides is not None:
        for key, val in overrides.items():
            env[key] = val
    return env


def run_scheduler_cmd(
    runner: Callable[..., Any],
    cmd: List[str],
    *,
    timeout_seconds: float,
    env: Mapping[str, str],
) -> Any:
    """Invoke a scheduler command safely with ``shell=False`` and spy bypass.

    Wraps the call in ``pubrun.capture.subprocesses.disable_spy()`` only when
    that module is already present in ``sys.modules``. Never imports it.
    Exceptions raised by ``runner`` propagate to the caller.
    """
    subproc_mod = sys.modules.get("pubrun.capture.subprocesses")
    disable_spy = (
        getattr(subproc_mod, "disable_spy", None)
        if subproc_mod is not None
        else None
    )
    env_dict = dict(env)
    if callable(disable_spy):
        with disable_spy():
            return runner(
                cmd,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
                env=env_dict,
            )
    return runner(
        cmd,
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_seconds,
        env=env_dict,
    )


def sanitize_text(raw: Any) -> str:
    """Strip ANSI escapes and ASCII control/DEL characters, and collapse spaces."""
    if not isinstance(raw, str):
        return ""
    cleaned = _ANSI_ESC_RE.sub("", raw)
    cleaned = "".join(
        " " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in cleaned
    )
    return " ".join(cleaned.split())


def truncate_snippet(raw: Any, limit: int = STDERR_SNIPPET_LIMIT) -> str:
    """Sanitize ``raw`` and truncate it to at most ``limit`` characters."""
    if limit <= 0:
        return ""
    cleaned = sanitize_text(raw)
    if len(cleaned) <= limit:
        return cleaned
    if limit <= 3:
        return cleaned[:limit]
    return cleaned[: limit - 3] + "..."


class BoundedWarnings:
    """Collect up to ``limit`` warning messages and summarize any dropped ones."""

    def __init__(self, tool: str, limit: int = MAX_WARNINGS_PER_TOOL) -> None:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
            raise ValueError(
                f"limit must be a non-negative int, got {limit!r}"
            )
        self._tool: str = tool
        self._limit: int = limit
        self._messages: List[str] = []
        self._suppressed: int = 0

    def add(self, message: str) -> None:
        """Keep ``message`` while under the limit; otherwise count it as suppressed."""
        if len(self._messages) < self._limit:
            self._messages.append(message)
        else:
            self._suppressed += 1

    def finish(self) -> List[str]:
        """Return a new list of kept warnings plus a suppression note when needed."""
        result = list(self._messages)
        if self._suppressed > 0:
            result.append(
                f"Suppressed {self._suppressed} additional {self._tool} warning(s)."
            )
        return result


def _utc_epoch(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    second: int,
    microsecond: int = 0,
) -> Optional[float]:
    """Build a UTC ``datetime`` and return its finite POSIX epoch float."""
    try:
        dt = datetime(
            year, month, day, hour, minute, second, microsecond, tzinfo=timezone.utc
        )
    except ValueError:
        return None
    epoch = (dt - _UTC_EPOCH).total_seconds()
    return epoch if math.isfinite(epoch) else None


def parse_scheduler_timestamp_utc(raw: Any) -> Optional[float]:
    """Parse a PBS, LSF, or SGE UTC timestamp or positive epoch into a float.

    Uses fixed English weekday and month tables so parsing does not depend on
    the process locale. Returns ``None`` for unrecognized, incomplete,
    estimated, or out-of-range values.
    """
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        try:
            epoch = float(raw)
        except OverflowError:
            return None
        return epoch if (math.isfinite(epoch) and epoch > 0.0) else None
    if not isinstance(raw, str):
        return None

    text = " ".join(raw.split())
    if not text or text.lower() in _EMPTY_TIMESTAMP_TOKENS:
        return None

    match = _CTIME_TS_RE.fullmatch(text)
    if match is not None:
        weekday = match.group(1).lower()
        month = _MONTHS.get(match.group(2).lower())
        if weekday not in _WEEKDAYS or month is None:
            return None
        return _utc_epoch(
            int(match.group(7)),
            month,
            int(match.group(3)),
            int(match.group(4)),
            int(match.group(5)),
            int(match.group(6)),
        )

    match = _LSF_TS_TIME_YEAR_RE.fullmatch(text)
    if match is not None:
        month = _MONTHS.get(match.group(1).lower())
        if month is None:
            return None
        sec = int(match.group(5)) if match.group(5) is not None else 0
        return _utc_epoch(
            int(match.group(6)),
            month,
            int(match.group(2)),
            int(match.group(3)),
            int(match.group(4)),
            sec,
        )

    match = _LSF_TS_YEAR_TIME_RE.fullmatch(text)
    if match is not None:
        month = _MONTHS.get(match.group(1).lower())
        if month is None:
            return None
        sec = int(match.group(6)) if match.group(6) is not None else 0
        return _utc_epoch(
            int(match.group(3)),
            month,
            int(match.group(2)),
            int(match.group(4)),
            int(match.group(5)),
            sec,
        )

    match = _UGE_TS_RE.fullmatch(text)
    if match is not None:
        frac = match.group(7)
        microsecond = int(frac.ljust(6, "0")[:6]) if frac is not None else 0
        return _utc_epoch(
            int(match.group(3)),
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(4)),
            int(match.group(5)),
            int(match.group(6)),
            microsecond,
        )

    return None


def parse_duration_seconds(raw: Any) -> Optional[float]:
    """Parse ``HH:MM:SS``, ``<N> second(s)``, ``<N>s``, or bare decimal seconds."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None

    hms_match = _HMS_DURATION_RE.fullmatch(text)
    if hms_match is not None:
        hours = int(hms_match.group(1))
        minutes = int(hms_match.group(2))
        seconds = int(hms_match.group(3))
        if minutes > 59 or seconds > 59:
            return None
        try:
            total = float(hours * 3600 + minutes * 60 + seconds)
        except OverflowError:
            return None
        return total if math.isfinite(total) else None

    sec_match = _SEC_DURATION_RE.fullmatch(text)
    if sec_match is not None:
        try:
            value = float(sec_match.group(1))
        except (ValueError, OverflowError):
            return None
        if not math.isfinite(value) or value < 0.0:
            return None
        return value

    return None


def parse_memory_bytes(raw: Any) -> Optional[int]:
    """Parse a non-negative memory string with binary unit suffix into bytes."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None

    match = _MEMORY_RE.fullmatch(text)
    if match is None:
        return None

    num_str = match.group(1)
    unit = match.group(2).lower()
    multiplier = _MEMORY_UNIT_MULTIPLIERS.get(unit)
    if multiplier is None:
        return None

    if "." not in num_str:
        return int(num_str) * multiplier

    try:
        value = float(num_str) * multiplier
    except (ValueError, OverflowError):
        return None
    if not math.isfinite(value) or value < 0.0:
        return None
    return int(round(value))


def resolve_signal_name(sig: int) -> str:
    """Resolve a positive POSIX signal number to its symbolic name."""
    if sig in _POSIX_SIGNAL_NAMES:
        return _POSIX_SIGNAL_NAMES[sig]
    try:
        name = signal.Signals(sig).name
        if name.startswith("SIG"):
            return name
    except (ValueError, AttributeError):
        pass
    return f"SIG{sig}"


def signal_exit_fields(sig: Any) -> Optional[Tuple[int, int, str]]:
    """Convert a POSIX signal number in 1..64 to ``(128 + sig, sig, name)``."""
    if isinstance(sig, bool) or not isinstance(sig, int) or sig < 1 or sig > 64:
        return None
    return (128 + sig, sig, resolve_signal_name(sig))


def _known_epoch(value: Any) -> Optional[float]:
    """Return ``float(value)`` for a finite non-boolean number, else ``None``."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        epoch = float(value)
    except OverflowError:
        return None
    return epoch if math.isfinite(epoch) else None


def start_time_matches(
    candidate_started_at: Optional[float],
    job_started_at: Optional[float],
    job_ended_at: Optional[float],
    *,
    skew_seconds: float = START_SKEW_SECONDS,
) -> bool:
    """Check whether a scheduler record's time span is compatible with a run start.

    Returns ``False`` when ``candidate_started_at`` falls more than
    ``skew_seconds`` before ``job_started_at`` or after ``job_ended_at``,
    indicating a reused job ID. Unknown (``None`` or non-finite) timestamps do
    not reject a match.
    """
    if isinstance(skew_seconds, bool) or not isinstance(skew_seconds, (int, float)):
        raise ValueError(
            f"skew_seconds must be a non-negative finite number, got {skew_seconds!r}"
        )
    try:
        skew = float(skew_seconds)
    except OverflowError as exc:
        raise ValueError(
            f"skew_seconds must be a non-negative finite number, got {skew_seconds!r}"
        ) from exc
    if not math.isfinite(skew) or skew < 0.0:
        raise ValueError(
            f"skew_seconds must be a non-negative finite number, got {skew_seconds!r}"
        )

    cand_start = _known_epoch(candidate_started_at)
    if cand_start is None:
        return True
    j_start = _known_epoch(job_started_at)
    if j_start is not None and cand_start < j_start - skew:
        return False
    j_end = _known_epoch(job_ended_at)
    if j_end is not None and cand_start > j_end + skew:
        return False
    return True


def _stripped_str(value: Any) -> Optional[str]:
    """Return a non-empty stripped string, or ``None`` for non-strings and blanks."""
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped if stripped else None


def scheduler_ids(
    candidate: ReconciliationCandidate, kind: str
) -> Optional[Tuple[str, Optional[str], Optional[str]]]:
    """Extract ``(job_id, array_job_id, array_task_id)`` for matching ``kind``."""
    sched = candidate.scheduler
    if not isinstance(sched, dict) or sched.get("kind") != kind:
        return None
    job_id = _stripped_str(sched.get("job_id"))
    if job_id is None:
        return None
    array_job_id = _stripped_str(sched.get("array_job_id"))
    array_task_id = _stripped_str(sched.get("array_task_id"))
    return (job_id, array_job_id, array_task_id)
