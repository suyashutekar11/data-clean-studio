"""
DataClean Studio — Modern Schema & Structure Inspection View
ui/schema_inspection_view.py

Redesigned database inspection interface matching the modern UI reference design:
- Header & Navigation: Section heading with database icon badge and modern rounded pill tabs.
- Summary Metric Cards: 3 cards (Total Columns, Primary Key Columns, Nullable Columns).
- Redesigned Schema Table: Soft mint/teal header with icons, contextual data type badges,
  soft green/red nullable badges, highlighted PRIMARY KEY badge with key icon,
  subtle alternating blue and white rows, and smooth hover highlighting.
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List
import streamlit as st


# ═════════════════════════════════════════════════════════════════════
# Vector SVG Icons (Lucide Monoline Vector Set)
# ═════════════════════════════════════════════════════════════════════

DB_HEADER_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
    '<path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
    '<path d="M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3"/>'
    '</svg>'
)

ICON_GRID_TOTAL_SVG = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#0284C7" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect width="18" height="18" x="3" y="3" rx="2"/>'
    '<path d="M3 9h18"/>'
    '<path d="M3 15h18"/>'
    '<path d="M9 3v18"/>'
    '<path d="M15 3v18"/>'
    '</svg>'
)

ICON_KEY_PK_SVG = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#059669" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="7.5" cy="15.5" r="4.5"/>'
    '<path d="m21 3-9.5 9.5"/>'
    '<path d="m15.5 7.5 3 3"/>'
    '<path d="m18.5 4.5 3 3"/>'
    '</svg>'
)

ICON_HASH_NULLABLE_SVG = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#7C3AED" '
    'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="4" x2="20" y1="9" y2="9"/>'
    '<line x1="4" x2="20" y1="15" y2="15"/>'
    '<line x1="10" x2="8" y1="3" y2="21"/>'
    '<line x1="16" x2="14" y1="3" y2="21"/>'
    '</svg>'
)

TH_LAYERS_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:5px;">'
    '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
    '<polyline points="2 17 12 22 22 17"/>'
    '<polyline points="2 12 12 17 22 12"/>'
    '</svg>'
)

TH_HELP_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:5px;">'
    '<circle cx="12" cy="12" r="10"/>'
    '<path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
    '<line x1="12" x2="12.01" y1="17" y2="17"/>'
    '</svg>'
)

TH_KEY_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:5px;">'
    '<circle cx="7.5" cy="15.5" r="4.5"/>'
    '<path d="m21 3-9.5 9.5"/>'
    '<path d="m15.5 7.5 3 3"/>'
    '</svg>'
)

TH_GEAR_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:5px;">'
    '<circle cx="12" cy="12" r="3"/>'
    '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>'
    '</svg>'
)

BADGE_KEY_TINY_SVG = (
    '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#065F46" '
    'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; flex-shrink:0;">'
    '<circle cx="7.5" cy="15.5" r="4.5"/>'
    '<path d="m21 3-9.5 9.5"/>'
    '<path d="m15.5 7.5 3 3"/>'
    '<path d="m18.5 4.5 3 3"/>'
    '</svg>'
)

TYPE_CALENDAR_SVG = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; flex-shrink:0;">'
    '<rect width="18" height="18" x="3" y="4" rx="2"/>'
    '<line x1="16" x2="16" y1="2" y2="6"/>'
    '<line x1="8" x2="8" y1="2" y2="6"/>'
    '<line x1="3" x2="21" y1="10" y2="10"/>'
    '</svg>'
)

TYPE_COIN_DB_SVG = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; flex-shrink:0;">'
    '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
    '<path d="M3 5v6c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
    '<path d="M3 11v6c0 1.66 4.03 3 9 3s9-1.34 9-3v-6"/>'
    '</svg>'
)

TYPE_GENERIC_SVG = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; flex-shrink:0;">'
    '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
    '<polyline points="2 17 12 22 22 17"/>'
    '<polyline points="2 12 12 17 22 12"/>'
    '</svg>'
)

ICON_COUNT_GRID_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#10B981" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect width="18" height="18" x="3" y="3" rx="2"/>'
    '<path d="M3 9h18"/>'
    '<path d="M3 15h18"/>'
    '<path d="M9 3v18"/>'
    '<path d="M15 3v18"/>'
    '</svg>'
)

INFO_CIRCLE_SVG = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#64748B" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle;">'
    '<circle cx="12" cy="12" r="10"/>'
    '<line x1="12" x2="12" y1="16" y2="12"/>'
    '<line x1="12" x2="12.01" y1="8" y2="8"/>'
    '</svg>'
)

TH_USER_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/>'
    '<circle cx="12" cy="7" r="4"/>'
    '</svg>'
)

TH_BUILDING_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<rect width="16" height="20" x="4" y="2" rx="2" ry="2"/>'
    '<path d="M9 22v-4h6v4"/>'
    '<path d="M8 6h.01"/><path d="M16 6h.01"/><path d="M12 6h.01"/>'
    '<path d="M12 10h.01"/><path d="M12 14h.01"/><path d="M16 10h.01"/>'
    '<path d="M16 14h.01"/><path d="M8 10h.01"/><path d="M8 14h.01"/>'
    '</svg>'
)

TH_MAIL_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<rect width="20" height="16" x="2" y="4" rx="2"/>'
    '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>'
    '</svg>'
)

TH_PHONE_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'
    '</svg>'
)

TH_PIN_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>'
    '<circle cx="12" cy="10" r="3"/>'
    '</svg>'
)

TH_COIN_DB_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
    '<path d="M3 5v6c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
    '<path d="M3 11v6c0 1.66 4.03 3 9 3s9-1.34 9-3v-6"/>'
    '</svg>'
)

TH_CALENDAR_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:middle; margin-right:6px;">'
    '<rect width="18" height="18" x="3" y="4" rx="2"/>'
    '<line x1="16" x2="16" y1="2" y2="6"/>'
    '<line x1="8" x2="8" y1="2" y2="6"/>'
    '<line x1="3" x2="21" y1="10" y2="10"/>'
    '</svg>'
)


def get_schema_inspection_css() -> str:
    """Returns CSS rules for Schema & Data Inspection header, tabs, metric cards, and table."""
    return """
    /* ═══════════════════════════════════════════════════════════════════
       SCHEMA & DATA INSPECTION — MODERN REDESIGN (2026 EDITION)
       ═══════════════════════════════════════════════════════════════════ */

    /* Section Header */
    .schema-inspection-header {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-top: 1.25rem;
        margin-bottom: 0.85rem;
    }

    .schema-header-icon-box {
        width: 38px;
        height: 38px;
        border-radius: 10px;
        background: #E6F8F6;
        border: 1px solid #99F6E4;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        box-shadow: 0 2px 6px rgba(13, 148, 136, 0.08);
    }

    .schema-header-title {
        font-size: 19px;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.015em;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    /* Framed panel containing the inspection tabs and both tab contents. */
    .st-key-schema_inspection_panel {
        background: rgba(255, 255, 255, 0.12) !important;
        border: 1px solid rgba(148, 163, 184, 0.55) !important;
        border-radius: 14px !important;
        padding: 8px 16px 16px !important;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.05) !important;
        box-sizing: border-box !important;
    }

    [data-theme="dark"] .schema-header-icon-box,
    .dark-theme .schema-header-icon-box {
        background: rgba(13, 148, 136, 0.18);
        border-color: rgba(45, 212, 191, 0.35);
    }

    [data-theme="dark"] .schema-header-title,
    .dark-theme .schema-header-title {
        color: #F8FAFC;
    }

    [data-theme="dark"] .st-key-schema_inspection_panel,
    .dark-theme .st-key-schema_inspection_panel {
        background: rgba(15, 23, 42, 0.18) !important;
        border-color: rgba(148, 163, 184, 0.38) !important;
    }

    /* Modern Rounded Tabs */
    [data-testid="stTabs"] {
        background: transparent !important;
    }

    [data-testid="stTabs"] [role="tablist"],
    [data-baseweb="tab-list"] {
        display: flex !important;
        gap: 10px !important;
        border-bottom: none !important;
        background: transparent !important;
        padding: 2px 0 16px 0 !important;
    }

    /* Hide Streamlit's default tab underline bar (::after on tab and highlight elements) */
    [data-testid="stTab"]::after,
    div[role="tab"]::after,
    button[role="tab"]::after,
    [data-baseweb="tab-highlight"],
    [data-baseweb="tab-border"],
    [data-testid="stTabs"] [data-baseweb="tab-highlight"],
    [data-testid="stTabs"] [data-baseweb="tab-border"],
    [data-testid="stTabs"] [role="tablist"] > div:not([role="tab"]),
    div[data-baseweb="tab-highlight"],
    div[data-baseweb="tab-border"],
    .react-aria-SelectionIndicator,
    [data-testid="stTab"] .react-aria-SelectionIndicator,
    div[role="tab"] .react-aria-SelectionIndicator,
    [data-testid="stTabs"] .react-aria-SelectionIndicator {
        display: none !important;
        content: none !important;
        height: 0 !important;
        width: 0 !important;
        visibility: hidden !important;
        opacity: 0 !important;
        border: none !important;
        background: transparent !important;
    }

    [data-testid="stTabs"] [data-testid="stTab"],
    [data-testid="stTabs"] div[role="tab"],
    [data-testid="stTabs"] button[role="tab"],
    [data-testid="stTab"] {
        background: rgba(255, 255, 255, 0.72) !important;
        border: 1px solid rgba(226, 232, 240, 0.95) !important;
        border-radius: 9px !important;
        padding: 7px 18px !important;
        min-height: 38px !important;
        display: inline-flex !important;
        align-items: center !important;
        gap: 8px !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        color: #475569 !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03) !important;
    }

    [data-testid="stTab"] p,
    [data-testid="stTab"] div,
    [data-testid="stTab"] span,
    [data-testid="stTabs"] div[role="tab"] p,
    [data-testid="stTabs"] div[role="tab"] div,
    [data-testid="stTabs"] div[role="tab"] span {
        color: inherit !important;
        margin: 0 !important;
        font-size: inherit !important;
        font-weight: inherit !important;
        display: inline-flex !important;
        align-items: center !important;
    }

    [data-testid="stTab"]:hover:not([aria-selected="true"]):not([data-selected="true"]),
    [data-testid="stTabs"] div[role="tab"]:hover:not([aria-selected="true"]):not([data-selected="true"]) {
        color: #0F172A !important;
        background: #FFFFFF !important;
        border-color: #CBD5E1 !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06) !important;
    }

    /* Active Tab (Teal Glow & Mint Background) */
    [data-testid="stTab"][aria-selected="true"],
    [data-testid="stTab"][data-selected="true"],
    [data-testid="stTabs"] div[role="tab"][aria-selected="true"],
    [data-testid="stTabs"] div[role="tab"][data-selected="true"],
    [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #0F766E !important;
        border: 1.5px solid #14B8A6 !important;
        background: #E6F8F6 !important;
        background-color: #E6F8F6 !important;
        font-weight: 600 !important;
        box-shadow: 0 0 12px rgba(45, 212, 191, 0.28), 0 2px 4px rgba(15, 118, 110, 0.08) !important;
    }

    [data-testid="stTab"][aria-selected="true"] p,
    [data-testid="stTab"][data-selected="true"] p,
    [data-testid="stTabs"] div[role="tab"][aria-selected="true"] p,
    [data-testid="stTabs"] div[role="tab"][data-selected="true"] p {
        color: #0F766E !important;
        font-weight: 600 !important;
    }

    /* Tab Icons via vector data URIs */
    [data-testid="stTab"]:nth-of-type(1)::before,
    [data-testid="stTabs"] div[role="tab"]:nth-of-type(1)::before,
    [data-testid="stTabs"] button[role="tab"]:nth-of-type(1)::before {
        content: '' !important;
        display: inline-block !important;
        width: 15px !important;
        height: 15px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230D9488' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='12 2 2 7 12 12 22 7 12 2'/%3E%3Cpolyline points='2 17 12 22 22 17'/%3E%3Cpolyline points='2 12 12 17 22 12'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
        flex-shrink: 0 !important;
    }

    [data-testid="stTab"]:nth-of-type(2)::before,
    [data-testid="stTabs"] div[role="tab"]:nth-of-type(2)::before,
    [data-testid="stTabs"] button[role="tab"]:nth-of-type(2)::before {
        content: '' !important;
        display: inline-block !important;
        width: 14px !important;
        height: 14px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='5 3 19 12 5 21 5 3'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
        flex-shrink: 0 !important;
    }

    [data-theme="dark"] [data-testid="stTab"],
    .dark-theme [data-testid="stTab"] {
        background: rgba(30, 41, 59, 0.7) !important;
        border-color: #334155 !important;
        color: #94A3B8 !important;
    }

    [data-theme="dark"] [data-testid="stTab"][aria-selected="true"],
    [data-theme="dark"] [data-testid="stTab"][data-selected="true"],
    .dark-theme [data-testid="stTab"][aria-selected="true"],
    .dark-theme [data-testid="stTab"][data-selected="true"] {
        background: rgba(20, 184, 166, 0.16) !important;
        border-color: #2DD4BF !important;
        color: #2DD4BF !important;
        box-shadow: 0 0 12px rgba(45, 212, 191, 0.25) !important;
    }

    /* ── Summary Metric Cards Grid (3 Columns) ── */
    .schema-metrics-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 16px;
        margin-bottom: 22px;
        margin-top: 4px;
        width: 100%;
        box-sizing: border-box;
    }

    .schema-metric-card {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 16px 20px;
        border-radius: 14px;
        box-sizing: border-box;
        transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.2s ease, border-color 0.2s ease;
    }

    .schema-metric-card:hover {
        transform: translateY(-2px);
    }

    /* Card 1: Total Columns (Blue) */
    .schema-metric-card.card-total {
        background: linear-gradient(135deg, #FFFFFF 0%, #F0F9FF 100%);
        border: 1.5px solid #BAE6FD;
        box-shadow: 0 4px 14px -2px rgba(2, 132, 199, 0.08);
    }
    .schema-metric-card.card-total:hover {
        box-shadow: 0 8px 22px -2px rgba(2, 132, 199, 0.16);
        border-color: #7DD3FC;
    }
    .schema-card-icon-box.icon-blue {
        width: 44px;
        height: 44px;
        border-radius: 10px;
        background: #E0F2FE;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    /* Card 2: Primary Key Columns (Green/Teal) */
    .schema-metric-card.card-pk {
        background: linear-gradient(135deg, #FFFFFF 0%, #F0FDF4 100%);
        border: 1.5px solid #A7F3D0;
        box-shadow: 0 4px 14px -2px rgba(16, 185, 129, 0.08);
    }
    .schema-metric-card.card-pk:hover {
        box-shadow: 0 8px 22px -2px rgba(16, 185, 129, 0.16);
        border-color: #6EE7B7;
    }
    .schema-card-icon-box.icon-green {
        width: 44px;
        height: 44px;
        border-radius: 10px;
        background: #D1FAE5;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    /* Card 3: Nullable Columns (Purple/Blue) */
    .schema-metric-card.card-nullable {
        background: linear-gradient(135deg, #FFFFFF 0%, #FAF5FF 100%);
        border: 1.5px solid #DDD6FE;
        box-shadow: 0 4px 14px -2px rgba(124, 58, 237, 0.08);
    }
    .schema-metric-card.card-nullable:hover {
        box-shadow: 0 8px 22px -2px rgba(124, 58, 237, 0.16);
        border-color: #C4B5FD;
    }
    .schema-card-icon-box.icon-purple {
        width: 44px;
        height: 44px;
        border-radius: 10px;
        background: #EDE9FE;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .schema-card-content {
        display: flex;
        flex-direction: column;
    }

    .schema-card-label {
        font-size: 13px;
        font-weight: 600;
        color: #0F172A;
        margin-bottom: 2px;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .schema-card-value {
        font-size: 26px;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.1;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    /* Dark Mode Overrides for Cards */
    [data-theme="dark"] .schema-metric-card.card-total,
    .dark-theme .schema-metric-card.card-total {
        background: linear-gradient(135deg, #0F172A 0%, #071E3D 100%);
        border-color: rgba(2, 132, 199, 0.35);
    }
    [data-theme="dark"] .schema-card-icon-box.icon-blue,
    .dark-theme .schema-card-icon-box.icon-blue {
        background: rgba(2, 132, 199, 0.22);
    }

    [data-theme="dark"] .schema-metric-card.card-pk,
    .dark-theme .schema-metric-card.card-pk {
        background: linear-gradient(135deg, #0F172A 0%, #062D24 100%);
        border-color: rgba(16, 185, 129, 0.35);
    }
    [data-theme="dark"] .schema-card-icon-box.icon-green,
    .dark-theme .schema-card-icon-box.icon-green {
        background: rgba(16, 185, 129, 0.22);
    }

    [data-theme="dark"] .schema-metric-card.card-nullable,
    .dark-theme .schema-metric-card.card-nullable {
        background: linear-gradient(135deg, #0F172A 0%, #1F103A 100%);
        border-color: rgba(124, 58, 237, 0.35);
    }
    [data-theme="dark"] .schema-card-icon-box.icon-purple,
    .dark-theme .schema-card-icon-box.icon-purple {
        background: rgba(124, 58, 237, 0.22);
    }

    [data-theme="dark"] .schema-card-label,
    .dark-theme .schema-card-label {
        color: #F8FAFC;
    }

    [data-theme="dark"] .schema-card-value,
    .dark-theme .schema-card-value {
        color: #FFFFFF;
    }

    /* ── Redesigned Schema Table ── */
    .schema-table-container {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 13px;
        overflow: hidden;
        box-shadow: 0 4px 16px -2px rgba(0, 0, 0, 0.04);
        max-width: 100%;
        margin-top: 4px;
    }

    .schema-table-wrap {
        overflow-x: auto;
        width: 100%;
    }

    .schema-table {
        width: 100%;
        border-collapse: collapse;
        border-spacing: 0;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .schema-table thead {
        background: #D2ECEA;
        border-bottom: 1.5px solid #CCFBF1;
    }

    .schema-table th {
        padding: 12px 18px;
        border-right: 1px solid #C7D9E2;
        text-align: left;
        font-size: 12.5px;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.01em;
        vertical-align: middle;
        white-space: nowrap;
    }

    .schema-table th .th-hash {
        color: #0D9488;
        font-weight: 800;
        font-size: 14px;
        margin-right: 4px;
        display: inline-block;
        vertical-align: middle;
    }

    .schema-table th .th-icon {
        display: inline-flex;
        align-items: center;
        margin-right: 6px;
        vertical-align: middle;
    }

    .schema-table td {
        padding: 12px 18px;
        border-bottom: 1px solid #E2E8F0;
        border-right: 1px solid #CBD5E1;
        vertical-align: middle;
        font-size: 13px;
    }

    .schema-table th:last-child,
    .schema-table td:last-child {
        border-right: none;
    }

    .schema-table tbody tr:last-child td {
        border-bottom: none;
    }

    /* Row Backgrounds: Alternating Subtle Blue & White */
    .schema-table tbody tr:nth-child(odd) {
        background: #FFFFFF;
    }

    .schema-table tbody tr:nth-child(even) {
        background: #F2F7FD;
    }

    .schema-table tbody tr:hover {
        background: #E6F7F5 !important;
        transition: background 0.15s ease;
    }

    [data-theme="dark"] .schema-table-container,
    .dark-theme .schema-table-container {
        background: #0F172A;
        border-color: #334155;
    }

    [data-theme="dark"] .schema-table thead,
    .dark-theme .schema-table thead {
        background: #0B2527;
        border-bottom-color: #134E4A;
    }

    [data-theme="dark"] .schema-table th,
    .dark-theme .schema-table th {
        color: #2DD4BF;
    }

    [data-theme="dark"] .schema-table td,
    .dark-theme .schema-table td {
        border-bottom-color: #1E293B;
        border-right-color: #1E293B;
    }

    [data-theme="dark"] .schema-table tbody tr:nth-child(odd),
    .dark-theme .schema-table tbody tr:nth-child(odd) {
        background: #0F172A;
    }

    [data-theme="dark"] .schema-table tbody tr:nth-child(even),
    .dark-theme .schema-table tbody tr:nth-child(even) {
        background: #09111E;
    }

    [data-theme="dark"] .schema-table tbody tr:hover,
    .dark-theme .schema-table tbody tr:hover {
        background: rgba(20, 184, 166, 0.12) !important;
    }

    /* Column Name */
    .col-name-text {
        font-weight: 600;
        color: #0F172A;
        font-size: 13.5px;
    }

    [data-theme="dark"] .col-name-text,
    .dark-theme .col-name-text {
        color: #F8FAFC;
    }

    /* Data Type Badge */
    .schema-type-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 3.5px 9px;
        background: #F1F5F9;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        white-space: nowrap;
    }

    .type-mini-badge {
        font-size: 10px;
        font-weight: 700;
        padding: 1.5px 4.5px;
        border-radius: 4px;
        display: inline-block;
        line-height: 1.1;
    }

    .type-badge-num {
        background: #E0F2FE;
        color: #0284C7;
    }

    .type-badge-str {
        background: #E0F2FE;
        color: #0284C7;
    }

    .type-badge-bool {
        background: #DCFCE7;
        color: #166534;
    }

    .type-badge-json {
        background: #EDE9FE;
        color: #7C3AED;
    }

    .type-mini-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .type-name-text {
        font-size: 12px;
        font-weight: 600;
        color: #334155;
        letter-spacing: -0.01em;
    }

    [data-theme="dark"] .schema-type-pill,
    .dark-theme .schema-type-pill {
        background: rgba(30, 41, 59, 0.7);
        border-color: #334155;
    }

    [data-theme="dark"] .type-name-text,
    .dark-theme .type-name-text {
        color: #CBD5E1;
    }

    /* Badges (Nullable & Key Info) */
    .badge-pill {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 3px 12px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        line-height: 1.3;
        white-space: nowrap;
    }

    .badge-yes {
        background: #DCFCE7;
        color: #166534;
    }

    .badge-no {
        background: #FEE2E2;
        color: #991B1B;
    }

    .badge-pk {
        background: #DCFCE7;
        border: 1px solid #A7F3D0;
        color: #065F46;
        gap: 5px;
        padding: 3px 10px;
    }

    .badge-fk {
        background: #E0F2FE;
        border: 1px solid #BAE6FD;
        color: #0369A1;
        gap: 5px;
        padding: 3px 10px;
    }

    [data-theme="dark"] .badge-yes,
    .dark-theme .badge-yes {
        background: rgba(22, 101, 52, 0.3);
        color: #4ADE80;
        border: 1px solid rgba(74, 222, 128, 0.25);
    }

    [data-theme="dark"] .badge-no,
    .dark-theme .badge-no {
        background: rgba(153, 27, 27, 0.3);
        color: #F87171;
        border: 1px solid rgba(248, 113, 113, 0.25);
    }

    [data-theme="dark"] .badge-pk,
    .dark-theme .badge-pk {
        background: rgba(6, 95, 70, 0.3);
        border-color: rgba(52, 211, 153, 0.35);
        color: #34D399;
    }

    .dash-text {
        color: #94A3B8;
        font-size: 14px;
        font-weight: 500;
    }

    .default-val-text {
        font-size: 12.5px;
        color: #334155;
        font-weight: 500;
        font-family: 'JetBrains Mono', 'Courier New', monospace;
    }

    [data-theme="dark"] .default-val-text,
    .dark-theme .default-val-text {
        color: #94A3B8;
    }

    /* Responsive */
    @media (max-width: 900px) {
        .schema-metrics-grid {
            grid-template-columns: 1fr;
        }
    }

    /* ═══════════════════════════════════════════════════════════════════
       LIVE DATA PREVIEW TAB — REDESIGN
       ═══════════════════════════════════════════════════════════════════ */

    /* Toolbar Card Layout (Container around the 3 columns) */
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stHorizontalBlock"]:first-of-type,
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stHorizontalBlock"]:first-of-type,
    [data-testid="stTabs"] [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]),
    .live-preview-toolbar-card {
        background: #EDF5FE !important;
        background-color: #EDF5FE !important;
        border: 1.5px solid #D0E1FD !important;
        border-radius: 14px !important;
        padding: 16px 22px 14px 22px !important;
        margin-bottom: 20px !important;
        margin-top: 4px !important;
        box-shadow: 0 2px 8px rgba(37, 99, 235, 0.04) !important;
        align-items: center !important;
    }

    [data-theme="dark"] div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stHorizontalBlock"]:first-of-type,
    [data-theme="dark"] div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stHorizontalBlock"]:first-of-type,
    [data-theme="dark"] [data-testid="stTabs"] [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]),
    .dark-theme div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stHorizontalBlock"]:first-of-type,
    .dark-theme div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stHorizontalBlock"]:first-of-type,
    .dark-theme [data-testid="stTabs"] [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]) {
        background: rgba(15, 23, 42, 0.75) !important;
        background-color: rgba(15, 23, 42, 0.75) !important;
        border-color: #1E293B !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25) !important;
    }

    /* Vertical centering of columns inside the toolbar */
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stHorizontalBlock"]:first-of-type > [data-testid="stColumn"],
    [data-testid="stTabs"] [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]) > [data-testid="stColumn"] {
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
    }

    /* Slider Column (Left) */
    .sample-size-header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 4px;
    }

    .sample-size-icon {
        display: inline-flex;
        align-items: center;
    }

    .sample-size-title {
        font-size: 13.5px;
        font-weight: 700;
        color: #0F172A;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .sample-size-pill {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 6px;
        padding: 1.5px 9px;
        font-size: 12.5px;
        font-weight: 700;
        color: #0F172A;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .sample-size-info {
        display: inline-flex;
        align-items: center;
        color: #64748B;
        cursor: help;
    }

    /* Streamlit Slider Styling */
    [data-testid="stSlider"] {
        padding-top: 0 !important;
        padding-bottom: 0 !important;
        margin-top: -2px !important;
    }

    /* Hide redundant slider thumb value / tick bar in live preview toolbar */
    [data-testid="stSlider"] output,
    [data-testid="stSlider"] [data-testid="stSliderThumbValue"],
    [data-testid="stSlider"] [data-testid="stSliderValue"],
    [data-testid="stSlider"] [data-testid="stSliderTickBar"],
    [data-testid="stSlider"] div[data-rac] output,
    [data-testid="stSlider"] div[data-rac] [aria-hidden="true"] p,
    [data-testid="stSlider"] div[data-rac][data-orientation="horizontal"] > div > div > div:not([data-rac]),
    [data-testid="stSlider"] .st-emotion-cache-1jxrdmn > div:not([style*="clip"]) {
        display: none !important;
    }

    /* Slider Track Background */
    [data-testid="stSlider"] .efbyxod2,
    [data-testid="stSlider"] .st-emotion-cache-eihkeu {
        background: transparent !important;
        background-color: transparent !important;
        position: relative !important;
    }

    [data-testid="stSlider"] .efbyxod2::before,
    [data-testid="stSlider"] .st-emotion-cache-eihkeu::before {
        content: '' !important;
        position: absolute !important;
        top: 50% !important;
        left: 0 !important;
        right: 0 !important;
        height: 6px !important;
        background: #CBD5E1 !important;
        border-radius: 3px !important;
        transform: translateY(-50%) !important;
        z-index: 1 !important;
    }

    /* Slider Filled Track */
    [data-testid="stSlider"] .efbyxod5,
    [data-testid="stSlider"] .st-emotion-cache-1x8spwu {
        background: #0D9488 !important;
        background-color: #0D9488 !important;
        height: 6px !important;
        border-radius: 3px !important;
        top: 50% !important;
        transform: translateY(-50%) !important;
        z-index: 2 !important;
    }

    /* Slider Thumb (Teal Circle with White Border) */
    [data-testid="stSlider"] [role="slider"],
    [data-testid="stSlider"] .efbyxod3,
    [data-testid="stSlider"] .st-emotion-cache-1jxrdmn {
        background: #0D9488 !important;
        background-color: #0D9488 !important;
        border: 2.5px solid #FFFFFF !important;
        box-shadow: 0 2px 6px rgba(13, 148, 136, 0.45) !important;
        width: 18px !important;
        height: 18px !important;
        min-width: 18px !important;
        min-height: 18px !important;
        border-radius: 50% !important;
        cursor: grab !important;
        outline: none !important;
        top: 50% !important;
        transform: translate(-50%, -50%) !important;
        z-index: 3 !important;
    }

    /* Row Count Column (Center) */
    .preview-count-wrapper {
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        min-height: 52px;
    }

    .preview-count-pill {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 9999px;
        padding: 7px 18px;
        display: inline-flex;
        align-items: center;
        gap: 9px;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
    }

    .preview-count-icon-box {
        width: 22px;
        height: 22px;
        border-radius: 5px;
        background: #E6F8F6;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .preview-count-text {
        font-size: 13.5px;
        font-weight: 600;
        color: #1E293B;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    [data-theme="dark"] .preview-count-pill,
    .dark-theme .preview-count-pill {
        background: #1E293B;
        border-color: #334155;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
    }
    [data-theme="dark"] .preview-count-text,
    .dark-theme .preview-count-text {
        color: #F1F5F9;
    }

    /* Export Button Column (Right) */
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"],
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"],
    [data-testid="stTabs"] [data-testid="stDownloadButton"] {
        display: flex !important;
        justify-content: flex-end !important;
        align-items: center !important;
        width: 100% !important;
    }

    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button,
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button,
    [data-testid="stTabs"] [data-testid="stDownloadButton"] button {
        border: 1.5px solid #14B8A6 !important;
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        color: #0F766E !important;
        border-radius: 9999px !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        padding: 8px 24px !important;
        box-shadow: 0 1px 3px rgba(13, 148, 136, 0.08) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        width: auto !important;
        min-height: 40px !important;
    }

    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button:hover,
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button:hover,
    [data-testid="stTabs"] [data-testid="stDownloadButton"] button:hover {
        background: #F0FDFA !important;
        background-color: #F0FDFA !important;
        border-color: #0D9488 !important;
        color: #0F766E !important;
        box-shadow: 0 3px 10px rgba(13, 148, 136, 0.2) !important;
        transform: translateY(-1px);
    }

    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button::before,
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button::before,
    [data-testid="stTabs"] [data-testid="stDownloadButton"] button::before {
        content: '' !important;
        display: inline-block !important;
        width: 15px !important;
        height: 15px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F766E' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='7 10 12 15 17 10'/%3E%3Cline x1='12' x2='12' y1='15' y2='3'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
        flex-shrink: 0 !important;
    }

    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button p,
    div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button p,
    [data-testid="stTabs"] [data-testid="stDownloadButton"] button p {
        color: #0F766E !important;
        font-weight: 600 !important;
        margin: 0 !important;
        font-size: 13.5px !important;
    }

    [data-theme="dark"] div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button,
    [data-theme="dark"] div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button,
    [data-theme="dark"] [data-testid="stTabs"] [data-testid="stDownloadButton"] button,
    .dark-theme div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button,
    .dark-theme div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button,
    .dark-theme [data-testid="stTabs"] [data-testid="stDownloadButton"] button {
        background: rgba(20, 184, 166, 0.12) !important;
        background-color: rgba(20, 184, 166, 0.12) !important;
        border-color: #2DD4BF !important;
        color: #2DD4BF !important;
    }

    [data-theme="dark"] div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button p,
    [data-theme="dark"] div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button p,
    [data-theme="dark"] [data-testid="stTabs"] [data-testid="stDownloadButton"] button p,
    .dark-theme div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button p,
    .dark-theme div[role="tabpanel"]:has([data-testid="stSlider"]) [data-testid="stDownloadButton"] button p,
    .dark-theme [data-testid="stTabs"] [data-testid="stDownloadButton"] button p {
        color: #2DD4BF !important;
    }

    /* Live Data Table Container */
    .live-preview-table-container {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 4px 16px -2px rgba(0, 0, 0, 0.04);
        width: 100%;
        margin-top: 4px;
        box-sizing: border-box;
    }

    .live-preview-table-wrap {
        overflow-x: auto;
        width: 100%;
        max-height: 580px;
        overflow-y: auto;
    }

    .live-preview-table-wrap::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    .live-preview-table-wrap::-webkit-scrollbar-thumb {
        background: #CBD5E1;
        border-radius: 3px;
    }
    .live-preview-table-wrap::-webkit-scrollbar-thumb:hover {
        background: #94A3B8;
    }

    .live-preview-table {
        width: 100%;
        border-collapse: collapse;
        border-spacing: 0;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 13.5px;
    }

    .live-preview-table thead {
        background: #D8F5F3;
        border-bottom: 1.5px solid #CCFBF1;
        position: sticky;
        top: 0;
        z-index: 2;
    }

    .live-preview-table th {
        padding: 12px 18px;
        font-size: 13px;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.01em;
        vertical-align: middle;
        white-space: nowrap;
        border-right: 1px solid rgba(204, 251, 241, 0.8);
    }
    .live-preview-table th:last-child {
        border-right: none;
    }

    .live-preview-table th .th-col-hash {
        color: #0D9488;
        font-weight: 800;
        font-size: 14px;
        margin-right: 5px;
        display: inline-block;
        vertical-align: middle;
    }

    .live-preview-table td {
        padding: 11px 18px;
        border-bottom: 1px solid #E2E8F0;
        border-right: 1px solid rgba(226, 232, 240, 0.6);
        vertical-align: middle;
        color: #1E293B;
        line-height: 1.4;
        white-space: nowrap;
    }
    .live-preview-table td:last-child {
        border-right: none;
    }
    .live-preview-table tbody tr:last-child td {
        border-bottom: none;
    }

    /* Alternating row styling: odd #F2F7FD, even #FFFFFF */
    .live-preview-table tbody tr:nth-child(odd) {
        background: #F2F7FD;
    }
    .live-preview-table tbody tr:nth-child(even) {
        background: #FFFFFF;
    }

    .live-preview-table tbody tr:hover {
        background: #E6F7F5 !important;
        transition: background 0.15s ease;
    }

    .live-preview-table td.cell-num {
        text-align: right;
        font-variant-numeric: tabular-nums;
        font-feature-settings: "tnum";
    }

    .live-preview-table td.cell-text {
        text-align: left;
    }

    .cell-null-dash {
        color: #94A3B8;
        font-weight: 500;
    }

    /* Dark Mode Overrides for Preview Tab */
    [data-theme="dark"] .live-preview-toolbar-card,
    [data-theme="dark"] [data-testid="stTabs"] div[role="tabpanel"]:nth-of-type(2) [data-testid="stHorizontalBlock"]:first-of-type,
    .dark-theme .live-preview-toolbar-card,
    .dark-theme [data-testid="stTabs"] div[role="tabpanel"]:nth-of-type(2) [data-testid="stHorizontalBlock"]:first-of-type {
        background: rgba(15, 23, 42, 0.65) !important;
        border-color: #334155 !important;
    }

    [data-theme="dark"] .sample-size-title,
    .dark-theme .sample-size-title {
        color: #F8FAFC !important;
    }

    [data-theme="dark"] .sample-size-pill,
    .dark-theme .sample-size-pill {
        background: #1E293B !important;
        color: #F8FAFC !important;
        border-color: #334155 !important;
    }

    [data-theme="dark"] .preview-count-pill,
    .dark-theme .preview-count-pill {
        background: #1E293B !important;
        border-color: #334155 !important;
    }

    [data-theme="dark"] .preview-count-text,
    .dark-theme .preview-count-text {
        color: #F8FAFC !important;
    }

    [data-theme="dark"] .preview-export-wrapper [data-testid="stDownloadButton"] button,
    .dark-theme .preview-export-wrapper [data-testid="stDownloadButton"] button {
        background: #0F172A !important;
        border-color: #2DD4BF !important;
        color: #2DD4BF !important;
    }

    [data-theme="dark"] .live-preview-table-container,
    .dark-theme .live-preview-table-container {
        background: #0F172A;
        border-color: #334155;
    }

    [data-theme="dark"] .live-preview-table thead,
    .dark-theme .live-preview-table thead {
        background: #0B2527;
        border-bottom-color: #134E4A;
    }

    [data-theme="dark"] .live-preview-table th,
    .dark-theme .live-preview-table th {
        color: #2DD4BF;
        border-right-color: #134E4A;
    }

    [data-theme="dark"] .live-preview-table td,
    .dark-theme .live-preview-table td {
        color: #F8FAFC;
        border-bottom-color: #1E293B;
        border-right-color: #1E293B;
    }

    [data-theme="dark"] .live-preview-table tbody tr:nth-child(odd),
    .dark-theme .live-preview-table tbody tr:nth-child(odd) {
        background: #09111E;
    }

    [data-theme="dark"] .live-preview-table tbody tr:nth-child(even),
    .dark-theme .live-preview-table tbody tr:nth-child(even) {
        background: #0F172A;
    }

    [data-theme="dark"] .live-preview-table tbody tr:hover,
    .dark-theme .live-preview-table tbody tr:hover {
        background: rgba(20, 184, 166, 0.12) !important;
    }
    """


def render_schema_inspection_header() -> None:
    """Renders the top section heading with the database icon container."""
    from ui.components import render_html
    st.markdown(f"<style>\n{get_schema_inspection_css()}\n</style>", unsafe_allow_html=True)
    html_markup = f"""
    <div class="schema-inspection-header">
        <div class="schema-header-icon-box">
            {DB_HEADER_SVG}
        </div>
        <span class="schema-header-title">Schema &amp; Data Inspection</span>
    </div>
    """
    render_html(html_markup)


def _get_type_badge_html(data_type: str) -> str:
    """Returns a contextual badge for the given SQL data type."""
    dt_str = str(data_type).strip()
    dt_clean = re.sub(r"\s+collate\s+\S+", "", dt_str, flags=re.IGNORECASE).strip()
    dt_lower = dt_clean.lower()

    if any(t in dt_lower for t in ("int", "bigint", "smallint", "tinyint", "mediumint")):
        prefix = '<span class="type-mini-badge type-badge-num">123</span>'
    elif any(t in dt_lower for t in ("varchar", "char", "text", "longtext", "mediumtext", "tinytext", "string")):
        prefix = '<span class="type-mini-badge type-badge-str">Aa</span>'
    elif any(t in dt_lower for t in ("date", "datetime", "timestamp", "time", "year")):
        prefix = f'<span class="type-mini-icon">{TYPE_CALENDAR_SVG}</span>'
    elif any(t in dt_lower for t in ("decimal", "numeric", "float", "double", "real")):
        prefix = f'<span class="type-mini-icon">{TYPE_COIN_DB_SVG}</span>'
    elif any(t in dt_lower for t in ("bool", "bit")):
        prefix = '<span class="type-mini-badge type-badge-bool">0/1</span>'
    elif "json" in dt_lower:
        prefix = '<span class="type-mini-badge type-badge-json">{}</span>'
    else:
        prefix = f'<span class="type-mini-icon">{TYPE_GENERIC_SVG}</span>'

    return f'<span class="schema-type-pill">{prefix}<span class="type-name-text">{html.escape(dt_clean)}</span></span>'


def render_schema_structure_tab(schema_data: List[Dict[str, Any]]) -> None:
    """
    Renders the complete Schema & Structure tab content:
    1. Summary Metric Cards: Total Columns, Primary Key Columns, Nullable Columns.
    2. Redesigned Schema Table with contextual badges, alternating rows, and hover effects.
    """
    from ui.components import render_html
    if not schema_data:
        st.info("No columns returned for this table.")
        return

    # Dynamic metrics calculation
    total_cols = len(schema_data)
    pk_cols = sum(
        1
        for row in schema_data
        if "PRIMARY KEY" in str(row.get("Key Info", "")).upper()
    )
    nullable_cols = sum(
        1
        for row in schema_data
        if str(row.get("Nullable", "")).upper() == "YES"
    )

    # 1. Summary Metric Cards (3 Cards arranged horizontally)
    metrics_html = f"""
    <div class="schema-metrics-grid">
        <div class="schema-metric-card card-total">
            <div class="schema-card-icon-box icon-blue">
                {ICON_GRID_TOTAL_SVG}
            </div>
            <div class="schema-card-content">
                <div class="schema-card-label">Total Columns</div>
                <div class="schema-card-value">{total_cols}</div>
            </div>
        </div>

        <div class="schema-metric-card card-pk">
            <div class="schema-card-icon-box icon-green">
                {ICON_KEY_PK_SVG}
            </div>
            <div class="schema-card-content">
                <div class="schema-card-label">Primary Key Columns</div>
                <div class="schema-card-value">{pk_cols}</div>
            </div>
        </div>

        <div class="schema-metric-card card-nullable">
            <div class="schema-card-icon-box icon-purple">
                {ICON_HASH_NULLABLE_SVG}
            </div>
            <div class="schema-card-content">
                <div class="schema-card-label">Nullable Columns</div>
                <div class="schema-card-value">{nullable_cols}</div>
            </div>
        </div>
    </div>
    """
    render_html(metrics_html)

    # 2. Table Rows
    rows_html = []
    for row in schema_data:
        col_name = str(row.get("Column Name", ""))
        data_type = str(row.get("Data Type", ""))
        nullable = str(row.get("Nullable", "")).upper()
        key_info = str(row.get("Key Info", ""))
        default_val = row.get("Default", "")

        type_badge = _get_type_badge_html(data_type)

        if nullable == "YES":
            nullable_badge = '<span class="badge-pill badge-yes">YES</span>'
        else:
            nullable_badge = '<span class="badge-pill badge-no">NO</span>'

        if "PRIMARY KEY" in key_info.upper():
            key_badge = f'<span class="badge-pill badge-pk">{BADGE_KEY_TINY_SVG} PRIMARY KEY</span>'
        elif "FOREIGN KEY" in key_info.upper():
            key_badge = '<span class="badge-pill badge-fk">🔗 FOREIGN KEY</span>'
        else:
            key_badge = '<span class="dash-text">-</span>'

        if default_val is not None and str(default_val).strip() not in ("-", "", "None", "null"):
            default_badge = f'<span class="default-val-text">{html.escape(str(default_val))}</span>'
        else:
            default_badge = '<span class="dash-text">-</span>'

        rows_html.append(
            f"""
            <tr>
                <td class="col-cell-name"><span class="col-name-text">{html.escape(col_name)}</span></td>
                <td>{type_badge}</td>
                <td style="text-align: center;">{nullable_badge}</td>
                <td>{key_badge}</td>
                <td>{default_badge}</td>
            </tr>
            """
        )

    table_html = f"""
    <div class="schema-table-container">
        <div class="schema-table-wrap">
            <table class="schema-table">
                <thead>
                    <tr>
                        <th style="width: 24%;"><span class="th-hash">#</span> Column Name</th>
                        <th style="width: 22%;">{TH_LAYERS_SVG} Data Type</th>
                        <th style="width: 16%; text-align: center;">{TH_HELP_SVG} Nullable</th>
                        <th style="width: 20%;">{TH_KEY_SVG} Key Info</th>
                        <th style="width: 18%;">{TH_GEAR_SVG} Default</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(rows_html)}
                </tbody>
            </table>
        </div>
    </div>
    """
    render_html(table_html)


def _get_column_header_icon(col_name: str, col_dtype: Any = None) -> str:
    """Returns a contextual SVG icon for a table column header."""
    name_lower = str(col_name).strip().lower()
    dtype_str = str(col_dtype).lower() if col_dtype is not None else ""

    if name_lower.endswith("_id") or name_lower == "id" or "code" in name_lower or "key" in name_lower:
        return '<span class="th-col-hash">#</span>'
    elif any(k in name_lower for k in ("salary", "price", "amount", "cost", "revenue", "pay", "wage", "fee", "rate", "balance", "bonus", "tax")):
        return TH_COIN_DB_SVG
    elif any(k in name_lower for k in ("date", "time", "year", "month", "day", "joining", "birth", "created", "updated")):
        return TH_CALENDAR_SVG
    elif any(k in name_lower for k in ("name", "user", "employee", "person", "author", "customer", "client", "contact", "manager", "lead", "agent")):
        return TH_USER_SVG
    elif any(k in name_lower for k in ("project", "task", "item", "product", "title", "service", "category", "type", "role")):
        return TH_LAYERS_SVG
    elif any(k in name_lower for k in ("dept", "department", "office", "company", "org", "organization", "branch", "store", "division")):
        return TH_BUILDING_SVG
    elif any(k in name_lower for k in ("email", "mail")):
        return TH_MAIL_SVG
    elif any(k in name_lower for k in ("phone", "mobile", "tel", "cell")):
        return TH_PHONE_SVG
    elif any(k in name_lower for k in ("city", "state", "country", "location", "address", "region", "zip", "postal")):
        return TH_PIN_SVG
    elif "int" in dtype_str or "float" in dtype_str or "decimal" in dtype_str or "num" in dtype_str:
        return '<span class="th-col-hash">#</span>'
    elif "date" in dtype_str or "time" in dtype_str:
        return TH_CALENDAR_SVG
    else:
        return TH_LAYERS_SVG


def _is_numeric_column(col_name: str, series: Any) -> bool:
    """Determines whether a column should be right-aligned as numeric."""
    import pandas as pd
    name_lower = str(col_name).strip().lower()
    if any(k in name_lower for k in ("phone", "mobile", "tel", "cell", "zip", "postal", "pin", "ssn")):
        return False
    if hasattr(series, "dtype") and pd.api.types.is_numeric_dtype(series):
        return True
    if name_lower.endswith("_id") or name_lower == "id":
        return True
    if any(k in name_lower for k in ("salary", "price", "amount", "cost", "revenue", "count", "quantity", "fee", "balance", "bonus", "tax")):
        return True
    if hasattr(series, "dropna"):
        non_null = series.dropna()
        if not non_null.empty:
            first_val = str(non_null.iloc[0]).strip()
            if first_val.replace(".", "", 1).replace("-", "", 1).isdigit():
                return True
    return False


def render_live_data_preview_tab(engine: Any, db_name: str, tbl_name: str) -> None:
    """
    Renders the complete Live Data Preview tab:
    1. Sample Size Toolbar:
       - Sample size label with layers icon, current selected value pill, and info tooltip.
       - Interactive sample size slider (5, 10, 25, 50, 100).
       - Live row count badge ("Displaying X sample rows") with mint table icon.
       - Native Export CSV download button styled with pill shape and download icon.
    2. Data Table Redesign:
       - Soft mint/teal header background with contextual column icons.
       - Alternating subtle light blue (#F2F7FD) and white (#FFFFFF) rows.
       - Smooth hover highlighting (#E6F7F5).
       - RAW DATABASE VALUES PRESERVED 100% (zero formatting, no currency signs, no thousand separators, no date conversions).
    """
    from src.metadata import MySQLMetadataInspector
    from ui.components import render_html
    import pandas as pd

    slider_key = f"live_preview_sample_size_{tbl_name}"
    current_limit = st.session_state.get(slider_key, 10)

    # 1. Toolbar Card
    toolbar_col1, toolbar_col2, toolbar_col3 = st.columns([1.5, 1.3, 0.9], gap="medium")

    with toolbar_col1:
        st.markdown(
            f"""
            <div class="sample-size-header">
                <span class="sample-size-icon">{TH_LAYERS_SVG}</span>
                <span class="sample-size-title">Sample Size</span>
                <span class="sample-size-pill">{current_limit}</span>
                <span class="sample-size-info" title="Limit the number of preview rows loaded from the database.">{INFO_CIRCLE_SVG}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        selected_limit = st.select_slider(
            "Sample Size",
            options=[5, 10, 25, 50, 100],
            value=current_limit if current_limit in [5, 10, 25, 50, 100] else 10,
            label_visibility="collapsed",
            key=slider_key,
        )

    # Query preview data using the selected sample size
    preview_df = MySQLMetadataInspector.get_table_preview(
        engine, db_name, tbl_name, limit=selected_limit
    )

    with toolbar_col2:
        count_val = len(preview_df)
        rows_label = f"Displaying {count_val} sample row" if count_val == 1 else f"Displaying {count_val} sample rows"
        st.markdown(
            f"""
            <div class="preview-count-wrapper">
                <div class="preview-count-pill">
                    <span class="preview-count-icon-box">{ICON_COUNT_GRID_SVG}</span>
                    <span class="preview-count-text">{rows_label}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with toolbar_col3:
        if not preview_df.empty:
            csv_data = preview_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Export CSV",
                data=csv_data,
                file_name=f"{tbl_name}_preview.csv",
                mime="text/csv",
                use_container_width=False,
                key=f"dl_csv_{tbl_name}",
            )

    # 2. Render Data Table
    if preview_df.empty:
        st.info("This table is empty (0 rows found).")
        return

    # Determine column headers & alignment
    headers_html = []
    col_is_numeric = {}
    for col in preview_df.columns:
        col_str = str(col)
        series = preview_df[col]
        is_num = _is_numeric_column(col_str, series)
        col_is_numeric[col] = is_num
        icon_svg = _get_column_header_icon(col_str, series.dtype)
        align = "right" if is_num else "left"
        headers_html.append(f'<th style="text-align: {align};">{icon_svg} {html.escape(col_str)}</th>')

    # Build rows (CRITICAL: ZERO TRANSFORMATION of cell values)
    rows_html = []
    for _, row in preview_df.iterrows():
        cells_html = []
        for col in preview_df.columns:
            val = row[col]
            is_num = col_is_numeric[col]
            cell_class = "cell-num" if is_num else "cell-text"

            if val is None or pd.isna(val):
                cell_content = '<span class="cell-null-dash">-</span>'
            else:
                # Raw value conversion without ANY formatting or modification
                cell_content = html.escape(str(val))

            cells_html.append(f'<td class="{cell_class}">{cell_content}</td>')

        rows_html.append(f"<tr>{''.join(cells_html)}</tr>")

    table_markup = f"""
    <div class="live-preview-table-container">
        <div class="live-preview-table-wrap">
            <table class="live-preview-table">
                <thead>
                    <tr>
                        {''.join(headers_html)}
                    </tr>
                </thead>
                <tbody>
                    {''.join(rows_html)}
                </tbody>
            </table>
        </div>
    </div>
    """
    render_html(table_markup)
