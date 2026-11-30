"""Dependency-free run status label constants shared by CLI parser and status scanning."""
from typing import Tuple

# Status labels
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_INTERRUPTED = "interrupted"
STATUS_BROKEN_PIPE = "broken pipe"
STATUS_RUNNING = "running"
STATUS_CRASHED = "crashed"
STATUS_GHOST = "ghost"

VALID_STATUSES: Tuple[str, ...] = (
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_INTERRUPTED,
    STATUS_BROKEN_PIPE,
    STATUS_RUNNING,
    STATUS_CRASHED,
    STATUS_GHOST,
)
