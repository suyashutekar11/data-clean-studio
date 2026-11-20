"""
DataClean Studio — Enterprise Landing Page & Header
ui/welcome_view.py

Provides responsive rendering for the DataClean Studio landing page,
integrating the official database security illustration SVG from the SVG folder:
1. Top pill navigation bar (DataClean Studio, Not Connected status pill, v1.2 Standard badge)
2. 2-column Hero section with typography, CTA button, and the existing SVG/dataclean_database_illustration.svg asset
3. Three feature cards (Non-Destructive Staging, Deep Data Profiling, Automated Cleaning)
4. "How It Works" workflow stepper with connecting lines
5. Centered security footer
"""

from __future__ import annotations

import pathlib
from typing import Optional, Union
import streamlit as st
import streamlit.components.v1 as components
from ui.components import render_html

# Locate the exact SVG file inside the SVG folder
_SVG_ASSET_PATH = (
    pathlib.Path(__file__).resolve().parent.parent
    / "SVG"
    / "dataclean_database_illustration.svg"
)


def load_database_illustration_svg() -> str:
    """
    Loads and returns the high-quality database illustration SVG from
    the SVG/dataclean_database_illustration.svg file.
    Preserves all vector graphics, gradients, filters, and feature callouts.
    """
    if _SVG_ASSET_PATH.exists():
        svg_content = _SVG_ASSET_PATH.read_text(encoding="utf-8")
    else:
        fallback = pathlib.Path("SVG/dataclean_database_illustration.svg")
        if fallback.exists():
            svg_content = fallback.read_text(encoding="utf-8")
        else:
            return ""

    # Ensure responsive class is attached to the root <svg> element
    if "<svg" in svg_content:
        first_tag_end = svg_content.find(">")
        svg_tag = svg_content[:first_tag_end]
        if "class=" not in svg_tag:
            svg_content = svg_content.replace("<svg", '<svg class="hero-database-svg"', 1)
        else:
            svg_content = svg_content.replace('class="', 'class="hero-database-svg ', 1)

    return svg_content


# Locate the high-resolution 3D database image asset
_HERO_ASSET_PATH = (
    pathlib.Path(__file__).resolve().parent.parent
    / "assets"
    / "hero_3d_database_2x.png"
)


# Assets for the centerpiece artwork
_DB_HERO_CLEAN_PNG = (
    pathlib.Path(__file__).resolve().parent.parent
    / "assets"
    / "database_security_hero.png"
)


def load_db_hero_clean_base64() -> tuple[str, str]:
    """
    Loads the transparent database security illustration for the hero.
    Returns (png_base64, webp_base64).
    """
    import base64
    png_bytes = b""
    if _DB_HERO_CLEAN_PNG.exists():
        png_bytes = _DB_HERO_CLEAN_PNG.read_bytes()
    png_b64 = base64.b64encode(png_bytes).decode("utf-8") if png_bytes else ""
    return png_b64, png_b64


def load_hero_database_image_base64() -> str:
    """Loads and caches the 2x hero 3D database illustration as base64."""
    import base64
    if _HERO_ASSET_PATH.exists():
        return base64.b64encode(_HERO_ASSET_PATH.read_bytes()).decode("utf-8")
    fallback = pathlib.Path("assets/hero_3d_database_2x.png")
    if fallback.exists():
        return base64.b64encode(fallback.read_bytes()).decode("utf-8")
    return ""


def render_app_header(
    connected: bool = False,
    host: str = "",
    port: Union[str, int] = "",
    version: str = "v1.2 Standard",
    theme: str = "light",
    database: Optional[str] = None,
    table: Optional[str] = None,
    module: Optional[str] = None,
    connecting: bool = False,
) -> None:
    """
    Renders top navigation header:
    - Connected: Slim navy breadcrumb navigation bar with connection indicator.
    """
    import html as html_lib

    if not connected:
        return

    # ── 2. Connected Mode: Slim 64px Navy Bar with Breadcrumb Navigation ──

    # Determine breadcrumb items
    db_val = database or st.session_state.get("selected_db") or ""
    if db_val == "-- Select Database --":
        db_val = ""

    tbl_val = table or st.session_state.get("selected_table") or ""
    if tbl_val == "-- Select Table --":
        tbl_val = ""

    mod_val = module or ""
    if not mod_val:
        act_view = st.session_state.get("active_view", "")
        ws_tbl = st.session_state.get("working_table_name")
        if "Cleaning Workspace" in act_view and ws_tbl:
            sub = st.session_state.get("workspace_sub_tab", "")
            if sub:
                # Strip leading emoji if present
                parts = sub.split(" ", 1)
                mod_val = parts[-1] if len(parts) > 1 and not parts[0].isalnum() else sub

    # Build breadcrumb HTML
    crumbs_html = []
    if not db_val:
        crumbs_html.append('<span class="landing-hdr-bc-last">DataClean Studio</span>')
    elif db_val and not tbl_val:
        crumbs_html.append(f'<span class="landing-hdr-bc-last">{html_lib.escape(str(db_val))}</span>')
    elif db_val and tbl_val and not mod_val:
        crumbs_html.append(f'<a href="?bc_nav=db" target="_self" class="landing-hdr-bc-muted">{html_lib.escape(str(db_val))}</a>')
        crumbs_html.append('<span class="landing-hdr-bc-sep">/</span>')
        crumbs_html.append(f'<span class="landing-hdr-bc-last">{html_lib.escape(str(tbl_val))}</span>')
    else:
        crumbs_html.append(f'<a href="?bc_nav=db" target="_self" class="landing-hdr-bc-muted">{html_lib.escape(str(db_val))}</a>')
        crumbs_html.append('<span class="landing-hdr-bc-sep">/</span>')
        crumbs_html.append(f'<a href="?bc_nav=table" target="_self" class="landing-hdr-bc-muted" title="{html_lib.escape(str(tbl_val))}">{html_lib.escape(str(tbl_val))}</a>')
        crumbs_html.append('<span class="landing-hdr-bc-sep">/</span>')
        crumbs_html.append(f'<span class="landing-hdr-bc-last">{html_lib.escape(str(mod_val))}</span>')

    breadcrumb_markup = f"""
    <div class="landing-hdr-breadcrumb">
        {''.join(crumbs_html)}
    </div>
    """

    # Build connection chip HTML
    if connected:
        h_str = str(host or "localhost")
        p_str = str(port or "3306")
        status_html = f"""
        <div class="landing-hdr-pill connected">
            <span class="landing-hdr-dot dot-online"></span>
            <span>Connected &middot; {html_lib.escape(h_str)}:{html_lib.escape(p_str)}</span>
        </div>
        """
    else:
        status_html = """
        <div class="landing-hdr-pill disconnected">
            <span class="landing-hdr-dot dot-offline"></span>
            <span>Not Connected</span>
        </div>
        """

    header_content = f"""
    <div class="landing-header-wrapper">
        <style>
        .landing-header-wrapper {{
            width: 100%;
            margin: 0 0 16px 0;
            box-sizing: border-box;
        }}
        .landing-hdr-bar {{
            background: #072635 !important;
            border-radius: 12px !important;
            height: 64px !important;
            min-height: 64px !important;
            max-height: 64px !important;
            padding: 0 20px !important;
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            box-shadow: 0 2px 8px rgba(7, 38, 53, 0.18) !important;
            box-sizing: border-box !important;
        }}
        .landing-hdr-breadcrumb {{
            display: flex !important;
            align-items: center !important;
            gap: 8px !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
            font-size: 13.5px !important;
            line-height: 1 !important;
            overflow: hidden !important;
            white-space: nowrap !important;
            text-overflow: ellipsis !important;
        }}
        .landing-hdr-bc-muted {{
            color: #94A3B8 !important;
            text-decoration: none !important;
            font-weight: 400 !important;
            transition: color 150ms ease !important;
        }}
        .landing-hdr-bc-muted:hover {{
            color: #CBD5E1 !important;
            text-decoration: underline !important;
        }}
        .landing-hdr-bc-sep {{
            color: #64748B !important;
            font-size: 13px !important;
            user-select: none !important;
        }}
        .landing-hdr-bc-last {{
            color: #FFFFFF !important;
            font-weight: 500 !important;
        }}
        .landing-hdr-meta {{
            display: flex !important;
            align-items: center !important;
            gap: 10px !important;
            flex-shrink: 0 !important;
        }}
        .landing-hdr-pill {{
            background: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 9999px !important;
            padding: 6px 14px !important;
            font-family: 'Inter', sans-serif !important;
            font-size: 12px !important;
            font-weight: 600 !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 8px !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
            white-space: nowrap !important;
        }}
        .landing-hdr-pill.disconnected {{
            color: #E11D48 !important;
        }}
        .landing-hdr-pill.connected {{
            color: #166534 !important;
        }}
        .landing-hdr-dot {{
            width: 8px !important;
            height: 8px !important;
            border-radius: 50% !important;
            display: inline-block !important;
            flex-shrink: 0 !important;
        }}
        .landing-hdr-dot.dot-offline {{
            background: #E11D48 !important;
            box-shadow: 0 0 0 2px rgba(225, 29, 72, 0.2) !important;
        }}
        .landing-hdr-dot.dot-online {{
            background: #10B981 !important;
            box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2) !important;
        }}
        @media (max-width: 640px) {{
            .landing-hdr-bar {{
                padding: 0 12px !important;
            }}
            .landing-hdr-breadcrumb {{
                font-size: 12px !important;
                gap: 6px !important;
            }}
        }}
        </style>

        <div class="landing-hdr-bar">
            {breadcrumb_markup}
            <div class="landing-hdr-meta">
                {status_html}
            </div>
        </div>
    </div>
    """
    render_html(header_content)


_THREE_JS_CACHE = None


def _get_three_js_code() -> str:
    """Loads and caches the local three.min.js script code."""
    global _THREE_JS_CACHE
    if _THREE_JS_CACHE is None:
        p = pathlib.Path(__file__).resolve().parent.parent / "assets" / "three.min.js"
        if p.exists():
            _THREE_JS_CACHE = p.read_text(encoding="utf-8")
        else:
            _THREE_JS_CACHE = ""
    return _THREE_JS_CACHE


def get_interactive_3d_database_html() -> str:
    """Return the transparent database security artwork for the landing hero."""
    png_b64, _ = load_db_hero_clean_base64()
    if not png_b64:
        return """<!DOCTYPE html><html><body style="margin:0;background:transparent"></body></html>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; width: 100%; height: 100%; overflow: hidden; background: transparent; }}
  body {{ display: grid; place-items: center; }}
  .hero-artwork-stage {{ position: relative; width: 100%; max-width: 580px; aspect-ratio: 1; display: grid; place-items: center; isolation: isolate; }}
  .hero-soft-blue-glow {{ position: absolute; width: 78%; height: 68%; border-radius: 50%; background: radial-gradient(ellipse, rgba(34, 211, 238, .25), rgba(14, 165, 233, .12) 45%, transparent 72%); filter: blur(28px); }}
  .orbit-layer {{ position: absolute; inset: 0; z-index: 1; width: 100%; height: 100%; pointer-events: none; overflow: visible; }}
  .orbit-back {{ fill: none; stroke: rgba(34, 211, 238, .26); stroke-width: 1.7; stroke-dasharray: 2 3; filter: drop-shadow(0 0 3px rgba(34, 211, 238, .38)); }}
  .orbit-front {{ fill: none; stroke: #22d3ee; stroke-width: 2; filter: drop-shadow(0 0 4px rgba(34, 211, 238, .72)); }}
  .orbit-trail {{ fill: none; stroke: rgba(103, 232, 249, .78); stroke-width: 4; stroke-linecap: round; filter: blur(2px); }}
  .orbit-rotor {{ transform-origin: 250px 250px; animation: orbit-spin 13s linear infinite; }}
  .orbit-rotor.orbit-slow {{ animation-duration: 17s; animation-direction: reverse; }}
  .orbit-rotor.orbit-fast {{ animation-duration: 21s; }}
  .orbit-node {{ fill: #ecfeff; stroke: #06b6d4; stroke-width: 3; filter: drop-shadow(0 0 8px rgba(6, 182, 212, .95)); }}
  .hero-picture {{ position: relative; z-index: 2; display: block; width: 100%; height: 100%; animation: hero-float 6s ease-in-out infinite; filter: drop-shadow(0 18px 28px rgba(3, 105, 161, .20)); }}
  .hero-img {{ display: block; width: 100%; height: 100%; object-fit: contain; }}
  @keyframes orbit-spin {{ to {{ transform: rotate(360deg); }} }}
  @keyframes hero-float {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-10px); }} }}
  @media (prefers-reduced-motion: reduce) {{ .hero-picture, .orbit-rotor {{ animation: none; }} }}
</style>
</head>
<body>
<div class="hero-artwork-stage" role="img" aria-label="Metallic database stack protected by a glowing blue security shield">
  <div class="hero-soft-blue-glow" aria-hidden="true"></div>
  <svg class="orbit-layer" viewBox="0 0 500 500" aria-hidden="true">
    <defs>
      <filter id="orbit-blur"><feGaussianBlur stdDeviation="3" /></filter>
    </defs>
    <!-- Upper-cylinder orbit, tilted 12 degrees; far arc is softly faded. -->
    <g transform="rotate(-12 250 205)">
      <path class="orbit-back" d="M 42 205 A 208 48 0 0 0 458 205" />
      <path class="orbit-front" d="M 458 205 A 208 48 0 0 0 42 205" />
      <ellipse class="orbit-trail" cx="250" cy="205" rx="201" ry="44" stroke-dasharray="24 1260" />
      <g class="orbit-rotor">
        <circle class="orbit-node" cx="451" cy="205" r="5.5" />
      </g>
    </g>
    <!-- Lower-cylinder orbit, tilted the other way for a subtle gyroscope feel. -->
    <g transform="rotate(12 250 294)">
      <path class="orbit-back" d="M 67 294 A 183 46 0 0 0 433 294" />
      <path class="orbit-front" d="M 433 294 A 183 46 0 0 0 67 294" />
      <ellipse class="orbit-trail" cx="250" cy="294" rx="176" ry="42" stroke-dasharray="20 1100" />
      <g class="orbit-rotor orbit-slow">
        <circle class="orbit-node" cx="426" cy="294" r="5" />
      </g>
    </g>
  </svg>
  <picture class="hero-picture">
    <img class="hero-img" src="data:image/png;base64,{png_b64}" alt="Database protected by a security shield" width="1024" height="1024">
  </picture>
</div>
</body>
</html>"""

def render_hero_welcome() -> None:
    """
    Renders the modern, focused landing page matching the user's reference design:
    - 2-Column Hero layout with clean, comfortable vertical spacing.
    - Left Column:
        - Category kicker: "DATA CLEAN STUDIO" (uppercase, tracked)
        - Main Headline: "Enterprise Data" (dark navy) / "Quality & Cleaning" (teal gradient)
        - Description: "Profile, clean and prepare high-quality data in a secure staging workspace. Make your data reliable, consistent and ready for analysis."
    - Right Column:
        - Real, living, interactive 3D Database cylinder stack with glossy cyan shield in front,
          checkmark, and actual continuous revolving orbital rings with traveling data node spheres.
    """
    # ── 1. Page Styles ──
    styles = """
    <style>
    /* ── Base Container & App Shell Clean-Up ── */
    .landing-hero-root {
        width: 100%;
        max-width: 1320px;
        margin: 0 auto;
        box-sizing: border-box;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        padding: 56px 32px 64px 32px;
        min-height: calc(100vh - 28px);
        position: relative;
        overflow: hidden;
        border-radius: 18px;
        background: transparent;
    }

    .landing-hero-root::before {
        content: "";
        position: absolute;
        inset: 0;
        pointer-events: none;
        opacity: .32;
        background-image: radial-gradient(rgba(14, 165, 233, .55) .8px, transparent .8px);
        background-size: 20px 20px;
        mask-image: linear-gradient(90deg, transparent, #000 25%, #000 90%, transparent);
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 83% 20%, rgba(80, 190, 255, .2), transparent 34%),
            radial-gradient(ellipse at 78% 85%, rgba(69, 240, 217, .2), transparent 37%),
            linear-gradient(120deg, #f7fcff 0%, #eaf6ff 50%, #d9f5fb 100%) !important;
    }

    /* Clean Streamlit block container padding */
    .block-container {
        padding-top: 10px !important;
        padding-bottom: 24px !important;
        max-width: 1200px !important;
        margin: 0 auto !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* ── Left Content Typography ── */
    .hero-left-box {
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
        min-height: 520px !important;
        padding-top: 0 !important;
        padding-right: 20px !important;
        box-sizing: border-box !important;
    }

    .hero-kicker-label {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-size: 11px !important;
        font-weight: 700 !important;
        letter-spacing: 2.4px !important;
        color: #64748B !important;
        text-transform: uppercase !important;
        margin-bottom: 16px !important;
        display: inline-block !important;
    }

    .hero-main-title {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-size: clamp(38px, 4.1vw, 58px) !important;
        font-weight: 800 !important;
        line-height: 1.15 !important;
        letter-spacing: -0.025em !important;
        margin: 0 0 20px 0 !important;
    }

    .hero-title-dark-part {
        color: #0A192F !important;
        display: block !important;
    }

    .hero-title-teal-part {
        background: linear-gradient(90deg, #0284C7 0%, #00B49F 50%, #0D766E 100%) !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
        display: inline-block !important;
    }

    .hero-body-desc {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        font-size: 15px !important;
        line-height: 1.62 !important;
        color: #475569 !important;
        max-width: 440px !important;
        margin: 0 !important;
        font-weight: 400 !important;
    }

    .hero-artwork-stage {
        max-width: 600px !important;
    }

    /* ── Custom Component iframe centering ── */
    div[data-testid="stCustomComponentV1"] {
        display: flex !important;
        justify-content: center !important;
        align-items: center !important;
        width: 100% !important;
        background: transparent !important;
        border: none !important;
    }
    div[data-testid="stCustomComponentV1"] iframe {
        display: block !important;
        margin: 0 auto !important;
        border: none !important;
        background: transparent !important;
    }

    @media (max-width: 900px) {
        .landing-hero-root { padding: 32px 20px !important; min-height: 0 !important; }
        .hero-main-title {
            font-size: 34px !important;
        }
        .hero-left-box {
            padding-top: 10px !important;
            min-height: auto !important;
        }
    }

    @media (max-width: 600px) {
        .hero-main-title {
            font-size: 28px !important;
        }
        .hero-body-desc {
            font-size: 14px !important;
        }
    }
    </style>
    """
    render_html(styles)

    # ── 2. Hero 2-Column Row ──
    col_hero_left, col_hero_right = st.columns([1.08, 0.92], gap="large")

    with col_hero_left:
        left_markup = """
        <div class="hero-left-box">
            <span class="hero-kicker-label">DATA CLEAN STUDIO</span>
            <h1 class="hero-main-title">
                <span class="hero-title-dark-part">Enterprise Data</span>
                <span class="hero-title-teal-part">Quality &amp; Cleaning</span>
            </h1>
            <p class="hero-body-desc">
                Profile, clean and prepare high-quality data in a secure staging workspace. Make your data reliable, consistent and ready for analysis.
            </p>
        </div>
        """
        render_html(left_markup)

    with col_hero_right:
        components.html(get_interactive_3d_database_html(), height=520, scrolling=False)

