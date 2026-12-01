from datetime import datetime, timedelta
from contextlib import ExitStack
import unittest
from unittest.mock import patch

import src.change_detection.detector_service as detector_module
from src.change_detection.detector_service import SourceChangeDetectionService
from src.change_detection.models import (
    PrimaryKeyConfig,
    SyncBatchResult,
    SyncConfig,
    SyncStatus,
)


def _monitor_config(*, enabled=True, last_check=None, interval=60):
    return SyncConfig(
        sync_config_id="cfg-1",
        workspace_table="orders__cleaning_test123",
        source_db="test_db",
        source_table="orders",
        snapshot_table="orders__sync_snapshot_test123",
        observed_snapshot_table="orders__sync_observed_test123",
        pk_config=PrimaryKeyConfig(columns=["id"], is_valid=True),
        monitoring_enabled=enabled,
        monitoring_interval_seconds=interval,
        last_monitoring_at=last_check,
    )


class AutomaticMonitoringTests(unittest.TestCase):
    def test_skips_when_disabled(self):
        config = _monitor_config(enabled=False)
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                SourceChangeDetectionService,
                "_acquire_synchronization_lock",
                return_value=(object(), "lock"),
            ))
            stack.enter_context(patch.object(
                SourceChangeDetectionService, "_release_synchronization_lock"
            ))
            stack.enter_context(patch.object(
                detector_module, "get_sync_config", return_value=config
            ))
            run = stack.enter_context(patch.object(
                SourceChangeDetectionService, "_run_synchronization_unlocked"
            ))
            result = SourceChangeDetectionService.run_automatic_monitoring(
                object(), "test_db", "orders", config.workspace_table
            )

        self.assertIsNone(result)
        run.assert_not_called()

    def test_skips_until_interval_is_due(self):
        config = _monitor_config(last_check=datetime.now() - timedelta(seconds=10), interval=60)
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                SourceChangeDetectionService,
                "_acquire_synchronization_lock",
                return_value=(object(), "lock"),
            ))
            stack.enter_context(patch.object(
                SourceChangeDetectionService, "_release_synchronization_lock"
            ))
            stack.enter_context(patch.object(
                detector_module, "get_sync_config", return_value=config
            ))
            run = stack.enter_context(patch.object(
                SourceChangeDetectionService, "_run_synchronization_unlocked"
            ))
            result = SourceChangeDetectionService.run_automatic_monitoring(
                object(), "test_db", "orders", config.workspace_table
            )

        self.assertIsNone(result)
        run.assert_not_called()

    def test_detects_and_records_counts_without_applying(self):
        config = _monitor_config(last_check=None)
        checked_at = datetime.now()
        batch = SyncBatchResult(
            batch_id="batch-1",
            workspace_table=config.workspace_table,
            source_db="test_db",
            source_table="orders",
            status=SyncStatus.SUCCESS,
            inserted_count=2,
            updated_count=1,
            deleted_count=3,
            completed_at=checked_at,
        )
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                SourceChangeDetectionService,
                "_acquire_synchronization_lock",
                return_value=(object(), "lock"),
            ))
            stack.enter_context(patch.object(
                SourceChangeDetectionService, "_release_synchronization_lock"
            ))
            stack.enter_context(patch.object(
                detector_module, "get_sync_config", return_value=config
            ))
            stack.enter_context(patch.object(
                SourceChangeDetectionService,
                "_run_synchronization_unlocked",
                return_value=batch,
            ))
            record_result = stack.enter_context(patch.object(
                detector_module, "record_monitoring_result"
            ))
            apply_changes = stack.enter_context(patch.object(
                SourceChangeDetectionService, "apply_pending_changes"
            ))
            result = SourceChangeDetectionService.run_automatic_monitoring(
                object(), "test_db", "orders", config.workspace_table
            )

        self.assertIs(result, batch)
        record_result.assert_called_once_with(
            unittest.mock.ANY,
            "test_db",
            config.workspace_table,
            checked_at=checked_at,
            inserted_count=2,
            updated_count=1,
            deleted_count=3,
            error=None,
        )
        apply_changes.assert_not_called()

    def test_skips_if_another_session_holds_lock(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                SourceChangeDetectionService,
                "_acquire_synchronization_lock",
                return_value=None,
            ))
            get_config = stack.enter_context(patch.object(
                detector_module, "get_sync_config"
            ))
            run = stack.enter_context(patch.object(
                SourceChangeDetectionService, "_run_synchronization_unlocked"
            ))
            result = SourceChangeDetectionService.run_automatic_monitoring(
                object(), "test_db", "orders", "orders__cleaning_test123"
            )

        self.assertIsNone(result)
        get_config.assert_not_called()
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
