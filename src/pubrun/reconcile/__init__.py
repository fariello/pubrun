"""CLI-only out-of-band run reconciliation package.

Provides the pluggable ``ReconciliationAdapter`` protocol, ``AdapterRegistry``,
write-once ``reconciliation.json`` sidecar I/O, and batch orchestration engine
using only the Python standard library and without importing ``pubrun.core``.
"""
from __future__ import annotations

from pubrun.reconcile.base import (
    ADAPTER_ENTRY_POINT_GROUP,
    CONFIDENCE_LEVELS,
    RECONCILIATION_RECORD_TYPE,
    RECONCILIATION_SCHEMA_VERSION,
    TERMINAL_RECONCILIATION_STATUSES,
    AdapterBatchResult,
    AdapterRegistry,
    ReconciliationAdapter,
    ReconciliationCandidate,
    ReconciliationObservation,
    get_default_registry,
    register_adapter,
)
from pubrun.reconcile.engine import (
    ReconciliationSummary,
    RunReconciliationOutcome,
    candidate_from_run_dir,
    reconcile_runs,
)
from pubrun.reconcile.local import LocalReconciliationAdapter
from pubrun.reconcile.lsf import LsfReconciliationAdapter
from pubrun.reconcile.pbs import PbsReconciliationAdapter
from pubrun.reconcile.sge import SgeReconciliationAdapter
from pubrun.reconcile.sidecar import (
    RECONCILIATION_FILENAME,
    ReconciliationWriteError,
    build_reconciliation_record,
    load_reconciliation,
    write_reconciliation,
)
from pubrun.reconcile.slurm import SlurmReconciliationAdapter

__all__ = [
    "ADAPTER_ENTRY_POINT_GROUP",
    "CONFIDENCE_LEVELS",
    "RECONCILIATION_FILENAME",
    "RECONCILIATION_RECORD_TYPE",
    "RECONCILIATION_SCHEMA_VERSION",
    "TERMINAL_RECONCILIATION_STATUSES",
    "AdapterBatchResult",
    "AdapterRegistry",
    "LocalReconciliationAdapter",
    "LsfReconciliationAdapter",
    "PbsReconciliationAdapter",
    "ReconciliationAdapter",
    "ReconciliationCandidate",
    "ReconciliationObservation",
    "ReconciliationSummary",
    "ReconciliationWriteError",
    "RunReconciliationOutcome",
    "SgeReconciliationAdapter",
    "SlurmReconciliationAdapter",
    "build_reconciliation_record",
    "candidate_from_run_dir",
    "get_default_registry",
    "load_reconciliation",
    "reconcile_runs",
    "register_adapter",
    "write_reconciliation",
]
