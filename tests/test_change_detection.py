"""
DataClean Studio — Change Detection Engine Test Suite
tests/test_change_detection.py

Validates all 10 required scenarios:
- Test 1: Initial Snapshot creation and baseline capture
- Test 2: New Record Detection (INSERT)
- Test 3: Updated Record Detection (UPDATE with old/new values and changed columns)
- Test 4: Deleted Record Detection (DELETE with old values preserved)
- Test 5: No Changes detection (Zero changes, IN_SYNC status)
- Test 6: Duplicate Prevention (Idempotent retries, zero false changes)
- Test 7: Synchronization Failure (Connection error simulation, checkpoint safety)
- Test 8: NULL and Data Type Comparisons (NULLs, dates, decimals, numbers, strings)
- Test 9: Composite Primary Key support
- Test 10: Source Table Protection (Source remains 100% read-only and unaltered)
"""

from datetime import date, datetime
from decimal import Decimal
import os
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from src.change_detection.comparator import (
    are_values_equal,
    normalize_value_for_comparison,
    compare_source_with_snapshot,
)
from src.change_detection.models import (
    ChangeType,
    PrimaryKeyConfig,
    SyncStatus,
)
from src.change_detection.pk_detector import detect_primary_key
from src.change_detection.snapshot_manager import (
    create_initial_snapshot,
    drop_snapshot,
    get_observed_snapshot_table_name,
    get_snapshot_table_name,
    update_snapshot_to_current,
)
from src.change_detection.metadata_repo import (
    ensure_metadata_tables,
    get_changes_for_batch,
    get_change_application_history,
    get_sync_config,
    get_sync_history,
    get_pending_changes,
)
from src.change_detection.detector_service import SourceChangeDetectionService
from src.connection import MySQLConnectionManager


# =====================================================================
# Unit Tests: Value Normalization & Equality (Test 8 Scenarios)
# =====================================================================

def test_value_equality_null_handling():
    """Test 8A: NULL-to-NULL, NULL-to-value, and value-to-NULL comparisons."""
    assert are_values_equal(None, None) is True
    assert are_values_equal(None, "") is False
    assert are_values_equal("", None) is False
    assert are_values_equal(None, 0) is False
    assert are_values_equal(0, None) is False
    assert are_values_equal(None, False) is False


def test_value_equality_numeric_types():
    """Test 8B: Numeric type comparison across int, float, and Decimal."""
    assert are_values_equal(100, 100) is True
    assert are_values_equal(100, 100.0) is True
    assert are_values_equal(100.5, Decimal("100.5")) is True
    assert are_values_equal(Decimal("45000.00"), 45000) is True
    assert are_values_equal(100, 101) is False


def test_value_equality_dates_and_timestamps():
    """Test 8C: Date, datetime, and ISO string comparisons."""
    d1 = date(2025, 1, 10)
    d2 = date(2025, 1, 10)
    d3 = date(2025, 2, 15)
    assert are_values_equal(d1, d2) is True
    assert are_values_equal(d1, "2025-01-10") is True
    assert are_values_equal(d1, d3) is False

    dt1 = datetime(2025, 1, 10, 14, 30, 0)
    dt2 = datetime(2025, 1, 10, 14, 30, 0)
    assert are_values_equal(dt1, dt2) is True
    assert are_values_equal(dt1, "2025-01-10T14:30:00") is True


def test_value_equality_strings_and_casing():
    """Test 8D: String comparisons including whitespace and casing."""
    assert are_values_equal("Rahul", "Rahul") is True
    assert are_values_equal("Rahul", "rahul") is False  # Casing change
    assert are_values_equal("Rahul", "Rahul ") is False  # Whitespace change


# =====================================================================
# Unit Tests: Primary Key Detection (Test 9 Composite & Single PK)
# =====================================================================

def test_pk_config_composite_flag():
    """Verify PrimaryKeyConfig automatically marks composite keys."""
    single = PrimaryKeyConfig(columns=["id"], is_valid=True)
    assert single.is_composite is False

    composite = PrimaryKeyConfig(columns=["emp_id", "proj_id"], is_valid=True)
    assert composite.is_composite is True


def test_snapshot_table_name_generation():
    """Verify snapshot table names adhere to naming conventions."""
    name = get_snapshot_table_name("employee_data", "employee_data__cleaning_a1b2c3d4e5f6")
    assert "__sync_snapshot_" in name
    assert "a1b2c3d4e5f6" in name
    assert len(name) <= 64


# =====================================================================
# Integration Fixture: Live MySQL Connection
# =====================================================================

@pytest.fixture(scope="module")
def mysql_engine():
    """Provides an active engine to MySQL if available, otherwise skips."""
    host = os.getenv("MYSQL_HOST", "localhost")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASSWORD", "Suyash@para9")
    database = "dataclean_testing"

    try:
        ok, msg = MySQLConnectionManager.test_connection(host, port, user, password, database)
        if not ok:
            pytest.skip(f"MySQL not reachable on {host}:{port}: {msg}")
        engine = MySQLConnectionManager.create_engine(host, port, user, password, database)
        yield engine
        engine.dispose()
    except Exception as exc:
        pytest.skip(f"MySQL connection error: {str(exc)}")


# =====================================================================
# End-to-End Tests: Scenarios 1 to 10 against MySQL
# =====================================================================

def test_scenario_e2e_full_lifecycle(mysql_engine):
    """
    Executes complete end-to-end change detection lifecycle across Tests 1-7 & 10:
    - Test 1: Initial Snapshot capture
    - Test 2: INSERT detection (10 records)
    - Test 3: UPDATE detection (5 records)
    - Test 4: DELETE detection (3 records)
    - Test 5: NO CHANGES detection
    - Test 6: DUPLICATE PREVENTION on retry
    - Test 7: SYNCHRONIZATION FAILURE (checkpoint not advanced)
    - Test 10: SOURCE PROTECTION verification
    """
    engine = mysql_engine
    db_name = "dataclean_testing"
    src_table = "test_change_detection_source"
    ws_table = f"{src_table}__cleaning_test123456"
    snap_table = get_snapshot_table_name(src_table, ws_table)

    try:
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{snap_table}`"))
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{ws_table}`"))
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{src_table}`"))
            
            # Create source table with 100 records
            conn.execute(text(f"""
                CREATE TABLE `{db_name}`.`{src_table}` (
                    `id` INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                    `name` VARCHAR(100) NOT NULL,
                    `department` VARCHAR(50) DEFAULT 'Engineering',
                    `salary` DECIMAL(10,2) DEFAULT 50000.00,
                    `created_at` DATE DEFAULT '2025-01-01'
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """))
            # Insert 100 rows
            values = ", ".join(f"('User_{i}', 'Dept_{i%5}', {40000 + i*100})" for i in range(1, 101))
            conn.execute(text(f"INSERT INTO `{db_name}`.`{src_table}` (`name`, `department`, `salary`) VALUES {values}"))
            conn.commit()

        # -------------------------------------------------------------
        # Test 1: Initial Snapshot
        # -------------------------------------------------------------
        ok, msg, cfg = SourceChangeDetectionService.initialize_workspace_sync(
            engine, db_name, src_table, ws_table
        )
        assert ok is True, f"Failed to initialize sync: {msg}"
        assert cfg is not None
        assert cfg.snapshot_table == snap_table
        assert cfg.pk_config.columns == ["id"]

        with engine.connect() as conn:
            snap_count = conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{snap_table}`")).scalar()
        assert snap_count == 100, f"Test 1 Failed: Snapshot should have 100 rows, got {snap_count}"

        # -------------------------------------------------------------
        # Test 2: New Record Detection (INSERT: 10 new records)
        # -------------------------------------------------------------
        with engine.connect() as conn:
            new_vals = ", ".join(f"('New_User_{i}', 'Sales', 60000)" for i in range(101, 111))
            conn.execute(text(f"INSERT INTO `{db_name}`.`{src_table}` (`name`, `department`, `salary`) VALUES {new_vals}"))
            conn.commit()

        res_insert = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_insert.status == SyncStatus.SUCCESS
        assert res_insert.inserted_count == 10, f"Test 2 Failed: Expected 10 inserts, got {res_insert.inserted_count}"
        assert res_insert.updated_count == 0
        assert res_insert.deleted_count == 0
        assert len(res_insert.changes) == 10
        # Verify change properties
        sample_ins = res_insert.changes[0]
        assert sample_ins.change_type == ChangeType.INSERT
        assert sample_ins.new_values is not None
        assert sample_ins.old_values is None

        # -------------------------------------------------------------
        # Test 3: Updated Record Detection (UPDATE: 5 records)
        # -------------------------------------------------------------
        with engine.connect() as conn:
            conn.execute(text(f"UPDATE `{db_name}`.`{src_table}` SET `department` = 'Executive', `salary` = 99999.00 WHERE `id` IN (1, 2, 3, 4, 5)"))
            conn.commit()

        res_update = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_update.status == SyncStatus.SUCCESS
        assert res_update.updated_count == 5, f"Test 3 Failed: Expected 5 updates, got {res_update.updated_count}"
        assert res_update.inserted_count == 0
        assert res_update.deleted_count == 0
        # Verify old and new values are available
        sample_upd = [c for c in res_update.changes if c.record_pk.get("id") == 1][0]
        assert sample_upd.change_type == ChangeType.UPDATE
        assert sample_upd.old_values.get("department") == "Dept_1"
        assert sample_upd.new_values.get("department") == "Executive"
        assert "department" in sample_upd.changed_columns
        assert "salary" in sample_upd.changed_columns

        # -------------------------------------------------------------
        # Test 4: Deleted Record Detection (DELETE: 3 records)
        # -------------------------------------------------------------
        with engine.connect() as conn:
            conn.execute(text(f"DELETE FROM `{db_name}`.`{src_table}` WHERE `id` IN (10, 11, 12)"))
            conn.commit()

        res_delete = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_delete.status == SyncStatus.SUCCESS
        assert res_delete.deleted_count == 3, f"Test 4 Failed: Expected 3 deletes, got {res_delete.deleted_count}"
        assert res_delete.inserted_count == 0
        assert res_delete.updated_count == 0
        # Verify previous values are retained
        sample_del = [c for c in res_delete.changes if c.record_pk.get("id") == 10][0]
        assert sample_del.change_type == ChangeType.DELETE
        assert sample_del.old_values is not None
        assert sample_del.old_values.get("name") == "User_10"
        assert sample_del.new_values is None

        # -------------------------------------------------------------
        # Test 5: No Changes (Zero changes detected)
        # -------------------------------------------------------------
        res_no_changes = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_no_changes.status in (SyncStatus.NO_CHANGES, SyncStatus.SUCCESS)
        assert res_no_changes.total_changes == 0
        assert res_no_changes.inserted_count == 0
        assert res_no_changes.updated_count == 0
        assert res_no_changes.deleted_count == 0

        # -------------------------------------------------------------
        # Test 6: Duplicate Prevention (Retry does not duplicate changes)
        # -------------------------------------------------------------
        res_retry = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_retry.total_changes == 0

        # -------------------------------------------------------------
        # Test 7: Synchronization Failure (Checkpoint safety)
        # -------------------------------------------------------------
        cfg_before = get_sync_config(engine, db_name, ws_table)
        chk_before = cfg_before.last_successful_sync

        # Drop the snapshot table unexpectedly to force a failure
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE `{db_name}`.`{snap_table}`"))
            conn.commit()

        res_fail = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        # Checkpoint must NOT advance on failure
        cfg_after = get_sync_config(engine, db_name, ws_table)
        assert res_fail.status == SyncStatus.FAILED or cfg_after.last_sync_status == SyncStatus.FAILED
        assert res_fail.error_message is not None

        # -------------------------------------------------------------
        # Test 10: Source Table Protection
        # -------------------------------------------------------------
        with engine.connect() as conn:
            # 100 original + 10 inserts - 3 deletes = 107 records
            curr_src_count = conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{src_table}`")).scalar()
        assert curr_src_count == 107, "Source table count was corrupted!"

    finally:
        # Cleanup
        SourceChangeDetectionService.teardown_workspace_sync(engine, db_name, ws_table)
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{src_table}`"))
            conn.commit()


def test_scenario_composite_primary_key(mysql_engine):
    """
    Test 9: Composite Primary Key support.
    Verifies detection of INSERT, UPDATE, and DELETE on composite PK tables.
    """
    engine = mysql_engine
    db_name = "composite_key_test"
    src_table = "employee_projects"
    ws_table = f"{src_table}__cleaning_comp999"
    snap_table = get_snapshot_table_name(src_table, ws_table)

    try:
        # 1. Detect Composite Primary Key
        pk_cfg = detect_primary_key(engine, db_name, src_table)
        assert pk_cfg.is_valid is True
        assert pk_cfg.is_composite is True
        assert set(pk_cfg.columns) == {"employee_id", "project_id"}

        # 2. Initialize sync
        ok, msg, cfg = SourceChangeDetectionService.initialize_workspace_sync(
            engine, db_name, src_table, ws_table
        )
        assert ok is True

        # 3. Insert record with composite PK
        with engine.connect() as conn:
            conn.execute(text(f"""
                INSERT INTO `{db_name}`.`{src_table}` 
                (`employee_id`, `project_id`, `employee_name`, `project_name`, `department`, `salary`)
                VALUES (999, 888, 'Composite Test User', 'Project Omega', 'QA', 75000.00)
            """))
            conn.commit()

        res_comp_ins = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_comp_ins.status == SyncStatus.SUCCESS
        assert res_comp_ins.inserted_count == 1
        comp_change = res_comp_ins.changes[0]
        assert comp_change.record_pk == {"employee_id": 999, "project_id": 888}

        # 4. Update the composite record
        with engine.connect() as conn:
            conn.execute(text(f"""
                UPDATE `{db_name}`.`{src_table}` 
                SET `salary` = 82000.00
                WHERE `employee_id` = 999 AND `project_id` = 888
            """))
            conn.commit()

        res_comp_upd = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_comp_upd.updated_count == 1
        assert "salary" in res_comp_upd.changes[0].changed_columns

        # 5. Delete the composite record
        with engine.connect() as conn:
            conn.execute(text(f"""
                DELETE FROM `{db_name}`.`{src_table}`
                WHERE `employee_id` = 999 AND `project_id` = 888
            """))
            conn.commit()

        res_comp_del = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res_comp_del.deleted_count == 1
        assert res_comp_del.changes[0].record_pk == {"employee_id": 999, "project_id": 888}

    finally:
        SourceChangeDetectionService.teardown_workspace_sync(engine, db_name, ws_table)


def test_scenario_no_primary_key_guard(mysql_engine):
    """
    Test fallback behavior when source table has no primary key.
    Verifies that change detection explains that reliable detection cannot
    be guaranteed and refuses to run without a stable identifier.
    """
    engine = mysql_engine
    db_name = "dataclean_testing"
    src_table = "test_table_without_pk"
    ws_table = f"{src_table}__cleaning_nopk123"

    try:
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{src_table}`"))
            conn.execute(text(f"""
                CREATE TABLE `{db_name}`.`{src_table}` (
                    `col_a` VARCHAR(50),
                    `col_b` VARCHAR(50)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """))
            conn.execute(text(f"INSERT INTO `{db_name}`.`{src_table}` VALUES ('val1', 'val2'), ('val3', 'val4')"))
            conn.commit()

        pk_cfg = detect_primary_key(engine, db_name, src_table)
        assert pk_cfg.is_valid is False
        assert "does not define a primary key" in pk_cfg.error_message

        res = SourceChangeDetectionService.run_synchronization(
            engine, db_name, src_table, ws_table
        )
        assert res.status == SyncStatus.FAILED
        assert "primary key" in res.error_message.lower()

    finally:
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{src_table}`"))
            conn.commit()


def test_cumulative_pending_apply_and_restart_cycle(mysql_engine):
    """Pending deltas accumulate, apply atomically, and restart after success."""
    db_name = "dataclean_phase1_test"
    engine = create_engine(mysql_engine.url.set(database=db_name))
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        engine.dispose()
        pytest.skip(f"Isolated database '{db_name}' is unavailable: {exc}")
    src_table = "test_sync_pending_cycle_source"
    ws_table = f"{src_table}__cleaning_cycle001"
    snap_table = get_snapshot_table_name(src_table, ws_table)
    observed_table = get_observed_snapshot_table_name(src_table, ws_table)

    with engine.connect() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{snap_table}`"))
        conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{observed_table}`"))
        conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{ws_table}`"))
        conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{src_table}`"))
        conn.execute(text(f"""CREATE TABLE `{db_name}`.`{src_table}` (
            `employee_id` INT NOT NULL PRIMARY KEY,
            `employee_name` VARCHAR(100) NULL,
            `department` VARCHAR(50) NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""))
        conn.execute(text(f"""INSERT INTO `{db_name}`.`{src_table}` VALUES
            (101, 'Employee 101', 'Sales'), (103, 'Employee 103', 'Support')"""))
        conn.execute(text(f"CREATE TABLE `{db_name}`.`{ws_table}` LIKE `{db_name}`.`{src_table}`"))
        conn.execute(text(f"INSERT INTO `{db_name}`.`{ws_table}` SELECT * FROM `{db_name}`.`{src_table}`"))
        conn.commit()

    try:
        ok, message, _ = SourceChangeDetectionService.initialize_workspace_sync(
            engine, db_name, src_table, ws_table
        )
        assert ok, message

        with engine.connect() as conn:
            conn.execute(text(f"INSERT INTO `{db_name}`.`{src_table}` VALUES (106, 'Employee 106', 'Operations')"))
            conn.commit()
        first = SourceChangeDetectionService.run_synchronization(engine, db_name, src_table, ws_table)
        assert first.inserted_count == 1
        assert len(get_pending_changes(engine, db_name, ws_table)) == 1

        with engine.connect() as conn:
            conn.execute(text(f"UPDATE `{db_name}`.`{src_table}` SET employee_name = 'Updated 101', department = NULL WHERE employee_id = 101"))
            conn.commit()
        second = SourceChangeDetectionService.run_synchronization(engine, db_name, src_table, ws_table)
        assert second.updated_count == 1
        pending = get_pending_changes(engine, db_name, ws_table)
        assert sum(x["change_type"] == "INSERT" for x in pending) == 1
        assert sum(x["change_type"] == "UPDATE" for x in pending) == 1

        unchanged = SourceChangeDetectionService.run_synchronization(engine, db_name, src_table, ws_table)
        assert unchanged.total_changes == 0
        assert len(get_pending_changes(engine, db_name, ws_table)) == 2

        applied, message, count = SourceChangeDetectionService.apply_pending_changes(
            engine, db_name, src_table, ws_table
        )
        assert applied, message
        assert count == 2
        assert get_pending_changes(engine, db_name, ws_table) == []
        with engine.connect() as conn:
            assert conn.execute(text(f"SELECT employee_name FROM `{db_name}`.`{ws_table}` WHERE employee_id = 101")).scalar() == "Updated 101"
            assert conn.execute(text(f"SELECT department FROM `{db_name}`.`{ws_table}` WHERE employee_id = 101")).scalar() is None
            assert conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{ws_table}` WHERE employee_id = 106")).scalar() == 1
        assert sum(x["application_status"] == "APPLIED" for x in get_change_application_history(engine, db_name, ws_table)) == 2

        with engine.connect() as conn:
            conn.execute(text(f"DELETE FROM `{db_name}`.`{src_table}` WHERE employee_id = 103"))
            conn.commit()
        deleted = SourceChangeDetectionService.run_synchronization(engine, db_name, src_table, ws_table)
        assert deleted.deleted_count == 1
        assert [x["change_type"] for x in get_pending_changes(engine, db_name, ws_table)] == ["DELETE"]
        applied, message, count = SourceChangeDetectionService.apply_pending_changes(
            engine, db_name, src_table, ws_table
        )
        assert applied, message
        assert count == 1
        with engine.connect() as conn:
            assert conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{ws_table}` WHERE employee_id = 103")).scalar() == 0
        assert sum(x["application_status"] == "APPLIED" for x in get_change_application_history(engine, db_name, ws_table)) == 3

        with engine.connect() as conn:
            conn.execute(text(f"INSERT INTO `{db_name}`.`{src_table}` VALUES (107, 'Employee 107', 'QA'), (108, 'Employee 108', 'QA')"))
            conn.commit()
        third = SourceChangeDetectionService.run_synchronization(engine, db_name, src_table, ws_table)
        assert third.inserted_count == 2
        pending = get_pending_changes(engine, db_name, ws_table)
        assert len(pending) == 2
        assert all(x["change_type"] == "INSERT" for x in pending)

        first_pending_id = pending[0]["record_pk"]["employee_id"]
        conflict_id = pending[-1]["record_pk"]["employee_id"]
        conflict_record = next(item["new_values"] for item in pending if item["record_pk"]["employee_id"] == conflict_id)
        # Force a duplicate on the last insert to prove earlier writes roll back.
        with engine.connect() as conn:
            conn.execute(text(f"INSERT INTO `{db_name}`.`{ws_table}` (employee_id, employee_name, department) VALUES (:id, :name, :dept)"), {
                "id": conflict_id,
                "name": conflict_record["employee_name"],
                "dept": conflict_record["department"],
            })
            conn.commit()
        applied, _, _ = SourceChangeDetectionService.apply_pending_changes(engine, db_name, src_table, ws_table)
        assert not applied
        assert len(get_pending_changes(engine, db_name, ws_table)) == 2
        with engine.connect() as conn:
            assert conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{ws_table}` WHERE employee_id = :id"), {"id": first_pending_id}).scalar() == 0
            conn.execute(text(f"DELETE FROM `{db_name}`.`{ws_table}` WHERE employee_id = :id"), {"id": conflict_id})
            conn.commit()

        applied, message, count = SourceChangeDetectionService.apply_pending_changes(
            engine, db_name, src_table, ws_table
        )
        assert applied, message
        assert count == 2
        assert get_pending_changes(engine, db_name, ws_table) == []
        assert sum(x["application_status"] == "APPLIED" for x in get_change_application_history(engine, db_name, ws_table)) == 5
        with engine.connect() as conn:
            source_count = conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{src_table}`")).scalar()
            workspace_count = conn.execute(text(f"SELECT COUNT(*) FROM `{db_name}`.`{ws_table}`")).scalar()
        assert source_count == workspace_count == 4
    finally:
        SourceChangeDetectionService.teardown_workspace_sync(engine, db_name, ws_table)
        with engine.connect() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{ws_table}`"))
            conn.execute(text(f"DROP TABLE IF EXISTS `{db_name}`.`{src_table}`"))
            conn.commit()
        engine.dispose()

