"""
DataClean Studio — Source Snapshot Manager
src/change_detection/snapshot_manager.py

Manages approved and latest-observed source snapshots in MySQL:
- Clones source structure and data for isolated comparison baselines.
- Keeps snapshot storage independent from cleaning workspaces.
- Keeps latest observation separate from the approved baseline.
- Enforces strict naming conventions and deletion safety guards.
"""

from __future__ import annotations

import logging
import re
import uuid
from typing import Optional, Tuple
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.staging import _make_safe_table_name, _quote_table, CLEANING_SUFFIX

logger = logging.getLogger(__name__)

SYNC_SNAPSHOT_SUFFIX = "__sync_snapshot_"
SYNC_OBSERVED_SUFFIX = "__sync_observed_"
MAX_IDENTIFIER_LENGTH = 64


def get_snapshot_table_name(source_table: str, workspace_table: str) -> str:
    """
    Derives the corresponding snapshot table name for a workspace.

    Format: <safe_source_table>__sync_snapshot_<unique_id>
    Reuses the workspace's unique ID to ensure 1-to-1 lifecycle correspondence.
    """
    safe_table = _make_safe_table_name(source_table)

    # Extract unique_id if workspace_table follows __cleaning_<unique_id>
    unique_id = None
    if CLEANING_SUFFIX in workspace_table:
        parts = workspace_table.split(CLEANING_SUFFIX)
        if len(parts) >= 2 and parts[1]:
            unique_id = parts[1]

    if not unique_id:
        unique_id = uuid.uuid4().hex[:12]

    suffix = f"{SYNC_SNAPSHOT_SUFFIX}{unique_id}"
    max_len = MAX_IDENTIFIER_LENGTH - len(suffix)
    if max_len < 1:
        max_len = 10
    safe_table = safe_table[:max_len]

    return f"{safe_table}{suffix}"


def get_observed_snapshot_table_name(source_table: str, workspace_table: str) -> str:
    """Name the latest-observed source snapshot, separate from the approved baseline."""
    safe_table = _make_safe_table_name(source_table)
    unique_id = workspace_table.split(CLEANING_SUFFIX, 1)[-1] if CLEANING_SUFFIX in workspace_table else uuid.uuid4().hex[:12]
    suffix = f"{SYNC_OBSERVED_SUFFIX}{unique_id}"
    return f"{safe_table[: max(1, MAX_IDENTIFIER_LENGTH - len(suffix))]}{suffix}"


def create_initial_snapshot(
    engine: Engine,
    source_db: str,
    source_table: str,
    snapshot_table: str,
) -> Tuple[bool, str, int]:
    """
    Creates an isolated baseline snapshot of the source table in MySQL.

    The snapshot captures the exact state of the source table at workspace creation.
    The source table is strictly read-only; only SELECT is executed against it.

    Args:
        engine: SQLAlchemy Engine.
        source_db: Database name.
        source_table: Production/source table.
        snapshot_table: Target snapshot table name.

    Returns:
        (success: bool, message: str, row_count: int)
    """
    if not engine or not source_db or not source_table or not snapshot_table:
        return False, "Invalid arguments provided for snapshot creation.", 0

    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names(schema=source_db)

        if source_table not in tables:
            return False, f"Source table '{source_table}' not found in database '{source_db}'.", 0

        quoted_source = _quote_table(source_db, source_table)
        quoted_snapshot = _quote_table(source_db, snapshot_table)

        # 1. Fetch source row count via read-only SELECT
        with engine.connect() as conn:
            cnt_res = conn.execute(text(f"SELECT COUNT(*) FROM {quoted_source}"))
            source_row_count = cnt_res.scalar() or 0

        # 2. If snapshot table already exists, check its row count or recreate
        if snapshot_table in tables:
            logger.info("Snapshot table '%s' already exists in '%s'.", snapshot_table, source_db)
            with engine.connect() as conn:
                res = conn.execute(text(f"SELECT COUNT(*) FROM {quoted_snapshot}"))
                existing_count = res.scalar() or 0
            return True, f"Snapshot table '{snapshot_table}' already exists.", existing_count

        # 3. Create snapshot table structure using CREATE TABLE LIKE
        with engine.connect() as conn:
            conn.execute(text(f"CREATE TABLE {quoted_snapshot} LIKE {quoted_source}"))
            # Snapshot updates participate in apply transactions; never inherit
            # a non-transactional source engine for internal tracking tables.
            conn.execute(text(f"ALTER TABLE {quoted_snapshot} ENGINE=InnoDB"))
            conn.commit()

        # 4. Populate snapshot data via INSERT INTO ... SELECT *
        with engine.connect() as conn:
            conn.execute(text(f"INSERT INTO {quoted_snapshot} SELECT * FROM {quoted_source}"))
            conn.commit()

        # 5. Verify row count
        with engine.connect() as conn:
            verify_res = conn.execute(text(f"SELECT COUNT(*) FROM {quoted_snapshot}"))
            snapshot_row_count = verify_res.scalar() or 0

        if snapshot_row_count != source_row_count:
            logger.warning(
                "Row count mismatch during snapshot creation: source=%d, snapshot=%d. Dropping inconsistent snapshot.",
                source_row_count,
                snapshot_row_count,
            )
            with engine.connect() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {quoted_snapshot}"))
                conn.commit()
            return False, f"Snapshot row count ({snapshot_row_count}) does not match source ({source_row_count}).", 0

        logger.info(
            "Baseline snapshot '%s' created successfully with %d rows.",
            snapshot_table,
            snapshot_row_count,
        )
        return True, f"Baseline snapshot created with {snapshot_row_count} records.", snapshot_row_count

    except SQLAlchemyError as exc:
        err_msg = f"Database error creating snapshot '{snapshot_table}': {str(exc)}"
        logger.error(err_msg)
        return False, err_msg, 0
    except Exception as exc:
        err_msg = f"Unexpected error creating snapshot '{snapshot_table}': {str(exc)}"
        logger.error(err_msg)
        return False, err_msg, 0


def update_snapshot_to_current(
    engine: Engine,
    source_db: str,
    source_table: str,
    snapshot_table: str,
) -> Tuple[bool, str]:
    """
    Refresh an internal snapshot table to match the current source observation.

    The synchronization service uses this for the latest-observed snapshot only.
    The approved snapshot advances row-by-row in the same transaction as applying
    explicitly approved changes to the Cleaning Workspace.

    Args:
        engine: SQLAlchemy Engine.
        source_db: Database name.
        source_table: Production/source table.
        snapshot_table: Snapshot table name.

    Returns:
        (success: bool, message: str)
    """
    if not engine or not source_db or not source_table or not snapshot_table:
        return False, "Invalid arguments for snapshot refresh."

    # Safety: Enforce snapshot naming guard
    if SYNC_SNAPSHOT_SUFFIX not in snapshot_table and SYNC_OBSERVED_SUFFIX not in snapshot_table:
        return False, f"Refusing to update table '{snapshot_table}': not a valid sync snapshot."

    quoted_source = _quote_table(source_db, source_table)
    quoted_snapshot = _quote_table(source_db, snapshot_table)

    try:
        with engine.connect() as conn:
            trans = conn.begin()
            try:
                # 1. Truncate snapshot data inside transaction
                conn.execute(text(f"DELETE FROM {quoted_snapshot}"))
                # 2. Copy current source table records
                conn.execute(text(f"INSERT INTO {quoted_snapshot} SELECT * FROM {quoted_source}"))
                trans.commit()
            except Exception:
                trans.rollback()
                raise

        logger.info("Baseline snapshot '%s' updated to current state.", snapshot_table)
        return True, f"Baseline snapshot '{snapshot_table}' updated successfully."

    except SQLAlchemyError as exc:
        err_msg = f"Database error updating snapshot '{snapshot_table}': {str(exc)}"
        logger.error(err_msg)
        return False, err_msg
    except Exception as exc:
        err_msg = f"Unexpected error updating snapshot '{snapshot_table}': {str(exc)}"
        logger.error(err_msg)
        return False, err_msg


def drop_snapshot(
    engine: Engine,
    database: str,
    snapshot_table: str,
) -> Tuple[bool, str]:
    """
    Safely drops a snapshot table from MySQL.

    Safety constraint:
    Strictly drops only internal tables using the approved or observed snapshot suffix.
    Never drops production source tables.

    Args:
        engine: SQLAlchemy Engine.
        database: Database name.
        snapshot_table: Snapshot table name to delete.

    Returns:
        (success: bool, message: str)
    """
    if not engine or not database or not snapshot_table:
        return False, "Invalid arguments for dropping snapshot."

    if SYNC_SNAPSHOT_SUFFIX not in snapshot_table and SYNC_OBSERVED_SUFFIX not in snapshot_table:
        return False, f"Refusing to drop table '{snapshot_table}': not a valid sync snapshot table."

    quoted_snapshot = _quote_table(database, snapshot_table)

    try:
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS {quoted_snapshot}"))
            conn.commit()

        logger.info("Snapshot table '%s' dropped successfully.", snapshot_table)
        return True, f"Snapshot table '{snapshot_table}' dropped successfully."

    except SQLAlchemyError as exc:
        err_msg = f"Error dropping snapshot table '{snapshot_table}': {str(exc)}"
        logger.error(err_msg)
        return False, err_msg
