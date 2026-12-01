"""
DataClean Studio — Source Data Change Detection and Synchronization View
ui/source_sync_view.py

Presents a modern, intuitive, enterprise-grade interface for:
- Viewing source table and baseline snapshot configurations.
- Triggering on-demand incremental change detection runs.
- Inspecting real-time results (INSERT, UPDATE, DELETE counts).
- Reviewing detailed changed columns, old values, and new values.
- Examining synchronization batch audit history.
"""

from __future__ import annotations

import html
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import pandas as pd
import streamlit as st
from sqlalchemy.engine import Engine

from src.change_detection.detector_service import SourceChangeDetectionService
from src.change_detection.models import ChangeType, SyncStatus
from src.change_detection.metadata_repo import (
    get_changes_for_batch,
    get_change_application_history,
    get_sync_config,
    get_sync_history,
    get_pending_changes,
    update_monitoring_settings,
)
from src.change_detection.pk_detector import detect_primary_key
from ui.components import (
    render_alert,
    render_badge,
    render_data_table,
    render_html,
    render_metric_card,
    render_section_header,
)

MONITORING_INTERVAL_OPTIONS = (30, 60, 120, 300, 600)
logger = logging.getLogger(__name__)


def get_source_sync_css() -> str:
    """Scoped CSS for Source Synchronization interface matching teal glassmorphism theme."""
    return """
    <style>
    .sync-header-box {
        background: #FFFFFF;
        border: 1px solid #D0E1FD;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 20px;
        box-shadow: 0 1px 3px rgba(37, 99, 235, 0.04);
    }
    .sync-header-title {
        font-size: 18px;
        font-weight: 700;
        color: #0F172A;
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 4px;
    }
    .sync-header-desc {
        font-size: 13px;
        color: #475569;
        margin-bottom: 14px;
        line-height: 1.5;
    }
    .sync-meta-strip {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 16px;
        padding-top: 10px;
        border-top: 1px solid #EEF2F6;
        font-size: 13px;
    }
    .sync-meta-item {
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .sync-meta-label {
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        font-size: 11px;
        letter-spacing: 0.03em;
    }
    .sync-meta-val {
        font-weight: 600;
        color: #0F172A;
        font-family: monospace;
        font-size: 12.5px;
    }
    .sync-pill-success {
        background: #ECFDF5;
        color: #047857;
        border: 1px solid #A7F3D0;
        padding: 3px 10px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.04em;
    }
    .sync-pill-warning {
        background: #FFFBEB;
        color: #B45309;
        border: 1px solid #FDE68A;
        padding: 3px 10px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.04em;
    }
    .sync-pill-danger {
        background: #FEF2F2;
        color: #B91C1C;
        border: 1px solid #FECACA;
        padding: 3px 10px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.04em;
    }
    .change-badge-insert {
        background: #ECFDF5;
        color: #059669;
        border: 1px solid #A7F3D0;
        padding: 2px 8px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 11px;
    }
    .change-badge-update {
        background: #FEF3C7;
        color: #D97706;
        border: 1px solid #FDE68A;
        padding: 2px 8px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 11px;
    }
    .change-badge-delete {
        background: #FEE2E2;
        color: #DC2626;
        border: 1px solid #FECACA;
        padding: 2px 8px;
        border-radius: 4px;
        font-weight: 700;
        font-size: 11px;
    }
    </style>
    """


def _run_source_sync_callback(
    engine: Engine,
    db_name: str,
    tbl_name: str,
    working_tbl: str,
) -> None:
    """Run one synchronization check and persist its result for the next render."""
    try:
        with st.spinner("Analyzing source table changes and comparing against baseline snapshot..."):
            result = SourceChangeDetectionService.run_synchronization(
                engine,
                db_name,
                tbl_name,
                working_tbl,
            )
        st.session_state["latest_sync_result"] = result
        if result.status in (SyncStatus.SUCCESS, SyncStatus.NO_CHANGES):
            if result.total_changes == 0:
                st.session_state["latest_sync_notice"] = (
                    "success",
                    "Source synchronization complete: In sync (0 changes detected).",
                )
            else:
                st.session_state["latest_sync_notice"] = (
                    "success",
                    f"Source synchronization complete: {result.total_changes} changes detected!",
                )
        else:
            st.session_state["latest_sync_notice"] = (
                "error",
                f"Synchronization error: {result.error_message}",
            )
    except Exception as exc:
        st.session_state["latest_sync_notice"] = (
            "error",
            f"Synchronization error: {exc}",
        )


def _render_sync_notice() -> None:
    """Render and clear the one-time message produced by the sync callback."""
    notice = st.session_state.pop("latest_sync_notice", None)
    if not notice:
        return
    level, message = notice
    if level == "success":
        st.toast(message)
    else:
        st.error(message)


def _render_apply_notice() -> None:
    """Render the one-time acknowledgement produced by a selective apply."""
    notice = st.session_state.pop("latest_apply_notice", None)
    if not notice:
        return
    level, message = notice
    if level == "success":
        st.toast(message, icon=":material/check_circle:", duration=2)
    else:
        st.toast(message, icon=":material/error:", duration=2)


def _set_visible_pending_selection(
    visible_change_ids: List[str],
    selection_state_key: str,
    editor_state_key: str,
    select_all_key: str,
) -> None:
    """Select or clear the currently filtered pending rows."""
    selected_ids = set(st.session_state.get(selection_state_key, []))
    if st.session_state.get(select_all_key, False):
        selected_ids.update(visible_change_ids)
    else:
        selected_ids.difference_update(visible_change_ids)
    st.session_state[selection_state_key] = list(selected_ids)
    # Rebuild the editor from the updated selection on the next script run.
    st.session_state.pop(editor_state_key, None)


def _save_monitoring_settings(
    engine: Engine,
    database: str,
    workspace_table: str,
    enabled_key: str,
    interval_key: str,
    error_key: str,
) -> None:
    """Persist monitoring controls for the active workspace."""
    try:
        update_monitoring_settings(
            engine,
            database,
            workspace_table,
            bool(st.session_state.get(enabled_key, False)),
            int(st.session_state.get(interval_key, 60)),
        )
        st.session_state.pop(error_key, None)
    except Exception as exc:
        logger.exception("Could not save source monitoring settings for '%s'.", workspace_table)
        st.session_state[error_key] = f"Could not save monitoring settings: {exc}"


def _render_monitoring_status(config: Any, local_error: Optional[str] = None) -> None:
    """Render monitoring status and the last automatic detection summary."""
    enabled = bool(config and config.monitoring_enabled)
    last_check = config.last_monitoring_at if config else None
    interval = max(30, int(config.monitoring_interval_seconds or 60)) if config else 60
    next_check = last_check + timedelta(seconds=interval) if last_check else None
    last_check_label = (
        last_check.strftime("%Y-%m-%d %H:%M:%S") if last_check else "Not run yet"
    )
    next_check_label = (
        next_check.strftime("%Y-%m-%d %H:%M:%S")
        if enabled and next_check
        else "Due on the next monitoring cycle"
        if enabled
        else "Monitoring is disabled"
    )

    status_col, last_col, next_col = st.columns(3)
    with status_col:
        st.metric("Monitoring status", "Active" if enabled else "Inactive")
    with last_col:
        st.metric("Last automatic check", last_check_label)
    with next_col:
        st.metric("Next scheduled check", next_check_label)

    if config and last_check:
        summary = (
            f"Last detection: {config.monitor_last_inserted_count} inserts, "
            f"{config.monitor_last_updated_count} updates, "
            f"{config.monitor_last_deleted_count} deletes."
        )
        st.caption(summary)
    elif enabled:
        st.caption("Monitoring will check the source on its next scheduled cycle.")

    error = local_error or (config.monitor_last_error if config else None)
    if error:
        st.error(f"Automatic monitoring error: {error}")


def _render_monitoring_panel(
    engine: Engine,
    database: str,
    source_table: str,
    workspace_table: str,
    config: Any,
) -> None:
    """Render persisted monitoring controls and a session-scoped scheduled check."""
    render_section_header("Automatic source monitoring")
    key_suffix = hashlib.sha1(
        f"{database}:{workspace_table}".encode("utf-8")
    ).hexdigest()[:12]
    enabled_key = f"src_sync_monitor_enabled_{key_suffix}"
    interval_key = f"src_sync_monitor_interval_{key_suffix}"
    error_key = f"src_sync_monitor_error_{key_suffix}"

    with st.container(border=True):
        if not config:
            st.info("Run Source Synchronization once to initialize this workspace before enabling monitoring.")
            _render_monitoring_status(None)
            return

        # The database is authoritative, so widget values rehydrate from the
        # workspace configuration on every full app rerun.
        st.session_state[enabled_key] = bool(config.monitoring_enabled)
        interval_value = max(30, int(config.monitoring_interval_seconds or 60))
        if interval_value not in MONITORING_INTERVAL_OPTIONS:
            interval_value = min(
                MONITORING_INTERVAL_OPTIONS,
                key=lambda option: abs(option - interval_value),
            )
        st.session_state[interval_key] = interval_value

        settings_col, interval_col = st.columns([1.5, 1])
        with settings_col:
            st.toggle(
                "Enable automatic monitoring",
                key=enabled_key,
                help="Periodically detect source changes while this page is open. Changes still require manual approval.",
                on_change=_save_monitoring_settings,
                args=(engine, database, workspace_table, enabled_key, interval_key, error_key),
            )
        with interval_col:
            st.selectbox(
                "Monitoring interval",
                options=MONITORING_INTERVAL_OPTIONS,
                format_func=lambda seconds: (
                    f"{seconds // 60} minute" if seconds == 60 else
                    f"{seconds // 60} minutes" if seconds >= 60 else
                    f"{seconds} seconds"
                ),
                key=interval_key,
                disabled=not config.monitoring_enabled,
                on_change=_save_monitoring_settings,
                args=(engine, database, workspace_table, enabled_key, interval_key, error_key),
            )

        settings_error = st.session_state.get(error_key)
        if settings_error:
            st.error(settings_error)

        if config.monitoring_enabled:
            interval = max(30, int(config.monitoring_interval_seconds or 60))

            @st.fragment(run_every=timedelta(seconds=interval))
            def _scheduled_monitoring_status() -> None:
                local_error = None
                try:
                    result = SourceChangeDetectionService.run_automatic_monitoring(
                        engine, database, source_table, workspace_table
                    )
                    if result and result.status == SyncStatus.FAILED:
                        local_error = result.error_message or "Source check failed."
                    elif result and result.total_changes > 0:
                        st.session_state["latest_sync_result"] = result
                        st.session_state["latest_sync_notice"] = (
                            "success",
                            "Automatic source monitoring detected "
                            f"{result.inserted_count} inserts, "
                            f"{result.updated_count} updates, and "
                            f"{result.deleted_count} deletes.",
                        )
                        st.session_state.pop(error_key, None)
                        # The synchronization KPIs and cumulative pending table
                        # render outside this fragment, so refresh the app after
                        # saving the latest batch and its one-time notification.
                        st.rerun(scope="app")
                    elif result:
                        st.session_state.pop(error_key, None)
                except Exception as exc:
                    local_error = str(exc)
                    st.session_state[error_key] = local_error
                    logger.exception(
                        "Automatic source monitoring failed for '%s'.", workspace_table
                    )

                try:
                    latest_config = get_sync_config(engine, database, workspace_table)
                except Exception as exc:
                    latest_config = config
                    local_error = local_error or str(exc)
                _render_monitoring_status(
                    latest_config or config,
                    local_error or st.session_state.get(error_key),
                )

            _scheduled_monitoring_status()
        else:
            _render_monitoring_status(config, st.session_state.get(error_key))


def render_source_sync_view(
    engine: Engine,
    db_name: str,
    tbl_name: str,
    working_tbl: str,
    on_back_to_hub: Optional[Any] = None,
) -> None:
    """
    Renders the Source Synchronization UI inside the Cleaning Workspace.
    """
    st.markdown(get_source_sync_css(), unsafe_allow_html=True)

    if on_back_to_hub:
        b_col, _ = st.columns([2.5, 7.5])
        with b_col:
            if st.button("← Back to Cleaning Hub", key="src_sync_btn_back_to_hub", help="Return to the workspace overview"):
                on_back_to_hub()
                st.rerun()

    # 1. Inspect existing sync configuration
    config = get_sync_config(engine, db_name, working_tbl)
    if not config:
        # Pre-detect PK
        pk_cfg = detect_primary_key(engine, db_name, tbl_name)
    else:
        pk_cfg = config.pk_config

    pk_display = ", ".join(pk_cfg.columns) if pk_cfg.columns else "None Detected"
    pk_badge_type = "Composite" if pk_cfg.is_composite else "Single-Column"
    last_sync_text = (
        config.last_successful_sync.strftime("%Y-%m-%d %H:%M:%S")
        if config and config.last_successful_sync
        else "Never Synchronized"
    )

    status_pill = (
        '<span class="sync-pill-success">READY</span>'
        if config and config.last_sync_status in (SyncStatus.SUCCESS, SyncStatus.NO_CHANGES)
        else '<span class="sync-pill-warning">INITIALIZING</span>'
        if not config
        else '<span class="sync-pill-danger">FAILED</span>'
        if config.last_sync_status == SyncStatus.FAILED
        else '<span class="sync-pill-warning">PENDING</span>'
    )

    # 2. Header & Configuration Strip
    render_html(f"""
        <div class="sync-header-box">
            <div class="sync-header-title">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0D9488" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/>
                </svg>
                Source Data Change Detection & Synchronization
            </div>
            <div class="sync-header-desc">
                Compares the live production table against your isolated workspace baseline snapshot.
                Identifies row-level <strong>INSERT</strong>, <strong>UPDATE</strong>, and <strong>DELETE</strong> changes without touching or modifying the original database.
            </div>
            <div class="sync-meta-strip">
                <div class="sync-meta-item">
                    <span class="sync-meta-label">Source Table:</span>
                    <span class="sync-meta-val">{html.escape(db_name)}.{html.escape(tbl_name)}</span>
                </div>
                <div class="sync-meta-item">
                    <span class="sync-meta-label">Primary Key:</span>
                    <span class="sync-meta-val">{html.escape(pk_display)} ({pk_badge_type})</span>
                </div>
                <div class="sync-meta-item">
                    <span class="sync-meta-label">Last Applied to Workspace:</span>
                    <span class="sync-meta-val">{html.escape(last_sync_text)}</span>
                </div>
                <div class="sync-meta-item" style="margin-left: auto;">
                    {status_pill}
                </div>
            </div>
        </div>
    """)

    # 3. Primary Key Validation Alert (if invalid)
    if not pk_cfg.is_valid:
        render_alert(
            "warning",
            "Primary Key Required for Change Detection",
            pk_cfg.error_message
            or f"Table '{tbl_name}' does not have a unique primary key constraint.",
        )
        return

    _render_monitoring_panel(engine, db_name, tbl_name, working_tbl, config)

    # 4. Action Toolbar: Run Manual Synchronization
    pending_changes = get_pending_changes(engine, db_name, working_tbl)
    col_act, col_info = st.columns([1.5, 3.5], vertical_alignment="center")
    with col_act:
        st.button(
            "Run Source Synchronization",
            type="primary",
            use_container_width=True,
            key="src_sync_btn_run_detection",
            help="Executes non-intrusive SELECT queries comparing current source records with baseline snapshot.",
            on_click=_run_source_sync_callback,
            args=(engine, db_name, tbl_name, working_tbl),
        )

    with col_info:
        st.caption(
            "Original database is strictly read-only. Cleaned workspace table is isolated and will not be overwritten."
        )

    if pending_changes:
        st.caption(
            "Filter the cumulative delta, select the records to approve, then push only those records to the Cleaning Workspace."
        )

    # 5. Render a one-time callback notice; the button itself remains stateless.
    _render_sync_notice()
    _render_apply_notice()

    # 6. Latest Results Summary
    latest_result = st.session_state.get("latest_sync_result")
    history = get_sync_history(engine, db_name, working_tbl, limit=10)

    # If no run this session but history exists, derive latest counts from latest history item
    if not latest_result and history:
        latest_item = history[0]
        ins_cnt = latest_item.get("inserted_count", 0)
        upd_cnt = latest_item.get("updated_count", 0)
        del_cnt = latest_item.get("deleted_count", 0)
        tot_cnt = latest_item.get("total_changes", 0)
    elif latest_result:
        ins_cnt = latest_result.inserted_count
        upd_cnt = latest_result.updated_count
        del_cnt = latest_result.deleted_count
        tot_cnt = latest_result.total_changes
    else:
        ins_cnt = 0
        upd_cnt = 0
        del_cnt = 0
        tot_cnt = 0

    render_section_header("Synchronization results")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card(
            "New Inserts",
            f"{ins_cnt:,}",
            hint="Records added in source",
        )
    with k2:
        render_metric_card(
            "Updated Records",
            f"{upd_cnt:,}",
            hint="Existing records with value changes",
        )
    with k3:
        render_metric_card(
            "Deleted Records",
            f"{del_cnt:,}",
            hint="Records removed from source",
        )
    with k4:
        render_metric_card(
            "Total Changes",
            f"{tot_cnt:,}",
            hint="Changes detected in latest run",
        )

    # 7. Detailed Changes Inspector (if changes exist)
    batch_to_inspect = (
        latest_result.batch_id
        if latest_result and latest_result.total_changes > 0
        else (history[0]["batch_id"] if history and history[0].get("total_changes", 0) > 0 else None)
    )

    if batch_to_inspect:
        changes = get_changes_for_batch(engine, db_name, batch_to_inspect)
        if changes:
            with st.expander(f"Inspect Detected Changes (Batch: `{batch_to_inspect}`)", expanded=True):
                rows_data = []
                for chg in changes:
                    pk_str = ", ".join(f"{k}={v}" for k, v in chg.get("record_pk", {}).items())
                    chg_type = chg.get("change_type")
                    cols_str = ", ".join(chg.get("changed_columns", [])) if chg.get("changed_columns") else "-"
                    
                    old_v = chg.get("old_values") or {}
                    new_v = chg.get("new_values") or {}

                    # Compact representations
                    if chg_type == "UPDATE":
                        diff_old = {c: old_v.get(c) for c in chg.get("changed_columns", [])}
                        diff_new = {c: new_v.get(c) for c in chg.get("changed_columns", [])}
                        old_repr = json.dumps(diff_old, default=str)
                        new_repr = json.dumps(diff_new, default=str)
                    elif chg_type == "INSERT":
                        old_repr = "-"
                        new_repr = json.dumps(new_v, default=str)
                    else:
                        old_repr = json.dumps(old_v, default=str)
                        new_repr = "-"

                    rows_data.append({
                        "Type": chg_type,
                        "Primary Key": pk_str,
                        "Changed Columns": cols_str,
                        "Previous (Snapshot)": old_repr,
                        "Current (Source)": new_repr,
                        "Detected At": str(chg.get("detected_at")),
                    })

                df_changes = pd.DataFrame(rows_data)
                render_data_table(df_changes, max_rows=25, total_rows=len(rows_data))
    elif tot_cnt == 0 and (latest_result or history):
        if pending_changes:
            render_alert(
                "info",
                "No New Changes This Run",
                f"No additional source changes were detected. {len(pending_changes)} previously detected change(s) still await approval and application.",
            )
        else:
            render_alert(
                "info",
                "Database In Sync",
                f"No changes detected between source table '{tbl_name}' and the approved workspace baseline. All records match.",
            )

    # Cumulative active delta is tracked independently from the last run.
    render_section_header("Cumulative pending changes")
    pending_ins = sum(item["change_type"] == ChangeType.INSERT.value for item in pending_changes)
    pending_upd = sum(item["change_type"] == ChangeType.UPDATE.value for item in pending_changes)
    pending_del = sum(item["change_type"] == ChangeType.DELETE.value for item in pending_changes)
    pk1, pk2, pk3, pk4 = st.columns(4)
    with pk1:
        render_metric_card("Pending Inserts", f"{pending_ins:,}", hint="Awaiting approval")
    with pk2:
        render_metric_card("Pending Updates", f"{pending_upd:,}", hint="Awaiting approval")
    with pk3:
        render_metric_card("Pending Deletes", f"{pending_del:,}", hint="Awaiting approval")
    with pk4:
        render_metric_card("Total Pending", f"{len(pending_changes):,}", hint="Not yet applied")

    if pending_changes:
        with st.expander("Review cumulative pending details", expanded=False):
            pending_fingerprint = hashlib.sha1(
                json.dumps(pending_changes, sort_keys=True, default=str).encode("utf-8")
            ).hexdigest()[:12]
            filter_col, search_col = st.columns([1, 2])
            with filter_col:
                type_filter = st.selectbox(
                    "Change type",
                    ["All", ChangeType.INSERT.value, ChangeType.UPDATE.value, ChangeType.DELETE.value],
                    key=f"src_sync_pending_type_{pending_fingerprint}",
                )
            with search_col:
                pending_search = st.text_input(
                    "Filter by primary key or changed column",
                    key=f"src_sync_pending_search_{pending_fingerprint}",
                    placeholder="Search primary-key values or column names",
                ).strip().casefold()

            pending_rows = []
            for item in pending_changes:
                pk_text = json.dumps(item["record_pk"], default=str, sort_keys=True)
                columns_text = ", ".join(item["changed_columns"]) or "-"
                if type_filter != "All" and item["change_type"] != type_filter:
                    continue
                searchable = f"{pk_text} {columns_text}".casefold()
                if pending_search and pending_search not in searchable:
                    continue
                pending_rows.append({
                    "Approve": False,
                    "Change ID": item["change_id"],
                    "Type": item["change_type"],
                    "Primary Key": pk_text,
                    "Changed Columns": columns_text,
                    "Approved Baseline Values": json.dumps(item["old_values"], default=str),
                    "Latest Source Values": json.dumps(item["new_values"], default=str),
                    "First Detected": str(item["first_detected_at"]),
                    "Last Detected": str(item["last_detected_at"]),
                    "Detection Batches": ", ".join(item["detection_batch_ids"]),
                })

            if pending_rows:
                pending_df = pd.DataFrame(pending_rows)
                search_fingerprint = hashlib.sha1(pending_search.encode("utf-8")).hexdigest()[:8]
                editor_key = (
                    f"src_sync_pending_editor_{pending_fingerprint}_"
                    f"{type_filter}_{search_fingerprint}"
                )
                visible_ids = pending_df["Change ID"].astype(str).tolist()
                selection_state_key = (
                    "src_sync_selected_ids_"
                    + hashlib.sha1(working_tbl.encode("utf-8")).hexdigest()[:12]
                )
                active_ids = {str(item["change_id"]) for item in pending_changes}
                selected_ids_state = set(st.session_state.get(selection_state_key, []))
                selected_ids_state.intersection_update(active_ids)

                # The editor stores only changes from its input dataframe. Fold
                # those edits into our persistent selection before rendering the
                # select-all checkbox so it reflects the visible row state.
                editor_state = st.session_state.get(editor_key, {})
                edited_rows = (
                    editor_state.get("edited_rows", {})
                    if isinstance(editor_state, dict)
                    else {}
                )
                for row_index, change_id in enumerate(visible_ids):
                    row_edits = edited_rows.get(row_index, edited_rows.get(str(row_index), {}))
                    if "Approve" in row_edits:
                        if row_edits["Approve"]:
                            selected_ids_state.add(change_id)
                        else:
                            selected_ids_state.discard(change_id)

                st.session_state[selection_state_key] = list(selected_ids_state)
                pending_df["Approve"] = [change_id in selected_ids_state for change_id in visible_ids]
                select_all_key = (
                    f"src_sync_pending_select_all_{pending_fingerprint}_"
                    f"{type_filter}_{search_fingerprint}"
                )
                st.session_state[select_all_key] = bool(visible_ids) and all(
                    change_id in selected_ids_state for change_id in visible_ids
                )
                st.checkbox(
                    "Select all",
                    key=select_all_key,
                    help="Select or clear all pending changes currently matching the filters.",
                    on_change=_set_visible_pending_selection,
                    args=(visible_ids, selection_state_key, editor_key, select_all_key),
                )
                edited_pending = st.data_editor(
                    pending_df,
                    key=editor_key,
                    hide_index=True,
                    use_container_width=True,
                    disabled=[column for column in pending_df.columns if column != "Approve"],
                    column_config={
                        "Approve": st.column_config.CheckboxColumn(
                            "Approve", help="Select this specific change for synchronization."
                        ),
                        "Change ID": st.column_config.TextColumn("Change ID", width="small"),
                    },
                )
                selected_ids = edited_pending.loc[
                    edited_pending["Approve"].fillna(False), "Change ID"
                ].astype(str).tolist()
                selected_ids_state.difference_update(visible_ids)
                selected_ids_state.update(selected_ids)
                st.session_state[selection_state_key] = list(selected_ids_state)
                st.caption(f"{len(selected_ids)} of {len(pending_rows)} visible changes selected.")
                if st.button(
                    f"Approve and push {len(selected_ids)} selected change(s) to Cleaning Workspace",
                    type="primary",
                    key=f"src_sync_btn_apply_selected_{pending_fingerprint}",
                    disabled=not selected_ids,
                ):
                    with st.spinner("Applying selected changes to the Cleaning Workspace..."):
                        ok, message, applied_count = SourceChangeDetectionService.apply_pending_changes(
                            engine,
                            db_name,
                            tbl_name,
                            working_tbl,
                            selected_change_ids=selected_ids,
                        )
                    if ok:
                        remaining_selected = set(
                            st.session_state.get(selection_state_key, [])
                        )
                        remaining_selected.difference_update(selected_ids)
                        st.session_state[selection_state_key] = list(remaining_selected)
                        record_label = "record" if applied_count == 1 else "records"
                        st.session_state["latest_apply_notice"] = (
                            "success",
                            f"{applied_count} {record_label} pushed to the Cleaning Workspace successfully.",
                        )
                        st.rerun()
                    else:
                        st.session_state["latest_apply_notice"] = ("error", message)
                        st.rerun()
            else:
                st.info("No pending changes match these filters.")

    # 8. Synchronization Audit History Table
    render_section_header("Synchronization audit history")
    if history:
        hist_rows = []
        for h in history:
            started = (
                h["started_at"].strftime("%Y-%m-%d %H:%M:%S")
                if isinstance(h.get("started_at"), datetime)
                else str(h.get("started_at", "-"))
            )
            hist_rows.append({
                "Batch ID": h.get("batch_id", "-"),
                "Execution Time": started,
                "Status": h.get("status", "-"),
                "Inserts": h.get("inserted_count", 0),
                "Updates": h.get("updated_count", 0),
                "Deletes": h.get("deleted_count", 0),
                "Total Delta": h.get("total_changes", 0),
                "Errors": h.get("error_message") or "-",
            })
        df_hist = pd.DataFrame(hist_rows)
        render_data_table(df_hist, max_rows=10, total_rows=len(hist_rows))
    else:
        st.info("No prior synchronization batches logged for this workspace.")

    render_section_header("Applied changes & change lifecycle history")
    application_history = get_change_application_history(engine, db_name, working_tbl, limit=100)
    if application_history:
        lifecycle_rows = []
        for item in application_history:
            lifecycle_rows.append({
                "Change ID": item["change_id"],
                "Batch ID": item["batch_id"],
                "Type": item["change_type"],
                "Primary Key": json.dumps(item["record_pk"], default=str),
                "Detected At": str(item["detected_at"]),
                "Application Status": item["application_status"],
                "Applied At": str(item["applied_at"] or "-"),
                "Original Values": json.dumps(item["old_values"], default=str),
                "Latest Detected Values": json.dumps(item["new_values"], default=str),
                "Error": item["apply_error"] or "-",
            })
        render_data_table(pd.DataFrame(lifecycle_rows), max_rows=100, total_rows=len(lifecycle_rows))
    else:
        st.info("No source change events have been recorded for this workspace.")
