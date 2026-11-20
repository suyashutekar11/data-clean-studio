"""
DataClean Studio — Modern Data Quality Profile Dialog View
Implements executive-grade data quality profile dialog matching the 2026 UI design:
- Streamlined header with analytics icon and close button.
- Clean Source Table / Workspace selection with inline pill Refresh button.
- Target Identity card with database icon and READ-ONLY BASELINE indicator.
- Single unified summary row with circular health score progress ring and 4 KPI cards (Rows, Columns, Duplicates, Findings).
- Compact rounded analysis tabs with contextual icons.
- Redesigned Column Quality Profiles table with soft mint/teal header, contextual icons, alternating rows, mini progress bar for Null %, and proper numeric alignment.
- Balanced footer actions (Download Report PDF and Close buttons).
"""

import html
import re
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import streamlit as st

from ui.components import render_html


# ═══════════════════════════════════════════════════════════════════════
# SVG ASSETS FOR DATA QUALITY PROFILE
# ═══════════════════════════════════════════════════════════════════════

DQP_ANALYTICS_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#0D9488" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="18" y1="20" x2="18" y2="4"></line>'
    '<line x1="6" y1="20" x2="6" y2="16"></line>'
    '<line x1="12" y1="20" x2="12" y2="10"></line>'
    '</svg>'
)

DQP_DB_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
    '<path d="M3 5v6c0 1.66 4.03 3 9 3s9-1.34 9-3V5"/>'
    '<path d="M3 11v6c0 1.66 4.03 3 9 3s9-1.34 9-3v-6"/>'
    '</svg>'
)

DQP_LOCK_SVG = (
    '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" style="margin-right:3px;">'
    '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>'
    '<path d="M7 11V7a5 5 0 0 1 10 0v4"></path>'
    '</svg>'
)

DQP_SPARKLE_SVG = (
    '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right:3px;">'
    '<path d="M12 2l2.4 7.2L22 12l-7.6 2.8L12 22l-2.4-7.2L2 12l7.6-2.8z"/>'
    '</svg>'
)

DQP_LAYERS_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polygon points="12 2 2 7 12 12 22 7 12 2"></polygon>'
    '<polyline points="2 17 12 22 22 17"></polyline>'
    '<polyline points="2 12 12 17 22 12"></polyline>'
    '</svg>'
)

DQP_COPY_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>'
    '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>'
    '</svg>'
)

DQP_ALERT_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
    '<line x1="12" y1="9" x2="12" y2="13"></line>'
    '<line x1="12" y1="17" x2="12.01" y2="17"></line>'
    '</svg>'
)

DQP_REFRESH_SVG = (
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21.5 2v6h-6M2.5 22v-6h6M2 11.5a10 10 0 0 1 18.8-4.3M22 12.5a10 10 0 0 1-18.8 4.2"/>'
    '</svg>'
)

DQP_DOWNLOAD_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>'
    '<polyline points="7 10 12 15 17 10"></polyline>'
    '<line x1="12" y1="15" x2="12" y2="3"></line>'
    '</svg>'
)

DQP_WARNING_TRIANGLE_TEAL_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#0D9488" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
    '<line x1="12" y1="9" x2="12" y2="13"></line>'
    '<line x1="12" y1="17" x2="12.01" y2="17"></line>'
    '</svg>'
)

DQP_GEAR_TEAL_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#0D9488" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="3"></circle>'
    '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>'
    '</svg>'
)

DQP_ALERT_ORANGE_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#EA580C" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
    '<line x1="12" y1="9" x2="12" y2="13"></line>'
    '<line x1="12" y1="17" x2="12.01" y2="17"></line>'
    '</svg>'
)

DQP_ALERT_AMBER_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#D97706" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
    '<line x1="12" y1="9" x2="12" y2="13"></line>'
    '<line x1="12" y1="17" x2="12.01" y2="17"></line>'
    '</svg>'
)

DQP_INFO_BLUE_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#0284C7" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
    '<circle cx="12" cy="12" r="10"></circle>'
    '<line x1="12" y1="16" x2="12" y2="12"></line>'
    '<line x1="12" y1="8" x2="12.01" y2="8"></line>'
    '</svg>'
)

DQP_TYPE_HEX_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<polygon points="12 2 22 8.5 22 15.5 12 22 2 15.5 2 8.5 12 2"/>'
    '</svg>'
)

DQP_SIGNAL_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="18" y1="20" x2="18" y2="10"/>'
    '<line x1="12" y1="20" x2="12" y2="4"/>'
    '<line x1="6" y1="20" x2="6" y2="14"/>'
    '</svg>'
)

DQP_DOC_SVG = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
    '<polyline points="14 2 14 8 20 8"/>'
    '<line x1="16" y1="13" x2="8" y2="13"/>'
    '<line x1="16" y1="17" x2="8" y2="17"/>'
    '</svg>'
)


# ═══════════════════════════════════════════════════════════════════════
# CSS STYLES FOR DATA QUALITY PROFILE DIALOG
# ═══════════════════════════════════════════════════════════════════════

def get_data_quality_profile_css() -> str:
    """Returns CSS rules for Data Quality Profile modal dialog."""
    return """
    /* ═══════════════════════════════════════════════════════════════════
       DATA QUALITY PROFILE — SIMPLIFIED MODERN REDESIGN
       ═══════════════════════════════════════════════════════════════════ */

    /* Dialog Container Rounding & Shadow */
    [data-testid="stDialog"] > div:first-child,
    div[role="dialog"] {
        border-radius: 20px !important;
        box-shadow: 0 20px 40px -10px rgba(15, 23, 42, 0.14), 0 0 1px rgba(15, 23, 42, 0.08) !important;
        border: 1px solid rgba(226, 232, 240, 0.95) !important;
        background: #FFFFFF !important;
    }

    /* Dialog Header */
    [data-testid="stDialog"] [data-testid="stDialogHeader"],
    div[role="dialog"] [data-testid="stDialogHeader"] {
        padding-bottom: 4px !important;
        margin-bottom: 10px !important;
    }

    [data-testid="stDialog"] [data-testid="stDialogHeader"] h2,
    div[role="dialog"] [data-testid="stDialogHeader"] h2 {
        display: inline-flex !important;
        align-items: center !important;
        gap: 10px !important;
        font-size: 19px !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        letter-spacing: -0.015em !important;
        font-family: 'Inter', -apple-system, sans-serif !important;
    }

    [data-testid="stDialog"] [data-testid="stDialogHeader"] h2::before,
    div[role="dialog"] [data-testid="stDialogHeader"] h2::before {
        content: '' !important;
        display: inline-flex !important;
        width: 30px !important;
        height: 30px !important;
        border-radius: 8px !important;
        background-color: #E6F8F6 !important;
        border: 1px solid #99F6E4 !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230D9488' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cline x1='18' y1='20' x2='18' y2='4'%3E%3C/line%3E%3Cline x1='6' y1='20' x2='6' y2='16'%3E%3C/line%3E%3Cline x1='12' y1='20' x2='12' y2='10'%3E%3C/line%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-position: center !important;
        background-size: 16px 16px !important;
        flex-shrink: 0 !important;
    }

    /* Dialog Close Button (top-right) */
    [data-testid="stDialog"] [data-testid="stDialogHeader"] button,
    div[role="dialog"] [data-testid="stDialogHeader"] button {
        color: #64748B !important;
        transition: all 0.15s ease !important;
    }
    [data-testid="stDialog"] [data-testid="stDialogHeader"] button:hover,
    div[role="dialog"] [data-testid="stDialogHeader"] button:hover {
        color: #0F172A !important;
        background-color: #F1F5F9 !important;
    }

    /* ── Scope Radio & Refresh Row ── */
    [data-testid="stDialog"] div[data-testid="stRadio"] > div {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        gap: 20px !important;
        box-shadow: none !important;
    }

    [data-testid="stDialog"] div[data-testid="stRadio"] label {
        font-size: 13.5px !important;
        font-weight: 600 !important;
        color: #0F172A !important;
        cursor: pointer !important;
    }

    [data-testid="stDialog"] div[data-testid="stRadio"] label span {
        font-size: 13.5px !important;
        font-weight: 600 !important;
    }

    /* Refresh Button (Pill Styling with Teal Border) */
    [data-testid="stDialog"] button[key="dlg_refresh_prof_btn"],
    [data-testid="stDialog"] [data-testid="stBaseButton-secondary"]:has(p:contains("Refresh")) {
        border: 1.5px solid #14B8A6 !important;
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        color: #0F766E !important;
        border-radius: 9999px !important;
        font-weight: 600 !important;
        font-size: 13px !important;
        padding: 6px 18px !important;
        min-height: 36px !important;
        box-shadow: 0 1px 2px rgba(13, 148, 136, 0.06) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        width: auto !important;
        float: right !important;
    }

    [data-testid="stDialog"] button[key="dlg_refresh_prof_btn"]::before,
    [data-testid="stDialog"] [data-testid="stBaseButton-secondary"]:has(p:contains("Refresh"))::before {
        content: '' !important;
        display: inline-block !important;
        width: 14px !important;
        height: 14px !important;
        margin-right: 4px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F766E' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21.5 2v6h-6M2.5 22v-6h6M2 11.5a10 10 0 0 1 18.8-4.3M22 12.5a10 10 0 0 1-18.8 4.2'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
    }

    [data-testid="stDialog"] button[key="dlg_refresh_prof_btn"]:hover,
    [data-testid="stDialog"] [data-testid="stBaseButton-secondary"]:has(p:contains("Refresh")):hover {
        background: #F0FDFA !important;
        background-color: #F0FDFA !important;
        border-color: #0D9488 !important;
        color: #0F766E !important;
        box-shadow: 0 2px 6px rgba(13, 148, 136, 0.16) !important;
        transform: translateY(-1px);
    }

    [data-testid="stDialog"] button[key="dlg_refresh_prof_btn"] p,
    [data-testid="stDialog"] [data-testid="stBaseButton-secondary"]:has(p:contains("Refresh")) p {
        color: #0F766E !important;
        font-weight: 600 !important;
        margin: 0 !important;
        font-size: 13px !important;
    }

    /* ── Target Identity Banner ── */
    .dqp-target-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: rgba(240, 249, 255, 0.7);
        border: 1px solid #D0E1FD;
        border-radius: 12px;
        padding: 9px 16px;
        margin-top: 4px;
        margin-bottom: 14px;
        width: 100%;
        box-sizing: border-box;
    }

    .dqp-target-left {
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .dqp-target-icon-box {
        width: 30px;
        height: 30px;
        border-radius: 7px;
        background: #E6F8F6;
        border: 1px solid #99F6E4;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #0D9488;
        flex-shrink: 0;
    }

    .dqp-target-name {
        font-size: 15px;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.01em;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .dqp-baseline-badge {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        background: rgba(241, 245, 249, 0.85);
        border: 1px solid #CBD5E1;
        border-radius: 9999px;
        padding: 4px 12px;
        font-size: 11px;
        font-weight: 700;
        color: #475569;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .dqp-sandbox-badge {
        background: rgba(230, 248, 246, 0.85);
        border-color: #99F6E4;
        color: #0D9488;
    }

    /* ── Health Score & Summary Row ── */
    .dqp-summary-row {
        display: flex;
        align-items: center;
        gap: 14px;
        background: rgba(248, 250, 252, 0.7);
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 12px 18px;
        margin-bottom: 18px;
        width: 100%;
        box-sizing: border-box;
    }

    /* Score Block */
    .dqp-score-section {
        display: flex;
        align-items: center;
        gap: 14px;
        padding-right: 14px;
        border-right: 1px solid #E2E8F0;
        flex-shrink: 0;
    }

    .dqp-score-circle {
        position: relative;
        width: 72px;
        height: 72px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .dqp-score-circle svg {
        transform: rotate(-90deg);
    }

    .dqp-score-text {
        position: absolute;
        display: flex;
        align-items: baseline;
        justify-content: center;
        font-family: 'Inter', sans-serif;
    }

    .dqp-score-val {
        font-size: 17px;
        font-weight: 800;
        color: #0F172A;
    }

    .dqp-score-denom {
        font-size: 12px;
        font-weight: 700;
        color: #64748B;
    }

    .dqp-score-pill {
        background: #DCFCE7;
        color: #166534;
        border-radius: 9999px;
        padding: 6px 14px;
        font-size: 13px;
        font-weight: 700;
        white-space: nowrap;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    /* 4 KPI Cards Grid */
    .dqp-kpi-grid {
        display: flex;
        align-items: center;
        gap: 12px;
        flex: 1;
    }

    .dqp-kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 10px 14px;
        display: flex;
        align-items: center;
        gap: 12px;
        flex: 1;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }

    .dqp-kpi-card:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.05);
    }

    .dqp-kpi-icon-box {
        width: 38px;
        height: 38px;
        border-radius: 9px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .dqp-icon-blue {
        background: #E0F2FE;
        color: #0284C7;
    }

    .dqp-icon-teal {
        background: #D1FAE5;
        color: #0D9488;
    }

    .dqp-icon-purple {
        background: #EDE9FE;
        color: #7C3AED;
    }

    .dqp-icon-amber {
        background: #FEF3C7;
        color: #D97706;
    }

    .dqp-kpi-content {
        display: flex;
        flex-direction: column;
    }

    .dqp-kpi-val {
        font-size: 18px;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.1;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .dqp-kpi-lbl {
        font-size: 11.5px;
        font-weight: 600;
        color: #64748B;
        margin-top: 2px;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    /* ── Tab Icons for Dialog ── */
    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(1)::before {
        content: '' !important;
        display: inline-block !important;
        width: 14px !important;
        height: 14px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='12 2 2 7 12 12 22 7 12 2'/%3E%3Cpolyline points='2 17 12 22 22 17'/%3E%3Cpolyline points='2 12 12 17 22 12'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
    }

    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(1)[aria-selected="true"]::before,
    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(1)[data-selected="true"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230D9488' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='12 2 2 7 12 12 22 7 12 2'/%3E%3Cpolyline points='2 17 12 22 22 17'/%3E%3Cpolyline points='2 12 12 17 22 12'/%3E%3C/svg%3E") !important;
    }

    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(2)::before {
        content: '' !important;
        display: inline-block !important;
        width: 13px !important;
        height: 13px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='5 3 19 12 5 21 5 3'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
    }

    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(2)[aria-selected="true"]::before,
    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(2)[data-selected="true"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230D9488' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolygon points='5 3 19 12 5 21 5 3'/%3E%3C/svg%3E") !important;
    }

    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(3)::before {
        content: '' !important;
        display: inline-block !important;
        width: 14px !important;
        height: 14px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cline x1='18' y1='20' x2='18' y2='4'/%3E%3Cline x1='6' y1='20' x2='6' y2='16'/%3E%3Cline x1='12' y1='20' x2='12' y2='10'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
    }

    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(3)[aria-selected="true"]::before,
    [data-testid="stDialog"] [data-testid="stTab"]:nth-of-type(3)[data-selected="true"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230D9488' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cline x1='18' y1='20' x2='18' y2='4'/%3E%3Cline x1='6' y1='20' x2='6' y2='16'/%3E%3Cline x1='12' y1='20' x2='12' y2='10'/%3E%3C/svg%3E") !important;
    }

    /* ── Column Quality Profiles Table ── */
    .dqp-table-container {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 2px 8px -2px rgba(0, 0, 0, 0.04);
        margin-top: 4px;
        margin-bottom: 16px;
        width: 100%;
        box-sizing: border-box;
    }

    .dqp-table-wrap {
        overflow-x: auto;
        width: 100%;
        max-height: 480px;
        overflow-y: auto;
    }

    .dqp-table-wrap::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    .dqp-table-wrap::-webkit-scrollbar-thumb {
        background: #CBD5E1;
        border-radius: 3px;
    }

    .dqp-table {
        width: 100%;
        border-collapse: collapse;
        border-spacing: 0;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 12.5px;
    }

    .dqp-table thead {
        background: #D8F5F3;
        border-bottom: 1.5px solid #CCFBF1;
        position: sticky;
        top: 0;
        z-index: 2;
    }

    .dqp-table th {
        padding: 10px 14px;
        font-size: 12px;
        font-weight: 700;
        color: #0F172A;
        white-space: nowrap;
        border-right: 1px solid rgba(204, 251, 241, 0.7);
        letter-spacing: -0.01em;
    }
    .dqp-table th:last-child {
        border-right: none;
    }

    .dqp-th-icon {
        display: inline-flex;
        align-items: center;
        margin-right: 5px;
        vertical-align: middle;
        color: #0D9488;
    }

    .dqp-table td {
        padding: 9px 14px;
        border-bottom: 1px solid #E2E8F0;
        vertical-align: middle;
        font-size: 12.5px;
    }

    .dqp-table tbody tr:last-child td {
        border-bottom: none;
    }

    .dqp-table tbody tr:nth-child(odd) {
        background: #FFFFFF;
    }

    .dqp-table tbody tr:nth-child(even) {
        background: #F2F7FD;
    }

    .dqp-table tbody tr:hover {
        background: #E6F7F5 !important;
    }

    .col-bold {
        font-weight: 700;
        color: #0F172A;
    }

    .col-type {
        font-size: 12px;
        color: #475569;
        font-family: 'JetBrains Mono', monospace;
    }

    .num-cell {
        text-align: right;
        font-variant-numeric: tabular-nums;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .null-bar-wrapper {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        width: 100%;
        justify-content: flex-end;
    }

    .null-mini-track {
        width: 44px;
        height: 5px;
        background: #E2E8F0;
        border-radius: 3px;
        overflow: hidden;
        position: relative;
        display: inline-block;
    }

    .null-mini-fill {
        height: 100%;
        background: #0D9488;
        border-radius: 3px;
        display: block;
    }

    .none-cell {
        color: #94A3B8;
        font-style: italic;
    }

    /* ═══════════════════════════════════════════════════════════════════
       DETECTED FINDINGS & ANOMALIES — MODERN REDESIGN
       ═══════════════════════════════════════════════════════════════════ */

    /* Findings Toolbar Container (stHorizontalBlock inside Tab 2) */
    div[role="tabpanel"]:nth-of-type(2) [data-testid="stHorizontalBlock"]:first-of-type,
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stHorizontalBlock"]:first-of-type {
        background: #F0F9FF !important;
        background-color: #F0F9FF !important;
        border: 1.5px solid #D0E1FD !important;
        border-radius: 14px !important;
        padding: 10px 18px !important;
        margin-top: 4px !important;
        margin-bottom: 16px !important;
        align-items: center !important;
        box-shadow: 0 1px 3px rgba(37, 99, 235, 0.04) !important;
    }

    div[role="tabpanel"]:nth-of-type(2) [data-testid="stHorizontalBlock"]:first-of-type > [data-testid="stColumn"],
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stHorizontalBlock"]:first-of-type > [data-testid="stColumn"] {
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
    }

    /* Left & Middle content wrapper */
    .findings-toolbar-left-content {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
        width: 100%;
    }

    .findings-toolbar-msg {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .findings-alert-icon-box {
        width: 34px;
        height: 34px;
        border-radius: 50%;
        background: #E6F8F6;
        border: 1px solid #99F6E4;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #0D9488;
        flex-shrink: 0;
    }

    .findings-msg-text {
        font-size: 13.5px;
        color: #0F172A;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 6px;
        white-space: nowrap;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .findings-msg-text strong {
        font-weight: 700;
        color: #0F172A;
    }

    .findings-tbl-badge {
        background: #E6F8F6;
        color: #0F766E;
        font-weight: 700;
        padding: 2px 10px;
        border-radius: 6px;
        font-family: 'JetBrains Mono', 'Courier New', monospace;
        font-size: 12.5px;
    }

    /* 4 Indicators Group */
    .findings-indicators-group {
        display: flex;
        align-items: center;
        gap: 18px;
    }

    .findings-indicator-item {
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .indicator-icon-box {
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }

    .indicator-text-box {
        display: flex;
        flex-direction: column;
        line-height: 1.1;
    }

    .indicator-val {
        font-size: 16px;
        font-weight: 800;
        color: #0F172A;
        font-family: 'Inter', sans-serif;
    }

    .indicator-lbl {
        font-size: 11px;
        font-weight: 600;
        color: #64748B;
        margin-top: 1px;
        font-family: 'Inter', sans-serif;
    }

    /* Export Audit CSV Button inside Tab 2 */
    div[role="tabpanel"]:nth-of-type(2) [data-testid="stDownloadButton"],
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"],
    [data-testid="stDialog"] div[role="tabpanel"] [data-testid="stDownloadButton"] {
        display: flex !important;
        justify-content: flex-end !important;
        align-items: center !important;
        width: 100% !important;
    }

    div[role="tabpanel"]:nth-of-type(2) [data-testid="stDownloadButton"] button,
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button,
    [data-testid="stDialog"] div[role="tabpanel"] [data-testid="stDownloadButton"] button {
        border: 1.5px solid #14B8A6 !important;
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        color: #0F766E !important;
        border-radius: 9999px !important;
        font-weight: 600 !important;
        font-size: 13px !important;
        padding: 7px 18px !important;
        min-height: 38px !important;
        box-shadow: 0 1px 2px rgba(13, 148, 136, 0.06) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 6px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        width: auto !important;
    }

    div[role="tabpanel"]:nth-of-type(2) [data-testid="stDownloadButton"] button:hover,
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button:hover,
    [data-testid="stDialog"] div[role="tabpanel"] [data-testid="stDownloadButton"] button:hover {
        background: #F0FDFA !important;
        background-color: #F0FDFA !important;
        border-color: #0D9488 !important;
        color: #0F766E !important;
        box-shadow: 0 3px 8px rgba(13, 148, 136, 0.16) !important;
        transform: translateY(-1px) !important;
    }

    div[role="tabpanel"]:nth-of-type(2) [data-testid="stDownloadButton"] button::before,
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button::before,
    [data-testid="stDialog"] div[role="tabpanel"] [data-testid="stDownloadButton"] button::before {
        content: '' !important;
        display: inline-block !important;
        width: 14px !important;
        height: 14px !important;
        margin-right: 5px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F766E' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='7 10 12 15 17 10'/%3E%3Cline x1='12' y1='15' x2='12' y2='3'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
    }

    div[role="tabpanel"]:nth-of-type(2) [data-testid="stDownloadButton"] button p,
    div[role="tabpanel"][id$="-tabpanel-1"] [data-testid="stDownloadButton"] button p,
    [data-testid="stDialog"] div[role="tabpanel"] [data-testid="stDownloadButton"] button p {
        color: #0F766E !important;
        font-weight: 600 !important;
        margin: 0 !important;
        font-size: 13px !important;
    }

    /* ── Findings Table ── */
    .findings-table-container {
        background: #FFFFFF;
        border: 1px solid #D0E1FD;
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 2px 8px -2px rgba(0, 0, 0, 0.04);
        margin-top: 4px;
        margin-bottom: 20px;
        width: 100%;
        box-sizing: border-box;
    }

    .findings-table-wrap {
        overflow-x: auto;
        width: 100%;
        max-height: 440px;
        overflow-y: auto;
    }

    .findings-table-wrap::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    .findings-table-wrap::-webkit-scrollbar-thumb {
        background: #CBD5E1;
        border-radius: 3px;
    }

    .findings-table {
        width: 100%;
        border-collapse: collapse;
        border-spacing: 0;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 12.5px;
    }

    .findings-table thead {
        background: #D8F5F3;
        border-bottom: 1.5px solid #CCFBF1;
        position: sticky;
        top: 0;
        z-index: 2;
    }

    .findings-table th {
        padding: 11px 16px;
        font-size: 12.5px;
        font-weight: 700;
        color: #0F172A;
        white-space: nowrap;
        border-right: 1px solid rgba(204, 251, 241, 0.7);
        letter-spacing: -0.01em;
    }
    .findings-table th:last-child {
        border-right: none;
    }

    .findings-th-icon {
        display: inline-flex;
        align-items: center;
        margin-right: 6px;
        vertical-align: middle;
        color: #0D9488;
    }

    .findings-table td {
        padding: 10px 16px;
        border-bottom: 1px solid #E2E8F0;
        vertical-align: middle;
        font-size: 12.5px;
    }

    .findings-table tbody tr:last-child td {
        border-bottom: none;
    }

    .findings-table tbody tr:nth-child(odd) {
        background: #FFFFFF;
    }

    .findings-table tbody tr:nth-child(even) {
        background: #F2F7FD;
    }

    .findings-table tbody tr:hover {
        background: #E6F7F5 !important;
    }

    .findings-type-cell {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        font-weight: 600;
        color: #0F172A;
    }

    .findings-type-icon-box {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    .findings-col-name {
        color: #0F172A;
        font-weight: 500;
    }

    .findings-count-cell {
        text-align: right;
        font-variant-numeric: tabular-nums;
        font-weight: 600;
        color: #0F172A;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .findings-sev-badge {
        display: inline-block;
        padding: 3px 14px;
        border-radius: 9999px;
        font-size: 11.5px;
        font-weight: 700;
        text-align: center;
        min-width: 68px;
        font-family: 'Inter', -apple-system, sans-serif;
    }

    .findings-sev-high {
        background: #FEE2E2;
        color: #991B1B;
    }

    .findings-sev-medium {
        background: #FEF3C7;
        color: #92400E;
    }

    .findings-sev-low {
        background: #DBEAFE;
        color: #1E40AF;
    }

    .findings-desc-cell {
        color: #334155;
        line-height: 1.35;
        font-size: 12.5px;
    }

    /* ── Footer Actions Styling (Scoped to footer) ── */
    [data-testid="stDialog"] div[data-testid="stColumn"]:has(button[key*="dlg_download_pdf"]) [data-testid="stDownloadButton"] button,
    [data-testid="stDialog"] button[key*="dlg_download_pdf"],
    [data-testid="stDialog"] [data-testid="stBaseButton-primary"]:has(p:contains("Download Report")),
    [data-testid="stDialog"] > div > div > [data-testid="stHorizontalBlock"]:last-of-type [data-testid="stDownloadButton"] button {
        background: #0D9488 !important;
        background-color: #0D9488 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 10px 20px !important;
        font-size: 14px !important;
        font-weight: 600 !important;
        min-height: 42px !important;
        box-shadow: 0 2px 6px rgba(13, 148, 136, 0.25) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        cursor: pointer !important;
        width: 100% !important;
    }

    [data-testid="stDialog"] div[data-testid="stColumn"]:has(button[key*="dlg_download_pdf"]) [data-testid="stDownloadButton"] button:hover,
    [data-testid="stDialog"] button[key*="dlg_download_pdf"]:hover,
    [data-testid="stDialog"] [data-testid="stBaseButton-primary"]:has(p:contains("Download Report")):hover,
    [data-testid="stDialog"] > div > div > [data-testid="stHorizontalBlock"]:last-of-type [data-testid="stDownloadButton"] button:hover {
        background: #0F766E !important;
        background-color: #0F766E !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 12px rgba(13, 148, 136, 0.35) !important;
    }

    [data-testid="stDialog"] div[data-testid="stColumn"]:has(button[key*="dlg_download_pdf"]) [data-testid="stDownloadButton"] button::before,
    [data-testid="stDialog"] button[key*="dlg_download_pdf"]::before,
    [data-testid="stDialog"] [data-testid="stBaseButton-primary"]:has(p:contains("Download Report"))::before,
    [data-testid="stDialog"] > div > div > [data-testid="stHorizontalBlock"]:last-of-type [data-testid="stDownloadButton"] button::before {
        content: '' !important;
        display: inline-block !important;
        width: 16px !important;
        height: 16px !important;
        margin-right: 6px !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23FFFFFF' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='7 10 12 15 17 10'/%3E%3Cline x1='12' y1='15' x2='12' y2='3'/%3E%3C/svg%3E") !important;
        background-repeat: no-repeat !important;
        background-size: contain !important;
        vertical-align: middle !important;
    }

    [data-testid="stDialog"] div[data-testid="stColumn"]:has(button[key*="dlg_download_pdf"]) [data-testid="stDownloadButton"] button p,
    [data-testid="stDialog"] button[key*="dlg_download_pdf"] p,
    [data-testid="stDialog"] [data-testid="stBaseButton-primary"]:has(p:contains("Download Report")) p,
    [data-testid="stDialog"] > div > div > [data-testid="stHorizontalBlock"]:last-of-type [data-testid="stDownloadButton"] button p {
        color: #FFFFFF !important;
        font-weight: 600 !important;
        margin: 0 !important;
        font-size: 14px !important;
    }

    [data-testid="stDialog"] button[key="dlg_close_window_btn"] {
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        color: #0F172A !important;
        border: 1.5px solid #CBD5E1 !important;
        border-radius: 10px !important;
        padding: 10px 20px !important;
        font-size: 14px !important;
        font-weight: 600 !important;
        min-height: 42px !important;
        transition: all 0.15s ease !important;
        cursor: pointer !important;
        width: 100% !important;
    }

    [data-testid="stDialog"] button[key="dlg_close_window_btn"]:hover {
        background: #F8FAFC !important;
        background-color: #F8FAFC !important;
        border-color: #94A3B8 !important;
    }

    [data-testid="stDialog"] button[key="dlg_close_window_btn"] p {
        color: #0F172A !important;
        font-weight: 600 !important;
        margin: 0 !important;
        font-size: 14px !important;
    }
    """


# ═══════════════════════════════════════════════════════════════════════
# VIEW COMPONENT FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════

def render_dqp_target_banner(db_name: str, target_tbl_name: str, is_workspace: bool) -> None:
    """Renders the clean target identity banner with database icon and baseline badge."""
    if is_workspace:
        badge_html = f'<span class="dqp-baseline-badge dqp-sandbox-badge">{DQP_SPARKLE_SVG} SANDBOX WORKSPACE</span>'
    else:
        badge_html = f'<span class="dqp-baseline-badge">{DQP_LOCK_SVG} READ-ONLY BASELINE</span>'

    banner_html = f"""
    <div class="dqp-target-banner">
        <div class="dqp-target-left">
            <div class="dqp-target-icon-box">
                {DQP_DB_SVG}
            </div>
            <span class="dqp-target-name">{html.escape(db_name)}.{html.escape(target_tbl_name)}</span>
        </div>
        <div class="dqp-target-right">
            {badge_html}
        </div>
    </div>
    """
    render_html(banner_html)


def render_dqp_summary_row(
    score: int,
    score_label: str,
    score_color: str,
    row_count: int,
    column_count: int,
    duplicate_count: int,
    findings_count: int,
) -> None:
    """
    Renders the unified horizontal summary row:
    - Circular progress indicator showing score/100 and status pill.
    - 4 KPI cards: Rows, Columns, Duplicates, Findings.
    """
    radius = 30
    circumference = 2 * 3.14159 * radius  # ~188.5
    pct = max(0, min(100, score))
    offset = circumference * (1.0 - pct / 100.0)

    # Status pill color based on score
    if pct >= 90:
        pill_bg = "#DCFCE7"
        pill_color = "#166534"
        ring_color = "#10B981"
    elif pct >= 75:
        pill_bg = "#CCFBF1"
        pill_color = "#0F766E"
        ring_color = "#0D9488"
    elif pct >= 50:
        pill_bg = "#FEF3C7"
        pill_color = "#B45309"
        ring_color = "#F59E0B"
    else:
        pill_bg = "#FEE2E2"
        pill_color = "#B91C1C"
        ring_color = "#EF4444"

    summary_html = f"""
    <div class="dqp-summary-row">
        <!-- Circular Progress Ring & Status Pill -->
        <div class="dqp-score-section">
            <div class="dqp-score-circle">
                <svg width="72" height="72" viewBox="0 0 72 72">
                    <circle cx="36" cy="36" r="{radius}" stroke="#E2E8F0" stroke-width="6" fill="transparent" />
                    <circle cx="36" cy="36" r="{radius}" stroke="{ring_color}" stroke-width="6" fill="transparent"
                            stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{offset:.2f}" stroke-linecap="round" />
                </svg>
                <div class="dqp-score-text">
                    <span class="dqp-score-val">{pct}</span><span class="dqp-score-denom">/100</span>
                </div>
            </div>
            <div class="dqp-score-pill" style="background: {pill_bg}; color: {pill_color};">
                {html.escape(score_label)}
            </div>
        </div>

        <!-- 4 KPI Cards -->
        <div class="dqp-kpi-grid">
            <!-- Rows Card -->
            <div class="dqp-kpi-card">
                <div class="dqp-kpi-icon-box dqp-icon-blue">
                    {DQP_DB_SVG}
                </div>
                <div class="dqp-kpi-content">
                    <div class="dqp-kpi-val">{row_count:,}</div>
                    <div class="dqp-kpi-lbl">Rows</div>
                </div>
            </div>

            <!-- Columns Card -->
            <div class="dqp-kpi-card">
                <div class="dqp-kpi-icon-box dqp-icon-teal">
                    {DQP_LAYERS_SVG}
                </div>
                <div class="dqp-kpi-content">
                    <div class="dqp-kpi-val">{column_count}</div>
                    <div class="dqp-kpi-lbl">Columns</div>
                </div>
            </div>

            <!-- Duplicates Card -->
            <div class="dqp-kpi-card">
                <div class="dqp-kpi-icon-box dqp-icon-purple">
                    {DQP_COPY_SVG}
                </div>
                <div class="dqp-kpi-content">
                    <div class="dqp-kpi-val">{duplicate_count:,}</div>
                    <div class="dqp-kpi-lbl">Duplicates</div>
                </div>
            </div>

            <!-- Findings Card -->
            <div class="dqp-kpi-card">
                <div class="dqp-kpi-icon-box dqp-icon-amber">
                    {DQP_ALERT_SVG}
                </div>
                <div class="dqp-kpi-content">
                    <div class="dqp-kpi-val">{findings_count}</div>
                    <div class="dqp-kpi-lbl">Findings</div>
                </div>
            </div>
        </div>
    </div>
    """
    render_html(summary_html)


def render_dqp_column_profiles_table(col_prof_df: Any) -> None:
    """
    Renders the modern Column Quality Profiles table matching the reference design:
    - Soft mint/teal header background with contextual column icons.
    - Alternating light blue (#F2F7FD) and white (#FFFFFF) rows.
    - Mini progress track for Null % column.
    - Formatted numerical values with tabular numbers and right alignment.
    - Safe handling for Min, Max, Average with None indicators.
    """
    if not isinstance(col_prof_df, pd.DataFrame) or col_prof_df.empty:
        st.info("No column profile data available.")
        return

    # Column header SVGs
    ICONS = {
        "column": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
        "type": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
        "rows": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>',
        "null_cnt": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
        "null_pct": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M16 12l-4-4-4 4"/></svg>',
        "empty": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
        "unique": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.5 2v6h-6M2.5 22v-6h6M2 11.5a10 10 0 0 1 18.8-4.3M22 12.5a10 10 0 0 1-18.8 4.2"/></svg>',
        "whitespace": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12h20M7 8h10M9 16h6"/></svg>',
        "min": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="8" y1="12" x2="16" y2="12"/></svg>',
        "max": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/></svg>',
        "avg": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/></svg>',
    }

    rows_html = []
    for _, row in col_prof_df.iterrows():
        col_name = str(row.get("Column", ""))
        dtype = str(row.get("Data Type", "")).lower()
        rows_val = row.get("Rows", 0)
        null_cnt = row.get("Null Count", 0)
        null_pct = float(row.get("Null %", 0.0) or 0.0)
        empty_str = row.get("Empty Strings", 0)
        unique_val = row.get("Unique Values", 0)
        ws_issues = row.get("Whitespace Issues", 0)

        min_val = row.get("Min")
        max_val = row.get("Max")
        avg_val = row.get("Average")

        def format_stat(val):
            if val is None or pd.isna(val):
                return '<span class="none-cell">None</span>'
            if isinstance(val, (int, float)):
                return f"{val:g}"
            return html.escape(str(val))

        min_str = format_stat(min_val)
        max_str = format_stat(max_val)
        avg_str = format_stat(avg_val)

        # Mini progress bar width
        bar_fill = min(100.0, max(0.0, null_pct))

        rows_html.append(f"""
        <tr>
            <td class="col-bold">{html.escape(col_name)}</td>
            <td class="col-type">{html.escape(dtype)}</td>
            <td class="num-cell">{rows_val}</td>
            <td class="num-cell">{null_cnt}</td>
            <td class="num-cell">
                <div class="null-bar-wrapper">
                    <span class="null-mini-track"><span class="null-mini-fill" style="width: {bar_fill:.1f}%;"></span></span>
                    <span>{null_pct:.1f}%</span>
                </div>
            </td>
            <td class="num-cell">{empty_str}</td>
            <td class="num-cell">{unique_val}</td>
            <td class="num-cell">{ws_issues}</td>
            <td class="num-cell">{min_str}</td>
            <td class="num-cell">{max_str}</td>
            <td class="num-cell">{avg_str}</td>
        </tr>
        """)

    table_markup = f"""
    <div class="dqp-table-container">
        <div class="dqp-table-wrap">
            <table class="dqp-table">
                <thead>
                    <tr>
                        <th style="text-align: left;"><span class="dqp-th-icon">{ICONS['column']}</span>Column</th>
                        <th style="text-align: left;"><span class="dqp-th-icon">{ICONS['type']}</span>Data Type</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['rows']}</span>Rows</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['null_cnt']}</span>Null Count</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['null_pct']}</span>Null %</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['empty']}</span>Empty Strings</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['unique']}</span>Unique Values</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['whitespace']}</span>Whitespace</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['min']}</span>Min</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['max']}</span>Max</th>
                        <th style="text-align: right;"><span class="dqp-th-icon">{ICONS['avg']}</span>Average</th>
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


def render_dqp_findings_table(findings: List[Dict[str, Any]]) -> None:
    """
    Renders the modern Detected Findings & Anomalies table matching the reference design:
    - Soft mint/teal header background (#D8F5F3) with contextual icons.
    - Alternating rows (#FFFFFF and #F2F7FD) with soft mint hover (#E6F7F5).
    - Type with contextual status icon (amber triangle, blue info, red alert).
    - Column name left-aligned.
    - # Count with tabular figures right-aligned.
    - Severity with soft rounded pill badges (High, Medium, Low).
    - Description cleanly formatted and left-aligned.
    - Outer container with rounded borders and smooth vertical scrolling.
    """
    if not findings:
        return

    rows_html = []
    for f in findings:
        issue_type = str(f.get("Type", "")).strip()
        col_name = str(f.get("Column", "")).strip()
        count_val = f.get("Count", 0)
        severity = str(f.get("Severity", "Low")).strip().capitalize()
        desc = str(f.get("Description", "")).strip()

        # Format Count
        try:
            formatted_count = f"{int(count_val):,}"
        except (ValueError, TypeError):
            formatted_count = html.escape(str(count_val))

        # Severity Badge
        sev_lower = severity.lower()
        if sev_lower == "high":
            sev_badge = '<span class="findings-sev-badge findings-sev-high">High</span>'
        elif sev_lower == "medium":
            sev_badge = '<span class="findings-sev-badge findings-sev-medium">Medium</span>'
        else:
            sev_badge = '<span class="findings-sev-badge findings-sev-low">Low</span>'

        # Type Icon
        type_lower = issue_type.lower()
        if "whitespace" in type_lower:
            type_icon = (
                '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0284C7" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
                '<circle cx="12" cy="12" r="10"></circle>'
                '<line x1="12" y1="16" x2="12" y2="12"></line>'
                '<line x1="12" y1="8" x2="12.01" y2="8"></line>'
                '</svg>'
            )
        elif "duplicate" in type_lower or sev_lower == "high":
            type_icon = (
                '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#DC2626" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
                '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
                '<line x1="12" y1="9" x2="12" y2="13"></line>'
                '<line x1="12" y1="17" x2="12.01" y2="17"></line>'
                '</svg>'
            )
        else:
            type_icon = (
                '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#D97706" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
                '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>'
                '<line x1="12" y1="9" x2="12" y2="13"></line>'
                '<line x1="12" y1="17" x2="12.01" y2="17"></line>'
                '</svg>'
            )

        rows_html.append(f"""
        <tr>
            <td>
                <div class="findings-type-cell">
                    <span class="findings-type-icon-box">{type_icon}</span>
                    <span>{html.escape(issue_type)}</span>
                </div>
            </td>
            <td class="findings-col-name">{html.escape(col_name)}</td>
            <td class="findings-count-cell">{formatted_count}</td>
            <td>{sev_badge}</td>
            <td class="findings-desc-cell">{html.escape(desc)}</td>
        </tr>
        """)

    table_markup = f"""
    <div class="findings-table-container">
        <div class="findings-table-wrap">
            <table class="findings-table">
                <thead>
                    <tr>
                        <th style="text-align: left; width: 180px;"><span class="findings-th-icon">{DQP_TYPE_HEX_SVG}</span>Type</th>
                        <th style="text-align: left; width: 170px;"><span class="findings-th-icon">{DQP_LAYERS_SVG}</span>Column</th>
                        <th style="text-align: right; width: 110px;"># Count</th>
                        <th style="text-align: left; width: 130px;"><span class="findings-th-icon">{DQP_SIGNAL_SVG}</span>Severity</th>
                        <th style="text-align: left;"><span class="findings-th-icon">{DQP_DOC_SVG}</span>Description</th>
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


def render_dqp_findings_view(
    findings: List[Dict[str, Any]],
    target_tbl_name: str,
    active_target: str,
) -> None:
    """
    Renders the complete Detected Findings & Anomalies view matching the reference design:
    - Single horizontal toolbar with warning icon, table badge, and 4 dynamic indicators:
      Total Issues (Teal), High (Orange/Red), Medium (Amber), Low (Blue).
    - Native Export Audit CSV download button seamlessly aligned right.
    - Custom Findings Table with contextual icons, alternating rows, and severity badges.
    """
    if not findings:
        render_html("""
            <div style="text-align: center; padding: 2.5rem 2rem; background: #F8FAFC; border-radius: 14px; border: 1px solid #E2E8F0; margin: 12px 0;">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">🎉</div>
                <div style="font-weight: 700; font-size: 1.15rem; color: #0D9488; margin-bottom: 0.25rem;">Zero Quality Issues Detected</div>
                <div style="font-size: 0.88rem; color: #64748B; max-width: 480px; margin: 0 auto; line-height: 1.4;">
                    This dataset passed all automated quality gates including NULL density, empty strings, and row-level duplicates.
                </div>
            </div>
            """)
        return

    # Dynamic counts calculation
    total_issues = len(findings)
    high_count = sum(1 for f in findings if str(f.get("Severity", "")).strip().lower() == "high")
    medium_count = sum(1 for f in findings if str(f.get("Severity", "")).strip().lower() == "medium")
    low_count = sum(1 for f in findings if str(f.get("Severity", "")).strip().lower() == "low")

    # Toolbar row
    tb_col1, tb_col2 = st.columns([5.2, 1.4], gap="small")
    with tb_col1:
        render_html(f"""
        <div class="findings-toolbar-left-content">
            <div class="findings-toolbar-msg">
                <div class="findings-alert-icon-box">
                    {DQP_WARNING_TRIANGLE_TEAL_SVG}
                </div>
                <div class="findings-msg-text">
                    Identified <strong>{total_issues}</strong> data cleanliness issue(s) on <span class="findings-tbl-badge">{html.escape(target_tbl_name)}</span>
                </div>
            </div>
            <div class="findings-indicators-group">
                <div class="findings-indicator-item">
                    <span class="indicator-icon-box">{DQP_GEAR_TEAL_SVG}</span>
                    <div class="indicator-text-box">
                        <span class="indicator-val">{total_issues}</span>
                        <span class="indicator-lbl">Total Issues</span>
                    </div>
                </div>
                <div class="findings-indicator-item">
                    <span class="indicator-icon-box">{DQP_ALERT_ORANGE_SVG}</span>
                    <div class="indicator-text-box">
                        <span class="indicator-val">{high_count}</span>
                        <span class="indicator-lbl">High</span>
                    </div>
                </div>
                <div class="findings-indicator-item">
                    <span class="indicator-icon-box">{DQP_ALERT_AMBER_SVG}</span>
                    <div class="indicator-text-box">
                        <span class="indicator-val">{medium_count}</span>
                        <span class="indicator-lbl">Medium</span>
                    </div>
                </div>
                <div class="findings-indicator-item">
                    <span class="indicator-icon-box">{DQP_INFO_BLUE_SVG}</span>
                    <div class="indicator-text-box">
                        <span class="indicator-val">{low_count}</span>
                        <span class="indicator-lbl">Low</span>
                    </div>
                </div>
            </div>
        </div>
        """)

    with tb_col2:
        findings_df = pd.DataFrame(findings)
        csv_findings = findings_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Export Audit CSV",
            data=csv_findings,
            file_name=f"{target_tbl_name}_quality_findings.csv",
            mime="text/csv",
            use_container_width=True,
            key=f"dlg_export_findings_{active_target}_btn",
        )

    # Render findings table
    render_dqp_findings_table(findings)
