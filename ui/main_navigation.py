"""Accessible top-level switcher for the production source and safe workspace."""

from __future__ import annotations

import time
from typing import List

import streamlit as st


NAV_OPTIONS: List[str] = ["Source Table", "Cleaning Workspace"]


def safe_rerun() -> None:
    """Debounce a rerun to avoid overlapping Streamlit DOM updates."""
    if st.session_state.get("_rerun_pending", False):
        return
    now = time.time()
    if now - st.session_state.get("_last_rerun_time", 0.0) < 0.5:
        return
    st.session_state._last_rerun_time = now
    st.session_state._rerun_pending = True
    try:
        st.rerun()
    except Exception:
        pass
    finally:
        st.session_state._rerun_pending = False


def get_main_nav_css(is_dark: bool = False) -> str:
    """Return scoped styles for two consistent, accessible workspace cards."""
    css = """
    div.st-key-_main_nav_radio {
        width: 100% !important;
        margin: 0 0 16px 0 !important;
        padding: 0 !important;
        background: transparent !important;
        border: 0 !important;
        box-shadow: none !important;
    }
    div.st-key-_main_nav_radio [data-testid="stWidgetLabel"] {
        display: none !important;
    }
    div.st-key-_main_nav_radio div[data-testid="stRadioGroup"],
    div.st-key-_main_nav_radio div[role="radiogroup"] {
        display: grid !important;
        grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
        align-items: center !important;
        gap: 12px !important;
        width: 100% !important;
        box-sizing: border-box !important;
        padding: 0 !important;
        margin: 0 0 16px 0 !important;
        border: none !important;
        background: transparent !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
    }
    div.st-key-_main_nav_radio div[data-testid="stRadioGroup"] > div,
    div.st-key-_main_nav_radio div[role="radiogroup"] > div {
        display: flex !important;
        width: 100% !important;
    }
    div.st-key-_main_nav_radio label[data-testid="stRadioOption"],
    div.st-key-_main_nav_radio div[role="radiogroup"] > label,
    div.st-key-_main_nav_radio label[data-baseweb="radio"] {
        position: relative !important;
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: flex-start !important;
        gap: 10px !important;
        width: 100% !important;
        min-width: 0 !important;
        min-height: 48px !important;
        height: 48px !important;
        box-sizing: border-box !important;
        margin: 0 !important;
        padding: 0 16px !important;
        border: 1px solid #D0E1FD !important;
        border-radius: 10px !important;
        background: #FFFFFF !important;
        color: #0F172A !important;
        cursor: pointer !important;
        transition: all 150ms ease !important;
    }
    div.st-key-_main_nav_radio label[data-testid="stRadioOption"] > div {
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
        width: 100% !important;
    }
    /* Counteract the app's legacy rule that hid the first radio in each label. */
    div.st-key-_main_nav_radio div[role="radiogroup"] > label > div:first-child:not([data-testid="stMarkdownContainer"]),
    div.st-key-_main_nav_radio label[data-baseweb="radio"] > div:first-child:not([data-testid="stMarkdownContainer"]) {
        display: flex !important;
        flex: 0 0 auto !important;
        visibility: visible !important;
        opacity: 1 !important;
    }
    div.st-key-_main_nav_radio [data-testid="stMarkdownContainer"] {
        display: flex !important;
        align-items: center !important;
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: 0 !important;
        visibility: visible !important;
        opacity: 1 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    div.st-key-_main_nav_radio [data-testid="stMarkdownContainer"] p {
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        color: #0F172A !important;
        font-size: 13.5px !important;
        font-weight: 600 !important;
        line-height: 1.2 !important;
        text-overflow: ellipsis !important;
        white-space: nowrap !important;
    }
    div.st-key-_main_nav_radio [data-testid="stMarkdownContainer"] strong {
        font-size: 13.5px !important;
        font-weight: 600 !important;
        color: #0F172A !important;
    }
    /* Live and Replica Badges via ::after */
    div.st-key-_main_nav_radio div[data-testid="stRadioGroup"] > div:nth-child(1) label::after,
    div.st-key-_main_nav_radio div[role="radiogroup"] > label:nth-of-type(1)::after,
    div.st-key-_main_nav_radio label[data-baseweb="radio"]:nth-of-type(1)::after {
        content: "LIVE" !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        margin-left: auto !important;
        background: #DCFCE7 !important;
        color: #166534 !important;
        border: 1px solid #BBF7D0 !important;
        font-size: 10px !important;
        font-weight: 700 !important;
        padding: 2px 8px !important;
        border-radius: 9999px !important;
        letter-spacing: 0.04em !important;
        line-height: 1.2 !important;
    }
    div.st-key-_main_nav_radio div[data-testid="stRadioGroup"] > div:nth-child(2) label::after,
    div.st-key-_main_nav_radio div[role="radiogroup"] > label:nth-of-type(2)::after,
    div.st-key-_main_nav_radio label[data-baseweb="radio"]:nth-of-type(2)::after {
        content: "REPLICA" !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        margin-left: auto !important;
        background: #EDE9FE !important;
        color: #6D28D9 !important;
        border: 1px solid #DDD6FE !important;
        font-size: 10px !important;
        font-weight: 700 !important;
        padding: 2px 8px !important;
        border-radius: 9999px !important;
        letter-spacing: 0.04em !important;
        line-height: 1.2 !important;
    }
    div.st-key-_main_nav_radio label[data-testid="stRadioOption"]:hover,
    div.st-key-_main_nav_radio div[role="radiogroup"] > label:hover,
    div.st-key-_main_nav_radio label[data-baseweb="radio"]:hover {
        border-color: #93C5FD !important;
        background: #F8FAFC !important;
    }
    div.st-key-_main_nav_radio label[data-testid="stRadioOption"][data-selected="true"],
    div.st-key-_main_nav_radio div[data-selected="true"] label[data-testid="stRadioOption"],
    div.st-key-_main_nav_radio label[data-testid="stRadioOption"]:has(input[type="radio"]:checked),
    div.st-key-_main_nav_radio div[role="radiogroup"] > label:has(input[type="radio"]:checked),
    div.st-key-_main_nav_radio label[data-baseweb="radio"]:has(input[type="radio"]:checked) {
        border: 1.5px solid #14B8A6 !important;
        background: #E6F8F6 !important;
        color: #0F172A !important;
        box-shadow: 0 1px 3px rgba(13, 148, 136, 0.08) !important;
    }
    div.st-key-_main_nav_radio label[data-testid="stRadioOption"][data-selected="true"]:hover,
    div.st-key-_main_nav_radio div[role="radiogroup"] > label:has(input[type="radio"]:checked):hover,
    div.st-key-_main_nav_radio label[data-baseweb="radio"]:has(input[type="radio"]:checked):hover {
        border-color: #0D9488 !important;
        background: #E6F8F6 !important;
    }
    div.st-key-_main_nav_radio label[data-selected="true"] div[class*="e1dm8mpf5"],
    div.st-key-_main_nav_radio label[data-selected="true"] div[class*="e1dm8mpf4"] {
        border-color: #0D9488 !important;
        background-color: #0D9488 !important;
    }
    div.st-key-_main_nav_radio label:has(input:focus-visible),
    div.st-key-_main_nav_radio div[role="radiogroup"] > label:has(input:focus-visible),
    div.st-key-_main_nav_radio label[data-baseweb="radio"]:has(input:focus-visible) {
        outline: 2px solid #14B8A6 !important;
        outline-offset: 2px !important;
    }
    @media (max-width: 640px) {
        div.st-key-_main_nav_radio div[role="radiogroup"] {
            grid-template-columns: minmax(0, 1fr) !important;
        }
        div.st-key-_main_nav_radio div[role="radiogroup"] > label,
        div.st-key-_main_nav_radio label[data-baseweb="radio"] {
            min-height: 48px !important;
            height: 48px !important;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        div.st-key-_main_nav_radio div[role="radiogroup"] > label,
        div.st-key-_main_nav_radio label[data-baseweb="radio"] {
            transition: none !important;
        }
    }
    """

    if is_dark:
        css += """
        div.st-key-_main_nav_radio div[role="radiogroup"] > label,
        div.st-key-_main_nav_radio label[data-baseweb="radio"] {
            border-color: rgba(71, 85, 105, 0.72) !important;
            background: rgba(15, 23, 42, 0.68) !important;
            color: #CBD5E1 !important;
        }
        div.st-key-_main_nav_radio [data-testid="stMarkdownContainer"] strong,
        div.st-key-_main_nav_radio div[role="radiogroup"] > label:has(input:checked),
        div.st-key-_main_nav_radio label[data-baseweb="radio"]:has(input:checked) {
            color: #F8FAFC !important;
        }
        div.st-key-_main_nav_radio [data-testid="stMarkdownContainer"] p {
            color: #CBD5E1 !important;
        }
        div.st-key-_main_nav_radio div[role="radiogroup"] > label:has(input:checked),
        div.st-key-_main_nav_radio label[data-baseweb="radio"]:has(input:checked) {
            border-color: #14B8A6 !important;
            background: rgba(20, 184, 166, 0.15) !important;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.28) !important;
        }
        """
    return css


def render_main_navigation() -> str:
    """Render and return the selected top-level view."""
    is_dark = st.session_state.get("ui_theme", "light") == "dark"
    st.markdown(
        f"<style>{get_main_nav_css(is_dark=is_dark)}</style>",
        unsafe_allow_html=True,
    )

    if st.session_state.get("active_view") not in NAV_OPTIONS:
        st.session_state.active_view = NAV_OPTIONS[1]

    current_view = st.session_state.active_view
    if st.session_state.get("_main_nav_radio") != current_view:
        st.session_state._main_nav_radio = current_view

    def _on_main_nav_change() -> None:
        chosen = st.session_state.get("_main_nav_radio")
        if chosen in NAV_OPTIONS:
            st.session_state.active_view = chosen
            st.query_params["active_view"] = chosen

    def _format_nav_option(option: str) -> str:
        if option == "Source Table":
            return "**Source Table**"
        return "**Cleaning Workspace**"

    selected_view = st.radio(
        "Workspace mode",
        options=NAV_OPTIONS,
        index=NAV_OPTIONS.index(current_view),
        format_func=_format_nav_option,
        key="_main_nav_radio",
        on_change=_on_main_nav_change,
        horizontal=True,
        label_visibility="collapsed",
    )

    if selected_view != current_view:
        st.session_state.active_view = selected_view
        st.query_params["active_view"] = selected_view
        safe_rerun()

    return st.session_state.active_view
