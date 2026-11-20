"""
DataClean Studio — Source Data Change Detection and Synchronization Engine
src/change_detection
"""

from src.change_detection.models import (
    ChangeType,
    PrimaryKeyConfig,
    RecordChange,
    SyncBatchResult,
    SyncConfig,
    SyncStatus,
)
from src.change_detection.pk_detector import detect_primary_key
from src.change_detection.snapshot_manager import (
    create_initial_snapshot,
    drop_snapshot,
    get_snapshot_table_name,
    get_observed_snapshot_table_name,
    update_snapshot_to_current,
    SYNC_SNAPSHOT_SUFFIX,
)
from src.change_detection.comparator import (
    are_values_equal,
    compare_source_with_snapshot,
    normalize_value_for_comparison,
)
from src.change_detection.metadata_repo import (
    ensure_metadata_tables,
    get_changes_for_batch,
    get_sync_config,
    get_sync_history,
    get_pending_changes,
    get_change_application_history,
    TABLE_SYNC_CHANGES,
    TABLE_SYNC_CONFIG,
    TABLE_SYNC_HISTORY,
)
from src.change_detection.detector_service import SourceChangeDetectionService

__all__ = [
    "ChangeType",
    "PrimaryKeyConfig",
    "RecordChange",
    "SyncBatchResult",
    "SyncConfig",
    "SyncStatus",
    "detect_primary_key",
    "create_initial_snapshot",
    "drop_snapshot",
    "get_snapshot_table_name",
    "get_observed_snapshot_table_name",
    "update_snapshot_to_current",
    "SYNC_SNAPSHOT_SUFFIX",
    "are_values_equal",
    "compare_source_with_snapshot",
    "normalize_value_for_comparison",
    "ensure_metadata_tables",
    "get_changes_for_batch",
    "get_sync_config",
    "get_sync_history",
    "get_pending_changes",
    "get_change_application_history",
    "TABLE_SYNC_CHANGES",
    "TABLE_SYNC_CONFIG",
    "TABLE_SYNC_HISTORY",
    "SourceChangeDetectionService",
]
