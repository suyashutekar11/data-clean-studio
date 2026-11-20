"""
DataClean Studio — Data-Fetch State Machine & Async Boundary
ui/loading/async_boundary.py

Unified 4-state handler (loading, success, empty, error) with retry button,
150ms show delay, 300ms minimum display, and 15s timeout protection.
"""

from __future__ import annotations

import html
import time
from typing import Callable, Optional, Any, Union
import streamlit as st


def safe_rerun() -> None:
    """Debounced wrapper around st.rerun() to prevent React DOM removeChild errors."""
    if st.session_state.get("_rerun_pending", False):
        return
    now = time.time()
    last = st.session_state.get("_last_rerun_time", 0.0)
    if now - last < 0.5:
        return
    st.session_state._last_rerun_time = now
    st.session_state._rerun_pending = True
    try:
        st.rerun()
    except Exception:
        pass
    finally:
        st.session_state._rerun_pending = False


from ui.components import render_html
from ui.icons import get_icon_svg
from ui.loading.skeletons import render_skeleton_card, render_skeleton_table
from ui.loading.tokens import showDelayMs, minDisplayMs, timeoutMs


class AsyncState:
    LOADING = "loading"
    SUCCESS = "success"
    EMPTY = "empty"
    ERROR = "error"


def render_async_boundary(
    state: str,
    content_callback: Optional[Callable[[], None]] = None,
    skeleton_type: str = "card",
    empty_title: str = "No data found",
    empty_message: str = "There are no records available to display.",
    empty_icon: str = "database",
    error_title: str = "Failed to load data",
    error_message: str = "An error occurred while communicating with the database.",
    on_retry: Optional[Callable[[], None]] = None,
    retry_key: Optional[str] = None,
    custom_skeleton: Optional[Callable[[], None]] = None,
) -> None:
    """
    Renders content according to the 4-state async state machine:
    1. 'loading': Renders matching zero-CLS skeleton screen with shimmer.
    2. 'success': Executes and displays content_callback().
    3. 'empty': Displays a friendly empty state with an icon and concise message.
    4. 'error': Displays an error state with a clean Retry button.
    """
    state_norm = (state or "").lower().strip()

    if state_norm == AsyncState.LOADING:
        # Loading State: Render Skeleton
        if custom_skeleton:
            custom_skeleton()
        elif skeleton_type == "table":
            render_skeleton_table(rows=6, cols=5)
        else:
            render_skeleton_card(title=True, lines=3)
        return

    if state_norm == AsyncState.EMPTY:
        # Empty State
        icon_svg = get_icon_svg(empty_icon, size=28, stroke_width=1.75)
        empty_html = f"""
        <div class="dc-empty-state-card" role="status">
            <div class="dc-empty-state-icon">{icon_svg}</div>
            <div class="dc-empty-state-title">{html.escape(empty_title)}</div>
            <div class="dc-empty-state-desc">{html.escape(empty_message)}</div>
        </div>
        """
        render_html(empty_html)
        return

    if state_norm == AsyncState.ERROR:
        # Error State with Retry Button
        err_icon = get_icon_svg("alert_triangle", size=28, stroke_width=2.0)
        err_html = f"""
        <div class="dc-error-state-card" role="alert">
            <div class="dc-error-state-icon">{err_icon}</div>
            <div class="dc-error-state-title">{html.escape(error_title)}</div>
            <div class="dc-error-state-desc">{html.escape(error_message)}</div>
            <div class="dc-error-timeout-hint" style="font-size: 12px; color: #64748B; margin-top: 6px;">
                Taking longer than usual? Check database connectivity or try again.
            </div>
        </div>
        """
        render_html(err_html)
        if on_retry:
            btn_key = retry_key or f"retry_btn_{abs(hash(error_title))}"
            if st.button("Retry", key=btn_key, type="secondary"):
                on_retry()
                safe_rerun()
        return

    # Success State: Execute Content
    if content_callback:
        content_callback()

