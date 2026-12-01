"""
DataClean Studio — Synchronization Metadata Repository
src/change_detection/metadata_repo.py

Manages persistence of sync configurations, checkpoint state,
batch execution history, and detected change logs in MySQL.
Ensures transaction safety, idempotency, and non-destructive operations.
"""

from __future__ import annotations

from datetime import datetime
import json
import logging
import hashlib
from sqlalchemy import inspect
from typing import Any, Dict, List, Optional
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.change_detection.models import (
    ChangeType,
    PrimaryKeyConfig,
    RecordChange,
    SyncBatchResult,
    SyncConfig,
    SyncStatus,
)
from src.staging import _quote_identifier, _quote_table

logger = logging.getLogger(__name__)

TABLE_SYNC_CONFIG = "__dataclean_sync_config"
TABLE_SYNC_HISTORY = "__dataclean_sync_history"
TABLE_SYNC_CHANGES = "__dataclean_sync_changes"
TABLE_SYNC_PENDING = "__dataclean_sync_pending"


def ensure_metadata_tables(engine: Engine, database: str) -> None:
    """
    Initializes metadata tables for change detection and synchronization tracking.
    Uses CREATE TABLE IF NOT EXISTS.
    """
    q_cfg = _quote_table(database, TABLE_SYNC_CONFIG)
    q_hist = _quote_table(database, TABLE_SYNC_HISTORY)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
    q_pending = _quote_table(database, TABLE_SYNC_PENDING)

    sql_cfg = f"""
    CREATE TABLE IF NOT EXISTS {q_cfg} (
        `sync_config_id` VARCHAR(64) NOT NULL PRIMARY KEY,
        `workspace_table` VARCHAR(128) NOT NULL,
        `source_db` VARCHAR(128) NOT NULL,
        `source_table` VARCHAR(128) NOT NULL,
        `snapshot_table` VARCHAR(128) NOT NULL,
        `observed_snapshot_table` VARCHAR(128) NULL,
        `primary_key_columns` TEXT NOT NULL,
        `last_successful_sync` DATETIME NULL,
        `last_sync_status` VARCHAR(32) NOT NULL DEFAULT 'INITIALIZED',
        `sync_enabled` TINYINT NOT NULL DEFAULT 1,
        `monitoring_enabled` TINYINT NOT NULL DEFAULT 0,
        `monitoring_interval_seconds` INT NOT NULL DEFAULT 60,
        `last_monitoring_at` DATETIME NULL,
        `monitor_last_inserted_count` INT NOT NULL DEFAULT 0,
        `monitor_last_updated_count` INT NOT NULL DEFAULT 0,
        `monitor_last_deleted_count` INT NOT NULL DEFAULT 0,
        `monitor_last_error` TEXT NULL,
        `created_at` DATETIME NOT NULL,
        `updated_at` DATETIME NOT NULL,
        INDEX `idx_ws_tbl` (`workspace_table`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sql_hist = f"""
    CREATE TABLE IF NOT EXISTS {q_hist} (
        `sync_batch_id` VARCHAR(64) NOT NULL PRIMARY KEY,
        `workspace_table` VARCHAR(128) NOT NULL,
        `source_db` VARCHAR(128) NOT NULL,
        `source_table` VARCHAR(128) NOT NULL,
        `started_at` DATETIME NOT NULL,
        `completed_at` DATETIME NULL,
        `status` VARCHAR(32) NOT NULL,
        `inserted_count` INT NOT NULL DEFAULT 0,
        `updated_count` INT NOT NULL DEFAULT 0,
        `deleted_count` INT NOT NULL DEFAULT 0,
        `failed_count` INT NOT NULL DEFAULT 0,
        `error_message` TEXT NULL,
        INDEX `idx_ws_hist` (`workspace_table`),
        INDEX `idx_started` (`started_at`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sql_chg = f"""
    CREATE TABLE IF NOT EXISTS {q_chg} (
        `change_id` VARCHAR(64) NOT NULL PRIMARY KEY,
        `sync_batch_id` VARCHAR(64) NOT NULL,
        `workspace_table` VARCHAR(128) NOT NULL,
        `change_type` VARCHAR(16) NOT NULL,
        `record_pk` TEXT NOT NULL,
        `old_values` LONGTEXT NULL,
        `new_values` LONGTEXT NULL,
        `changed_columns` TEXT NULL,
        `detected_at` DATETIME NOT NULL,
        `application_status` VARCHAR(24) NOT NULL DEFAULT 'HISTORICAL',
        `applied_at` DATETIME NULL,
        `apply_error` TEXT NULL,
        INDEX `idx_batch` (`sync_batch_id`),
        INDEX `idx_ws_chg` (`workspace_table`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    sql_pending = f"""
    CREATE TABLE IF NOT EXISTS {q_pending} (
        `pending_id` VARCHAR(64) NOT NULL PRIMARY KEY,
        `workspace_table` VARCHAR(128) NOT NULL,
        `change_type` VARCHAR(16) NOT NULL,
        `record_pk` LONGTEXT NOT NULL,
        `old_values` LONGTEXT NULL,
        `new_values` LONGTEXT NULL,
        `changed_columns` TEXT NULL,
        `first_detected_at` DATETIME NOT NULL,
        `last_detected_at` DATETIME NOT NULL,
        `detection_batch_ids` LONGTEXT NOT NULL,
        INDEX `idx_ws_pending` (`workspace_table`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """

    try:
        with engine.connect() as conn:
            conn.execute(text(sql_cfg))
            conn.execute(text(sql_hist))
            conn.execute(text(sql_chg))
            conn.execute(text(sql_pending))
            # CREATE TABLE IF NOT EXISTS does not migrate databases created by
            # earlier versions, so add lifecycle columns and observed snapshot.
            cfg_columns = {c["name"] for c in inspect(engine).get_columns(TABLE_SYNC_CONFIG, schema=database)}
            chg_columns = {c["name"] for c in inspect(engine).get_columns(TABLE_SYNC_CHANGES, schema=database)}
            cfg_migrations = {
                "monitoring_enabled": "TINYINT NOT NULL DEFAULT 0",
                "monitoring_interval_seconds": "INT NOT NULL DEFAULT 60",
                "last_monitoring_at": "DATETIME NULL",
                "monitor_last_inserted_count": "INT NOT NULL DEFAULT 0",
                "monitor_last_updated_count": "INT NOT NULL DEFAULT 0",
                "monitor_last_deleted_count": "INT NOT NULL DEFAULT 0",
                "monitor_last_error": "TEXT NULL",
            }
            for column, definition in cfg_migrations.items():
                if column not in cfg_columns:
                    conn.execute(text(f"ALTER TABLE {q_cfg} ADD COLUMN `{column}` {definition}"))
            if "observed_snapshot_table" not in cfg_columns:
                conn.execute(text(f"ALTER TABLE {q_cfg} ADD COLUMN `observed_snapshot_table` VARCHAR(128) NULL"))
            if "application_status" not in chg_columns:
                conn.execute(text(f"ALTER TABLE {q_chg} ADD COLUMN `application_status` VARCHAR(24) NOT NULL DEFAULT 'HISTORICAL'"))
            if "applied_at" not in chg_columns:
                conn.execute(text(f"ALTER TABLE {q_chg} ADD COLUMN `applied_at` DATETIME NULL"))
            if "apply_error" not in chg_columns:
                conn.execute(text(f"ALTER TABLE {q_chg} ADD COLUMN `apply_error` TEXT NULL"))
            conn.commit()
    except SQLAlchemyError as exc:
        logger.error("Error creating sync metadata tables in '%s': %s", database, str(exc))
        raise


def get_sync_config(engine: Engine, database: str, workspace_table: str) -> Optional[SyncConfig]:
    """Retrieves synchronization configuration for a workspace table."""
    ensure_metadata_tables(engine, database)
    q_cfg = _quote_table(database, TABLE_SYNC_CONFIG)

    sql = text(f"""
        SELECT sync_config_id, workspace_table, source_db, source_table,
               snapshot_table, primary_key_columns, last_successful_sync,
               last_sync_status, sync_enabled, created_at, updated_at
               , observed_snapshot_table, monitoring_enabled,
               monitoring_interval_seconds, last_monitoring_at,
               monitor_last_inserted_count, monitor_last_updated_count,
               monitor_last_deleted_count, monitor_last_error
        FROM {q_cfg}
        WHERE workspace_table = :ws
        LIMIT 1
    """)

    try:
        with engine.connect() as conn:
            row = conn.execute(sql, {"ws": workspace_table}).fetchone()
            if not row:
                return None

            pk_cols = json.loads(row[5]) if row[5] else []
            pk_cfg = PrimaryKeyConfig(
                columns=pk_cols,
                is_composite=len(pk_cols) > 1,
                is_valid=len(pk_cols) > 0,
            )

            status_val = row[7]
            try:
                status = SyncStatus(status_val)
            except ValueError:
                status = SyncStatus.INITIALIZED

            return SyncConfig(
                sync_config_id=row[0],
                workspace_table=row[1],
                source_db=row[2],
                source_table=row[3],
                snapshot_table=row[4],
                pk_config=pk_cfg,
                observed_snapshot_table=row[11],
                last_successful_sync=row[6],
                last_sync_status=status,
                sync_enabled=bool(row[8]),
                created_at=row[9],
                updated_at=row[10],
                monitoring_enabled=bool(row[12]),
                monitoring_interval_seconds=int(row[13] or 60),
                last_monitoring_at=row[14],
                monitor_last_inserted_count=int(row[15] or 0),
                monitor_last_updated_count=int(row[16] or 0),
                monitor_last_deleted_count=int(row[17] or 0),
                monitor_last_error=row[18],
            )
    except SQLAlchemyError as exc:
        logger.error("Error fetching sync config for '%s': %s", workspace_table, str(exc))
        return None


def save_sync_config(engine: Engine, database: str, config: SyncConfig) -> None:
    """Inserts or updates synchronization configuration for a workspace table."""
    ensure_metadata_tables(engine, database)
    q_cfg = _quote_table(database, TABLE_SYNC_CONFIG)

    sql = text(f"""
        INSERT INTO {q_cfg} (
            sync_config_id, workspace_table, source_db, source_table,
            snapshot_table, observed_snapshot_table, primary_key_columns, last_successful_sync,
            last_sync_status, sync_enabled, monitoring_enabled,
            monitoring_interval_seconds, last_monitoring_at,
            monitor_last_inserted_count, monitor_last_updated_count,
            monitor_last_deleted_count, monitor_last_error, created_at, updated_at
        ) VALUES (
            :cfg_id, :ws, :s_db, :s_tbl, :snap, :observed, :pks, :last_sync,
            :status, :enabled, :monitoring_enabled, :monitor_interval,
            :last_monitoring, :monitor_ins, :monitor_upd, :monitor_del,
            :monitor_error, :created, :updated
        ) ON DUPLICATE KEY UPDATE
            snapshot_table = VALUES(snapshot_table),
            observed_snapshot_table = VALUES(observed_snapshot_table),
            primary_key_columns = VALUES(primary_key_columns),
            last_successful_sync = VALUES(last_successful_sync),
            last_sync_status = VALUES(last_sync_status),
            sync_enabled = VALUES(sync_enabled),
            updated_at = VALUES(updated_at)
    """)

    params = {
        "cfg_id": config.sync_config_id,
        "ws": config.workspace_table,
        "s_db": config.source_db,
        "s_tbl": config.source_table,
        "snap": config.snapshot_table,
        "observed": config.observed_snapshot_table,
        "pks": json.dumps(config.pk_config.columns),
        "last_sync": config.last_successful_sync,
        "status": config.last_sync_status.value if isinstance(config.last_sync_status, SyncStatus) else str(config.last_sync_status),
        "enabled": 1 if config.sync_enabled else 0,
        "monitoring_enabled": 1 if config.monitoring_enabled else 0,
        "monitor_interval": config.monitoring_interval_seconds,
        "last_monitoring": config.last_monitoring_at,
        "monitor_ins": config.monitor_last_inserted_count,
        "monitor_upd": config.monitor_last_updated_count,
        "monitor_del": config.monitor_last_deleted_count,
        "monitor_error": config.monitor_last_error,
        "created": config.created_at,
        "updated": datetime.now(),
    }

    with engine.connect() as conn:
        conn.execute(sql, params)
        conn.commit()


def record_monitoring_result(
    engine: Engine,
    database: str,
    workspace_table: str,
    checked_at: datetime,
    inserted_count: int,
    updated_count: int,
    deleted_count: int,
    error: Optional[str] = None,
) -> None:
    """Persist the most recent scheduled detection without touching its settings."""
    ensure_metadata_tables(engine, database)
    q_cfg = _quote_table(database, TABLE_SYNC_CONFIG)
    with engine.connect() as conn:
        conn.execute(text(f"""UPDATE {q_cfg} SET
            last_monitoring_at = :checked,
            monitor_last_inserted_count = :ins,
            monitor_last_updated_count = :upd,
            monitor_last_deleted_count = :del,
            monitor_last_error = :err,
            updated_at = :updated
            WHERE workspace_table = :ws"""), {
            "checked": checked_at,
            "ins": inserted_count,
            "upd": updated_count,
            "del": deleted_count,
            "err": error[:4000] if error else None,
            "updated": datetime.now(),
            "ws": workspace_table,
        })
        conn.commit()


def update_monitoring_settings(
    engine: Engine,
    database: str,
    workspace_table: str,
    enabled: bool,
    interval_seconds: int,
) -> None:
    """Update only the monitoring controls without overwriting sync state."""
    ensure_metadata_tables(engine, database)
    q_cfg = _quote_table(database, TABLE_SYNC_CONFIG)
    with engine.connect() as conn:
        conn.execute(text(f"""UPDATE {q_cfg}
            SET monitoring_enabled = :enabled,
                monitoring_interval_seconds = :interval,
                updated_at = :updated
            WHERE workspace_table = :ws"""), {
            "enabled": 1 if enabled else 0,
            "interval": max(30, int(interval_seconds)),
            "updated": datetime.now(),
            "ws": workspace_table,
        })
        conn.commit()


def record_batch_start(
    engine: Engine,
    database: str,
    batch_id: str,
    workspace_table: str,
    source_db: str,
    source_table: str,
) -> None:
    """Records the initiation of a synchronization batch in history."""
    ensure_metadata_tables(engine, database)
    q_hist = _quote_table(database, TABLE_SYNC_HISTORY)

    sql = text(f"""
        INSERT INTO {q_hist} (
            sync_batch_id, workspace_table, source_db, source_table,
            started_at, status
        ) VALUES (
            :bid, :ws, :s_db, :s_tbl, :started, :status
        )
    """)

    with engine.connect() as conn:
        conn.execute(sql, {
            "bid": batch_id,
            "ws": workspace_table,
            "s_db": source_db,
            "s_tbl": source_table,
            "started": datetime.now(),
            "status": SyncStatus.IN_PROGRESS.value,
        })
        conn.commit()


def record_batch_completion(
    engine: Engine,
    database: str,
    result: SyncBatchResult,
) -> None:
    """Updates batch history with final counts and execution status."""
    ensure_metadata_tables(engine, database)
    q_hist = _quote_table(database, TABLE_SYNC_HISTORY)

    sql = text(f"""
        UPDATE {q_hist} SET
            completed_at = :completed,
            status = :status,
            inserted_count = :ins,
            updated_count = :upd,
            deleted_count = :del,
            failed_count = :fail,
            error_message = :err
        WHERE sync_batch_id = :bid
    """)

    with engine.connect() as conn:
        conn.execute(sql, {
            "bid": result.batch_id,
            "completed": result.completed_at or datetime.now(),
            "status": result.status.value if isinstance(result.status, SyncStatus) else str(result.status),
            "ins": result.inserted_count,
            "upd": result.updated_count,
            "del": result.deleted_count,
            "fail": result.failed_count,
            "err": result.error_message,
        })
        conn.commit()


def save_detected_changes(
    engine: Engine,
    database: str,
    changes: List[RecordChange],
) -> None:
    """Persists individual detected record changes into __dataclean_sync_changes."""
    if not changes:
        return

    ensure_metadata_tables(engine, database)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)

    sql = text(f"""
        INSERT INTO {q_chg} (
            change_id, sync_batch_id, workspace_table, change_type,
            record_pk, old_values, new_values, changed_columns, detected_at,
            application_status
        ) VALUES (
            :cid, :bid, :ws, :ctype, :pk, :old, :new, :cols, :ts, 'PENDING'
        )
    """)

    # JSON serializer helper for dates and decimals
    def _json_serial(obj):
        if hasattr(obj, "isoformat"):
            return obj.isoformat()
        return str(obj)

    with engine.connect() as conn:
        for chg in changes:
            conn.execute(sql, {
                "cid": chg.change_id,
                "bid": chg.sync_batch_id,
                "ws": chg.workspace_table,
                "ctype": chg.change_type.value if isinstance(chg.change_type, ChangeType) else str(chg.change_type),
                "pk": json.dumps(chg.record_pk, sort_keys=True, default=_json_serial),
                "old": json.dumps(chg.old_values, default=_json_serial) if chg.old_values is not None else None,
                "new": json.dumps(chg.new_values, default=_json_serial) if chg.new_values is not None else None,
                "cols": json.dumps(chg.changed_columns) if chg.changed_columns else None,
                "ts": chg.detected_at,
            })
        conn.commit()


def _json_serial(obj: Any) -> str:
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return str(obj)


def get_pending_changes(
    engine: Engine, database: str, workspace_table: str
) -> List[Dict[str, Any]]:
    """Return the effective outstanding source delta for one workspace."""
    ensure_metadata_tables(engine, database)
    q_pending = _quote_table(database, TABLE_SYNC_PENDING)
    sql = text(f"""SELECT pending_id, change_type, record_pk, old_values,
        new_values, changed_columns, first_detected_at, last_detected_at,
        detection_batch_ids FROM {q_pending} WHERE workspace_table = :ws
        ORDER BY first_detected_at""")
    with engine.connect() as conn:
        rows = conn.execute(sql, {"ws": workspace_table}).fetchall()
    return [{
        "change_id": r[0], "change_type": r[1],
        "record_pk": json.loads(r[2]) if r[2] else {},
        "old_values": json.loads(r[3]) if r[3] else None,
        "new_values": json.loads(r[4]) if r[4] else None,
        "changed_columns": json.loads(r[5]) if r[5] else [],
        "first_detected_at": r[6], "last_detected_at": r[7],
        "detection_batch_ids": json.loads(r[8]) if r[8] else [],
    } for r in rows]


def replace_pending_changes(
    engine: Engine,
    database: str,
    workspace_table: str,
    changes: List[RecordChange],
    latest_events: Optional[List[RecordChange]] = None,
    legacy_tracking: Optional[Dict[str, Dict[str, Any]]] = None,
) -> None:
    """Atomically replace active effective changes while retaining event history."""
    ensure_metadata_tables(engine, database)
    q_pending = _quote_table(database, TABLE_SYNC_PENDING)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)

    with engine.connect() as conn:
        trans = conn.begin()
        try:
            prior_rows = conn.execute(text(f"""SELECT change_type, record_pk, old_values,
                new_values, changed_columns, first_detected_at, last_detected_at,
                detection_batch_ids FROM {q_pending} WHERE workspace_table = :ws FOR UPDATE"""),
                {"ws": workspace_table}).fetchall()
            prior = [{
                "change_type": row[0],
                "record_pk": json.loads(row[1]) if row[1] else {},
                "old_values": json.loads(row[2]) if row[2] else None,
                "new_values": json.loads(row[3]) if row[3] else None,
                "changed_columns": json.loads(row[4]) if row[4] else [],
                "first_detected_at": row[5],
                "last_detected_at": row[6],
                "detection_batch_ids": json.loads(row[7]) if row[7] else [],
            } for row in prior_rows]
            prior_by_pk = {
                json.dumps(item["record_pk"], sort_keys=True, default=_json_serial): item
                for item in prior
            }
            conn.execute(text(f"DELETE FROM {q_pending} WHERE workspace_table = :ws"), {"ws": workspace_table})
            for change in changes:
                pk_json = json.dumps(change.record_pk, sort_keys=True, default=_json_serial)
                previous = prior_by_pk.get(pk_json)
                legacy = (legacy_tracking or {}).get(pk_json, {})
                pending_id = hashlib.sha256(f"{workspace_table}:{pk_json}".encode()).hexdigest()
                batches = list(previous.get("detection_batch_ids", [])) if previous else list(legacy.get("detection_batch_ids", []))
                same_effective_change = bool(previous) and (
                    previous["change_type"] == change.change_type.value
                    and json.dumps(previous.get("new_values"), sort_keys=True, default=_json_serial)
                    == json.dumps(change.new_values, sort_keys=True, default=_json_serial)
                    and json.dumps(previous.get("old_values"), sort_keys=True, default=_json_serial)
                    == json.dumps(change.old_values, sort_keys=True, default=_json_serial)
                )
                if not same_effective_change and change.sync_batch_id not in batches:
                    batches.append(change.sync_batch_id)
                conn.execute(text(f"""INSERT INTO {q_pending} (
                    pending_id, workspace_table, change_type, record_pk,
                    old_values, new_values, changed_columns, first_detected_at,
                    last_detected_at, detection_batch_ids
                ) VALUES (:pid, :ws, :typ, :pk, :old, :new, :cols, :first, :last, :batches)"""), {
                    "pid": pending_id, "ws": workspace_table,
                    "typ": change.change_type.value, "pk": pk_json,
                    "old": json.dumps(change.old_values, default=_json_serial) if change.old_values is not None else None,
                    "new": json.dumps(change.new_values, default=_json_serial) if change.new_values is not None else None,
                    "cols": json.dumps(change.changed_columns),
                    "first": previous.get("first_detected_at") if previous else legacy.get("first_detected_at", change.detected_at),
                    "last": previous.get("last_detected_at") if same_effective_change else legacy.get("last_detected_at", change.detected_at),
                    "batches": json.dumps(batches),
                })
            active_pks = {json.dumps(c.record_pk, sort_keys=True, default=_json_serial) for c in changes}
            latest_event_ids = {event.change_id for event in latest_events or []}
            latest_pks = {
                json.dumps(event.record_pk, sort_keys=True, default=_json_serial)
                for event in latest_events or []
            }
            existing_events = conn.execute(text(f"""SELECT change_id, record_pk, application_status
                FROM {q_chg} WHERE workspace_table = :ws"""), {"ws": workspace_table}).fetchall()
            for event_id, stored_pk, event_status in existing_events:
                if event_id in latest_event_ids or event_status != "PENDING":
                    continue
                try:
                    event_pk = json.dumps(json.loads(stored_pk), sort_keys=True, default=_json_serial)
                except (TypeError, ValueError):
                    continue
                if event_pk in latest_pks:
                    conn.execute(text(f"UPDATE {q_chg} SET application_status = 'SUPERSEDED' WHERE change_id = :cid"),
                                 {"cid": event_id})
            for event in latest_events or []:
                event_pk = json.dumps(event.record_pk, sort_keys=True, default=_json_serial)
                event_status = "PENDING" if event_pk in active_pks else "REVERTED"
                conn.execute(text(f"UPDATE {q_chg} SET application_status = :status WHERE change_id = :cid"),
                             {"status": event_status, "cid": event.change_id})
            event_rows = conn.execute(text(f"""SELECT change_id, record_pk FROM {q_chg}
                WHERE workspace_table = :ws AND application_status IN ('PENDING', 'APPLY_FAILED')"""),
                {"ws": workspace_table}).fetchall()
            for event_id, stored_pk in event_rows:
                try:
                    event_pk = json.dumps(json.loads(stored_pk), sort_keys=True, default=_json_serial)
                except (TypeError, ValueError):
                    continue
                if event_pk not in active_pks:
                    conn.execute(text(f"UPDATE {q_chg} SET application_status = 'REVERTED' WHERE change_id = :cid"),
                                 {"cid": event_id})
            trans.commit()
        except Exception:
            trans.rollback()
            raise


def mark_changes_applied(
    conn: Any,
    database: str,
    workspace_table: str,
    applied_at: datetime,
    pending_ids: Optional[List[str]] = None,
) -> None:
    """Mark selected pending events as APPLIED and remove only those queue rows.

    When ``pending_ids`` is omitted, retain the historical apply-all behavior.
    """
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
    q_pending = _quote_table(database, TABLE_SYNC_PENDING)
    params: Dict[str, Any] = {"applied": applied_at, "ws": workspace_table}
    selection = ""
    if pending_ids is not None:
        if not pending_ids:
            return
        placeholders = []
        for index, pending_id in enumerate(pending_ids):
            name = f"pending_{index}"
            placeholders.append(f":{name}")
            params[name] = pending_id
        selection = f" AND p.pending_id IN ({', '.join(placeholders)})"

    conn.execute(text(f"""UPDATE {q_chg} AS c
        JOIN {q_pending} AS p
          ON p.workspace_table = c.workspace_table AND p.record_pk = c.record_pk
        SET c.application_status = 'APPLIED', c.applied_at = :applied,
            c.apply_error = NULL
        WHERE c.workspace_table = :ws
          AND c.application_status IN ('PENDING', 'APPLY_FAILED'){selection}"""), params)
    if pending_ids is None:
        conn.execute(text(f"DELETE FROM {q_pending} WHERE workspace_table = :ws"), {"ws": workspace_table})
    else:
        delete_params = {"ws": workspace_table}
        placeholders = []
        for index, pending_id in enumerate(pending_ids):
            name = f"pending_{index}"
            placeholders.append(f":{name}")
            delete_params[name] = pending_id
        conn.execute(text(f"""DELETE FROM {q_pending}
            WHERE workspace_table = :ws AND pending_id IN ({', '.join(placeholders)})"""), delete_params)


def record_apply_failure(
    engine: Engine,
    database: str,
    workspace_table: str,
    error: str,
    pending_ids: Optional[List[str]] = None,
) -> None:
    """Attach the latest failed apply diagnostic without clearing active pending rows."""
    ensure_metadata_tables(engine, database)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
    q_pending = _quote_table(database, TABLE_SYNC_PENDING)
    params: Dict[str, Any] = {"err": error[:4000], "ws": workspace_table}
    selection = ""
    if pending_ids is not None:
        if not pending_ids:
            return
        placeholders = []
        for index, pending_id in enumerate(pending_ids):
            name = f"pending_{index}"
            placeholders.append(f":{name}")
            params[name] = pending_id
        selection = f" AND p.pending_id IN ({', '.join(placeholders)})"
    with engine.connect() as conn:
        if pending_ids is None:
            conn.execute(text(f"""UPDATE {q_chg} SET application_status = 'APPLY_FAILED', apply_error = :err
                WHERE workspace_table = :ws AND application_status IN ('PENDING', 'APPLY_FAILED')"""), params)
        else:
            conn.execute(text(f"""UPDATE {q_chg} AS c
                JOIN {q_pending} AS p
                  ON p.workspace_table = c.workspace_table AND p.record_pk = c.record_pk
                SET c.application_status = 'APPLY_FAILED', c.apply_error = :err
                WHERE c.workspace_table = :ws
                  AND c.application_status IN ('PENDING', 'APPLY_FAILED'){selection}"""), params)
        conn.commit()


def get_change_application_history(
    engine: Engine, database: str, workspace_table: str, limit: int = 100
) -> List[Dict[str, Any]]:
    """List preserved detection events with application lifecycle status."""
    ensure_metadata_tables(engine, database)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
    with engine.connect() as conn:
        rows = conn.execute(text(f"""SELECT change_id, sync_batch_id, change_type,
            record_pk, old_values, new_values, detected_at, application_status,
            applied_at, apply_error FROM {q_chg} WHERE workspace_table = :ws
            ORDER BY detected_at DESC LIMIT :lim"""),
            {"ws": workspace_table, "lim": limit}).fetchall()
    return [{
        "change_id": r[0], "batch_id": r[1], "change_type": r[2],
        "record_pk": json.loads(r[3]) if r[3] else {},
        "old_values": json.loads(r[4]) if r[4] else None,
        "new_values": json.loads(r[5]) if r[5] else None,
        "detected_at": r[6], "application_status": r[7],
        "applied_at": r[8], "apply_error": r[9],
    } for r in rows]


def get_legacy_baseline_events(
    engine: Engine, database: str, workspace_table: str
) -> List[Dict[str, Any]]:
    """Return each record's earliest pre-lifecycle event for one-time migration."""
    ensure_metadata_tables(engine, database)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
    with engine.connect() as conn:
        rows = conn.execute(text(f"""SELECT change_type, record_pk, old_values,
            new_values, detected_at, sync_batch_id FROM {q_chg} WHERE workspace_table = :ws
            ORDER BY detected_at ASC, change_id ASC"""), {"ws": workspace_table}).fetchall()
    earliest: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        pk = json.loads(row[1]) if row[1] else {}
        key = json.dumps(pk, sort_keys=True, default=_json_serial)
        earliest.setdefault(key, {
            "change_type": row[0], "record_pk": pk,
            "old_values": json.loads(row[2]) if row[2] else None,
            "new_values": json.loads(row[3]) if row[3] else None,
            "detected_at": row[4],
            "first_detected_at": row[4],
            "last_detected_at": row[4],
            "detection_batch_ids": [row[5]] if row[5] else [],
        })
        event = earliest[key]
        if row[5] and row[5] not in event["detection_batch_ids"]:
            event["detection_batch_ids"].append(row[5])
        event["last_detected_at"] = row[4]
    return list(earliest.values())


def mark_legacy_events_pending(
    engine: Engine, database: str, workspace_table: str,
    active_primary_keys: List[Dict[str, Any]],
) -> None:
    """Reclassify pre-lifecycle event history that maps to active migrated deltas."""
    ensure_metadata_tables(engine, database)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
    active = {json.dumps(pk, sort_keys=True, default=_json_serial) for pk in active_primary_keys}
    with engine.connect() as conn:
        rows = conn.execute(text(f"""SELECT change_id, record_pk FROM {q_chg}
            WHERE workspace_table = :ws AND application_status = 'HISTORICAL'"""),
            {"ws": workspace_table}).fetchall()
        for change_id, record_pk in rows:
            try:
                key = json.dumps(json.loads(record_pk), sort_keys=True, default=_json_serial)
            except (TypeError, ValueError):
                continue
            state = "PENDING" if key in active else "REVERTED"
            conn.execute(text(f"UPDATE {q_chg} SET application_status = :state WHERE change_id = :cid"),
                         {"state": state, "cid": change_id})
        conn.commit()


def get_sync_history(
    engine: Engine,
    database: str,
    workspace_table: str,
    limit: int = 15,
) -> List[Dict[str, Any]]:
    """Retrieves chronological execution history of synchronization runs for a workspace."""
    ensure_metadata_tables(engine, database)
    q_hist = _quote_table(database, TABLE_SYNC_HISTORY)

    sql = text(f"""
        SELECT sync_batch_id, workspace_table, source_db, source_table,
               started_at, completed_at, status, inserted_count, updated_count,
               deleted_count, failed_count, error_message
        FROM {q_hist}
        WHERE workspace_table = :ws
        ORDER BY started_at DESC
        LIMIT :limit
    """)

    try:
        with engine.connect() as conn:
            rows = conn.execute(sql, {"ws": workspace_table, "limit": limit}).fetchall()
            history = []
            for r in rows:
                history.append({
                    "batch_id": r[0],
                    "workspace_table": r[1],
                    "source_db": r[2],
                    "source_table": r[3],
                    "started_at": r[4],
                    "completed_at": r[5],
                    "status": r[6],
                    "inserted_count": r[7],
                    "updated_count": r[8],
                    "deleted_count": r[9],
                    "total_changes": (r[7] or 0) + (r[8] or 0) + (r[9] or 0),
                    "failed_count": r[10],
                    "error_message": r[11],
                })
            return history
    except SQLAlchemyError as exc:
        logger.error("Error retrieving sync history for '%s': %s", workspace_table, str(exc))
        return []


def get_changes_for_batch(
    engine: Engine,
    database: str,
    batch_id: str,
) -> List[Dict[str, Any]]:
    """Retrieves all detected record changes for a specific synchronization batch."""
    ensure_metadata_tables(engine, database)
    q_chg = _quote_table(database, TABLE_SYNC_CHANGES)

    sql = text(f"""
        SELECT change_id, sync_batch_id, workspace_table, change_type,
               record_pk, old_values, new_values, changed_columns, detected_at
        FROM {q_chg}
        WHERE sync_batch_id = :bid
        ORDER BY detected_at ASC
    """)

    try:
        with engine.connect() as conn:
            rows = conn.execute(sql, {"bid": batch_id}).fetchall()
            changes = []
            for r in rows:
                changes.append({
                    "change_id": r[0],
                    "sync_batch_id": r[1],
                    "workspace_table": r[2],
                    "change_type": r[3],
                    "record_pk": json.loads(r[4]) if r[4] else {},
                    "old_values": json.loads(r[5]) if r[5] else None,
                    "new_values": json.loads(r[6]) if r[6] else None,
                    "changed_columns": json.loads(r[7]) if r[7] else [],
                    "detected_at": r[8],
                })
            return changes
    except SQLAlchemyError as exc:
        logger.error("Error retrieving sync changes for batch '%s': %s", batch_id, str(exc))
        return []


def delete_workspace_metadata(
    engine: Engine,
    database: str,
    workspace_table: str,
) -> None:
    """Cleans up all synchronization configurations, history, and change logs for a torn-down workspace."""
    try:
        ensure_metadata_tables(engine, database)
        q_cfg = _quote_table(database, TABLE_SYNC_CONFIG)
        q_hist = _quote_table(database, TABLE_SYNC_HISTORY)
        q_chg = _quote_table(database, TABLE_SYNC_CHANGES)
        q_pending = _quote_table(database, TABLE_SYNC_PENDING)

        with engine.connect() as conn:
            conn.execute(text(f"DELETE FROM {q_pending} WHERE workspace_table = :ws"), {"ws": workspace_table})
            conn.execute(text(f"DELETE FROM {q_chg} WHERE workspace_table = :ws"), {"ws": workspace_table})
            conn.execute(text(f"DELETE FROM {q_hist} WHERE workspace_table = :ws"), {"ws": workspace_table})
            conn.execute(text(f"DELETE FROM {q_cfg} WHERE workspace_table = :ws"), {"ws": workspace_table})
            conn.commit()
    except Exception as exc:
        logger.warning("Error cleaning up sync metadata for '%s': %s", workspace_table, str(exc))
