"""
DataClean Studio — Enterprise Loading System Tokens
ui/loading/tokens.py

Centralized design tokens and tuning variables for the loading-state system.
"""

from __future__ import annotations

# ═══════════════════════════════════════════════════════════════════
# ★ TUNING VARIABLES (EASY CUSTOMIZATION AT TOP OF FILE) ★
# ═══════════════════════════════════════════════════════════════════
minDisplayMs: int = 400         # Min time (ms) loader is displayed to prevent flicker
showDelayMs: int = 150          # Delay (ms) before showing loader for fast requests
timeoutMs: int = 15000          # Timeout (ms) before showing "taking longer than usual"
shimmerSpeed: str = "1.5s"      # Shimmer animation cycle duration
loaderEnabled: bool = True      # Master toggle for initial boot loader
# ═══════════════════════════════════════════════════════════════════

# Design tokens shared across both light and dark themes
LOADING_CSS_VARS = f"""
:root {{
    /* Tuning Variables exposed as CSS variables */
    --dc-load-min-display: {minDisplayMs}ms;
    --dc-load-show-delay: {showDelayMs}ms;
    --dc-load-timeout: {timeoutMs}ms;
    --dc-shimmer-speed: {shimmerSpeed};
    --dc-load-easing: cubic-bezier(0.4, 0, 0.2, 1);

    /* Light Theme Loading Tokens */
    --dc-skel-base: #E2E8F0;
    --dc-skel-highlight: #F8FAFC;
    --dc-skel-shimmer: linear-gradient(
        90deg,
        rgba(226, 232, 240, 0) 0%,
        rgba(255, 255, 255, 0.85) 50%,
        rgba(226, 232, 240, 0) 100%
    );
    --dc-spinner-track: rgba(15, 118, 110, 0.15);
    --dc-spinner-head: #0F766E;
    --dc-progress-bg: linear-gradient(90deg, #0F766E 0%, #0284C7 50%, #38BDF8 100%);
    --dc-progress-glow: rgba(56, 189, 248, 0.45);
    --dc-overlay-bg: rgba(248, 250, 252, 0.82);
    --dc-boot-bg: linear-gradient(180deg, #F0FDF4 0%, #F0F9FF 50%, #F8FAFC 100%);
    --dc-status-connecting-bg: #FEF3C7;
    --dc-status-connecting-text: #D97706;
    --dc-status-connecting-border: #FDE68A;
}}

/* Dark Mode Overrides (follows .dark-theme or dark mode session state) */
[data-theme="dark"],
.dark-theme,
[data-testid="stAppViewContainer"]:has(.dark-theme-marker) {{
    --dc-skel-base: #1E293B;
    --dc-skel-highlight: #334155;
    --dc-skel-shimmer: linear-gradient(
        90deg,
        rgba(30, 41, 59, 0) 0%,
        rgba(56, 189, 248, 0.18) 50%,
        rgba(30, 41, 59, 0) 100%
    );
    --dc-spinner-track: rgba(45, 212, 191, 0.15);
    --dc-spinner-head: #2DD4BF;
    --dc-progress-bg: linear-gradient(90deg, #0D9488 0%, #38BDF8 50%, #818CF8 100%);
    --dc-progress-glow: rgba(56, 189, 248, 0.65);
    --dc-overlay-bg: rgba(15, 23, 42, 0.85);
    --dc-boot-bg: linear-gradient(180deg, #071626 0%, #0F172A 50%, #020617 100%);
    --dc-status-connecting-bg: rgba(217, 119, 6, 0.20);
    --dc-status-connecting-text: #FBBF24;
    --dc-status-connecting-border: rgba(251, 191, 36, 0.35);
}}
"""

