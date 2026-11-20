"""
DataClean Studio — Reusable Skeleton Components
ui/loading/skeletons.py

Exact-match skeleton placeholders for tables, cards, metrics, text, charts, and avatars.
Zero cumulative layout shift (CLS).
"""

from __future__ import annotations

import html
from typing import Optional, List, Union
from ui.components import render_html


def render_skeleton(
    width: str = "100%",
    height: str = "16px",
    radius: str = "6px",
    extra_class: str = "",
    as_string: bool = False,
) -> Optional[str]:
    """Renders a primitive shimmering skeleton block."""
    markup = f"""
    <div class="dc-skeleton {html.escape(extra_class)}" style="width: {width}; height: {height}; border-radius: {radius};" aria-hidden="true"></div>
    """
    if as_string:
        return markup
    render_html(markup)
    return None


def render_skeleton_text(
    lines: int = 3,
    widths: Optional[List[str]] = None,
    as_string: bool = False,
) -> Optional[str]:
    """Renders multi-line text skeletons with natural staggered line lengths."""
    default_widths = ["100%", "92%", "78%", "85%", "60%"]
    items = []
    for i in range(lines):
        w = widths[i] if widths and i < len(widths) else default_widths[i % len(default_widths)]
        mb = "8px" if i < lines - 1 else "0"
        items.append(f'<div class="dc-skeleton dc-skel-line" style="width: {w}; height: 13px; margin-bottom: {mb};" aria-hidden="true"></div>')
    
    markup = f'<div class="dc-skel-text-group" aria-hidden="true">{"".join(items)}</div>'
    if as_string:
        return markup
    render_html(markup)
    return None


def render_skeleton_card(
    title: bool = True,
    lines: int = 2,
    as_string: bool = False,
) -> Optional[str]:
    """Renders a card skeleton matching render_card() dimensions exactly."""
    title_markup = '<div class="dc-skeleton" style="width: 45%; height: 18px; margin-bottom: 12px;" aria-hidden="true"></div>' if title else ""
    body_markup = render_skeleton_text(lines=lines, as_string=True)
    markup = f"""
    <div class="dc-card dc-skel-card" aria-hidden="true">
        <div class="dc-card-body" style="padding: 20px;">
            {title_markup}
            {body_markup}
        </div>
    </div>
    """
    if as_string:
        return markup
    render_html(markup)
    return None


def render_skeleton_metrics(
    count: int = 4,
    as_string: bool = False,
) -> Optional[str]:
    """Renders metric cards skeleton matching render_metric_card() layout."""
    cards = []
    for _ in range(count):
        cards.append("""
        <div class="dc-metric-card dc-skel-metric" aria-hidden="true" style="min-height: 104px;">
            <div class="dc-skeleton" style="width: 55%; height: 13px; margin-bottom: 10px;"></div>
            <div class="dc-skeleton" style="width: 40%; height: 28px; margin-bottom: 8px;"></div>
            <div class="dc-skeleton" style="width: 70%; height: 11px;"></div>
        </div>
        """)
    markup = f'<div class="dc-skel-metrics-grid" style="display: grid; grid-template-columns: repeat({count}, minmax(0, 1fr)); gap: 16px; margin: 12px 0;" aria-hidden="true">{"".join(cards)}</div>'
    if as_string:
        return markup
    render_html(markup)
    return None


def render_skeleton_table(
    rows: int = 6,
    cols: int = 5,
    title: bool = True,
    as_string: bool = False,
) -> Optional[str]:
    """Renders a table skeleton matching render_data_table() layout (sticky header, row height 44px)."""
    title_markup = '<div class="dc-skeleton" style="width: 25%; height: 18px; margin-bottom: 14px;" aria-hidden="true"></div>' if title else ""
    
    # Headers
    ths = []
    for _ in range(cols):
        ths.append('<th class="dc-th"><div class="dc-skeleton" style="width: 75%; height: 14px;"></div></th>')
    header_row = f'<tr>{"".join(ths)}</tr>'

    # Rows
    body_rows = []
    for _ in range(rows):
        tds = []
        for c in range(cols):
            w = "60%" if c == 0 else ("45%" if c == cols - 1 else "80%")
            tds.append(f'<td class="dc-td"><div class="dc-skeleton" style="width: {w}; height: 14px;"></div></td>')
        body_rows.append(f'<tr class="dc-tr">{"".join(tds)}</tr>')

    markup = f"""
    <div class="dc-table-container dc-skel-table" aria-hidden="true" style="margin-top: 16px;">
        {title_markup}
        <div class="dc-table-scroll">
            <table class="dc-table">
                <thead>{header_row}</thead>
                <tbody>{"".join(body_rows)}</tbody>
            </table>
        </div>
        <div class="dc-table-footer" style="display: flex; justify-content: space-between; align-items: center; padding: 12px 16px;">
            <div class="dc-skeleton" style="width: 140px; height: 12px;"></div>
            <div class="dc-skeleton" style="width: 80px; height: 26px; border-radius: 6px;"></div>
        </div>
    </div>
    """
    if as_string:
        return markup
    render_html(markup)
    return None


def render_skeleton_chart(
    height: str = "240px",
    bars: int = 8,
    as_string: bool = False,
) -> Optional[str]:
    """Renders a chart skeleton with animated vertical bars."""
    bar_items = []
    heights = ["45%", "75%", "60%", "90%", "35%", "80%", "65%", "50%", "70%", "85%"]
    for i in range(bars):
        h = heights[i % len(heights)]
        bar_items.append(f"""
        <div style="flex: 1; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; height: 100%;">
            <div class="dc-skeleton" style="width: 65%; height: {h}; border-radius: 4px 4px 0 0;"></div>
            <div class="dc-skeleton" style="width: 80%; height: 10px; margin-top: 8px;"></div>
        </div>
        """)
    markup = f"""
    <div class="dc-card dc-skel-chart" style="padding: 20px; margin: 16px 0;" aria-hidden="true">
        <div class="dc-skeleton" style="width: 30%; height: 16px; margin-bottom: 20px;"></div>
        <div style="display: flex; gap: 12px; height: {height}; align-items: flex-end; padding-bottom: 6px;">
            {''.join(bar_items)}
        </div>
    </div>
    """
    if as_string:
        return markup
    render_html(markup)
    return None


def render_skeleton_avatar(
    size: str = "36px",
    as_string: bool = False,
) -> Optional[str]:
    """Renders a circular avatar skeleton."""
    markup = f'<div class="dc-skeleton dc-skel-avatar" style="width: {size}; height: {size}; border-radius: 50%;" aria-hidden="true"></div>'
    if as_string:
        return markup
    render_html(markup)
    return None

