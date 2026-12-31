"""SVG Heatmap Generation Engine.

Independent of Flask — pure functions that accept contribution data + config
and return a valid SVG document string.
"""
from __future__ import annotations

import html
from calendar import month_abbr
from datetime import date, datetime, timedelta
from typing import Any, Sequence

from app.themes.presets import get_theme, merge_theme_overrides
from app.utils.colors import sanitize_color, level_from_count


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def normalize_calendar(
    days: Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Ensure each day has date (ISO), count (int), level (0-4)."""
    out: list[dict[str, Any]] = []
    for d in days:
        raw_date = d.get("date") or d.get("day")
        if isinstance(raw_date, datetime):
            iso = raw_date.date().isoformat()
        elif isinstance(raw_date, date):
            iso = raw_date.isoformat()
        else:
            iso = str(raw_date)[:10]
        count = int(d.get("count") or d.get("contributionCount") or 0)
        level = d.get("level")
        if level is None:
            level = level_from_count(count)
        else:
            level = max(0, min(4, int(level)))
        out.append({"date": iso, "count": count, "level": level})
    return out


def group_by_weeks(days: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Group contribution days into weeks (Sun–Sat or Mon–Sun).

    GitHub uses Sunday as first day of week.
    """
    if not days:
        return []
    # Parse and sort
    parsed = []
    for d in days:
        try:
            dt = date.fromisoformat(d["date"])
        except ValueError:
            continue
        parsed.append({**d, "_dt": dt})
    parsed.sort(key=lambda x: x["_dt"])

    weeks: list[list[dict[str, Any]]] = []
    current_week: list[dict[str, Any] | None] = [None] * 7

    for item in parsed:
        dt: date = item["_dt"]
        # Sunday = 0
        weekday = (dt.weekday() + 1) % 7
        if weekday == 0 and any(x is not None for x in current_week):
            weeks.append([x for x in current_week if x is not None] if False else list(current_week))  # type: ignore
            # better: keep Nones for alignment? For rendering we use full weeks
            current_week = [None] * 7
        # Actually rebuild properly
    # Cleaner approach:
    weeks = []
    week: list[dict[str, Any] | None] = [None] * 7
    prev_week_num = None
    for item in parsed:
        dt = item["_dt"]
        # ISO week with Sunday start: shift
        week_num = (dt - timedelta(days=(dt.weekday() + 1) % 7)).toordinal() // 7
        weekday = (dt.weekday() + 1) % 7  # Sun=0
        if prev_week_num is not None and week_num != prev_week_num:
            weeks.append(week)
            week = [None] * 7
        week[weekday] = item
        prev_week_num = week_num
    if any(x is not None for x in week):
        weeks.append(week)
    return weeks


def compute_layout(
    weeks: list[list[dict[str, Any] | None]],
    cell_size: int,
    cell_gap: int,
    show_month_labels: bool,
    show_weekday_labels: bool,
    show_legend: bool,
    show_total: bool,
    orientation: str = "horizontal",
) -> dict[str, Any]:
    """Compute SVG dimensions and offsets."""
    n_weeks = max(len(weeks), 1)
    n_days = 7
    pad_left = 28 if show_weekday_labels else 8
    pad_top = 24 if show_month_labels else 8
    pad_right = 8
    pad_bottom = 32 if (show_legend or show_total) else 8

    grid_w = n_weeks * cell_size + (n_weeks - 1) * cell_gap
    grid_h = n_days * cell_size + (n_days - 1) * cell_gap

    if orientation == "vertical":
        # swap conceptually
        total_w = pad_left + grid_h + pad_right
        total_h = pad_top + grid_w + pad_bottom
    else:
        total_w = pad_left + grid_w + pad_right
        total_h = pad_top + grid_h + pad_bottom

    return {
        "pad_left": pad_left,
        "pad_top": pad_top,
        "pad_right": pad_right,
        "pad_bottom": pad_bottom,
        "grid_w": grid_w,
        "grid_h": grid_h,
        "total_w": total_w,
        "total_h": total_h,
        "cell_size": cell_size,
        "cell_gap": cell_gap,
        "n_weeks": n_weeks,
        "orientation": orientation,
    }


# ---------------------------------------------------------------------------
# SVG primitives (escaped)
# ---------------------------------------------------------------------------

def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def rect(
    x: float, y: float, w: float, h: float,
    fill: str, rx: float = 0, ry: float | None = None,
    extra: str = "",
) -> str:
    ry = ry if ry is not None else rx
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'fill="{esc(fill)}" rx="{rx}" ry="{ry}" {extra}/>'
    )


def text(
    content: str, x: float, y: float,
    fill: str, font_size: float, font_family: str,
    anchor: str = "start", weight: str = "normal", extra: str = "",
) -> str:
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{esc(fill)}" '
        f'font-size="{font_size}" font-family="{esc(font_family)}" '
        f'font-weight="{weight}" text-anchor="{anchor}" {extra}>'
        f"{esc(content)}</text>"
    )


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------

def render_calendar_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Traditional GitHub-style contribution calendar grid."""
    cell_size = int(options.get("cell_size", 12))
    cell_gap = int(options.get("cell_gap", theme.get("cell_gap", 3)))
    cell_radius = float(options.get("cell_radius", theme.get("cell_radius", 2)))
    show_month = options.get("show_month_labels", True)
    show_weekday = options.get("show_weekday_labels", True)
    show_legend = options.get("show_legend", True)
    show_total = options.get("show_total", True)
    show_year = options.get("show_year", False)
    orientation = options.get("orientation", "horizontal")
    title = options.get("title") or ""
    username = options.get("username") or ""

    bg = sanitize_color(theme.get("bg", "#0d1117"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    levels = [sanitize_color(c) for c in theme.get("levels", ["#0e4429", "#006d32", "#26a641", "#39d353"])]
    # level 0 = empty, 1-4 = levels[0..3]
    palette = [empty] + levels[:4]
    while len(palette) < 5:
        palette.append(palette[-1])

    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    font_size = float(theme.get("font_size", 11))
    show_glow = bool(theme.get("show_glow", False))
    glow_color = sanitize_color(theme.get("glow_color", theme.get("accent", "#39d353")))
    glow_blur = float(theme.get("glow_blur", 3))
    style = theme.get("style", "classic")

    weeks = group_by_weeks(days)
    layout = compute_layout(
        weeks, cell_size, cell_gap, show_month, show_weekday, show_legend, show_total, orientation
    )

    total_contribs = sum(d.get("count", 0) for d in days)
    year_label = ""
    if days:
        try:
            year_label = str(date.fromisoformat(days[0]["date"]).year)
            if days[-1]["date"][:4] != year_label:
                year_label = f"{year_label}–{days[-1]['date'][:4]}"
        except Exception:
            pass

    parts: list[str] = []
    w, h = layout["total_w"], layout["total_h"]
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="GitHub contribution heatmap'
        f'{(" for " + esc(username)) if username else ""}">'
    )
    parts.append(f"<title>{esc(title or f'Contribution heatmap — {total_contribs} contributions')}</title>")
    # Build a single <defs> block with font + optional glow filter
    defs_inner = '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
    if show_glow:
        defs_inner += (
            f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
            f'<feGaussianBlur stdDeviation="{glow_blur}" result="blur"/>'
            f'<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            f'</filter>'
        )
    parts.append(f'<defs>{defs_inner}</defs>')

    # Background
    parts.append(rect(0, 0, w, h, bg, 0))

    # Weekday labels
    if show_weekday:
        labels = ["", "Mon", "", "Wed", "", "Fri", ""]
        for i, lab in enumerate(labels):
            if not lab:
                continue
            y = layout["pad_top"] + i * (cell_size + cell_gap) + cell_size * 0.75
            parts.append(text(lab, layout["pad_left"] - 6, y, muted, font_size - 1, font, anchor="end"))

    # Month labels
    if show_month and weeks:
        # Determine the dominant year (most days' year) to avoid showing
        # Dec labels that bleed in from the prior year at position 0.
        year_counts: dict[int, int] = {}
        for week in weeks:
            for d in week:
                if d is None:
                    continue
                try:
                    year_counts[date.fromisoformat(d["date"]).year] = \
                        year_counts.get(date.fromisoformat(d["date"]).year, 0) + 1
                except Exception:
                    pass
        dominant_year = max(year_counts, key=lambda y: year_counts[y]) if year_counts else None

        last_month = None
        last_label_wi = -4  # track column of last placed label to avoid overlap
        for wi, week in enumerate(weeks):
            # find first non-null day
            day = next((d for d in week if d is not None), None)
            if not day:
                continue
            try:
                dt = date.fromisoformat(day["date"])
            except Exception:
                continue
            m = dt.month
            # Skip months from a prior year bleeding into the first columns
            if dominant_year is not None and dt.year < dominant_year:
                last_month = m
                continue
            if m != last_month:
                # Require at least 2 columns gap between labels to avoid overlap
                if wi - last_label_wi >= 2:
                    last_month = m
                    last_label_wi = wi
                    x = layout["pad_left"] + wi * (cell_size + cell_gap)
                    parts.append(
                        text(month_abbr[m], x, layout["pad_top"] - 6, muted, font_size - 1, font)
                    )

    # Cells
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            if day is None:
                continue
            x = layout["pad_left"] + wi * (cell_size + cell_gap)
            y = layout["pad_top"] + di * (cell_size + cell_gap)
            level = int(day.get("level", 0))
            fill = palette[max(0, min(4, level))]
            extra = ""
            if show_glow and level >= 3:
                extra = 'filter="url(#glow)"'
            if style == "pixel":
                cell_radius = 0
            parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=extra))
            # accessibility title
            # (skip nested <title> for performance; aria on root is enough)

    # Legend + total
    footer_y = layout["pad_top"] + layout["grid_h"] + 18
    if show_legend:
        lx = layout["pad_left"]
        parts.append(text("Less", lx, footer_y, muted, font_size - 1, font))
        lx += 28
        for i, c in enumerate(palette):
            parts.append(rect(lx, footer_y - cell_size + 2, cell_size, cell_size, c, max(1, cell_radius - 1)))
            lx += cell_size + 2
        parts.append(text("More", lx + 4, footer_y, muted, font_size - 1, font))

    if show_total:
        total_x = layout["total_w"] - layout["pad_right"]
        label = f"{total_contribs:,} contributions"
        if show_year and year_label:
            label = f"{label} in {year_label}"
        parts.append(text(label, total_x, footer_y, text_color, font_size, font, anchor="end", weight="500"))

    parts.append("</svg>")
    return "\n".join(parts)


def render_compact_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Compact single-row-ish or denser grid."""
    opts = dict(options)
    opts["cell_size"] = int(options.get("cell_size", 8))
    opts["cell_gap"] = int(options.get("cell_gap", 2))
    opts["show_month_labels"] = options.get("show_month_labels", False)
    opts["show_weekday_labels"] = False
    return render_calendar_svg(days, theme, opts)


def render_bars_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Horizontal bar chart of weekly contribution totals."""
    cell_gap = 2
    bar_width = int(options.get("cell_size", 6))
    max_bar_h = int(options.get("max_bar_height", 40))
    show_total = options.get("show_total", True)
    show_year = options.get("show_year", False)

    bg = sanitize_color(theme.get("bg", "#0d1117"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    levels = [sanitize_color(c) for c in theme.get("levels", [])]
    palette = [empty] + levels[:4]
    while len(palette) < 5:
        palette.append(palette[-1] if palette else "#39d353")
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    accent = sanitize_color(theme.get("accent", "#39d353"))

    # Compute year range label
    year_label = ""
    if days:
        try:
            sorted_days = sorted(days, key=lambda d: d["date"])
            y0 = date.fromisoformat(sorted_days[0]["date"]).year
            y1 = date.fromisoformat(sorted_days[-1]["date"]).year
            year_label = str(y0) if y0 == y1 else f"{y0}–{y1}"
        except Exception:
            pass

    weeks = group_by_weeks(days)
    weekly_totals: list[int] = []
    for week in weeks:
        total = sum((d or {}).get("count", 0) for d in week if d)
        weekly_totals.append(total)

    max_val = max(weekly_totals) if weekly_totals else 1
    n = len(weekly_totals)
    pad = 16
    total_w = pad * 2 + n * (bar_width + cell_gap)
    total_h = pad * 2 + max_bar_h + (20 if show_total else 0)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}" role="img">',
        f'<defs><style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style></defs>',
        rect(0, 0, total_w, total_h, bg, 0),
    ]

    for i, val in enumerate(weekly_totals):
        h = max(1, int((val / max_val) * max_bar_h)) if max_val else 1
        level = level_from_count(val)
        fill = palette[min(level, 4)]
        x = pad + i * (bar_width + cell_gap)
        y = pad + max_bar_h - h
        parts.append(rect(x, y, bar_width, h, fill, 1))

    if show_total:
        total = sum(weekly_totals)
        label = f"{total:,} contributions"
        if show_year and year_label:
            label = f"{label} in {year_label}"
        parts.append(
            text(label, total_w - pad, total_h - 6, text_color, 11, font, anchor="end")
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_circular_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Radial / circular contribution ring (year as circle)."""
    import math

    size = int(options.get("size", 220))
    bg = sanitize_color(theme.get("bg", "#0d1117"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    levels = [sanitize_color(c) for c in theme.get("levels", [])]
    palette = [empty] + levels[:4]
    while len(palette) < 5:
        palette.append(palette[-1] if palette else "#39d353")
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    accent = sanitize_color(theme.get("accent", "#39d353"))

    n = len(days) or 1
    cx, cy = size / 2, size / 2
    outer_r = size / 2 - 12
    inner_r = outer_r * 0.55
    band = outer_r - inner_r

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}" role="img">',
        rect(0, 0, size, size, bg, 0),
    ]

    total = sum(d.get("count", 0) for d in days)
    for i, d in enumerate(days):
        level = int(d.get("level", 0))
        fill = palette[max(0, min(4, level))]
        start_a = (i / n) * 2 * math.pi - math.pi / 2
        end_a = ((i + 1) / n) * 2 * math.pi - math.pi / 2
        # approximate with arc path
        large = 1 if (end_a - start_a) > math.pi else 0
        x1 = cx + outer_r * math.cos(start_a)
        y1 = cy + outer_r * math.sin(start_a)
        x2 = cx + outer_r * math.cos(end_a)
        y2 = cy + outer_r * math.sin(end_a)
        xi1 = cx + inner_r * math.cos(end_a)
        yi1 = cy + inner_r * math.sin(end_a)
        xi2 = cx + inner_r * math.cos(start_a)
        yi2 = cy + inner_r * math.sin(start_a)
        path = (
            f"M {x1:.2f} {y1:.2f} A {outer_r:.2f} {outer_r:.2f} 0 {large} 1 {x2:.2f} {y2:.2f} "
            f"L {xi1:.2f} {yi1:.2f} A {inner_r:.2f} {inner_r:.2f} 0 {large} 0 {xi2:.2f} {yi2:.2f} Z"
        )
        parts.append(f'<path d="{path}" fill="{esc(fill)}"/>')

    parts.append(
        text(f"{total:,}", cx, cy - 4, text_color, 18, font, anchor="middle", weight="600")
    )
    parts.append(
        text("contributions", cx, cy + 14, muted, 10, font, anchor="middle")
    )
    parts.append("</svg>")
    return "\n".join(parts)


def render_pixel_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Pixel-art style calendar (hard edges, larger cells)."""
    opts = dict(options)
    opts["cell_size"] = int(options.get("cell_size", 14))
    opts["cell_gap"] = int(options.get("cell_gap", 1))
    opts["cell_radius"] = 0
    t = dict(theme)
    t["style"] = "pixel"
    t["cell_radius"] = 0
    return render_calendar_svg(days, t, opts)


def render_timeline_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Smooth line chart of daily contribution counts over time."""
    from calendar import month_abbr as _month_abbr

    width = int(options.get("width", 800))
    height = int(options.get("height", 160))
    pad_left = 36
    pad_right = 16
    pad_top = 16
    pad_bottom = 32

    bg = sanitize_color(theme.get("bg", "#0d1117"))
    levels = [sanitize_color(c) for c in theme.get("levels", ["#0e4429", "#006d32", "#26a641", "#39d353"])]
    accent = sanitize_color(theme.get("accent", levels[-1] if levels else "#39d353"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    font_size = float(theme.get("font_size", 11))
    show_total = options.get("show_total", True)
    show_year = options.get("show_year", False)
    show_glow = bool(theme.get("show_glow", False))
    glow_color = sanitize_color(theme.get("glow_color", accent))

    # Sort days
    sorted_days = sorted(days, key=lambda d: d["date"])
    if not sorted_days:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
            f'{rect(0, 0, width, height, bg)}</svg>'
        )

    # Compute year range label
    year_label = ""
    if sorted_days:
        try:
            y0 = date.fromisoformat(sorted_days[0]["date"]).year
            y1 = date.fromisoformat(sorted_days[-1]["date"]).year
            year_label = str(y0) if y0 == y1 else f"{y0}–{y1}"
        except Exception:
            pass

    counts = [d.get("count", 0) for d in sorted_days]
    max_count = max(counts) if counts else 1
    max_count = max(max_count, 1)
    total = sum(counts)
    n = len(sorted_days)

    chart_w = width - pad_left - pad_right
    chart_h = height - pad_top - pad_bottom

    def px(i: int) -> float:
        return pad_left + (i / (n - 1)) * chart_w if n > 1 else pad_left

    def py(v: int) -> float:
        return pad_top + chart_h - (v / max_count) * chart_h

    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Contribution timeline">'
    )
    parts.append(f"<title>Contribution timeline — {total:,} contributions</title>")

    # Single <defs>: font + optional glow filter
    tl_defs = '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
    if show_glow:
        tl_defs += (
            '<filter id="glow" x="-20%" y="-20%" width="140%" height="140%">'
            '<feGaussianBlur stdDeviation="2.5" result="blur"/>'
            '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            '</filter>'
        )
    parts.append(f'<defs>{tl_defs}</defs>')

    parts.append(rect(0, 0, width, height, bg, 0))

    # Horizontal grid lines (3 levels)
    for frac in [0.25, 0.5, 0.75, 1.0]:
        gy = pad_top + chart_h - frac * chart_h
        parts.append(
            f'<line x1="{pad_left:.1f}" y1="{gy:.1f}" x2="{pad_left + chart_w:.1f}" y2="{gy:.1f}" '
            f'stroke="{muted}" stroke-opacity="0.15" stroke-width="1"/>'
        )
        label_val = int(frac * max_count)
        parts.append(text(str(label_val), pad_left - 4, gy + 4, muted, font_size - 1, font, anchor="end"))

    # Month labels along x-axis
    last_month = None
    for i, d in enumerate(sorted_days):
        try:
            dt = date.fromisoformat(d["date"])
        except Exception:
            continue
        if dt.month != last_month and dt.day <= 7:
            last_month = dt.month
            lx = px(i)
            parts.append(text(_month_abbr[dt.month], lx, height - pad_bottom + 14, muted, font_size - 1, font, anchor="middle"))

    # Filled area under curve
    if n > 1:
        area_pts = [f"{px(0):.1f},{py(0):.1f}"]
        for i in range(1, n):
            area_pts.append(f"{px(i):.1f},{py(counts[i]):.1f}")
        area_pts.append(f"{px(n - 1):.1f},{pad_top + chart_h:.1f}")
        area_pts.append(f"{pad_left:.1f},{pad_top + chart_h:.1f}")
        area_path = "M " + " L ".join(area_pts) + " Z"
        parts.append(
            f'<path d="{area_path}" fill="{accent}" fill-opacity="0.12"/>'
        )

    # Smooth line using cubic bezier
    if n == 1:
        cx0, cy0 = px(0), py(counts[0])
        parts.append(f'<circle cx="{cx0:.1f}" cy="{cy0:.1f}" r="3" fill="{accent}"/>')
    else:
        # Build smooth polyline path with cardinal spline approximation
        path_parts = [f"M {px(0):.1f},{py(counts[0]):.1f}"]
        for i in range(1, n):
            x0, y0 = px(i - 1), py(counts[i - 1])
            x1, y1 = px(i), py(counts[i])
            cpx = (x0 + x1) / 2
            path_parts.append(f"C {cpx:.1f},{y0:.1f} {cpx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}")
        line_path = " ".join(path_parts)
        glow_attr = 'filter="url(#glow)"' if show_glow else ""
        parts.append(
            f'<path d="{line_path}" fill="none" stroke="{accent}" '
            f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round" {glow_attr}/>'
        )

    # Total label
    if show_total:
        total_label = f"{total:,} contributions"
        if show_year and year_label:
            total_label = f"{total_label} in {year_label}"
        parts.append(
            text(total_label, width - pad_right, height - pad_bottom + 14,
                 text_color, font_size, font, anchor="end", weight="500")
        )

    # Baseline
    base_y = pad_top + chart_h
    parts.append(
        f'<line x1="{pad_left:.1f}" y1="{base_y:.1f}" x2="{pad_left + chart_w:.1f}" y2="{base_y:.1f}" '
        f'stroke="{muted}" stroke-opacity="0.3" stroke-width="1"/>'
    )

    parts.append("</svg>")
    return "\n".join(parts)


RENDERERS = {
    "calendar": render_calendar_svg,
    "compact": render_compact_svg,
    "circular": render_circular_svg,
    "bars": render_bars_svg,
    "pixel": render_pixel_svg,
    "timeline": render_timeline_svg,
}


def generate_heatmap_svg(
    contribution_days: Sequence[dict[str, Any]],
    theme_id: str = "classic",
    visualization_type: str = "calendar",
    options: dict[str, Any] | None = None,
    theme_overrides: dict[str, Any] | None = None,
) -> str:
    """
    Main entry point for SVG generation.

    Args:
        contribution_days: list of {date, count, level?}
        theme_id: built-in theme key
        visualization_type: calendar | compact | circular | bars | pixel | timeline
        options: layout/display options
        theme_overrides: color/size overrides

    Returns:
        Valid SVG document as string.
    """
    options = options or {}
    days = normalize_calendar(contribution_days)
    theme = get_theme(theme_id)
    theme = merge_theme_overrides(theme, theme_overrides)

    renderer = RENDERERS.get(visualization_type, render_calendar_svg)
    return renderer(days, theme, options)
