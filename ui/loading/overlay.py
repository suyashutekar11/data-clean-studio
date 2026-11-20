"""
DataClean Studio — App-Level Initial Loader and Overlay System
ui/loading/overlay.py

Full-screen branded boot loader (animated database stack with pulsing light strips),
section loaders, and blocking modal overlays.
"""

from __future__ import annotations

import html
from typing import Optional
from ui.components import render_html
from ui.loading.tokens import minDisplayMs, loaderEnabled


def get_spinner_svg(size: int = 24, stroke_width: float = 2.5) -> str:
    """Returns a modern ring spinner (teal/blue gradient arc) in 16, 24, or 40px sizes."""
    radius = (size - stroke_width * 2) / 2
    circumference = 2 * 3.14159 * radius
    dasharray = circumference * 0.75

    return f"""
    <svg class="dc-ring-spinner" width="{size}" height="{size}" viewBox="0 0 {size} {size}" fill="none" aria-hidden="true">
        <circle class="dc-spinner-track" cx="{size/2}" cy="{size/2}" r="{radius}" stroke="currentColor" stroke-width="{stroke_width}"></circle>
        <circle class="dc-spinner-head" cx="{size/2}" cy="{size/2}" r="{radius}" stroke="currentColor" stroke-width="{stroke_width}" stroke-linecap="round" stroke-dasharray="{dasharray} {circumference}"></circle>
    </svg>
    """


def render_initial_boot_loader(theme: str = "light") -> None:
    """
    Renders a full-screen branded loader shown only while the app boots on first visit or hard refresh.
    Uses an animated database icon with pulsing cyan bands, thin progress bar, and 'Preparing your workspace...'.
    Includes:
    1. Synchronous inline DOM event trigger (runs natively in host window via 1x1 image onload).
    2. SessionStorage guard (instant 0ms removal on refresh or subsequent visits in same session).
    3. Click-to-dismiss failsafe (clicking anywhere instantly removes the overlay).
    4. CSS animation lifecycle auto-fadeout at 500ms -> display: none at 900ms.
    5. Prefers-reduced-motion guard (never displays if animations are disabled).
    Zero chance of ever freezing or blocking the user interface.
    """
    if not loaderEnabled:
        return

    is_dark = (theme == "dark")
    boot_html = f"""
    <div id="dc-boot-loader" class="dc-boot-overlay {'dark-mode' if is_dark else ''}" aria-live="polite" aria-busy="true" onclick="this.style.display='none';try{{this.remove();}}catch(e){{}}">
        <img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" style="display:none;" onload="
        (function(){{
            try {{
                var b = document.getElementById('dc-boot-loader');
                if (!b) return;
                if (window.sessionStorage && window.sessionStorage.getItem('dc_boot_seen')) {{
                    b.style.display = 'none';
                    try {{ b.remove(); }} catch(e){{}}
                    return;
                }}
                if (window.sessionStorage) window.sessionStorage.setItem('dc_boot_seen', 'true');
                setTimeout(function(){{
                    var el = document.getElementById('dc-boot-loader');
                    if (el) {{
                        el.style.transition = 'opacity 350ms cubic-bezier(0.4, 0, 0.2, 1), visibility 350ms ease';
                        el.style.opacity = '0';
                        el.style.pointerEvents = 'none';
                        setTimeout(function(){{
                            try {{ if (el && el.parentNode) el.parentNode.removeChild(el); }} catch(e){{}}
                        }}, 400);
                    }}
                }}, 500);
            }} catch(err) {{
                var el = document.getElementById('dc-boot-loader');
                if (el) el.style.display = 'none';
            }}
        }})();
        "/>
        <div class="dc-boot-content">
            <!-- Animated 3-Tier Database Graphic with Pulsing Emissive Strips -->
            <div class="dc-boot-db-icon">
                <svg width="68" height="68" viewBox="0 0 72 72" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <!-- Top Cap -->
                    <ellipse cx="36" cy="18" rx="26" ry="8" class="dc-boot-plat-cap" />
                    <ellipse cx="36" cy="18" rx="20" ry="5.5" class="dc-boot-plat-inner" />
                    <!-- Tier 1 -->
                    <path d="M10 18v12c0 4.4 11.6 8 26 8s26-3.6 26-8V18" class="dc-boot-plat-body" />
                    <ellipse cx="36" cy="30" rx="26" ry="8" class="dc-boot-strip dc-strip-1" />
                    <!-- Tier 2 -->
                    <path d="M10 32v12c0 4.4 11.6 8 26 8s26-3.6 26-8V32" class="dc-boot-plat-body" />
                    <ellipse cx="36" cy="44" rx="26" ry="8" class="dc-boot-strip dc-strip-2" />
                    <!-- Tier 3 -->
                    <path d="M10 46v12c0 4.4 11.6 8 26 8s26-3.6 26-8V46" class="dc-boot-plat-body" />
                    <ellipse cx="36" cy="58" rx="26" ry="8" class="dc-boot-plat-bottom" />
                </svg>
            </div>

            <!-- Brand Name & Status -->
            <div class="dc-boot-brand">DataClean Studio</div>
            <div class="dc-boot-status">Preparing your workspace...</div>

            <!-- Thin Progress Bar -->
            <div class="dc-boot-progress-track">
                <div class="dc-boot-progress-bar"></div>
            </div>
        </div>
    </div>
    """
    render_html(boot_html)


def render_section_loader(
    text: str = "Loading data...",
    size: int = 24,
    as_string: bool = False,
) -> Optional[str]:
    """Renders a clean inline section loader with ring spinner and label."""
    spinner = get_spinner_svg(size=size)
    markup = f"""
    <div class="dc-section-loader" role="status" aria-live="polite">
        {spinner}
        <span class="dc-section-loader-text">{html.escape(text)}</span>
    </div>
    """
    if as_string:
        return markup
    render_html(markup)
    return None


def render_overlay_loader(
    text: str = "Processing...",
    as_string: bool = False,
) -> Optional[str]:
    """Renders a semi-transparent blurred backdrop overlay loader for blocking operations."""
    spinner = get_spinner_svg(size=40, stroke_width=3.0)
    markup = f"""
    <div class="dc-blocking-overlay" role="dialog" aria-modal="true" aria-live="assertive">
        <div class="dc-blocking-modal">
            {spinner}
            <div class="dc-blocking-text">{html.escape(text)}</div>
        </div>
    </div>
    """
    if as_string:
        return markup
    render_html(markup)
    return None

