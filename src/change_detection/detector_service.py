"""
DataClean Studio — Source Change Detection Service Orchestrator
src/change_detection/detector_service.py

High-level orchestration service for Source Data Change Detection and Synchronization:
- Discovers and validates primary keys.
- Establishes and manages baseline source snapshots.
- Executes row-level delta comparison (INSERT, UPDATE, DELETE).
- Maintains transaction-safe checkpoints and execution logs.
- Preserves the original source table (strictly read-only).
- Isolates change detection from workspace cleaning operations.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import json
import logging
from typing import Any, Dict, List, Optional, Tuple
import uuid
from sqlalchemy.engine import Engine
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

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
    get_observed_snapshot_table_name,
    get_snapshot_table_name,
    SYNC_SNAPSHOT_SUFFIX,
    update_snapshot_to_current,
)
from src.staging import CLEANING_SUFFIX, _quote_identifier, _quote_table
from src.change_detection.comparator import compare_source_with_snapshot
from src.change_detection.metadata_repo import (
    delete_workspace_metadata,
    ensure_metadata_tables,
    get_changes_for_batch,
    get_sync_config,
    get_sync_history,
    get_pending_changes,
    get_legacy_baseline_events,
    mark_legacy_events_pending,
    replace_pending_changes,
    mark_changes_applied,
    record_apply_failure,
    record_batch_completion,
    record_batch_start,
    record_monitoring_result,
    save_detected_changes,
    save_sync_config,
)

logger = logging.getLogger(__name__)


def _json_default(value: Any) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def _restore_legacy_approved_snapshot(
    engine: Engine, database: str, config: SyncConfig
) -> List[Dict[str, Any]]:
    """Rebuild the original approved row values from legacy detection events."""
    if SYNC_SNAPSHOT_SUFFIX not in config.snapshot_table:
        raise ValueError("Refusing legacy baseline migration for an untrusted snapshot table.")

    events = get_legacy_baseline_events(engine, database, config.workspace_table)
    snapshot_q = _quote_table(database, config.snapshot_table)
    # Old snapshots inherited the source storage engine. Convert only this
    # internal table so the future apply transaction can guarantee rollback.
    with engine.connect() as conn:
        conn.execute(text(f"ALTER TABLE {snapshot_q} ENGINE=InnoDB"))
        conn.commit()

    if not events:
        return events

    allowed_columns = {
        column["name"]
        for column in inspect(engine).get_columns(config.snapshot_table, schema=database)
    }
    pk_columns = config.pk_config.columns
    with engine.connect() as conn:
        trans = conn.begin()
        try:
            for event in events:
                pk = event["record_pk"]
                clauses, params = [], {}
                for index, column in enumerate(pk_columns):
                    name = f"legacy_pk_{index}"
                    clauses.append(f"{_quote_identifier(column)} = :{name}")
                    params[name] = pk.get(column)
                where = " AND ".join(clauses)
                exists = conn.execute(
                    text(f"SELECT 1 FROM {snapshot_q} WHERE {where} LIMIT 1"), params
                ).first() is not None

                if event["change_type"] == ChangeType.INSERT.value:
                    conn.execute(text(f"DELETE FROM {snapshot_q} WHERE {where}"), params)
                    continue

                old_values = event.get("old_values")
                if not old_values:
                    continue
                values = {key: value for key, value in old_values.items() if key in allowed_columns}
                if exists:
                    non_pk = [key for key in values if key not in pk_columns]
                    if non_pk:
                        update_params = dict(params)
                        assignments = []
                        for index, column in enumerate(non_pk):
                            name = f"legacy_value_{index}"
                            assignments.append(f"{_quote_identifier(column)} = :{name}")
                            update_params[name] = values[column]
                        conn.execute(text(f"UPDATE {snapshot_q} SET {', '.join(assignments)} WHERE {where}"), update_params)
                else:
                    columns, names, insert_params = [], [], {}
                    for index, (column, value) in enumerate(values.items()):
                        name = f"legacy_insert_{index}"
                        columns.append(_quote_identifier(column))
                        names.append(f":{name}")
                        insert_params[name] = value
                    conn.execute(text(f"INSERT INTO {snapshot_q} ({', '.join(columns)}) VALUES ({', '.join(names)})"), insert_params)
            trans.commit()
        except Exception:
            trans.rollback()
            raise
    return events


class SourceChangeDetectionService:
    """Orchestrates source data change detection and snapshot lifecycle."""

    @classmethod
    def initialize_workspace_sync(
        cls,
        engine: Engine,
        source_db: str,
        source_table: str,
        workspace_table: str,
    ) -> Tuple[bool, str, Optional[SyncConfig]]:
        """
        Initializes source synchronization metadata and baseline snapshot for a new workspace.

        1. Identifies the primary key of the source table.
        2. Derives isolated snapshot table name.
        3. Creates the baseline source snapshot in MySQL.
        4. Saves initial SyncConfig.

        Args:
            engine: SQLAlchemy Engine
            source_db: Database name
            source_table: Source table name
            workspace_table: Workspace table name

        Returns:
            (success: bool, message: str, config: Optional[SyncConfig])
        """
        if not engine or not source_db or not source_table or not workspace_table:
            return False, "Invalid arguments for sync initialization.", None

        try:
            ensure_metadata_tables(engine, source_db)

            # 1. Detect primary key
            pk_cfg = detect_primary_key(engine, source_db, source_table)
            if not pk_cfg.is_valid:
                logger.warning(
                    "Primary key detection warning for '%s.%s': %s",
                    source_db,
                    source_table,
                    pk_cfg.error_message,
                )

            # 2. Derive snapshot table name
            snapshot_table = get_snapshot_table_name(source_table, workspace_table)
            observed_snapshot_table = get_observed_snapshot_table_name(source_table, workspace_table)

            # 3. Create baseline snapshot
            ok, snap_msg, row_count = create_initial_snapshot(
                engine,
                source_db,
                source_table,
                snapshot_table,
            )
            if not ok:
                return False, f"Failed to create baseline snapshot: {snap_msg}", None

            observed_ok, observed_msg, _ = create_initial_snapshot(
                engine, source_db, source_table, observed_snapshot_table
            )
            if not observed_ok:
                drop_snapshot(engine, source_db, snapshot_table)
                return False, f"Failed to create observed snapshot: {observed_msg}", None

            # 4. Save SyncConfig
            config = SyncConfig(
                sync_config_id=uuid.uuid4().hex[:16],
                workspace_table=workspace_table,
                source_db=source_db,
                source_table=source_table,
                snapshot_table=snapshot_table,
                pk_config=pk_cfg,
                observed_snapshot_table=observed_snapshot_table,
                last_successful_sync=datetime.now(),
                last_sync_status=SyncStatus.SUCCESS,
                sync_enabled=True,
            )
            save_sync_config(engine, source_db, config)

            logger.info(
                "Source synchronization initialized for '%s' (snapshot='%s', rows=%d).",
                workspace_table,
                snapshot_table,
                row_count,
            )
            return True, f"Baseline snapshot established with {row_count} records.", config

        except Exception as exc:
            err = f"Error initializing sync for workspace '{workspace_table}': {str(exc)}"
            logger.error(err)
            return False, err, None

    @staticmethod
    def _acquire_synchronization_lock(
        engine: Engine, source_db: str, workspace_table: str
    ) -> Optional[Tuple[Any, str]]:
        """Acquire a connection-scoped MySQL lock for one workspace sync run."""
        digest = hashlib.sha256(f"{source_db}:{workspace_table}".encode("utf-8")).hexdigest()[:48]
        lock_name = f"dataclean_sync_{digest}"
        lock_conn = engine.connect()
        try:
            acquired = lock_conn.execute(
                text("SELECT GET_LOCK(:lock_name, 0)"), {"lock_name": lock_name}
            ).scalar()
            lock_conn.commit()
            if acquired != 1:
                lock_conn.close()
                return None
            return lock_conn, lock_name
        except Exception:
            lock_conn.invalidate()
            lock_conn.close()
            raise

    @staticmethod
    def _release_synchronization_lock(lock: Optional[Tuple[Any, str]]) -> None:
        """Release the MySQL lock, invalidating a broken pooled connection."""
        if not lock:
            return
        lock_conn, lock_name = lock
        try:
            lock_conn.execute(
                text("SELECT RELEASE_LOCK(:lock_name)"), {"lock_name": lock_name}
            )
            lock_conn.commit()
        except Exception:
            lock_conn.invalidate()
            logger.exception("Could not release source synchronization lock '%s'.", lock_name)
        finally:
            lock_conn.close()

    @classmethod
    def run_synchronization(
        cls,
        engine: Engine,
        source_db: str,
        source_table: str,
        workspace_table: str,
    ) -> SyncBatchResult:
        """Run manual detection while excluding concurrent checks for this workspace."""
        lock = cls._acquire_synchronization_lock(engine, source_db, workspace_table)
        if not lock:
            now = datetime.now()
            return SyncBatchResult(
                batch_id=uuid.uuid4().hex[:16],
                workspace_table=workspace_table,
                source_db=source_db,
                source_table=source_table,
                status=SyncStatus.FAILED,
                failed_count=1,
                started_at=now,
                completed_at=now,
                error_message="A synchronization check is already running for this workspace. Try again shortly.",
            )
        try:
            return cls._run_synchronization_unlocked(
                engine, source_db, source_table, workspace_table
            )
        finally:
            cls._release_synchronization_lock(lock)

    @classmethod
    def run_automatic_monitoring(
        cls,
        engine: Engine,
        source_db: str,
        source_table: str,
        workspace_table: str,
    ) -> Optional[SyncBatchResult]:
        """Run detection only when enabled and due; never applies pending changes."""
        lock = cls._acquire_synchronization_lock(engine, source_db, workspace_table)
        if not lock:
            return None
        try:
            config = get_sync_config(engine, source_db, workspace_table)
            if not config:
                raise RuntimeError("Monitoring configuration could not be loaded.")
            if not config.monitoring_enabled:
                return None

            now = datetime.now()
            interval = max(30, int(config.monitoring_interval_seconds or 60))
            if config.last_monitoring_at and now < config.last_monitoring_at + timedelta(seconds=interval):
                return None

            result = cls._run_synchronization_unlocked(
                engine, source_db, source_table, workspace_table
            )
            record_monitoring_result(
                engine,
                source_db,
                workspace_table,
                checked_at=result.completed_at or datetime.now(),
                inserted_count=result.inserted_count,
                updated_count=result.updated_count,
                deleted_count=result.deleted_count,
                error=result.error_message if result.status == SyncStatus.FAILED else None,
            )
            return result
        finally:
            cls._release_synchronization_lock(lock)

    @classmethod
    def _run_synchronization_unlocked(
        cls,
        engine: Engine,
        source_db: str,
        source_table: str,
        workspace_table: str,
    ) -> SyncBatchResult:
        """
        Executes an incremental change detection run against the source table.

        Steps:
        1. Validates connection and configuration.
        2. Checks primary key validity.
        3. Starts a new batch execution in history.
        4. Runs delta comparison (INSERT, UPDATE, DELETE).
        5. Saves detected changes.
6. On SUCCESS: refreshes latest-observed snapshot and reconciles pending changes.
7. The approved baseline advances only during an explicitly approved apply transaction.

        Args:
            engine: SQLAlchemy Engine
            source_db: Source database
            source_table: Source table
            workspace_table: Workspace table

        Returns:
            SyncBatchResult summarizing execution outcomes and detected changes.
        """
        batch_id = uuid.uuid4().hex[:16]
        started_at = datetime.now()

        # 1. Retrieve or auto-initialize configuration
        config = get_sync_config(engine, source_db, workspace_table)
        migrated_legacy_tracking = False
        legacy_events: List[Dict[str, Any]] = []
        if not config:
            init_ok, init_msg, config = cls.initialize_workspace_sync(
                engine, source_db, source_table, workspace_table
            )
            if not init_ok or not config:
                res = SyncBatchResult(
                    batch_id=batch_id,
                    workspace_table=workspace_table,
                    source_db=source_db,
                    source_table=source_table,
                    status=SyncStatus.FAILED,
                    started_at=started_at,
                    completed_at=datetime.now(),
                    error_message=f"Sync initialization failed: {init_msg}",
                )
                return res

        # Migrate workspaces created before latest-observed snapshots existed.
        if not config.observed_snapshot_table:
            if not config.pk_config.columns:
                return SyncBatchResult(
                    batch_id=batch_id,
                    workspace_table=workspace_table,
                    source_db=source_db,
                    source_table=source_table,
                    status=SyncStatus.FAILED,
                    started_at=started_at,
                    completed_at=datetime.now(),
                    error_message="Cannot migrate synchronization tracking without a primary key.",
                )
            legacy_events = _restore_legacy_approved_snapshot(engine, source_db, config)
            config.observed_snapshot_table = get_observed_snapshot_table_name(
                source_table, workspace_table
            )
            observed_ok, observed_msg, _ = create_initial_snapshot(
                engine, source_db, source_table, config.observed_snapshot_table
            )
            if not observed_ok:
                raise RuntimeError(f"Could not initialize latest-observed snapshot: {observed_msg}")
            observed_ok, observed_msg = update_snapshot_to_current(
                engine, source_db, source_table, config.observed_snapshot_table
            )
            if not observed_ok:
                raise RuntimeError(f"Could not refresh latest-observed snapshot: {observed_msg}")
            save_sync_config(engine, source_db, config)
            migrated_legacy_tracking = True

        # 2. Validate primary key
        if not config.pk_config.is_valid or not config.pk_config.columns:
            # Re-check PK in case table was altered
            pk_cfg = detect_primary_key(engine, source_db, source_table)
            if not pk_cfg.is_valid:
                res = SyncBatchResult(
                    batch_id=batch_id,
                    workspace_table=workspace_table,
                    source_db=source_db,
                    source_table=source_table,
                    status=SyncStatus.FAILED,
                    started_at=started_at,
                    completed_at=datetime.now(),
                    error_message=pk_cfg.error_message,
                )
                return res
            config.pk_config = pk_cfg
            save_sync_config(engine, source_db, config)

        # 3. Record batch start
        try:
            record_batch_start(
                engine,
                source_db,
                batch_id,
                workspace_table,
                source_db,
                source_table,
            )
        except Exception as exc:
            logger.error("Failed to record sync batch start: %s", str(exc))

        # 4. Compare source with baseline snapshot
        try:
            # Latest run events compare to the prior observation. Effective
            # outstanding changes compare to the last approved/apply baseline.
            changes, counts = compare_source_with_snapshot(
                engine=engine,
                source_db=source_db,
                source_table=source_table,
                snapshot_table=config.observed_snapshot_table,
                pk_config=config.pk_config,
                batch_id=batch_id,
                workspace_table=workspace_table,
            )

            pending_changes, _ = compare_source_with_snapshot(
                engine=engine,
                source_db=source_db,
                source_table=source_table,
                snapshot_table=config.snapshot_table,
                pk_config=config.pk_config,
                batch_id=batch_id,
                workspace_table=workspace_table,
            )

            # Preserve each newly observed event and refresh the effective
            # pending set without changing the approved baseline.
            save_detected_changes(engine, source_db, changes)
            legacy_tracking = {}
            if migrated_legacy_tracking:
                for event in legacy_events:
                    pk_key = json.dumps(event["record_pk"], sort_keys=True, default=_json_default)
                    tracking = legacy_tracking.setdefault(pk_key, {
                        "first_detected_at": event["first_detected_at"],
                        "last_detected_at": event["last_detected_at"],
                        "detection_batch_ids": [],
                    })
                    tracking["first_detected_at"] = min(tracking["first_detected_at"], event["first_detected_at"])
                    tracking["last_detected_at"] = max(tracking["last_detected_at"], event["last_detected_at"])
                    for batch_id in event["detection_batch_ids"]:
                        if batch_id not in tracking["detection_batch_ids"]:
                            tracking["detection_batch_ids"].append(batch_id)
            replace_pending_changes(
                engine, source_db, workspace_table, pending_changes, changes,
                legacy_tracking=legacy_tracking,
            )
            if migrated_legacy_tracking:
                mark_legacy_events_pending(
                    engine, source_db, workspace_table,
                    [change.record_pk for change in pending_changes],
                )
            observed_ok, observed_msg = update_snapshot_to_current(
                engine, source_db, source_table, config.observed_snapshot_table
            )
            if not observed_ok:
                raise RuntimeError(f"Failed to update latest-observed snapshot: {observed_msg}")

            # Update run status without advancing the approved apply checkpoint.
            completed_at = datetime.now()
            config.last_sync_status = SyncStatus.SUCCESS if changes else SyncStatus.NO_CHANGES
            save_sync_config(engine, source_db, config)

            result = SyncBatchResult(
                batch_id=batch_id,
                workspace_table=workspace_table,
                source_db=source_db,
                source_table=source_table,
                status=SyncStatus.SUCCESS if changes else SyncStatus.NO_CHANGES,
                inserted_count=counts["inserted"],
                updated_count=counts["updated"],
                deleted_count=counts["deleted"],
                failed_count=0,
                changes=changes,
                started_at=started_at,
                completed_at=completed_at,
                error_message=None,
            )

            record_batch_completion(engine, source_db, result)
            return result

        except Exception as exc:
            err = f"Synchronization failed: {str(exc)}"
            logger.error(err)
            completed_at = datetime.now()

            config.last_sync_status = SyncStatus.FAILED
            save_sync_config(engine, source_db, config)

            failed_result = SyncBatchResult(
                batch_id=batch_id,
                workspace_table=workspace_table,
                source_db=source_db,
                source_table=source_table,
                status=SyncStatus.FAILED,
                inserted_count=0,
                updated_count=0,
                deleted_count=0,
                failed_count=1,
                changes=[],
                started_at=started_at,
                completed_at=completed_at,
                error_message=err,
            )

            try:
                record_batch_completion(engine, source_db, failed_result)
            except Exception:
                pass

            return failed_result

    @classmethod
    def apply_pending_changes(
        cls,
        engine: Engine,
        database: str,
        source_table: str,
        workspace_table: str,
        selected_change_ids: Optional[List[str]] = None,
    ) -> Tuple[bool, str, int]:
        """Apply all or selected explicitly approved pending rows atomically."""
        if not workspace_table or workspace_table.count(CLEANING_SUFFIX) != 1:
            return False, "Refusing to apply changes to a non-workspace table.", 0
        config = get_sync_config(engine, database, workspace_table)
        if not config:
            return False, "Synchronization is not configured for this workspace.", 0
        if config.source_db != database or config.source_table != source_table:
            return False, "The selected source does not match this workspace's synchronization configuration.", 0
        pending = get_pending_changes(engine, database, workspace_table)
        if not pending:
            return True, "There are no pending source changes to apply.", 0

        workspace_q = _quote_table(database, workspace_table)
        approved_q = _quote_table(database, config.snapshot_table)
        config_q = _quote_table(database, "__dataclean_sync_config")
        pending_q = _quote_table(database, "__dataclean_sync_pending")
        pk_columns = config.pk_config.columns
        if not pk_columns:
            return False, "A valid primary key is required to apply source changes.", 0

        with engine.connect() as conn:
            engines = conn.execute(text("""SELECT TABLE_NAME, ENGINE
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA = :db AND TABLE_NAME IN (:workspace, :snapshot)"""), {
                "db": database,
                "workspace": workspace_table,
                "snapshot": config.snapshot_table,
            }).fetchall()
        engines_by_name = {row[0]: (row[1] or "").upper() for row in engines}
        if engines_by_name.get(workspace_table) != "INNODB" or engines_by_name.get(config.snapshot_table) != "INNODB":
            return False, (
                "Apply requires the Cleaning Workspace and approved baseline snapshot "
                "to use InnoDB so the integration can be rolled back safely. Pending changes were retained."
            ), 0

        def _predicate(pk: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
            clauses, params = [], {}
            for index, column in enumerate(pk_columns):
                param = f"pk_{index}"
                clauses.append(f"{_quote_identifier(column)} = :{param}")
                params[param] = pk.get(column)
            return " AND ".join(clauses), params

        def _exists(conn: Any, table: str, where: str, params: Dict[str, Any]) -> bool:
            return conn.execute(text(f"SELECT 1 FROM {table} WHERE {where} LIMIT 1 FOR UPDATE"), params).first() is not None

        def _insert(conn: Any, table: str, values: Dict[str, Any]) -> None:
            cols, params, names = [], {}, []
            for index, (column, value) in enumerate(values.items()):
                name = f"v_{index}"
                cols.append(_quote_identifier(column))
                names.append(f":{name}")
                params[name] = value
            conn.execute(text(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(names)})"), params)

        def _update(conn: Any, table: str, change: Dict[str, Any], where: str, pk_params: Dict[str, Any]) -> None:
            values = change.get("new_values") or {}
            columns = [c for c in change.get("changed_columns", []) if c in values and c not in pk_columns]
            if not _exists(conn, table, where, pk_params):
                raise RuntimeError(f"Cannot apply UPDATE: record {change['record_pk']} is missing in {table}.")
            if not columns:
                return
            params = dict(pk_params)
            assignments = []
            for index, column in enumerate(columns):
                name = f"v_{index}"
                assignments.append(f"{_quote_identifier(column)} = :{name}")
                params[name] = values.get(column)
            conn.execute(text(f"UPDATE {table} SET {', '.join(assignments)} WHERE {where}"), params)

        try:
            with engine.connect() as conn:
                trans = conn.begin()
                try:
                    pending_params: Dict[str, Any] = {"ws": workspace_table}
                    selection = ""
                    if selected_change_ids is not None:
                        if not selected_change_ids:
                            trans.rollback()
                            return False, "Select at least one pending change to approve.", 0
                        id_params = []
                        for index, change_id in enumerate(selected_change_ids):
                            name = f"change_{index}"
                            id_params.append(f":{name}")
                            pending_params[name] = change_id
                        selection = f" AND pending_id IN ({', '.join(id_params)})"
                    pending_rows = conn.execute(text(f"""SELECT pending_id, change_type, record_pk,
                        old_values, new_values, changed_columns, first_detected_at,
                        last_detected_at, detection_batch_ids FROM {pending_q}
                        WHERE workspace_table = :ws{selection} FOR UPDATE"""),
                        pending_params).fetchall()
                    pending = [{
                        "change_id": row[0],
                        "change_type": row[1],
                        "record_pk": json.loads(row[2]) if row[2] else {},
                        "old_values": json.loads(row[3]) if row[3] else None,
                        "new_values": json.loads(row[4]) if row[4] else None,
                        "changed_columns": json.loads(row[5]) if row[5] else [],
                        "first_detected_at": row[6],
                        "last_detected_at": row[7],
                        "detection_batch_ids": json.loads(row[8]) if row[8] else [],
                    } for row in pending_rows]
                    if not pending:
                        trans.commit()
                        return True, "The selected changes are no longer pending.", 0
                    for change in pending:
                        where, pk_params = _predicate(change["record_pk"])
                        kind = change["change_type"]
                        if kind == ChangeType.INSERT.value:
                            for table in (workspace_q, approved_q):
                                if _exists(conn, table, where, pk_params):
                                    raise RuntimeError(f"Cannot apply INSERT: record {change['record_pk']} already exists in {table}.")
                                _insert(conn, table, change.get("new_values") or {})
                        elif kind == ChangeType.UPDATE.value:
                            _update(conn, workspace_q, change, where, pk_params)
                            _update(conn, approved_q, change, where, pk_params)
                        elif kind == ChangeType.DELETE.value:
                            conn.execute(text(f"DELETE FROM {workspace_q} WHERE {where}"), pk_params)
                            conn.execute(text(f"DELETE FROM {approved_q} WHERE {where}"), pk_params)
                        else:
                            raise RuntimeError(f"Unsupported pending change type: {kind}")

                    # Pending rows and all detected event history transition in
                    # the same transaction as the workspace and approved baseline.
                    applied_at = datetime.now()
                    mark_changes_applied(
                        conn,
                        database,
                        workspace_table,
                        applied_at,
                        pending_ids=[change["change_id"] for change in pending],
                    )
                    conn.execute(text(f"""UPDATE {config_q} SET last_successful_sync = :applied,
                        last_sync_status = :status, updated_at = :applied
                        WHERE workspace_table = :ws"""), {
                        "applied": applied_at,
                        "status": SyncStatus.SUCCESS.value,
                        "ws": workspace_table,
                    })
                    trans.commit()
                except Exception:
                    trans.rollback()
                    raise
            return True, f"Applied {len(pending)} selected source changes to the Cleaning Workspace.", len(pending)
        except Exception as exc:
            record_apply_failure(
                engine,
                database,
                workspace_table,
                str(exc),
                pending_ids=selected_change_ids,
            )
            logger.exception("Failed to apply pending source changes to '%s'.", workspace_table)
            return False, f"Changes were not applied; pending items were retained. {exc}", 0

    @classmethod
    def get_sync_status(
        cls,
        engine: Engine,
        source_db: str,
        workspace_table: str,
    ) -> Dict[str, Any]:
        """Returns the current synchronization status, config, and recent history."""
        config = get_sync_config(engine, source_db, workspace_table)
        history = get_sync_history(engine, source_db, workspace_table, limit=10)

        return {
            "has_config": config is not None,
            "config": config,
            "history": history,
            "last_sync": config.last_successful_sync if config else None,
            "status": config.last_sync_status.value if config else "NOT_CONFIGURED",
        }

    @classmethod
    def teardown_workspace_sync(
        cls,
        engine: Engine,
        database: str,
        workspace_table: str,
    ) -> Tuple[bool, str]:
        """Tears down the baseline snapshot and purges sync metadata for a workspace."""
        try:
            config = get_sync_config(engine, database, workspace_table)
            if config and config.snapshot_table:
                drop_snapshot(engine, database, config.snapshot_table)
            if config and config.observed_snapshot_table:
                drop_snapshot(engine, database, config.observed_snapshot_table)

            delete_workspace_metadata(engine, database, workspace_table)
            logger.info("Torn down sync resources for workspace '%s'.", workspace_table)
            return True, f"Sync resources for '{workspace_table}' removed."
        except Exception as exc:
            err = f"Error tearing down sync for '{workspace_table}': {str(exc)}"
            logger.warning(err)
            return False, err
