"""
DataClean Studio — Record Comparison Utility
src/change_detection/comparator.py

Executes row-level comparison between current source table and baseline snapshot:
- Detects INSERTs (new primary keys in source)
- Detects DELETEs (missing primary keys in source)
- Detects UPDATEs (identical primary keys with modified column values)
- Handles NULLs, numeric types, strings, decimals, and dates/timestamps deterministically.
- Supports single-column and composite primary keys.
"""

from __future__ import annotations

import datetime
from decimal import Decimal
import logging
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple
import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.change_detection.models import (
    ChangeType,
    PrimaryKeyConfig,
    RecordChange,
)
from src.staging import _quote_table

logger = logging.getLogger(__name__)


def normalize_value_for_comparison(val: Any) -> Any:
    """
    Normalizes a value for deterministic equality comparison.
    - Treats None, np.nan, pd.NA, pd.NaT as None.
    - Normalizes dates, times, and timestamps to ISO strings.
    - Converts Decimals and floats with matching numeric representations.
    - Converts bytes to strings if decodable.
    """
    if val is None:
        return None

    # Handle pandas / numpy missing representations
    if pd.isna(val):
        return None

    # Handle dates, datetimes, timestamps
    if isinstance(val, (datetime.datetime, datetime.date, pd.Timestamp)):
        return val.isoformat()

    if isinstance(val, (datetime.time,)):
        return val.isoformat()

    # Handle Decimal numbers
    if isinstance(val, Decimal):
        # Convert to string or normalize
        return str(val.normalize() if hasattr(val, "normalize") else val)

    # Handle bytes
    if isinstance(val, bytes):
        try:
            return val.decode("utf-8")
        except Exception:
            return val.hex()

    return val


def are_values_equal(val1: Any, val2: Any) -> bool:
    """
    Deterministically evaluates whether two database column values are equal.

    Rules:
    - None == None -> True
    - None != <any value> -> False
    - Handles numeric comparisons (int vs float vs Decimal)
    - Handles date/datetime comparisons
    - Exact string comparison
    """
    norm1 = normalize_value_for_comparison(val1)
    norm2 = normalize_value_for_comparison(val2)

    if norm1 is None and norm2 is None:
        return True
    if norm1 is None or norm2 is None:
        return False

    # Exact equality
    if norm1 == norm2:
        return True

    # Numeric tolerance for floats/decimals (e.g. 10.0 == 10)
    try:
        if isinstance(norm1, (int, float, Decimal)) and isinstance(norm2, (int, float, Decimal)):
            return float(norm1) == float(norm2)
        # Attempt string-to-float if one is float/int and the other is numeric string
        if isinstance(norm1, (int, float)) and isinstance(norm2, str):
            return float(norm1) == float(norm2)
        if isinstance(norm2, (int, float)) and isinstance(norm1, str):
            return float(norm1) == float(norm2)
    except (ValueError, TypeError, OverflowError):
        pass

    return False


def build_pk_tuple(row: Dict[str, Any], pk_cols: List[str]) -> Tuple[Any, ...]:
    """Extracts a hashable tuple representation of the primary key for a row."""
    return tuple(normalize_value_for_comparison(row.get(col)) for col in pk_cols)


def build_pk_dict(row: Dict[str, Any], pk_cols: List[str]) -> Dict[str, Any]:
    """Builds a structured dictionary of primary key column names and raw values."""
    return {col: row.get(col) for col in pk_cols}


def compare_source_with_snapshot(
    engine: Engine,
    source_db: str,
    source_table: str,
    snapshot_table: str,
    pk_config: PrimaryKeyConfig,
    batch_id: str,
    workspace_table: str,
) -> Tuple[List[RecordChange], Dict[str, int]]:
    """
    Performs full delta comparison between the live source table and the baseline snapshot.

    Reads both tables via read-only SELECT and identifies:
    - INSERTs: Keys in source not in snapshot
    - DELETEs: Keys in snapshot not in source
    - UPDATEs: Keys in both where one or more non-PK column values changed

    Args:
        engine: SQLAlchemy Engine
        source_db: Database name
        source_table: Production/source table
        snapshot_table: Snapshot table name
        pk_config: PrimaryKeyConfig containing PK column list
        batch_id: Unique batch execution ID
        workspace_table: Associated workspace table identifier

    Returns:
        (changes: List[RecordChange], counts: Dict[str, int])
    """
    if not pk_config.is_valid or not pk_config.columns:
        raise ValueError(
            f"Cannot perform change detection on '{source_table}': {pk_config.error_message or 'No primary key.'}"
        )

    pk_cols = pk_config.columns
    quoted_source = _quote_table(source_db, source_table)
    quoted_snapshot = _quote_table(source_db, snapshot_table)

    try:
        # Read all rows from live source and baseline snapshot
        with engine.connect() as conn:
            df_source = pd.read_sql_query(text(f"SELECT * FROM {quoted_source}"), conn)
            df_snapshot = pd.read_sql_query(text(f"SELECT * FROM {quoted_snapshot}"), conn)

        # Convert to list of dicts (handling NaN as None)
        source_records = df_source.replace({np.nan: None}).to_dict(orient="records")
        snapshot_records = df_snapshot.replace({np.nan: None}).to_dict(orient="records")

        # Non-PK columns to track for updates
        all_cols = list(df_source.columns)
        tracked_cols = [c for c in all_cols if c not in pk_cols and not c.startswith("__")]

        # Index records by PK tuple
        source_map: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
        for r in source_records:
            pk_val = build_pk_tuple(r, pk_cols)
            source_map[pk_val] = r

        snapshot_map: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
        for r in snapshot_records:
            pk_val = build_pk_tuple(r, pk_cols)
            snapshot_map[pk_val] = r

        source_keys: Set[Tuple[Any, ...]] = set(source_map.keys())
        snapshot_keys: Set[Tuple[Any, ...]] = set(snapshot_map.keys())

        changes: List[RecordChange] = []
        counts = {"inserted": 0, "updated": 0, "deleted": 0}

        # 1. Detect INSERTs: Present in source, absent in snapshot
        insert_keys = source_keys - snapshot_keys
        for pk_val in insert_keys:
            rec = source_map[pk_val]
            change = RecordChange(
                change_id=uuid.uuid4().hex[:16],
                sync_batch_id=batch_id,
                workspace_table=workspace_table,
                change_type=ChangeType.INSERT,
                record_pk=build_pk_dict(rec, pk_cols),
                old_values=None,
                new_values=rec,
                changed_columns=[],
            )
            changes.append(change)
            counts["inserted"] += 1

        # 2. Detect DELETEs: Present in snapshot, absent in source
        delete_keys = snapshot_keys - source_keys
        for pk_val in delete_keys:
            rec = snapshot_map[pk_val]
            change = RecordChange(
                change_id=uuid.uuid4().hex[:16],
                sync_batch_id=batch_id,
                workspace_table=workspace_table,
                change_type=ChangeType.DELETE,
                record_pk=build_pk_dict(rec, pk_cols),
                old_values=rec,
                new_values=None,
                changed_columns=[],
            )
            changes.append(change)
            counts["deleted"] += 1

        # 3. Detect UPDATEs: Present in both, check tracked columns
        common_keys = source_keys & snapshot_keys
        for pk_val in common_keys:
            src_row = source_map[pk_val]
            snp_row = snapshot_map[pk_val]

            modified_cols: List[str] = []
            for col in tracked_cols:
                val_src = src_row.get(col)
                val_snp = snp_row.get(col)
                if not are_values_equal(val_src, val_snp):
                    modified_cols.append(col)

            if modified_cols:
                change = RecordChange(
                    change_id=uuid.uuid4().hex[:16],
                    sync_batch_id=batch_id,
                    workspace_table=workspace_table,
                    change_type=ChangeType.UPDATE,
                    record_pk=build_pk_dict(src_row, pk_cols),
                    old_values=snp_row,
                    new_values=src_row,
                    changed_columns=modified_cols,
                )
                changes.append(change)
                counts["updated"] += 1

        logger.info(
            "Change detection for '%s.%s' complete: %d inserts, %d updates, %d deletes.",
            source_db,
            source_table,
            counts["inserted"],
            counts["updated"],
            counts["deleted"],
        )

        return changes, counts

    except SQLAlchemyError as exc:
        err = f"Database error during change detection comparison: {str(exc)}"
        logger.error(err)
        raise RuntimeError(err) from exc
    except Exception as exc:
        err = f"Unexpected error during change detection comparison: {str(exc)}"
        logger.error(err)
        raise RuntimeError(err) from exc
