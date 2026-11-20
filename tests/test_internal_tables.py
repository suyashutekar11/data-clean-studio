from unittest.mock import MagicMock, patch

from src.internal_tables import (
    filter_user_tables,
    is_internal_table,
    register_internal_table_marker,
    register_internal_table_prefix,
)
from src.metadata import MySQLMetadataInspector


def test_internal_table_registry_covers_existing_generated_names():
    names = [
        "employees",
        "employees__cleaning_37145c19325b",
        "employees__sync_snapshot_37145c19325b",
        "employees__sync_observed_37145c19325b",
        "__dataclean_sync_config",
        "__dataclean_sync_history",
        "__dataclean_sync_changes",
        "__dataclean_sync_pending",
        "_tmp_dedup_a1b2c3d4",
    ]

    assert filter_user_tables(names) == ["employees"]


def test_ordinary_words_do_not_make_a_table_internal():
    names = ["sync", "workspace", "cleaning", "metadata", "customer_sync_history"]

    assert filter_user_tables(names) == names


def test_registered_prefix_and_marker_are_filtered(monkeypatch):
    from src import internal_tables

    monkeypatch.setattr(internal_tables, "INTERNAL_TABLE_PREFIXES", list(internal_tables.INTERNAL_TABLE_PREFIXES))
    monkeypatch.setattr(internal_tables, "INTERNAL_TABLE_MARKERS", list(internal_tables.INTERNAL_TABLE_MARKERS))
    register_internal_table_prefix("__future_internal_")
    register_internal_table_marker("__future_snapshot_")

    assert is_internal_table("__future_internal_a7")
    assert is_internal_table("orders__future_snapshot_a7")
    assert filter_user_tables(["customers", "__future_internal_a7"]) == ["customers"]


def test_user_table_listing_filters_but_backend_listing_remains_complete():
    engine = MagicMock()
    all_tables = ["employees", "employees__sync_observed_123", "__dataclean_sync_config"]

    with patch.object(MySQLMetadataInspector, "get_tables", return_value=all_tables):
        assert MySQLMetadataInspector.get_tables(engine, "db") == all_tables
        assert MySQLMetadataInspector.get_user_tables(engine, "db") == ["employees"]
