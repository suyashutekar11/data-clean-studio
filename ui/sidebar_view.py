"""
DataClean Studio — Redesigned Connection Manager Sidebar
ui/sidebar_view.py

Provides components and styling for the redesigned sidebar matching the reference design:
1. Header: Shield logo in mint square, title, subtitle, collapse button with « and teal divider.
2. Promotional Card: "Secure Database Connection" with 3D teal database stack & shield.
3. Section Heading: "DATABASE CONNECTION" with purple database badge and horizontal divider.
4. Custom Form Styles: Input compartments, stepper controls, eye toggle, label icons.
5. Action Buttons & Status Card: Disconnected / Connected states.
6. Bottom Decorative Waves: Layered mint/teal waves.
"""

from __future__ import annotations
import streamlit as st
import html
from typing import Optional, Union
from ui.components import render_html


def get_sidebar_css() -> str:
    """Returns CSS targeting the Streamlit sidebar to precisely match the reference design."""
    return """
    <style>
    /* ─── 1. Sidebar Container & Layout ──────────────────────── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 55%, #F0FDF4 100%) !important;
        border-right: 1px solid #E2E8F0 !important;
        box-shadow: 2px 0 12px rgba(15, 23, 42, 0.03) !important;
        position: relative !important;
        overflow: hidden !important;
        min-width: 326px !important;
        width: 326px !important;
    }

    /* Collapse native header container so brand header sits at its true top position */
    [data-testid="stSidebarHeader"] {
        padding: 0 !important;
        margin: 0 !important;
        height: 0 !important;
        min-height: 0 !important;
        overflow: hidden !important;
        position: absolute !important;
    }
    [data-testid="stSidebarHeader"] [data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebarCollapseButton"] {
        opacity: 0 !important;
        position: absolute !important;
        pointer-events: none !important;
        height: 0 !important;
        width: 0 !important;
        overflow: hidden !important;
    }

    [data-testid="stSidebar"] > div:first-child,
    [data-testid="stSidebarContent"] {
        padding: 18px 16px 20px 16px !important;
        height: 100vh !important;
        overflow-y: auto !important;
        box-sizing: border-box !important;
        position: static !important;
        scrollbar-width: thin !important;
        scrollbar-color: rgba(148, 163, 184, 0.3) transparent !important;
    }

    /* Minimal Modern Custom Scrollbar (Whisper-thin 4px, zero browser clutter) */
    [data-testid="stSidebar"]::-webkit-scrollbar,
    [data-testid="stSidebarContent"]::-webkit-scrollbar,
    [data-testid="stSidebarUserContent"]::-webkit-scrollbar {
        width: 4px !important;
        height: 4px !important;
    }
    [data-testid="stSidebar"]::-webkit-scrollbar-track,
    [data-testid="stSidebarContent"]::-webkit-scrollbar-track,
    [data-testid="stSidebarUserContent"]::-webkit-scrollbar-track {
        background: transparent !important;
    }
    [data-testid="stSidebar"]::-webkit-scrollbar-thumb,
    [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb,
    [data-testid="stSidebarUserContent"]::-webkit-scrollbar-thumb {
        background: rgba(148, 163, 184, 0.3) !important;
        border-radius: 9999px !important;
        transition: background 0.2s ease !important;
    }
    [data-testid="stSidebar"]::-webkit-scrollbar-thumb:hover,
    [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb:hover,
    [data-testid="stSidebarUserContent"]::-webkit-scrollbar-thumb:hover {
        background: rgba(13, 148, 136, 0.6) !important;
    }

    [data-testid="stSidebarUserContent"] {
        position: static !important;
    }

    /* Tighten vertical gap between blocks to eliminate unnecessary vertical scrolling */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.65rem !important;
    }

    [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] > div:not(:has(.sb-bottom-waves)),
    .sb-brand-wrapper,
    .sb-section-heading-row,
    [data-testid="stTextInput"],
    [data-testid="stNumberInput"],
    [data-testid="stExpander"],
    [data-testid="stHorizontalBlock"],
    .sb-status-card {
        position: relative !important;
        z-index: 2 !important;
    }

    /* Unconstrain wrappers around the bottom waves so it anchors to sidebar edges */
    [data-testid="stElementContainer"]:has(.sb-bottom-waves),
    [data-testid="element-container"]:has(.sb-bottom-waves),
    div:has(> .sb-bottom-waves),
    [data-testid="stMarkdown"]:has(.sb-bottom-waves),
    [data-testid="stMarkdownContainer"]:has(.sb-bottom-waves) {
        position: static !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        overflow: visible !important;
    }

    /* ─── 2. Header & Branding ──────────────────────────────── */
    .sb-brand-wrapper {
        width: 100%;
        margin-bottom: 12px;
    }
    .sb-brand-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        width: 100%;
    }
    .sb-brand-left {
        display: flex;
        align-items: center;
        gap: 12px;
        min-width: 0;
    }

    /* ─── 3. Professional 40x40px SaaS Sidebar Toggle Controls ── */
    .sb-brand-toggle-btn {
        width: 40px !important;
        height: 40px !important;
        min-width: 40px !important;
        min-height: 40px !important;
        border-radius: 12px !important;
        background: #FFFFFF !important;
        border: 1px solid rgba(34, 211, 238, 0.45) !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.08) !important;
        color: #0F172A !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 0 !important;
        cursor: pointer !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        outline: none !important;
        flex-shrink: 0 !important;
    }
    .sb-brand-toggle-btn:hover {
        background: #F0FDFA !important;
        border-color: rgba(34, 211, 238, 0.85) !important;
        color: #0D9488 !important;
        box-shadow: 0 4px 14px rgba(6, 182, 212, 0.18) !important;
        transform: translateY(-1px) !important;
    }
    .sb-brand-toggle-btn:active {
        transform: translateY(0) !important;
        box-shadow: 0 1px 4px rgba(6, 182, 212, 0.12) !important;
    }
    .sb-brand-toggle-btn svg {
        width: 18px !important;
        height: 18px !important;
        stroke: currentColor !important;
        stroke-width: 2.2 !important;
        fill: none !important;
        stroke-linecap: round !important;
        stroke-linejoin: round !important;
    }

    /* Collapsed Sidebar Toggle Button (extreme top-left, 16px from edges) */
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="stExpandSidebarButton"] {
        position: fixed !important;
        top: 16px !important;
        left: 16px !important;
        z-index: 99999 !important;
        width: 40px !important;
        height: 40px !important;
        min-width: 40px !important;
        min-height: 40px !important;
        border-radius: 12px !important;
        background: #FFFFFF !important;
        border: 1px solid rgba(34, 211, 238, 0.45) !important;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.08) !important;
        color: #0F172A !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 0 !important;
        cursor: pointer !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        outline: none !important;
        font-size: 0 !important;
    }
    [data-testid="stExpandSidebarButton"] * {
        display: none !important;
    }
    [data-testid="stExpandSidebarButton"]::after,
    [data-testid="stSidebarCollapsedControl"] button::after {
        content: '' !important;
        display: block !important;
        width: 18px !important;
        height: 18px !important;
        background-repeat: no-repeat !important;
        background-position: center !important;
        background-size: contain !important;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%230F172A' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m9 18 6-6-6-6'/%3E%3C/svg%3E") !important;
        transition: transform 0.15s ease !important;
    }
    [data-testid="stSidebarCollapsedControl"]:hover,
    [data-testid="stExpandSidebarButton"]:hover {
        background: #F0FDFA !important;
        border-color: rgba(34, 211, 238, 0.85) !important;
        color: #0D9488 !important;
        box-shadow: 0 4px 14px rgba(6, 182, 212, 0.18) !important;
        transform: translateY(-1px) !important;
    }
    [data-testid="stSidebarCollapsedControl"]:hover::after,
    [data-testid="stExpandSidebarButton"]:hover::after {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%230D9488' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m9 18 6-6-6-6'/%3E%3C/svg%3E") !important;
    }
    [data-testid="stSidebarCollapsedControl"]:active,
    [data-testid="stExpandSidebarButton"]:active {
        transform: translateY(0) !important;
        box-shadow: 0 1px 4px rgba(6, 182, 212, 0.12) !important;
    }
    [data-testid="stSidebarCollapsedControl"] button {
        width: 40px !important;
        height: 40px !important;
        min-width: 40px !important;
        min-height: 40px !important;
        border-radius: 12px !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: inherit !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        padding: 0 !important;
        cursor: pointer !important;
        outline: none !important;
    }
    .sb-brand-logo-sq {
        width: 44px;
        height: 44px;
        border-radius: 12px;
        background: #CCFBF1;
        border: 1px solid #99F6E4;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        box-shadow: 0 2px 6px rgba(13, 148, 136, 0.12);
    }
    .sb-brand-title {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 16px;
        font-weight: 800;
        color: #0F172A !important;
        line-height: 1.2;
        letter-spacing: -0.015em;
        white-space: nowrap !important;
    }
    .sb-brand-sub {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 12px;
        font-weight: 500;
        color: #64748B !important;
        margin-top: 2px;
        white-space: nowrap !important;
    }
    .sb-header-teal-divider {
        height: 2px;
        background: #0D9488;
        border-radius: 1px;
        margin-top: 14px;
        margin-bottom: 18px;
        margin-top: 10px;
        margin-bottom: 12px;
        width: 100%;
    }

    /* ─── 4. Section Title Heading ──────────────────────────── */
    .sb-section-heading-row {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-top: 4px;
        margin-bottom: 16px;
        margin-top: 2px;
        margin-bottom: 10px;
        width: 100%;
        box-sizing: border-box;
    }
    .sb-sec-badge {
        width: 18px;
        height: 18px;
        border-radius: 4px;
        background: #7C3AED;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .sb-sec-text {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.08em;
        color: #475569;
        text-transform: uppercase;
        white-space: nowrap;
    }
    .sb-sec-line {
        flex: 1;
        height: 1px;
        background: #CBD5E1;
    }

    /* ─── 5. Form Labels & Input Compartments ───────────────── */
    [data-testid="stSidebar"] label[data-testid="stWidgetLabel"] {
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: space-between !important;
        width: 100% !important;
        margin-bottom: 6px !important;
        min-height: 22px !important;
    }
    [data-testid="stSidebar"] label[data-testid="stWidgetLabel"] p {
        font-size: 13px !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        display: inline-flex !important;
        align-items: center !important;
        gap: 8px !important;
        margin: 0 !important;
        line-height: 1.4 !important;
    }

    /* Label Icons via pseudo-element */
    /* Host label: computer monitor */
    [data-testid="stSidebar"] [data-testid="stTextInput"]:has(input[aria-label*="Host" i]) label[data-testid="stWidgetLabel"] p::before {
        content: '';
        display: inline-block;
        width: 16px;
        height: 16px;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F172A' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='2' y='3' width='20' height='14' rx='2'%3E%3C/rect%3E%3Cline x1='8' y1='21' x2='16' y2='21'%3E%3C/line%3E%3Cline x1='12' y1='17' x2='12' y2='21'%3E%3C/line%3E%3C/svg%3E");
        background-repeat: no-repeat;
        background-size: contain;
    }
    /* Port label: network fork / branch */
    [data-testid="stSidebar"] [data-testid="stNumberInput"] label[data-testid="stWidgetLabel"] p::before {
        content: '';
        display: inline-block;
        width: 16px;
        height: 16px;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F172A' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='18' cy='5' r='3'%3E%3C/circle%3E%3Ccircle cx='6' cy='12' r='3'%3E%3C/circle%3E%3Ccircle cx='18' cy='19' r='3'%3E%3C/circle%3E%3Cline x1='8.59' y1='13.51' x2='15.42' y2='17.49'%3E%3C/line%3E%3Cline x1='15.41' y1='6.51' x2='8.59' y2='10.49'%3E%3C/line%3E%3C/svg%3E");
        background-repeat: no-repeat;
        background-size: contain;
    }
    /* Username label: user person */
    [data-testid="stSidebar"] [data-testid="stTextInput"]:has(input[aria-label*="Username" i]) label[data-testid="stWidgetLabel"] p::before {
        content: '';
        display: inline-block;
        width: 16px;
        height: 16px;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F172A' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2'%3E%3C/path%3E%3Ccircle cx='12' cy='7' r='4'%3E%3C/circle%3E%3C/svg%3E");
        background-repeat: no-repeat;
        background-size: contain;
    }
    /* Password label: padlock */
    [data-testid="stSidebar"] [data-testid="stTextInput"]:has(input[aria-label*="Password" i]) label[data-testid="stWidgetLabel"] p::before {
        content: '';
        display: inline-block;
        width: 16px;
        height: 16px;
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%230F172A' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='11' width='18' height='11' rx='2' ry='2'%3E%3C/rect%3E%3Cpath d='M7 11V7a5 5 0 0 1 10 0v4'%3E%3C/path%3E%3C/svg%3E");
        background-repeat: no-repeat;
        background-size: contain;
    }

    /* Info Tooltip Icon styling */
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] {
        margin-left: auto !important;
        color: #475569 !important;
        opacity: 0.9 !important;
    }
    [data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg {
        width: 15px !important;
        height: 15px !important;
        stroke: #475569 !important;
    }

    /* ─── Input Container Boxes (Streamlit React-Aria & BaseWeb) ─── */
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"] {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 10px !important;
        height: 42px !important;
        min-height: 42px !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
        overflow: hidden !important;
        display: flex !important;
        align-items: center !important;
        transition: border-color 150ms ease, box-shadow 150ms ease !important;
        box-sizing: border-box !important;
    }

    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"]:focus-within,
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"]:focus-within {
        border-color: #0D9488 !important;
        box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.15) !important;
        background: #FFFFFF !important;
    }

    /* Left Icon Compartment (44px wide with subtle right border) */
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"]::before,
    [data-testid="stSidebar"] [data-testid="stNumberInputContainer"]::before {
        content: '' !important;
        width: 44px !important;
        min-width: 44px !important;
        height: 100% !important;
        background-color: #F8FAFC !important;
        border-right: 1px solid #E2E8F0 !important;
        background-repeat: no-repeat !important;
        background-position: center !important;
        background-size: 16px 16px !important;
        flex-shrink: 0 !important;
        box-sizing: border-box !important;
    }

    /* Host input left icon: server rack */
    [data-testid="stSidebar"] [data-testid="stTextInput"]:has(input[aria-label*="Host" i]) [data-testid="stTextInputRootElement"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='2' y='2' width='20' height='8' rx='2' ry='2'%3E%3C/rect%3E%3Crect x='2' y='14' width='20' height='8' rx='2' ry='2'%3E%3C/rect%3E%3Cline x1='6' y1='6' x2='6.01' y2='6'%3E%3C/line%3E%3Cline x1='6' y1='18' x2='6.01' y2='18'%3E%3C/line%3E%3C/svg%3E") !important;
    }

    /* Port input left icon: electric plug */
    [data-testid="stSidebar"] [data-testid="stNumberInput"] [data-testid="stNumberInputContainer"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 22v-5'%3E%3C/path%3E%3Cpath d='M9 8V2'%3E%3C/path%3E%3Cpath d='M15 8V2'%3E%3C/path%3E%3Cpath d='M18 8v5a6 6 0 0 1-12 0V8z'%3E%3C/path%3E%3C/svg%3E") !important;
    }

    /* Username input left icon: user silhouette */
    [data-testid="stSidebar"] [data-testid="stTextInput"]:has(input[aria-label*="Username" i]) [data-testid="stTextInputRootElement"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2'%3E%3C/path%3E%3Ccircle cx='12' cy='7' r='4'%3E%3C/circle%3E%3C/svg%3E") !important;
    }

    /* Password input left icon: padlock */
    [data-testid="stSidebar"] [data-testid="stTextInput"]:has(input[aria-label*="Password" i]) [data-testid="stTextInputRootElement"]::before {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='11' width='18' height='11' rx='2' ry='2'%3E%3C/rect%3E%3Cpath d='M7 11V7a5 5 0 0 1 10 0v4'%3E%3C/path%3E%3C/svg%3E") !important;
    }

    /* Actual inputs inside the box */
    [data-testid="stSidebar"] input[data-testid="stTextInputField"],
    [data-testid="stSidebar"] input[data-testid="stNumberInputField"],
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] input,
    [data-testid="stSidebar"] [data-testid="stNumberInputContainer"] input {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        outline: none !important;
        height: 100% !important;
        padding: 0 12px !important;
        font-size: 13.5px !important;
        font-weight: 500 !important;
        color: #0F172A !important;
        font-family: 'Inter', -apple-system, sans-serif !important;
    }

    /* Port stepper buttons: minus and plus */
    [data-testid="stSidebar"] [data-testid="stNumberInputStepDown"],
    [data-testid="stSidebar"] [data-testid="stNumberInputStepUp"] {
        background: transparent !important;
        border: none !important;
        border-left: 1px solid #E2E8F0 !important;
        border-radius: 0 !important;
        height: 100% !important;
        width: 30px !important;
        color: #0F172A !important;
        cursor: pointer !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-shadow: none !important;
        padding: 0 !important;
        transition: background 120ms ease !important;
    }
    [data-testid="stSidebar"] [data-testid="stNumberInputStepDown"]:hover,
    [data-testid="stSidebar"] [data-testid="stNumberInputStepUp"]:hover {
        background: #F1F5F9 !important;
        color: #0D9488 !important;
    }

    /* Password eye toggle button */
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button[aria-label*="password" i] {
        background: transparent !important;
        border: none !important;
        border-left: 1px solid #E2E8F0 !important;
        border-radius: 0 !important;
        height: 100% !important;
        width: 36px !important;
        color: #475569 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-shadow: none !important;
        padding: 0 !important;
        transition: background 120ms ease !important;
    }
    [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] button[aria-label*="password" i]:hover {
        background: #F1F5F9 !important;
        color: #0F172A !important;
    }

    /* ─── 6. Advanced Connection Options ────────────────────── */
    [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: #F0F9FF !important;
        border: 1px solid #BAE6FD !important;
        border-radius: 10px !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
        margin-top: 14px !important;
        margin-bottom: 14px !important;
        margin-top: 8px !important;
        margin-bottom: 8px !important;
        overflow: hidden !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary {
        background: transparent !important;
        padding: 11px 14px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #0F172A !important;
        display: flex !important;
        align-items: center !important;
        cursor: pointer !important;
        transition: background 140ms ease !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
        background: rgba(186, 230, 253, 0.25) !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary p {
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #0F172A !important;
        margin: 0 !important;
    }
    [data-testid="stSidebar"] [data-testid="stExpander"] summary svg {
        color: #475569 !important;
    }

    /* ─── 7. Action Buttons ─────────────────────────────────── */
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
        gap: 12px !important;
        margin-top: 4px !important;
        margin-bottom: 14px !important;
        margin-top: 2px !important;
        margin-bottom: 10px !important;
    }

    /* Test button (White outlined) */
    [data-testid="stSidebar"] button[key*="test" i],
    [data-testid="stSidebar"] .stButton:has(button:contains("Test")) button,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child button {
        height: 42px !important;
        background: #FFFFFF !important;
        border: 1.5px solid #CBD5E1 !important;
        border-radius: 10px !important;
        color: #0F172A !important;
        font-size: 14px !important;
        font-weight: 700 !important;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        transition: all 140ms ease !important;
        width: 100% !important;
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child button:hover {
        border-color: #94A3B8 !important;
        background: #F8FAFC !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 3px 8px rgba(15, 23, 42, 0.08) !important;
    }

    /* Connect button (Teal gradient) */
    [data-testid="stSidebar"] button[key*="connect" i],
    [data-testid="stSidebar"] .stButton:has(button:contains("Connect")) button,
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:last-child button {
        height: 42px !important;
        background: linear-gradient(135deg, #0D9488 0%, #0F766E 100%) !important;
        border: none !important;
        border-radius: 10px !important;
        color: #FFFFFF !important;
        font-size: 14px !important;
        font-weight: 700 !important;
        box-shadow: 0 3px 10px rgba(13, 148, 136, 0.28) !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        gap: 8px !important;
        transition: all 140ms ease !important;
        width: 100% !important;
    }
    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:last-child button:hover {
        background: linear-gradient(135deg, #0F766E 0%, #115E59 100%) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 5px 14px rgba(13, 148, 136, 0.36) !important;
    }

    /* ─── 8. Connection Status Card ─────────────────────────── */
    .sb-status-card {
        border-radius: 14px;
        padding: 14px 16px;
        margin-top: 14px;
        margin-bottom: 18px;
        padding: 12px 14px;
        margin-top: 10px;
        margin-bottom: 12px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        box-sizing: border-box;
    }
    .sb-status-card.disconnected {
        background: #FFF1F2;
        border: 1px solid #FECDD3;
        box-shadow: 0 2px 8px rgba(225, 29, 72, 0.04);
    }
    .sb-status-card.connected {
        background: #F0FDF4;
        border: 1px solid #BBF7D0;
        box-shadow: 0 2px 8px rgba(22, 163, 74, 0.05);
    }
    .sb-status-card.connecting {
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        box-shadow: 0 2px 8px rgba(217, 119, 6, 0.08);
    }
    .sb-status-dot.dot-amber {
        background: #D97706;
        box-shadow: 0 0 0 3px rgba(217, 119, 6, 0.25);
        animation: dcPulseAmberDot 1.2s infinite ease-in-out;
    }
    @keyframes dcPulseAmberDot {
        0%, 100% { transform: scale(1); opacity: 1; }
        50% { transform: scale(1.2); opacity: 0.65; }
    }
    .sb-status-left {
        display: flex;
        align-items: center;
        gap: 12px;
        min-width: 0;
    }
    .sb-status-dot {
        width: 12px;
        height: 12px;
        border-radius: 50%;
        flex-shrink: 0;
    }
    .sb-status-dot.dot-red {
        background: #E11D48;
        box-shadow: 0 0 0 3px rgba(225, 29, 72, 0.15);
    }
    .sb-status-dot.dot-green {
        background: #10B981;
        box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
    }
    .sb-status-title {
        font-size: 14px;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.25;
    }
    .sb-status-desc {
        font-size: 11.5px;
        color: #64748B;
        margin-top: 2px;
        line-height: 1.35;
    }
    .sb-status-right {
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
    }

    /* ─── 9. Bottom Layered Teal Waves ──────────────────────── */
    .sb-bottom-waves {
        position: absolute !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100% !important;
        height: 100px !important;
        z-index: 1 !important;
        pointer-events: none !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        border-radius: 0 !important;
        overflow: hidden !important;
        line-height: 0 !important;
        background: transparent !important;
        box-sizing: border-box !important;
    }
    .sb-bottom-waves svg {
        width: 100% !important;
        height: 100% !important;
        display: block !important;
    }

    /* ─── 10. Dark Theme Overrides ──────────────────────────── */
    [data-theme="dark"] [data-testid="stSidebar"],
    .dark-theme [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 55%, #064E3B 100%) !important;
        border-right: 1px solid #334155 !important;
        box-shadow: 2px 0 16px rgba(0, 0, 0, 0.35) !important;
    }

    [data-theme="dark"] .sb-brand-title,
    .dark-theme .sb-brand-title {
        color: #F8FAFC !important;
    }

    [data-theme="dark"] .sb-brand-sub,
    .dark-theme .sb-brand-sub {
        color: #94A3B8 !important;
    }

    [data-theme="dark"] .sb-brand-toggle-btn,
    .dark-theme .sb-brand-toggle-btn,
    [data-theme="dark"] [data-testid="stSidebarCollapsedControl"],
    .dark-theme [data-testid="stSidebarCollapsedControl"],
    [data-theme="dark"] [data-testid="stExpandSidebarButton"],
    .dark-theme [data-testid="stExpandSidebarButton"],
    [data-theme="dark"] [data-testid="stSidebarCollapsedControl"] button,
    .dark-theme [data-testid="stSidebarCollapsedControl"] button {
        background: #1E293B !important;
        border-color: #334155 !important;
        color: #F8FAFC !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25) !important;
    }
    [data-theme="dark"] [data-testid="stExpandSidebarButton"]::after,
    .dark-theme [data-testid="stExpandSidebarButton"]::after {
        background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='%23F8FAFC' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m9 18 6-6-6-6'/%3E%3C/svg%3E") !important;
    }
    [data-theme="dark"] .sb-brand-toggle-btn:hover,
    .dark-theme .sb-brand-toggle-btn:hover,
    [data-theme="dark"] [data-testid="stSidebarCollapsedControl"]:hover,
    .dark-theme [data-testid="stSidebarCollapsedControl"]:hover,
    [data-theme="dark"] [data-testid="stExpandSidebarButton"]:hover,
    .dark-theme [data-testid="stExpandSidebarButton"]:hover,
    [data-theme="dark"] [data-testid="stSidebarCollapsedControl"] button:hover,
    .dark-theme [data-testid="stSidebarCollapsedControl"] button:hover {
        background: #0F2926 !important;
        border-color: #115E59 !important;
        color: #2DD4BF !important;
        box-shadow: 0 4px 12px rgba(45, 212, 191, 0.2) !important;
        transform: translateY(-1px) !important;
    }

    /* Dark Mode Minimal Scrollbar */
    [data-theme="dark"] [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb,
    .dark-theme [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb,
    [data-theme="dark"] [data-testid="stSidebarUserContent"]::-webkit-scrollbar-thumb,
    .dark-theme [data-testid="stSidebarUserContent"]::-webkit-scrollbar-thumb {
        background: rgba(148, 163, 184, 0.2) !important;
    }
    [data-theme="dark"] [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb:hover,
    .dark-theme [data-testid="stSidebarContent"]::-webkit-scrollbar-thumb:hover,
    [data-theme="dark"] [data-testid="stSidebarUserContent"]::-webkit-scrollbar-thumb:hover,
    .dark-theme [data-testid="stSidebarUserContent"]::-webkit-scrollbar-thumb:hover {
        background: rgba(45, 212, 191, 0.5) !important;
    }

    [data-theme="dark"] .sb-sec-text,
    .dark-theme .sb-sec-text {
        color: #94A3B8 !important;
    }
    [data-theme="dark"] .sb-sec-line,
    .dark-theme .sb-sec-line {
        background: #334155 !important;
    }

    [data-theme="dark"] [data-testid="stSidebar"] label[data-testid="stWidgetLabel"] p,
    .dark-theme [data-testid="stSidebar"] label[data-testid="stWidgetLabel"] p {
        color: #F1F5F9 !important;
    }

    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
    [data-testid="stSidebar"] [data-testid="stNumberInputContainer"],
    .dark-theme [data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
    .dark-theme [data-testid="stSidebar"] [data-testid="stNumberInputContainer"] {
        background: #1E293B !important;
        border-color: #334155 !important;
    }
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stTextInputRootElement"]::before,
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stNumberInputContainer"]::before,
    .dark-theme [data-testid="stSidebar"] [data-testid="stTextInputRootElement"]::before,
    .dark-theme [data-testid="stSidebar"] [data-testid="stNumberInputContainer"]::before {
        background-color: #0F172A !important;
        border-right-color: #334155 !important;
    }
    [data-theme="dark"] [data-testid="stSidebar"] input[data-testid="stTextInputField"],
    [data-theme="dark"] [data-testid="stSidebar"] input[data-testid="stNumberInputField"],
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] input,
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stNumberInputContainer"] input,
    .dark-theme [data-testid="stSidebar"] input[data-testid="stTextInputField"],
    .dark-theme [data-testid="stSidebar"] input[data-testid="stNumberInputField"] {
        color: #F8FAFC !important;
    }

    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stExpander"],
    .dark-theme [data-testid="stSidebar"] [data-testid="stExpander"] {
        background: #1E293B !important;
        border-color: #334155 !important;
    }
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stExpander"] summary,
    .dark-theme [data-testid="stSidebar"] [data-testid="stExpander"] summary {
        color: #F8FAFC !important;
    }
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stExpander"] summary p,
    .dark-theme [data-testid="stSidebar"] [data-testid="stExpander"] summary p {
        color: #F8FAFC !important;
    }

    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child button,
    .dark-theme [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child button {
        background: #1E293B !important;
        border-color: #334155 !important;
        color: #F8FAFC !important;
    }
    [data-theme="dark"] [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child button:hover,
    .dark-theme [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div:first-child button:hover {
        background: #334155 !important;
        border-color: #475569 !important;
    }

    [data-theme="dark"] .sb-status-card.disconnected,
    .dark-theme .sb-status-card.disconnected {
        background: #4C0519 !important;
        border-color: #881337 !important;
    }
    [data-theme="dark"] .sb-status-card.disconnected .sb-status-title,
    .dark-theme .sb-status-card.disconnected .sb-status-title {
        color: #FECDD3 !important;
    }
    [data-theme="dark"] .sb-status-card.disconnected .sb-status-desc,
    .dark-theme .sb-status-card.disconnected .sb-status-desc {
        color: #FDA4AF !important;
    }

    [data-theme="dark"] .sb-status-card.connected,
    .dark-theme .sb-status-card.connected {
        background: #064E3B !important;
        border-color: #047857 !important;
    }
    [data-theme="dark"] .sb-status-card.connected .sb-status-title,
    .dark-theme .sb-status-card.connected .sb-status-title {
        color: #A7F3D0 !important;
    }
    [data-theme="dark"] .sb-status-card.connected .sb-status-desc,
    .dark-theme .sb-status-card.connected .sb-status-desc {
        color: #6EE7B7 !important;
    }

    [data-theme="dark"] .sb-status-card.connecting,
    .dark-theme .sb-status-card.connecting {
        background: #451A03 !important;
        border-color: #78350F !important;
    }
    [data-theme="dark"] .sb-status-card.connecting .sb-status-title,
    .dark-theme .sb-status-card.connecting .sb-status-title {
        color: #FDE68A !important;
    }
    [data-theme="dark"] .sb-status-card.connecting .sb-status-desc,
    .dark-theme .sb-status-card.connecting .sb-status-desc {
        color: #FCD34D !important;
    }

    [data-theme="dark"] div[class*="st-key-sb_prof_src_btn"] button,
    [data-theme="dark"] div[class*="st-key-sb_prof_ws_btn"] button,
    .dark-theme div[class*="st-key-sb_prof_src_btn"] button,
    .dark-theme div[class*="st-key-sb_prof_ws_btn"] button {
        background: #1E293B !important;
        border-color: #334155 !important;
        color: #F8FAFC !important;
    }
    [data-theme="dark"] div[class*="st-key-sb_prof_src_btn"] button:hover,
    [data-theme="dark"] div[class*="st-key-sb_prof_ws_btn"] button:hover,
    .dark-theme div[class*="st-key-sb_prof_src_btn"] button:hover,
    .dark-theme div[class*="st-key-sb_prof_ws_btn"] button:hover {
        background: #334155 !important;
        border-color: #3B82F6 !important;
        color: #60A5FA !important;
    }

    [data-theme="dark"] div[class*="st-key-sb_disconnect_btn"] button,
    .dark-theme div[class*="st-key-sb_disconnect_btn"] button {
        background: #450A0A !important;
        border-color: #7F1D1D !important;
        color: #FCA5A5 !important;
    }
    [data-theme="dark"] div[class*="st-key-sb_disconnect_btn"] button:hover,
    .dark-theme div[class*="st-key-sb_disconnect_btn"] button:hover {
        background: #7F1D1D !important;
        border-color: #991B1B !important;
        color: #FEE2E2 !important;
    }
    </style>
    """


def render_sidebar_brand_redesign() -> None:
    """Renders the top branding header with mint square logo, titles, and teal divider."""
    """Renders the top branding header with mint square logo, titles, toggle button, and teal divider."""
    html = (
        '<div class="sb-brand-wrapper">'
        '    <div class="sb-brand-row">'
        '        <div class="sb-brand-left">'
        '            <div class="sb-brand-logo-sq">'
        '                <svg width="22" height="24" viewBox="0 0 24 26" fill="none">'
        '                    <path d="M12 1L2 5.5V12C2 18.5 6.3 24.3 12 25.8C17.7 24.3 22 18.5 22 12V5.5L12 1Z" fill="#0284C7" stroke="#38BDF8" stroke-width="1.3"/>'
        '                    <path d="M12 4.5L5 8V12C5 16.5 8 20.8 12 22C16 20.8 19 16.5 19 12V8L12 4.5Z" fill="#38BDF8" fill-opacity="0.4"/>'
        '                </svg>'
        '            </div>'
        '            <div>'
        '                <div class="sb-brand-title">DataClean Studio</div>'
        '                <div class="sb-brand-sub">Connection Manager</div>'
        '            </div>'
        '        </div>'
        '        <button class="sb-brand-toggle-btn" id="dc-sidebar-toggle-btn" title="Collapse Sidebar" aria-label="Collapse Sidebar" onclick="'
        '            try {'
        '                var doc = window.parent ? window.parent.document : document;'
        '                var btn = doc.querySelector(\'[data-testid=\"stSidebarCollapseButton\"] button, [data-testid=\"stSidebarCollapseButton\"], [data-testid=\"stSidebarHeader\"] button, button[kind=\"header\"]\');'
        '                if (btn) {'
        '                    btn.click();'
        '                } else {'
        '                    var local = document.querySelector(\'[data-testid=\"stSidebarCollapseButton\"] button, [data-testid=\"stSidebarCollapseButton\"]\');'
        '                    if (local) local.click();'
        '                }'
        '            } catch(e) { console.warn(e); }'
        '        ">'
        '            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '                <path d="m15 18-6-6 6-6"/>'
        '            </svg>'
        '        </button>'
        '    </div>'
        '    <div class="sb-header-teal-divider"></div>'
        '</div>'
    )
    render_html(html)


def render_sidebar_section_heading() -> None:
    """Renders 'DATABASE CONNECTION' heading with purple database icon and horizontal line."""
    html = """
    <div class="sb-section-heading-row">
        <div class="sb-sec-badge">
            <svg width="12" height="12" viewBox="0 0 20 20" fill="none">
                <rect x="2" y="2" width="16" height="4.5" rx="1.2" fill="#FFFFFF"/>
                <circle cx="5" cy="4.25" r="0.9" fill="#7C3AED"/>
                <rect x="2" y="8" width="16" height="4.5" rx="1.2" fill="#FFFFFF"/>
                <circle cx="5" cy="10.25" r="0.9" fill="#7C3AED"/>
                <rect x="2" y="14" width="16" height="4.5" rx="1.2" fill="#FFFFFF"/>
                <circle cx="5" cy="16.25" r="0.9" fill="#7C3AED"/>
            </svg>
        </div>
        <span class="sb-sec-text">DATABASE CONNECTION</span>
        <div class="sb-sec-line"></div>
    </div>
    """
    render_html(html)


def render_sidebar_status_card_redesign(
    connected: bool = False,
    host: str = "",
    username: str = "",
    server_ver: str = "",
    connecting: bool = False,
) -> None:
    """Renders the connection status card (pale pink Disconnected / amber Connecting / pale green Connected)."""
    is_connecting = connecting or st.session_state.get("is_connecting", False)

    if connected:
        html = f"""
        <div class="sb-status-card connected">
            <div class="sb-status-left">
                <div class="sb-status-dot dot-green"></div>
                <div>
                    <div class="sb-status-title">Connected</div>
                    <div class="sb-status-desc">{host} &bull; {username} {f'&bull; {server_ver}' if server_ver else ''}</div>
                </div>
            </div>
            <div class="sb-status-right">
                <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="#10B981" stroke-width="2">
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
                    <polyline points="22 4 12 14.01 9 11.01"></polyline>
                </svg>
            </div>
        </div>
        """
    elif is_connecting:
        html = f"""
        <div class="sb-status-card connecting">
            <div class="sb-status-left">
                <div class="sb-status-dot dot-amber"></div>
                <div>
                    <div class="sb-status-title">Connecting...</div>
                    <div class="sb-status-desc">Handshake with {html.escape(str(host or 'MySQL server'))}</div>
                </div>
            </div>
            <div class="sb-status-right">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" style="animation: dcSpin 800ms linear infinite;">
                    <circle cx="12" cy="12" r="9" stroke="#D97706" stroke-opacity="0.25" stroke-width="2.5"></circle>
                    <path d="M12 3a9 9 0 0 1 9 9" stroke="#D97706" stroke-width="2.5" stroke-linecap="round"></path>
                </svg>
            </div>
        </div>
        """
    else:
        html = """
        <div class="sb-status-card disconnected">
            <div class="sb-status-left">
                <div class="sb-status-dot dot-red"></div>
                <div>
                    <div class="sb-status-title">Disconnected</div>
                    <div class="sb-status-desc">Not connected to any database</div>
                </div>
            </div>
            <div class="sb-status-right">
                <svg width="42" height="42" viewBox="0 0 60 60" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <path d="M12 36 C12 32 48 32 48 36 V44 C48 48 12 48 12 44 Z" fill="#FECDD3"/>
                    <ellipse cx="30" cy="36" rx="18" ry="5.5" fill="#FFE4E6"/>
                    <path d="M12 25 C12 21 48 21 48 25 V33 C48 37 12 37 12 33 Z" fill="#FECDD3"/>
                    <ellipse cx="30" cy="25" rx="18" ry="5.5" fill="#FFE4E6"/>
                    <path d="M12 14 C12 10 48 10 48 14 V22 C48 26 12 26 12 22 Z" fill="#FECDD3"/>
                    <ellipse cx="30" cy="14" rx="18" ry="5.5" fill="#FFF1F2"/>
                    <ellipse cx="30" cy="14" rx="15" ry="4" fill="#FFFFFF" fill-opacity="0.8"/>
                    <path d="M12 25 C18 28 42 28 48 25" stroke="#F43F5E" stroke-width="0.8" stroke-opacity="0.3"/>
                    <path d="M12 36 C18 39 42 39 48 36" stroke="#F43F5E" stroke-width="0.8" stroke-opacity="0.3"/>
                </svg>
            </div>
        </div>
        """
    render_html(html)


def render_sidebar_bottom_waves() -> None:
    """Renders decorative layered mint and teal waves at the bottom of the sidebar."""
    html = """
    <div class="sb-bottom-waves">
        <svg viewBox="0 0 360 100" preserveAspectRatio="none" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M0 28 C65 10 155 58 240 30 C290 14 330 22 360 26 V100 H0 Z" fill="#99F6E4" fill-opacity="0.4"/>
            <path d="M0 45 C80 26 160 66 250 40 C295 28 335 38 360 44 V100 H0 Z" fill="#5EEAD4" fill-opacity="0.5"/>
            <path d="M0 62 C95 45 180 72 270 54 C305 48 335 54 360 58 V100 H0 Z" fill="#2DD4BF" fill-opacity="0.65"/>
            <path d="M0 78 C110 65 200 84 285 72 C320 68 345 71 360 74 V100 H0 Z" fill="#14B8A6" fill-opacity="0.25"/>
        </svg>
    </div>
    """
    render_html(html)
