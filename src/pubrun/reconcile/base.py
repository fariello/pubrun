"""Core adapter protocol, data models, and registry for out-of-band reconciliation.

Uses only the Python standard library and never imports ``pubrun.core`` or
triggers auto-start hooks.
"""
from __future__ import annotations

import importlib.metadata
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Sequence, Tuple, runtime_checkable

RECONCILIATION_SCHEMA_VERSION = "1.0"
RECONCILIATION_RECORD_TYPE = "pubrun-reconciliation"
TERMINAL_RECONCILIATION_STATUSES: Tuple[str, ...] = (
    "completed",
    "failed",
    "interrupted",
    "crashed",
)
CONFIDENCE_LEVELS: Tuple[str, ...] = ("high", "medium", "low")
ADAPTER_ENTRY_POINT_GROUP = "pubrun.reconcile_adapters"

_ADAPTER_NAME_RE = re.compile(r"\A[a-z][a-z0-9_-]{0,63}\Z")
_REASON_TOKEN_RE = re.compile(r"\A[a-z][a-z0-9_]{0,63}\Z")


@dataclass(frozen=True)
class ReconciliationCandidate:
    """Read-only snapshot of an unfinalized run directory eligible for reconciliation."""

    run_dir: Path
    run_id: Optional[str] = None
    current_status: Optional[str] = None
    manifest_outcome: Optional[str] = None
    has_manifest: bool = False
    has_lock: bool = False
    pid: Optional[int] = None
    hostname: Optional[str] = None
    started_at_utc: Optional[float] = None
    raw_script: Optional[str] = None
    boot_id: Optional[str] = None
    cgroup_version: Optional[int] = None
    cgroup_path: Optional[str] = None
    cgroup_oom_kill_start: Optional[int] = None
    cgroup_oom_group_kill_start: Optional[int] = None
    scheduler: Optional[Dict[str, Any]] = None
    wrapper_pid: Optional[int] = None


@dataclass(frozen=True)
class ReconciliationObservation:
    """Adapter observation for a single run directory."""

    adapter: str
    terminal: bool
    status: str
    reason: str
    confidence: str
    detail: str
    exit_code: Optional[int] = None
    signal: Optional[int] = None
    signal_name: Optional[str] = None
    started_at_utc: Optional[float] = None
    ended_at_utc: Optional[float] = None
    elapsed_seconds: Optional[float] = None
    evidence: Dict[str, Any] = field(default_factory=dict)
    warnings: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AdapterBatchResult:
    """Batch result returned by ``ReconciliationAdapter.reconcile_batch``."""

    observations: Dict[Path, ReconciliationObservation] = field(default_factory=dict)
    warnings: Tuple[str, ...] = ()
    errors: Tuple[str, ...] = ()


@runtime_checkable
class ReconciliationAdapter(Protocol):
    """Protocol implemented by built-in and third-party reconciliation adapters."""

    name: str
    priority: int

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        """Return True if this adapter can inspect ``candidate``."""
        ...

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        """Evaluate ``candidates`` and return observations keyed by ``run_dir``."""
        ...


def _validate_adapter(adapter: Any) -> Tuple[str, int]:
    """Validate adapter protocol compliance, name pattern, and integer priority."""
    name = getattr(adapter, "name", None)
    if not isinstance(name, str) or not _ADAPTER_NAME_RE.match(name):
        raise ValueError(
            f"Invalid adapter name {name!r}: must match {_ADAPTER_NAME_RE.pattern}"
        )
    priority = getattr(adapter, "priority", None)
    if not isinstance(priority, int) or isinstance(priority, bool):
        raise ValueError(
            f"Invalid adapter priority {priority!r} for adapter {name!r}: must be an int"
        )
    if not callable(getattr(adapter, "can_handle", None)):
        raise TypeError(f"Adapter {name!r} must implement callable can_handle(candidate)")
    if not callable(getattr(adapter, "reconcile_batch", None)):
        raise TypeError(
            f"Adapter {name!r} must implement callable reconcile_batch(candidates)"
        )
    return name, priority


class AdapterRegistry:
    """Thread-safe registry for reconciliation adapters ordered by ``(priority, name)``."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._adapters: Dict[str, ReconciliationAdapter] = {}

    def register(
        self, adapter: ReconciliationAdapter, *, replace: bool = False
    ) -> None:
        """Register an adapter; reject duplicate names unless ``replace=True``."""
        name, _ = _validate_adapter(adapter)
        with self._lock:
            if not replace and name in self._adapters:
                raise ValueError(
                    f"Reconciliation adapter {name!r} is already registered"
                )
            self._adapters[name] = adapter

    def unregister(self, name: str) -> bool:
        """Remove the adapter registered under ``name``; return True if removed."""
        with self._lock:
            return self._adapters.pop(name, None) is not None

    def get(self, name: str) -> Optional[ReconciliationAdapter]:
        """Return the adapter registered under ``name``, or ``None``."""
        with self._lock:
            return self._adapters.get(name)

    def list_adapters(self) -> List[ReconciliationAdapter]:
        """Return all registered adapters sorted deterministically by ``(priority, name)``."""
        with self._lock:
            return sorted(
                self._adapters.values(),
                key=lambda adapter: (adapter.priority, adapter.name),
            )

    def load_entry_points(
        self, group: str = ADAPTER_ENTRY_POINT_GROUP
    ) -> List[str]:
        """Discover and register adapters from Python entry points without raising.

        Returns a list of non-fatal warning strings for any entry point that
        failed to load, instantiate, or register.
        """
        warnings: List[str] = []
        try:
            eps: Any = importlib.metadata.entry_points()
            if hasattr(eps, "select"):
                group_eps = eps.select(group=group)
            else:
                group_eps = eps.get(group, ())
        except Exception as exc:
            return [
                f"Failed to read entry points for group {group!r}: {exc}"
            ]

        for ep in group_eps:
            ep_label = getattr(ep, "name", repr(ep))
            try:
                loaded = ep.load()
                if isinstance(loaded, type):
                    candidate = loaded()
                elif callable(loaded) and not isinstance(loaded, ReconciliationAdapter):
                    candidate = loaded()
                else:
                    candidate = loaded
                self.register(candidate, replace=False)
            except Exception as exc:
                warnings.append(
                    f"Failed to load reconciliation adapter entry point {ep_label!r}: {exc}"
                )
        return warnings


_DEFAULT_REGISTRY = AdapterRegistry()
_DEFAULTS_REGISTERED = False
_DEFAULT_ENTRY_POINTS_LOADED = False
_DEFAULT_REGISTRY_LOCK = threading.RLock()


def _ensure_builtin_adapters_registered() -> None:
    """Lazily register built-in Slurm, PBS, LSF, SGE, and local adapters once on the default registry."""
    global _DEFAULTS_REGISTERED
    if _DEFAULTS_REGISTERED:
        return
    from pubrun.reconcile.local import LocalReconciliationAdapter
    from pubrun.reconcile.lsf import LsfReconciliationAdapter
    from pubrun.reconcile.pbs import PbsReconciliationAdapter
    from pubrun.reconcile.sge import SgeReconciliationAdapter
    from pubrun.reconcile.slurm import SlurmReconciliationAdapter

    for adapter in (
        SlurmReconciliationAdapter(),
        PbsReconciliationAdapter(),
        LsfReconciliationAdapter(),
        SgeReconciliationAdapter(),
        LocalReconciliationAdapter(),
    ):
        if _DEFAULT_REGISTRY.get(adapter.name) is None:
            _DEFAULT_REGISTRY.register(adapter, replace=False)
    _DEFAULTS_REGISTERED = True


def register_adapter(
    adapter: ReconciliationAdapter, *, replace: bool = False
) -> None:
    """Register an adapter on the default reconciliation registry."""
    with _DEFAULT_REGISTRY_LOCK:
        _DEFAULT_REGISTRY.register(adapter, replace=replace)


def get_default_registry(*, include_entry_points: bool = True) -> AdapterRegistry:
    """Return the process-wide default ``AdapterRegistry``."""
    global _DEFAULT_ENTRY_POINTS_LOADED
    with _DEFAULT_REGISTRY_LOCK:
        _ensure_builtin_adapters_registered()
        if include_entry_points and not _DEFAULT_ENTRY_POINTS_LOADED:
            _DEFAULT_REGISTRY.load_entry_points()
            _DEFAULT_ENTRY_POINTS_LOADED = True
        return _DEFAULT_REGISTRY
