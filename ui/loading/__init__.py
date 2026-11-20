"""
DataClean Studio — Enterprise Loading-State System (2026 Edition)
ui/loading/__init__.py

Public interface for all loading behaviors, skeleton screens, overlays, and tokens.
"""

from __future__ import annotations

import streamlit as st

from ui.loading.tokens import (
    minDisplayMs,
    showDelayMs,
    timeoutMs,
    shimmerSpeed,
    loaderEnabled,
)
from ui.loading.skeletons import (
    render_skeleton,
    render_skeleton_text,
    render_skeleton_card,
    render_skeleton_table,
    render_skeleton_metrics,
    render_skeleton_chart,
    render_skeleton_avatar,
)
from ui.loading.overlay import (
    get_spinner_svg,
    render_initial_boot_loader,
    render_section_loader,
    render_overlay_loader,
)
from ui.loading.async_boundary import (
    AsyncState,
    render_async_boundary,
)
from ui.loading.client_scripts import (
    get_loading_system_css,
    get_loading_system_js,
)


import streamlit.components.v1 as components


def inject_loading_system(theme: str = "light") -> None:
    """
    Injects the complete enterprise loading system:
    1. CSS variables, tokens, and shimmer keyframes for both light & dark themes.
    2. Client-side top progress bar and button loading controllers.
    3. App-level initial boot loader (shown once on first visit / refresh, zero freeze risk).
    """
    css = get_loading_system_css()
    js = get_loading_system_js()

    # Inject CSS
    st.markdown(f"<style>\n{css}\n</style>", unsafe_allow_html=True)

    # Inject JavaScript via components.html to allow execution in parent DOM
    try:
        components.html(js, height=0, width=0)
    except Exception:
        pass

    # Render Initial Boot Loader only once per session
    if "dc_app_booted" not in st.session_state:
        st.session_state.dc_app_booted = True
        render_initial_boot_loader(theme=theme)


__all__ = [
    "minDisplayMs",
    "showDelayMs",
    "timeoutMs",
    "shimmerSpeed",
    "loaderEnabled",
    "render_skeleton",
    "render_skeleton_text",
    "render_skeleton_card",
    "render_skeleton_table",
    "render_skeleton_metrics",
    "render_skeleton_chart",
    "render_skeleton_avatar",
    "get_spinner_svg",
    "render_initial_boot_loader",
    "render_section_loader",
    "render_overlay_loader",
    "AsyncState",
    "render_async_boundary",
    "inject_loading_system",
]

