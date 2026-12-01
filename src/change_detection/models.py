"""
DataClean Studio — Source Change Detection Engine Data Models
src/change_detection/models.py

Defines structured representations for:
- Primary key configurations (single-column and composite)
- Change records (INSERT, UPDATE, DELETE)
- Synchronization batch results
- Synchronization configurations
- Change types and execution statuses
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class ChangeType(str, Enum):
    """Enumeration of supported change types."""
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class SyncStatus(str, Enum):
    """Enumeration of synchronization execution statuses."""
    INITIALIZED = "INITIALIZED"
    IN_PROGRESS = "IN_PROGRESS"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    NO_CHANGES = "NO_CHANGES"


@dataclass(frozen=True)
class PrimaryKeyConfig:
    """
    Configuration and metadata for a source table's primary key.
    Supports single-column and composite primary keys.
    """
    columns: List[str]
    is_composite: bool = False
    is_valid: bool = True
    error_message: Optional[str] = None

    def __post_init__(self):
        # Enforce is_composite flag based on columns length
        if len(self.columns) > 1 and not self.is_composite:
            object.__setattr__(self, "is_composite", True)


@dataclass
class RecordChange:
    """
    Represents an atomic detected change in a single record.
    """
    change_id: str
    sync_batch_id: str
    workspace_table: str
    change_type: ChangeType
    record_pk: Dict[str, Any]
    old_values: Optional[Dict[str, Any]] = None
    new_values: Optional[Dict[str, Any]] = None
    changed_columns: List[str] = field(default_factory=list)
    detected_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation for logging and serialization."""
        return {
            "change_id": self.change_id,
            "sync_batch_id": self.sync_batch_id,
            "workspace_table": self.workspace_table,
            "change_type": self.change_type.value if isinstance(self.change_type, ChangeType) else str(self.change_type),
            "record_pk": self.record_pk,
            "old_values": self.old_values,
            "new_values": self.new_values,
            "changed_columns": self.changed_columns,
            "detected_at": self.detected_at.isoformat() if isinstance(self.detected_at, datetime) else str(self.detected_at),
        }


@dataclass
class SyncBatchResult:
    """
    Aggregated outcome of a synchronization batch execution.
    """
    batch_id: str
    workspace_table: str
    source_db: str
    source_table: str
    status: SyncStatus
    inserted_count: int = 0
    updated_count: int = 0
    deleted_count: int = 0
    failed_count: int = 0
    changes: List[RecordChange] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    @property
    def total_changes(self) -> int:
        """Total number of changes detected in this batch."""
        return self.inserted_count + self.updated_count + self.deleted_count

    def to_summary_dict(self) -> Dict[str, Any]:
        """Summary representation suitable for history logging and UI rendering."""
        return {
            "batch_id": self.batch_id,
            "workspace_table": self.workspace_table,
            "source_db": self.source_db,
            "source_table": self.source_table,
            "status": self.status.value if isinstance(self.status, SyncStatus) else str(self.status),
            "inserted_count": self.inserted_count,
            "updated_count": self.updated_count,
            "deleted_count": self.deleted_count,
            "total_changes": self.total_changes,
            "failed_count": self.failed_count,
            "started_at": self.started_at.isoformat() if isinstance(self.started_at, datetime) else str(self.started_at),
            "completed_at": self.completed_at.isoformat() if self.completed_at and isinstance(self.completed_at, datetime) else None,
            "error_message": self.error_message,
        }


@dataclass
class SyncConfig:
    """
    Configuration for approved and latest-observed workspace sync snapshots.
    """
    sync_config_id: str
    workspace_table: str
    source_db: str
    source_table: str
    # Approved workspace baseline; advances only when pending changes commit.
    snapshot_table: str
    pk_config: PrimaryKeyConfig
    # Latest source observation; advances after a successful detection run.
    observed_snapshot_table: Optional[str] = None
    last_successful_sync: Optional[datetime] = None
    last_sync_status: SyncStatus = SyncStatus.INITIALIZED
    sync_enabled: bool = True
    monitoring_enabled: bool = False
    monitoring_interval_seconds: int = 60
    last_monitoring_at: Optional[datetime] = None
    monitor_last_inserted_count: int = 0
    monitor_last_updated_count: int = 0
    monitor_last_deleted_count: int = 0
    monitor_last_error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
