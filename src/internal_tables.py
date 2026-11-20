"""Central registry for DataClean Studio generated database table names.

Backend metadata access intentionally remains unfiltered. User-facing table
selectors can use :func:`is_internal_table` or :func:`filter_user_tables`.
New global internal tables should use the ``__dataclean_`` prefix; generated
table families with a source-table prefix should register a distinctive marker.
"""

from __future__ import annotations

from typing import Iterable, List


# Reserved global prefixes and distinctive markers used by generated names.
# Do not add ordinary words such as "sync" or "workspace" here.
INTERNAL_TABLE_PREFIXES: List[str] = ["__dataclean_", "_tmp_dedup_"]
INTERNAL_TABLE_MARKERS: List[str] = [
    "__cleaning_",
    "__sync_snapshot_",
    "__sync_observed_",
]


def register_internal_table_prefix(prefix: str) -> None:
    """Register a reserved prefix for future DataClean Studio tables."""
    normalized = prefix.strip().casefold()
    if not normalized:
        raise ValueError("Internal table prefix must not be empty.")
    if normalized not in {item.casefold() for item in INTERNAL_TABLE_PREFIXES}:
        INTERNAL_TABLE_PREFIXES.append(prefix.strip())


def register_internal_table_marker(marker: str) -> None:
    """Register a distinctive marker found in generated table names."""
    normalized = marker.strip().casefold()
    if not normalized:
        raise ValueError("Internal table marker must not be empty.")
    if normalized not in {item.casefold() for item in INTERNAL_TABLE_MARKERS}:
        INTERNAL_TABLE_MARKERS.append(marker.strip())


def is_internal_table(table_name: str) -> bool:
    """Return whether *table_name* matches a reserved internal name."""
    normalized = table_name.casefold()
    has_reserved_prefix = any(
        normalized.startswith(prefix.casefold()) for prefix in INTERNAL_TABLE_PREFIXES
    )
    has_reserved_marker = any(
        marker.casefold() in normalized for marker in INTERNAL_TABLE_MARKERS
    )
    return has_reserved_prefix or has_reserved_marker


def filter_user_tables(table_names: Iterable[str]) -> List[str]:
    """Return visible user tables while preserving input order."""
    return [table for table in table_names if not is_internal_table(table)]
