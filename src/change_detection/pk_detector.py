"""
DataClean Studio — Primary Key Identification Utility
src/change_detection/pk_detector.py

Identifies and validates single-column and composite primary keys
for source tables via SQLAlchemy metadata inspection.
"""

from __future__ import annotations

import logging
from typing import List, Optional
from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.change_detection.models import PrimaryKeyConfig

logger = logging.getLogger(__name__)


def detect_primary_key(
    engine: Engine,
    database: str,
    table_name: str,
) -> PrimaryKeyConfig:
    """
    Discovers and validates the primary key definition for a table in MySQL.

    Supports:
    - Single-column primary keys (e.g., ['employee_id'])
    - Composite primary keys (e.g., ['employee_id', 'project_id'])

    Fallback:
    - If no primary key exists, inspects unique constraints with non-nullable columns.
    - If no stable identifier is found, returns an invalid PrimaryKeyConfig with
      a descriptive error message explaining why reliable change detection cannot proceed.

    Args:
        engine: Active SQLAlchemy Engine.
        database: Database/schema name.
        table_name: Source table name.

    Returns:
        PrimaryKeyConfig instance describing the discovered primary key.
    """
    if not engine or not database or not table_name:
        return PrimaryKeyConfig(
            columns=[],
            is_valid=False,
            error_message="Invalid connection engine, database, or table name specified.",
        )

    try:
        inspector = inspect(engine)
        
        # Verify table exists in the schema
        tables = inspector.get_table_names(schema=database)
        if table_name not in tables:
            return PrimaryKeyConfig(
                columns=[],
                is_valid=False,
                error_message=f"Source table '{table_name}' does not exist in database '{database}'.",
            )

        # 1. Inspect explicit primary key constraint
        pk_constraint = inspector.get_pk_constraint(table_name, schema=database) or {}
        pk_cols = pk_constraint.get("constrained_columns", [])

        if pk_cols:
            cols = [str(c) for c in pk_cols if c]
            is_composite = len(cols) > 1
            logger.info(
                "Discovered primary key for '%s.%s': %s (Composite: %s)",
                database,
                table_name,
                cols,
                is_composite,
            )
            return PrimaryKeyConfig(
                columns=cols,
                is_composite=is_composite,
                is_valid=True,
            )

        # 2. Fallback: Check for unique constraints whose columns are NOT NULL
        columns_info = {c["name"]: c for c in inspector.get_columns(table_name, schema=database)}
        unique_constraints = inspector.get_unique_constraints(table_name, schema=database) or []

        for uq in unique_constraints:
            uq_cols = uq.get("column_names", [])
            if uq_cols:
                # Verify all columns in this unique constraint are non-nullable
                all_not_null = all(
                    not columns_info.get(c, {}).get("nullable", True)
                    for c in uq_cols
                )
                if all_not_null:
                    cols = [str(c) for c in uq_cols]
                    logger.warning(
                        "Table '%s.%s' has no primary key, but a valid non-nullable UNIQUE constraint was found: %s",
                        database,
                        table_name,
                        cols,
                    )
                    return PrimaryKeyConfig(
                        columns=cols,
                        is_composite=len(cols) > 1,
                        is_valid=True,
                    )

        # 3. No reliable primary key or unique key found
        msg = (
            f"Source table '{table_name}' does not define a primary key or unique identifier. "
            f"Reliable change detection (INSERT, UPDATE, DELETE) cannot be guaranteed without a primary key. "
            f"Please define a PRIMARY KEY on '{table_name}' or select another table."
        )
        logger.warning(msg)
        return PrimaryKeyConfig(
            columns=[],
            is_valid=False,
            error_message=msg,
        )

    except SQLAlchemyError as exc:
        err_msg = f"Database error discovering primary key for '{database}.{table_name}': {str(exc)}"
        logger.error(err_msg)
        return PrimaryKeyConfig(
            columns=[],
            is_valid=False,
            error_message=err_msg,
        )
    except Exception as exc:
        err_msg = f"Unexpected error discovering primary key for '{database}.{table_name}': {str(exc)}"
        logger.error(err_msg)
        return PrimaryKeyConfig(
            columns=[],
            is_valid=False,
            error_message=err_msg,
        )
