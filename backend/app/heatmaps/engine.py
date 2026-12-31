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
# Stats computation
# ---------------------------------------------------------------------------

# XP thresholds per rank (total contributions)
_RANKS = [
    (0,     "Lurker",      "ghost"),
    (50,    "Dabbler",     "sprout"),
    (200,   "Coder",       "code"),
    (500,   "Contributor", "zap"),
    (1000,  "Hacker",      "flame"),
    (2500,  "Wizard",      "wand"),
    (5000,  "Legend",      "trophy"),
    (10000, "Mythic",      "gem"),
]

# Crisp 24x24 vector icon primitives (stroke-based, theme-colored)
_SVG_ICONS: dict[str, str] = {
    "ghost": (
        '<path d="M9 10h.01M15 10h.01M12 2a8 8 0 0 0-8 8v12l3-3 2.5 2.5 '
        'L12 19l2.5 2.5L17 19l3 3V10a8 8 0 0 0-8-8z"/>'
    ),
    "sprout": (
        '<path d="M7 20h10M10 20c5.5-2.5.8-6.4 3-10"/>'
        '<path d="M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 '
        '2.8-.5 4.4 0 5.5.8z"/>'
        '<path d="M14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2z"/>'
    ),
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
    "flame": (
        '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 '
        '2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>'
    ),
    "wand": (
        '<path d="m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28'
        'a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72Z"/>'
        '<path d="m14 7 3 3M5 6v4M19 14v4M10 2v2M7 8H3M21 16h-4M11 3H9"/>'
    ),
    "trophy": (
        '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6M18 9h1.5a2.5 2.5 0 0 0 0-5H18M4 22h16'
        'M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22'
        'M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22'
        'M18 2H6v7a6 6 0 0 0 12 0V2Z"/>'
    ),
    "gem": (
        '<path d="M6 3h12l4 6-10 13L2 9Z"/>'
        '<path d="M11 3 8 9l4 13 4-13-3-6"/>'
        '<path d="M2 9h20"/>'
    ),
    "calendar": (
        '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>'
        '<line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/>'
        '<line x1="3" y1="10" x2="21" y2="10"/>'
    ),
}


def _svg_icon(name: str, x: float, y: float, size: float, color: str) -> str:
    """Render an inline 24x24 vector icon scaled to `size` at (x, y)."""
    body = _SVG_ICONS.get(name, _SVG_ICONS["zap"])
    scale = size / 24.0
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.4f})" '
        f'fill="none" stroke="{esc(color)}" stroke-width="2.2" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</g>'
    )


def compute_stats(days: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute all gamified contribution stats from a normalised day list.

    Returns a dict with:
        total           – total contribution count
        active_days     – days with count > 0
        current_streak  – streak ending on most recent active day
        longest_streak  – all-time longest streak
        peak_day        – {date, count} of highest single day
        weekend_ratio   – fraction of contributions that fell on Sat/Sun (0–1)
        consistency_pct – active_days / total_days * 100
        xp              – same as total (alias for display)
        level           – numeric level (1-based bucket)
        rank_name       – human rank label
        rank_icon       – vector icon key for the rank
        next_milestone  – next XP threshold (None if max rank)
        xp_to_next      – contributions needed to reach next milestone
    """
    if not days:
        return {
            "total": 0, "active_days": 0, "current_streak": 0,
            "longest_streak": 0, "peak_day": None, "weekend_ratio": 0.0,
            "consistency_pct": 0.0, "xp": 0, "level": 1,
            "rank_name": "Lurker", "rank_icon": "ghost",
            "next_milestone": 50, "xp_to_next": 50,
        }

    sorted_days = sorted(days, key=lambda d: d["date"])
    total = sum(d["count"] for d in sorted_days)
    active_days = sum(1 for d in sorted_days if d["count"] > 0)
    total_days = len(sorted_days)
    consistency_pct = round(active_days / total_days * 100, 1) if total_days else 0.0

    # Peak day
    peak = max(sorted_days, key=lambda d: d["count"])
    peak_day = {"date": peak["date"], "count": peak["count"]}

    # Weekend ratio
    weekend_contributions = 0
    for d in sorted_days:
        try:
            dt = date.fromisoformat(d["date"])
            if dt.weekday() >= 5:  # Sat=5, Sun=6
                weekend_contributions += d["count"]
        except Exception:
            pass
    weekend_ratio = round(weekend_contributions / total, 3) if total else 0.0

    # Streaks — only count days with count > 0, consecutive calendar days
    dates_with_activity = {
        date.fromisoformat(d["date"])
        for d in sorted_days if d["count"] > 0
    }
    all_dates = sorted(date.fromisoformat(d["date"]) for d in sorted_days)

    longest_streak = current_streak = 0
    run = 0
    prev: date | None = None
    for dt in sorted(dates_with_activity):
        if prev is not None and (dt - prev).days == 1:
            run += 1
        else:
            run = 1
        longest_streak = max(longest_streak, run)
        prev = dt

    # Current streak: walk backward from today/yesterday (or dataset end if active yesterday/today)
    last_date = all_dates[-1] if all_dates else None
    current_streak = 0
    if last_date:
        today = date.today()
        # Only count a current streak if the dataset reaches today or yesterday
        # and the trailing day (today/last_date) is active; otherwise streak is 0.
        if last_date >= today - timedelta(days=1):
            cursor = last_date
            if cursor not in dates_with_activity and cursor == today:
                cursor -= timedelta(days=1)
            while cursor in dates_with_activity:
                current_streak += 1
                cursor -= timedelta(days=1)

    # Rank / XP / level
    rank_name, rank_icon, level = _RANKS[0][1], _RANKS[0][2], 1
    rank_floor = _RANKS[0][0]
    next_milestone: int | None = _RANKS[1][0] if len(_RANKS) > 1 else None
    for i, (threshold, name, icon) in enumerate(_RANKS):
        if total >= threshold:
            rank_name, rank_icon, level = name, icon, i + 1
            rank_floor = threshold
            next_milestone = _RANKS[i + 1][0] if i + 1 < len(_RANKS) else None

    xp_to_next = (next_milestone - total) if next_milestone is not None else 0

    return {
        "total": total,
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "peak_day": peak_day,
        "weekend_ratio": weekend_ratio,
        "consistency_pct": consistency_pct,
        "xp": total,
        "level": level,
        "rank_name": rank_name,
        "rank_icon": rank_icon,
        "rank_floor": rank_floor,
        "next_milestone": next_milestone,
        "xp_to_next": xp_to_next,
    }


# ---------------------------------------------------------------------------
# HUD rendering helper
# ---------------------------------------------------------------------------

def _render_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a compact gamified HUD strip.

    Lays out rank badge + key stats in a single horizontal row.
    Returns a list of SVG element strings to append.
    """
    bg = sanitize_color(theme.get("bg", "#0d1117"))
    accent = sanitize_color(theme.get("accent", "#39d353"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))

    parts: list[str] = []
    fs = max(font_size - 1, 9.0)
    lh = fs + 4  # line height
    icon_size = max(fs + 0.5, 10.0)
    badge_h = lh + 4
    icon_y = y + (badge_h - icon_size) / 2
    text_y = y + lh

    # Rank badge pill
    badge_text = f"{stats['rank_name']} Lv.{stats['level']}"
    badge_w = max(96.0, 26.0 + len(badge_text) * (fs * 0.56))
    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{badge_w:.1f}" height="{badge_h:.1f}" '
        f'rx="4" fill="{accent}" fill-opacity="0.18"/>'
    )
    parts.append(_svg_icon(stats["rank_icon"], x + 7, icon_y, icon_size, accent))
    parts.append(
        f'<text x="{x + 7 + icon_size + 5:.1f}" y="{text_y:.1f}" '
        f'fill="{accent}" font-size="{fs}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(badge_text)}</text>'
    )

    # Stat pills: streak · consistency · peak
    stats_items = [
        ("flame", f"{stats['current_streak']}d streak", stats['current_streak'] >= 7),
        ("calendar", f"{stats['consistency_pct']}% active", stats['consistency_pct'] >= 50),
        ("zap", f"peak {stats['peak_day']['count']}" if stats.get('peak_day') else "", False),
    ]
    sx = x + badge_w + 14
    for icon_name, label, highlight in stats_items:
        if not label:
            continue
        fill_color = accent if highlight else muted
        parts.append(_svg_icon(icon_name, sx, icon_y, icon_size, fill_color))
        parts.append(
            f'<text x="{sx + icon_size + 4:.1f}" y="{text_y:.1f}" '
            f'fill="{fill_color}" font-size="{fs}" font-family="{esc(font)}">'
            f'{esc(label)}</text>'
        )
        sx += icon_size + 4 + len(label) * (fs * 0.54) + 14

    # XP progress bar (right-aligned) — computed within current rank bucket
    if stats.get("next_milestone"):
        bar_w = min(120.0, width * 0.18)
        bar_x = x + width - bar_w
        bar_y = y + 2
        bar_h = lh
        floor = int(stats.get("rank_floor", 0))
        span = max(1, int(stats["next_milestone"]) - floor)
        progress = max(0.0, min(1.0, (int(stats["total"]) - floor) / span))
        parts.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
            f'rx="3" fill="{muted}" fill-opacity="0.2"/>'
        )
        parts.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
            f'rx="3" fill="{accent}" fill-opacity="0.7"/>'
        )
        parts.append(
            f'<text x="{bar_x + bar_w / 2:.1f}" y="{bar_y + bar_h - 2:.1f}" '
            f'fill="{text_color}" font-size="{fs - 1}" font-family="{esc(font)}" text-anchor="middle">'
            f'{esc(str(stats["xp_to_next"]))} to {esc(stats["rank_name"] if not stats["xp_to_next"] else _next_rank_name(stats["level"]))}'
            f'</text>'
        )

    return parts


# ---------------------------------------------------------------------------
# Terminal Green — CLI monitor, ASCII block density & shell HUD helpers
# ---------------------------------------------------------------------------

_TERMINAL_GLYPHS = ["·", "░", "▒", "▓", "█"]


def _render_terminal_cell(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
    font: str,
    show_glow: bool = False,
) -> list[str]:
    """Render a contribution cell as an ASCII/block density glyph."""
    lvl = max(0, min(4, level))
    glyph = _TERMINAL_GLYPHS[lvl]
    color = palette[lvl]
    bg_tint = "#091209" if lvl == 0 else "#0c190c"
    glyph_size = size * (1.05 if lvl >= 1 else 0.95)
    cy = y + size * 0.82
    cx = x + size / 2.0
    extra = 'filter="url(#glow)"' if (show_glow and lvl >= 3) else ""
    return [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" fill="{bg_tint}"/>',
        f'<text x="{cx:.1f}" y="{cy:.1f}" fill="{esc(color)}" font-size="{glyph_size:.1f}" '
        f'font-family="{esc(font)}" text-anchor="middle" {extra}>{glyph}</text>',
    ]


def _render_terminal_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
    animate_cursor: bool = True,
) -> list[str]:
    """Render a shell readout footer ($ stats --uptime=... --streak=... [OK])."""
    accent = sanitize_color(theme.get("accent", "#00ff41"))
    muted = sanitize_color(theme.get("text_muted", "#1a5a1a"))
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="2" fill="#071007" stroke="#1a5a1a" stroke-width="1"/>'
    )

    prompt = "$ "
    cmd = f"stats --uptime={stats['consistency_pct']}% --streak={stats['current_streak']}d "
    status = "[OK]"

    px = x + 8.0
    parts.append(
        f'<text x="{px:.1f}" y="{text_y:.1f}" fill="{accent}" font-size="{fs}" '
        f'font-family="{esc(font)}" font-weight="600">{esc(prompt)}</text>'
    )
    cmd_x = px + len(prompt) * (fs * 0.62)
    parts.append(
        f'<text x="{cmd_x:.1f}" y="{text_y:.1f}" fill="#4a9a4a" font-size="{fs}" '
        f'font-family="{esc(font)}">{esc(cmd)}</text>'
    )
    status_x = cmd_x + len(cmd) * (fs * 0.6)
    parts.append(
        f'<text x="{status_x:.1f}" y="{text_y:.1f}" fill="{accent}" font-size="{fs}" '
        f'font-family="{esc(font)}" font-weight="600">{esc(status)}</text>'
    )

    # Blinking block cursor right after [OK]
    cursor_x = status_x + len(status) * (fs * 0.62) + 4
    cursor_y = y + 6.5
    if animate_cursor:
        parts.append(
            f'<rect x="{cursor_x:.1f}" y="{cursor_y:.1f}" width="6" height="11" fill="{accent}">'
            f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;0.45;0.5;0.95;1" '
            f'dur="1.1s" repeatCount="indefinite"/>'
            f'</rect>'
        )
    else:
        parts.append(
            f'<rect x="{cursor_x:.1f}" y="{cursor_y:.1f}" width="6" height="11" fill="{accent}" fill-opacity="0.85"/>'
        )

    # Right-aligned best streak summary
    best_label = f"best={stats['longest_streak']}d · peak={stats['peak_day']['count'] if stats.get('peak_day') else 0}"
    parts.append(
        f'<text x="{x + width - 8:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}" text-anchor="end">'
        f'{esc(best_label)}</text>'
    )

    return parts


# ---------------------------------------------------------------------------
# Cyberpunk — netrunner HUD, glitch brackets & SYS_LOAD meter helpers
# ---------------------------------------------------------------------------

def _longest_streak_dates(days: list[dict[str, Any]]) -> set[str]:
    """Return ISO date strings belonging to the longest consecutive streak."""
    active_dates: list[date] = []
    seen: set[date] = set()
    for d in days:
        if d.get("count", 0) > 0:
            try:
                dt = date.fromisoformat(d["date"])
            except Exception:
                continue
            if dt not in seen:
                seen.add(dt)
                active_dates.append(dt)
    active_dates.sort()
    best: list[date] = []
    cur: list[date] = []
    for dt in active_dates:
        if cur and (dt - cur[-1]).days == 1:
            cur.append(dt)
        else:
            cur = [dt]
        if len(cur) > len(best):
            best = list(cur)
    return {dt.isoformat() for dt in best}


def _cyber_rank(total: int) -> str:
    if total >= 3500:
        return "LEGEND"
    if total >= 1000:
        return "NETRUNNER"
    return "FIXER"


def _render_cyberpunk_brackets(
    x: float, y: float, w: float, h: float, color_a: str = "#00f0ff", color_b: str = "#ff00aa"
) -> list[str]:
    """Draw angled neon corner brackets + subtle glitch line around peak streak week(s)."""
    arm = 6.0
    pad = 2.5
    x0, y0 = x - pad, y - pad
    x1, y1 = x + w + pad, y + h + pad
    return [
        # Top-left bracket
        f'<polyline points="{x0:.1f},{y0 + arm:.1f} {x0:.1f},{y0:.1f} {x0 + arm:.1f},{y0:.1f}" '
        f'fill="none" stroke="{color_a}" stroke-width="1.4"/>',
        # Top-right bracket
        f'<polyline points="{x1 - arm:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x1:.1f},{y0 + arm:.1f}" '
        f'fill="none" stroke="{color_b}" stroke-width="1.4"/>',
        # Bottom-left bracket
        f'<polyline points="{x0:.1f},{y1 - arm:.1f} {x0:.1f},{y1:.1f} {x0 + arm:.1f},{y1:.1f}" '
        f'fill="none" stroke="{color_b}" stroke-width="1.4"/>',
        # Bottom-right bracket
        f'<polyline points="{x1 - arm:.1f},{y1:.1f} {x1:.1f},{y1:.1f} {x1:.1f},{y1 - arm:.1f}" '
        f'fill="none" stroke="{color_a}" stroke-width="1.4"/>',
        # Subtle horizontal glitch offset ticks
        f'<line x1="{x0 + 1:.1f}" y1="{y0 - 2:.1f}" x2="{x0 + min(w, 18):.1f}" y2="{y0 - 2:.1f}" '
        f'stroke="{color_b}" stroke-opacity="0.7" stroke-width="1"/>',
    ]


def _render_cyberpunk_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a Cyberpunk netrunner HUD footer with rank & SYS_LOAD meter."""
    accent = sanitize_color(theme.get("accent", "#ff00aa"))
    cyan = "#00f0ff"
    yellow = "#f0ff00"
    muted = sanitize_color(theme.get("text_muted", "#7a5c9a"))
    rank = _cyber_rank(stats["total"])
    load_pct = float(stats["consistency_pct"])
    fs = max(8.5, min(font_size, 9.5))
    box_h = 24.0
    text_y = y + 15.5
    chamfer = 6.0

    pts = (
        f"{x + chamfer:.1f},{y:.1f} {x + width:.1f},{y:.1f} "
        f"{x + width:.1f},{y + box_h - chamfer:.1f} {x + width - chamfer:.1f},{y + box_h:.1f} "
        f"{x:.1f},{y + box_h:.1f} {x:.1f},{y + chamfer:.1f}"
    )
    parts: list[str] = [
        f'<polygon points="{pts}" fill="#14042e" stroke="{accent}" stroke-width="1.2"/>',
        f'<line x1="{x + chamfer:.1f}" y1="{y:.1f}" x2="{x + min(width * 0.35, 160):.1f}" y2="{y:.1f}" '
        f'stroke="{cyan}" stroke-width="1.5"/>',
    ]

    # Rank label
    parts.append(
        f'<text x="{x + 12:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}">RANK:</text>'
    )
    parts.append(
        f'<text x="{x + 50:.1f}" y="{text_y:.1f}" fill="{cyan}" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="700" letter-spacing="0.8">'
        f'{esc(rank)}</text>'
    )

    # Streak readout
    streak_x = x + 50 + len(rank) * (fs * 0.85) + 18
    parts.append(
        f'<text x="{streak_x:.1f}" y="{text_y:.1f}" fill="{accent}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}">'
        f'STRK {stats["current_streak"]}D // BEST {stats["longest_streak"]}D</text>'
    )

    # Right-aligned SYS_LOAD segmented neon meter
    segments = 10
    filled = max(0, min(segments, round(load_pct / 100.0 * segments)))
    seg_w, seg_gap, seg_h = 6.0, 2.0, 9.0
    meter_w = segments * seg_w + (segments - 1) * seg_gap
    meter_x = x + width - meter_w - 12
    meter_y = y + (box_h - seg_h) / 2
    parts.append(
        f'<text x="{meter_x - 8:.1f}" y="{text_y:.1f}" fill="{yellow}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}" text-anchor="end">'
        f'SYS_LOAD {load_pct:.0f}%</text>'
    )
    for s in range(segments):
        sx = meter_x + s * (seg_w + seg_gap)
        if s < filled:
            seg_color = cyan if s < 4 else (accent if s < 8 else yellow)
            parts.append(
                f'<rect x="{sx:.1f}" y="{meter_y:.1f}" width="{seg_w:.1f}" height="{seg_h:.1f}" '
                f'fill="{seg_color}" transform="skewX(-12)" '
                f'transform-origin="{sx:.1f} {meter_y + seg_h / 2:.1f}"/>'
            )
        else:
            parts.append(
                f'<rect x="{sx:.1f}" y="{meter_y:.1f}" width="{seg_w:.1f}" height="{seg_h:.1f}" '
                f'fill="#2a1040" transform="skewX(-12)" '
                f'transform-origin="{sx:.1f} {meter_y + seg_h / 2:.1f}"/>'
            )

    return parts


# ---------------------------------------------------------------------------
# Neon Glow — glowing circuit board traces & Charge % HUD helpers
# ---------------------------------------------------------------------------

def _render_neon_traces(
    cell_coords: dict[str, tuple[float, float, int]],
    glow_active: bool = True,
) -> list[str]:
    """Connect consecutive active calendar days with glowing PCB trace lines."""
    parts: list[str] = []
    parsed_dates = sorted(
        (date.fromisoformat(iso), iso) for iso in cell_coords.keys()
    )
    date_set = {dt: iso for dt, iso in parsed_dates}
    glow_attr = 'filter="url(#glow)"' if glow_active else ""

    for dt, iso in parsed_dates:
        nxt = dt + timedelta(days=1)
        if nxt not in date_set:
            continue
        x1, y1, lvl1 = cell_coords[iso]
        x2, y2, lvl2 = cell_coords[date_set[nxt]]
        high = max(lvl1, lvl2)
        color = "#76ff03" if high >= 4 else ("#00e5ff" if high >= 2 else "#e040fb")
        opacity = "0.75" if high >= 3 else "0.42"
        width = "1.8" if high >= 3 else "1.2"
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-opacity="{opacity}" stroke-width="{width}" '
            f'stroke-linecap="round" {glow_attr}/>'
        )
    return parts


def _render_neon_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a glowing Charge % bar footer based on active days."""
    cyan = sanitize_color(theme.get("accent", "#00e5ff"))
    lime = "#76ff03"
    muted = sanitize_color(theme.get("text_muted", "#6b6b8a"))
    charge_pct = float(stats["consistency_pct"])
    fs = max(9.0, min(font_size, 10.0))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="4" fill="#0d0d16" stroke="{cyan}" stroke-opacity="0.45" stroke-width="1"/>'
    )

    # Zap icon + Charge %
    parts.append(_svg_icon("zap", x + 8, y + (box_h - 11) / 2, 11, lime))
    charge_label = f"CHARGE {charge_pct:.1f}%"
    parts.append(
        f'<text x="{x + 23:.1f}" y="{text_y:.1f}" fill="{lime}" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(charge_label)}</text>'
    )

    # Active days + best streak summary
    meta_x = x + 23 + len(charge_label) * (fs * 0.62) + 16
    meta_label = f"{stats['active_days']} active · best {stats['longest_streak']}d"
    parts.append(
        f'<text x="{meta_x:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}">'
        f'{esc(meta_label)}</text>'
    )

    # Glowing gradient Charge % bar (right-aligned)
    bar_w = min(150.0, width * 0.28)
    bar_h = 9.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    fill_w = max(0.0, min(bar_w, bar_w * (charge_pct / 100.0)))

    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4.5" fill="#1a1a2e"/>'
    )
    if fill_w > 0:
        parts.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{fill_w:.1f}" height="{bar_h:.1f}" '
            f'rx="4.5" fill="url(#neonChargeGrad)" filter="url(#glow)"/>'
        )

    return parts


# ---------------------------------------------------------------------------
# Forest — growing ecosystem tiles, campfire motif & Woodland HUD helpers
# ---------------------------------------------------------------------------

def _forest_rank(total: int) -> tuple[str, int | None]:
    if total >= 3500:
        return "Ancient Forest", None
    if total >= 1000:
        return "Old Growth", 3500
    return "Woodland", 1000


def _render_forest_cell(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
    radius: float = 3.0,
    is_streak_day: bool = False,
    is_campfire: bool = False,
) -> list[str]:
    """Render an ecosystem cell progressing from soil (0) to lush canopy (4)."""
    parts: list[str] = []
    lvl = max(0, min(4, level))
    cx = x + size / 2.0
    cy = y + size / 2.0
    stroke = 'stroke="#8fbc8f" stroke-opacity="0.55" stroke-width="0.9"' if is_streak_day else ""

    if lvl == 0:
        # Soil tile with subtle earthy specks
        parts.append(rect(x, y, size, size, "#1d1a15", radius))
        parts.append(f'<circle cx="{x + size * 0.3:.1f}" cy="{y + size * 0.65:.1f}" r="0.8" fill="#3a2f24"/>')
        parts.append(f'<circle cx="{x + size * 0.72:.1f}" cy="{y + size * 0.42:.1f}" r="0.7" fill="#3a2f24"/>')
    elif lvl == 1:
        # Sprout emerging from mossy earth
        parts.append(rect(x, y, size, size, palette[1], radius, extra=stroke))
        parts.append(f'<line x1="{cx:.1f}" y1="{y + size * 0.8:.1f}" x2="{cx:.1f}" y2="{y + size * 0.42:.1f}" stroke="#a8d5a8" stroke-width="1"/>')
        parts.append(f'<ellipse cx="{cx - size * 0.16:.1f}" cy="{y + size * 0.44:.1f}" rx="{size * 0.16:.1f}" ry="{size * 0.09:.1f}" fill="#8fbc8f" transform="rotate(-25 {cx - size * 0.16:.1f} {y + size * 0.44:.1f})"/>')
        parts.append(f'<ellipse cx="{cx + size * 0.16:.1f}" cy="{y + size * 0.44:.1f}" rx="{size * 0.16:.1f}" ry="{size * 0.09:.1f}" fill="#a8d5a8" transform="rotate(25 {cx + size * 0.16:.1f} {y + size * 0.44:.1f})"/>')
    elif lvl == 2:
        # Low bush / fern cluster
        parts.append(rect(x, y, size, size, palette[2], radius, extra=stroke))
        parts.append(f'<circle cx="{cx - size * 0.17:.1f}" cy="{y + size * 0.6:.1f}" r="{size * 0.2:.1f}" fill="#5a9a5e"/>')
        parts.append(f'<circle cx="{cx + size * 0.17:.1f}" cy="{y + size * 0.6:.1f}" r="{size * 0.2:.1f}" fill="#5a9a5e"/>')
        parts.append(f'<circle cx="{cx:.1f}" cy="{y + size * 0.45:.1f}" r="{size * 0.24:.1f}" fill="#8fbc8f"/>')
    elif lvl == 3:
        # Evergreen pine tree
        parts.append(rect(x, y, size, size, palette[2], radius, extra=stroke))
        parts.append(f'<rect x="{cx - 0.8:.1f}" y="{y + size * 0.68:.1f}" width="1.6" height="{size * 0.2:.1f}" fill="#5d4037"/>')
        parts.append(f'<polygon points="{cx:.1f},{y + size * 0.18:.1f} {x + size * 0.2:.1f},{y + size * 0.72:.1f} {x + size * 0.8:.1f},{y + size * 0.72:.1f}" fill="#8fbc8f"/>')
        parts.append(f'<polygon points="{cx:.1f},{y + size * 0.18:.1f} {x + size * 0.28:.1f},{y + size * 0.5:.1f} {x + size * 0.72:.1f},{y + size * 0.5:.1f}" fill="#a8d5a8"/>')
    else:
        # Lush full canopy crown
        parts.append(rect(x, y, size, size, palette[3], radius, extra=stroke))
        parts.append(f'<circle cx="{cx - size * 0.18:.1f}" cy="{y + size * 0.54:.1f}" r="{size * 0.24:.1f}" fill="#a8d5a8"/>')
        parts.append(f'<circle cx="{cx + size * 0.18:.1f}" cy="{y + size * 0.54:.1f}" r="{size * 0.24:.1f}" fill="#9ccc9c"/>')
        parts.append(f'<circle cx="{cx:.1f}" cy="{y + size * 0.36:.1f}" r="{size * 0.26:.1f}" fill="#c8e6c9"/>')
        parts.append(f'<circle cx="{cx - size * 0.08:.1f}" cy="{y + size * 0.3:.1f}" r="{size * 0.09:.1f}" fill="#e8f5e9" fill-opacity="0.75"/>')

    if is_campfire:
        # Campfire clearing motif marking the longest streak landmark
        parts.append(
            f'<rect x="{x - 0.6:.1f}" y="{y - 0.6:.1f}" width="{size + 1.2:.1f}" height="{size + 1.2:.1f}" '
            f'rx="{radius + 0.5}" fill="none" stroke="#ffab40" stroke-width="1.2"/>'
        )
        parts.append(f'<line x1="{x + size * 0.2:.1f}" y1="{y + size * 0.82:.1f}" x2="{x + size * 0.8:.1f}" y2="{y + size * 0.66:.1f}" stroke="#6d4c41" stroke-width="1.4" stroke-linecap="round"/>')
        parts.append(f'<line x1="{x + size * 0.8:.1f}" y1="{y + size * 0.82:.1f}" x2="{x + size * 0.2:.1f}" y2="{y + size * 0.66:.1f}" stroke="#5d4037" stroke-width="1.4" stroke-linecap="round"/>')
        parts.append(f'<circle cx="{cx:.1f}" cy="{y + size * 0.56:.1f}" r="{size * 0.24:.1f}" fill="#ff6d00" fill-opacity="0.85"/>')
        parts.append(f'<circle cx="{cx:.1f}" cy="{y + size * 0.52:.1f}" r="{size * 0.14:.1f}" fill="#ffd54f"/>')

    return parts


def _render_forest_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render an ecosystem rank HUD footer (Woodland -> Old Growth -> Ancient Forest)."""
    accent = sanitize_color(theme.get("accent", "#8fbc8f"))
    text_color = sanitize_color(theme.get("text", "#d4e8d4"))
    muted = sanitize_color(theme.get("text_muted", "#5a7a5e"))
    rank_name, next_goal = _forest_rank(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="5" fill="#132216" stroke="#2d4a32" stroke-width="1"/>'
    )

    # Sprout icon + rank badge pill
    badge_w = max(92.0, 26.0 + len(rank_name) * (fs * 0.56))
    parts.append(
        f'<rect x="{x + 4:.1f}" y="{y + 3:.1f}" width="{badge_w:.1f}" height="{box_h - 6:.1f}" '
        f'rx="4" fill="{accent}" fill-opacity="0.18"/>'
    )
    parts.append(_svg_icon("sprout", x + 10, y + (box_h - 11) / 2, 11, accent))
    parts.append(
        f'<text x="{x + 25:.1f}" y="{text_y:.1f}" fill="{accent}" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(rank_name)}</text>'
    )

    # Grove stats
    sx = x + badge_w + 16
    parts.append(_svg_icon("flame", sx, y + (box_h - 11) / 2, 11, "#ffab40"))
    streak_label = f"{stats['longest_streak']}d grove"
    parts.append(
        f'<text x="{sx + 15:.1f}" y="{text_y:.1f}" fill="{text_color}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">{esc(streak_label)}</text>'
    )
    active_x = sx + 15 + len(streak_label) * (fs * 0.54) + 14
    parts.append(
        f'<text x="{active_x:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">'
        f'{stats["active_days"]} days grown</text>'
    )

    # Growth progress bar (right-aligned)
    if next_goal is not None:
        progress = max(0.0, min(1.0, stats["total"] / next_goal))
        bar_w = min(130.0, width * 0.22)
        bar_h = 8.0
        bar_x = x + width - bar_w - 10
        bar_y = y + (box_h - bar_h) / 2
        next_label = f"{next_goal - stats['total']:,} to grow"
        parts.append(
            f'<text x="{bar_x - 8:.1f}" y="{text_y:.1f}" fill="{muted}" '
            f'font-size="{fs - 1:.1f}" font-family="{esc(font)}" text-anchor="end">'
            f'{esc(next_label)}</text>'
        )
        parts.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
            f'rx="4" fill="#1e3020"/>'
        )
        parts.append(
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
            f'rx="4" fill="{accent}"/>'
        )

    return parts


# ---------------------------------------------------------------------------
# Ocean Blue — ocean depth zones, bubbles/waves & Depth HUD helpers
# ---------------------------------------------------------------------------

def _ocean_zone(total: int) -> tuple[str, int | None]:
    if total >= 3000:
        return "Abyss", None
    if total >= 1000:
        return "Twilight", 3000
    return "Sunlight", 1000


def _render_ocean_cell(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
    radius: float = 4.0,
    is_streak_day: bool = False,
) -> list[str]:
    """Render an ocean cell with subtle bubble & wave accents on high streaks."""
    parts: list[str] = []
    lvl = max(0, min(4, level))
    fill = palette[lvl]
    stroke = 'stroke="#7ef9ff" stroke-opacity="0.45" stroke-width="0.8"' if is_streak_day else ""
    parts.append(rect(x, y, size, size, fill, radius, extra=stroke))

    if lvl >= 3 or (is_streak_day and lvl >= 2):
        # Tiny rising bubble ring inside high-activity / streak cells
        bx = x + size * 0.68
        by = y + size * 0.34
        parts.append(
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{max(1.0, size * 0.13):.1f}" '
            f'fill="none" stroke="#e0f7fa" stroke-opacity="0.6" stroke-width="0.7"/>'
        )
        if lvl == 4:
            # Subtle wave crest sheen
            parts.append(
                f'<path d="M {x + size * 0.18:.1f} {y + size * 0.68:.1f} '
                f'Q {x + size * 0.38:.1f} {y + size * 0.52:.1f} {x + size * 0.55:.1f} {y + size * 0.68:.1f} '
                f'T {x + size * 0.84:.1f} {y + size * 0.68:.1f}" '
                f'fill="none" stroke="#0a1628" stroke-opacity="0.35" stroke-width="0.9" stroke-linecap="round"/>'
            )
    return parts


def _render_ocean_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render an ocean depth rank HUD footer (e.g. Depth: 1,420m · Twilight)."""
    accent = sanitize_color(theme.get("accent", "#0ad4d4"))
    light = "#7ef9ff"
    muted = sanitize_color(theme.get("text_muted", "#4a7c8c"))
    zone, next_depth = _ocean_zone(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="6" fill="#0c1f35" stroke="#0e4d64" stroke-width="1"/>'
    )

    # Zone pill
    badge_w = max(72.0, 20.0 + len(zone) * (fs * 0.56))
    parts.append(
        f'<rect x="{x + 4:.1f}" y="{y + 3:.1f}" width="{badge_w:.1f}" height="{box_h - 6:.1f}" '
        f'rx="4" fill="{accent}" fill-opacity="0.2"/>'
    )
    parts.append(
        f'<text x="{x + 4 + badge_w / 2:.1f}" y="{text_y:.1f}" fill="{light}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600" text-anchor="middle">'
        f'{esc(zone)}</text>'
    )

    # Depth rank readout
    depth_x = x + badge_w + 16
    depth_label = f"Depth: {stats['total']:,}m"
    parts.append(
        f'<text x="{depth_x:.1f}" y="{text_y:.1f}" fill="#e0f7fa" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(depth_label)}</text>'
    )

    streak_x = depth_x + len(depth_label) * (fs * 0.56) + 16
    parts.append(
        f'<text x="{streak_x:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">'
        f'{stats["longest_streak"]}d current · {stats["consistency_pct"]}% active</text>'
    )

    # Right-aligned depth gauge bar
    gauge_goal = next_depth or max(stats["total"], 3000)
    progress = max(0.0, min(1.0, stats["total"] / gauge_goal))
    bar_w = min(130.0, width * 0.22)
    bar_h = 8.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="#0d2b3e"/>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="url(#oceanGaugeGrad)"/>'
    )

    return parts


# ---------------------------------------------------------------------------
# Aurora — sky-watch ribbons, high-intensity glow & Solar Storm HUD helpers
# ---------------------------------------------------------------------------

def _aurora_status(total: int) -> tuple[str, int | None]:
    if total >= 3000:
        return "Solar Storm", None
    if total >= 1000:
        return "Shimmer", 3000
    return "Clear Sky", 1000


def _render_aurora_ribbons(
    pad_left: float,
    pad_top: float,
    grid_h: float,
    cell_size: int,
    cell_gap: int,
    high_weeks: list[int],
) -> list[str]:
    """Draw sweeping translucent aurora ribbon curves behind active/intense weeks."""
    if not high_weeks:
        return []
    parts: list[str] = []
    spans: list[tuple[int, int]] = []
    s = e = high_weeks[0]
    for wi in high_weeks[1:]:
        if wi <= e + 2:
            e = wi
        else:
            spans.append((s, e))
            s = e = wi
    spans.append((s, e))

    for s_wi, e_wi in spans:
        x0 = pad_left + s_wi * (cell_size + cell_gap) - 4
        x1 = pad_left + (e_wi + 1) * (cell_size + cell_gap) + 4
        mid = (x0 + x1) / 2.0
        y_top = pad_top - 4
        y_bot = pad_top + grid_h + 4
        parts.append(
            f'<path d="M {x0:.1f} {y_bot:.1f} C {x0 + (x1 - x0) * 0.25:.1f} {y_top:.1f}, '
            f'{mid:.1f} {y_top + 14:.1f}, {x1:.1f} {y_top:.1f} '
            f'L {x1:.1f} {y_bot - 12:.1f} C {mid:.1f} {y_bot + 4:.1f}, '
            f'{x0 + (x1 - x0) * 0.35:.1f} {y_bot - 20:.1f}, {x0:.1f} {y_bot:.1f} Z" '
            f'fill="url(#auroraRibbonGrad)" fill-opacity="0.22" filter="url(#auroraSoft)"/>'
        )
    return parts


def _render_aurora_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a sky-watch HUD footer (Clear Sky -> Shimmer -> Solar Storm)."""
    teal = sanitize_color(theme.get("accent", "#4ecdc4"))
    violet = "#a78bfa"
    muted = sanitize_color(theme.get("text_muted", "#5a6a8a"))
    status, next_goal = _aurora_status(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="6" fill="#0d1424" stroke="#22314f" stroke-width="1"/>'
    )

    # Status pill
    badge_w = max(86.0, 26.0 + len(status) * (fs * 0.56))
    parts.append(
        f'<rect x="{x + 4:.1f}" y="{y + 3:.1f}" width="{badge_w:.1f}" height="{box_h - 6:.1f}" '
        f'rx="4" fill="url(#auroraRibbonGrad)" fill-opacity="0.24"/>'
    )
    parts.append(_svg_icon("wand", x + 10, y + (box_h - 11) / 2, 11, teal))
    parts.append(
        f'<text x="{x + 25:.1f}" y="{text_y:.1f}" fill="#e0e7ff" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(status)}</text>'
    )

    # Sky watch metrics
    sx = x + badge_w + 16
    kp_val = min(9, max(1, round(stats["consistency_pct"] / 11.5)))
    parts.append(
        f'<text x="{sx:.1f}" y="{text_y:.1f}" fill="{violet}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'Kp-{kp_val}</text>'
    )
    meta_x = sx + 38
    parts.append(
        f'<text x="{meta_x:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">'
        f'{stats["longest_streak"]}d aurora watch · {stats["consistency_pct"]}% clear</text>'
    )

    # Right-aligned aurora intensity bar
    goal = next_goal or max(stats["total"], 3000)
    progress = max(0.0, min(1.0, stats["total"] / goal))
    bar_w = min(130.0, width * 0.22)
    bar_h = 8.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="#1a2744"/>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="url(#auroraRibbonGrad)"/>'
    )

    return parts


# ---------------------------------------------------------------------------
# Sunset Gradient — horizon tracker, sun motif & Golden Hour HUD helpers
# ---------------------------------------------------------------------------

def _sunset_tier(total: int) -> tuple[str, int | None]:
    if total >= 3000:
        return "Endless Summer", None
    if total >= 1000:
        return "Golden Hour", 3000
    return "Dawn", 1000


def _render_sunset_sun(cx: float, base_y: float) -> list[str]:
    """Draw a minimal rising sun motif + horizon line above the peak week."""
    r = 5.0
    return [
        # Soft radial halo behind sun
        f'<circle cx="{cx:.1f}" cy="{base_y:.1f}" r="{r + 4.5:.1f}" fill="#f2cc8f" fill-opacity="0.16"/>',
        # Half-sun disc
        f'<path d="M {cx - r:.1f} {base_y:.1f} A {r:.1f} {r:.1f} 0 0 1 {cx + r:.1f} {base_y:.1f} Z" '
        f'fill="#f2cc8f"/>',
        # Minimal rays
        f'<line x1="{cx:.1f}" y1="{base_y - r - 1.5:.1f}" x2="{cx:.1f}" y2="{base_y - r - 3.5:.1f}" stroke="#f2cc8f" stroke-width="1" stroke-linecap="round"/>',
        f'<line x1="{cx - r - 1.2:.1f}" y1="{base_y - r * 0.7:.1f}" x2="{cx - r - 2.8:.1f}" y2="{base_y - r * 0.95:.1f}" stroke="#e07a5f" stroke-width="0.9" stroke-linecap="round"/>',
        f'<line x1="{cx + r + 1.2:.1f}" y1="{base_y - r * 0.7:.1f}" x2="{cx + r + 2.8:.1f}" y2="{base_y - r * 0.95:.1f}" stroke="#e07a5f" stroke-width="0.9" stroke-linecap="round"/>',
        # Horizon line
        f'<line x1="{cx - 10:.1f}" y1="{base_y:.1f}" x2="{cx + 10:.1f}" y2="{base_y:.1f}" stroke="#e07a5f" stroke-width="1" stroke-linecap="round"/>',
    ]


def _render_sunset_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a horizon tier HUD footer (Dawn -> Golden Hour -> Endless Summer)."""
    gold = "#f2cc8f"
    coral = sanitize_color(theme.get("accent", "#e07a5f"))
    muted = sanitize_color(theme.get("text_muted", "#a67c6d"))
    tier, next_goal = _sunset_tier(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="6" fill="#231111" stroke="#4a2420" stroke-width="1"/>'
    )

    # Minimal sun glyph inside tier badge pill
    badge_w = max(84.0, 26.0 + len(tier) * (fs * 0.56))
    parts.append(
        f'<rect x="{x + 4:.1f}" y="{y + 3:.1f}" width="{badge_w:.1f}" height="{box_h - 6:.1f}" '
        f'rx="4" fill="url(#sunsetBarGrad)" fill-opacity="0.24"/>'
    )
    parts.append(
        f'<path d="M {x + 10:.1f} {y + 15:.1f} A 4.5 4.5 0 0 1 {x + 19:.1f} {y + 15:.1f} Z" fill="{gold}"/>'
        f'<line x1="{x + 9:.1f}" y1="{y + 15:.1f}" x2="{x + 20:.1f}" y2="{y + 15:.1f}" stroke="{coral}" stroke-width="1"/>'
    )
    parts.append(
        f'<text x="{x + 25:.1f}" y="{text_y:.1f}" fill="{gold}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(tier)}</text>'
    )

    # Warm streak summary
    sx = x + badge_w + 16
    parts.append(
        f'<text x="{sx:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">'
        f'{stats["longest_streak"]}d horizon streak · {stats["consistency_pct"]}% bright</text>'
    )

    # Right-aligned warm horizon progress bar
    goal = next_goal or max(stats["total"], 3000)
    progress = max(0.0, min(1.0, stats["total"] / goal))
    bar_w = min(130.0, width * 0.22)
    bar_h = 8.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="#3a2020"/>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="url(#sunsetBarGrad)"/>'
    )

    return parts


# ---------------------------------------------------------------------------
# Glassmorphism — collectible card sheen, frosted highlights & rarity HUD
# ---------------------------------------------------------------------------

def _glass_rarity(total: int) -> tuple[str, int | None, str]:
    if total >= 3000:
        return "Iridescent", None, "#c084fc"
    if total >= 1000:
        return "Prism", 3000, "#818cf8"
    return "Frost", 1000, "#bae6fd"


def _render_glass_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a collectible card rarity HUD footer (Frost -> Prism -> Iridescent)."""
    muted = sanitize_color(theme.get("text_muted", "#94a3b8"))
    rarity, next_goal, rarity_color = _glass_rarity(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="7" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.14)" stroke-width="1"/>'
    )

    # Rarity pill with gem icon
    badge_w = max(78.0, 26.0 + len(rarity) * (fs * 0.56))
    parts.append(
        f'<rect x="{x + 4:.1f}" y="{y + 3:.1f}" width="{badge_w:.1f}" height="{box_h - 6:.1f}" '
        f'rx="5" fill="{rarity_color}" fill-opacity="0.18" stroke="{rarity_color}" stroke-opacity="0.45" stroke-width="0.8"/>'
    )
    parts.append(_svg_icon("gem", x + 10, y + (box_h - 11) / 2, 11, rarity_color))
    parts.append(
        f'<text x="{x + 25:.1f}" y="{text_y:.1f}" fill="#f1f5f9" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(rarity)}</text>'
    )

    # Card edition number & stats
    sx = x + badge_w + 16
    edition = f"CARD #{stats['total']:04d}"
    parts.append(
        f'<text x="{sx:.1f}" y="{text_y:.1f}" fill="{rarity_color}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(edition)}</text>'
    )
    meta_x = sx + len(edition) * (fs * 0.58) + 16
    parts.append(
        f'<text x="{meta_x:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">'
        f'{stats["longest_streak"]}d streak · {stats["consistency_pct"]}% active</text>'
    )

    # Right-aligned frosted rarity bar
    goal = next_goal or max(stats["total"], 3000)
    progress = max(0.0, min(1.0, stats["total"] / goal))
    bar_w = min(130.0, width * 0.22)
    bar_h = 8.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="rgba(255,255,255,0.08)"/>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="url(#glassSheenBorder)"/>'
    )

    return parts


# ---------------------------------------------------------------------------
# Material — tactile raised tiles (elevation shadows) & stat chips HUD
# ---------------------------------------------------------------------------

def _render_material_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render compact elevated Material-style chips for Total, Streak, and Peak."""
    accent = sanitize_color(theme.get("accent", "#66bb6a"))
    text_color = sanitize_color(theme.get("text", "#e0e0e0"))
    muted = sanitize_color(theme.get("text_muted", "#9e9e9e"))
    fs = max(9.0, min(font_size, 10.0))
    chip_h = 20.0
    cy = y + 2.0
    text_y = cy + 13.5
    parts: list[str] = []

    peak_count = stats["peak_day"]["count"] if stats.get("peak_day") else 0
    chips = [
        ("code", f"Total {stats['total']:,}", accent),
        ("flame", f"Streak {stats['longest_streak']}d", "#ffb74d"),
        ("zap", f"Peak {peak_count}", "#81c784"),
    ]

    cx = x
    for icon_name, label, icon_color in chips:
        chip_w = max(72.0, 26.0 + len(label) * (fs * 0.56))
        parts.append(
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{chip_w:.1f}" height="{chip_h:.1f}" '
            f'rx="10" fill="#232323" stroke="#333333" stroke-width="0.8" filter="url(#matElev2)"/>'
        )
        parts.append(_svg_icon(icon_name, cx + 8, cy + (chip_h - 10) / 2, 10, icon_color))
        parts.append(
            f'<text x="{cx + 22:.1f}" y="{text_y:.1f}" fill="{text_color}" '
            f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="500">'
            f'{esc(label)}</text>'
        )
        cx += chip_w + 8

    # Right-aligned active days readout
    parts.append(
        f'<text x="{x + width:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" text-anchor="end">'
        f'{stats["consistency_pct"]}% active</text>'
    )

    return parts


# ---------------------------------------------------------------------------
# High Contrast — accessible geometric shapes & arcade scoreboard HUD
# ---------------------------------------------------------------------------

def _render_hc_cell(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
) -> list[str]:
    """Render an accessible cell with distinct shape markers (dot, slash, plus, solid)."""
    parts: list[str] = []
    lvl = max(0, min(4, level))
    fill = palette[lvl]
    cx = x + size / 2.0
    cy = y + size / 2.0

    if lvl == 0:
        parts.append(rect(x, y, size, size, fill, 0, extra='stroke="#444444" stroke-width="0.6"'))
    elif lvl == 1:
        parts.append(rect(x, y, size, size, fill, 0, extra='stroke="#00aa00" stroke-width="0.6"'))
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(1.4, size * 0.18):.1f}" fill="#ffffff"/>')
    elif lvl == 2:
        parts.append(rect(x, y, size, size, fill, 0, extra='stroke="#00ff00" stroke-width="0.6"'))
        pad = size * 0.22
        parts.append(
            f'<line x1="{x + pad:.1f}" y1="{y + size - pad:.1f}" '
            f'x2="{x + size - pad:.1f}" y2="{y + pad:.1f}" '
            f'stroke="#ffffff" stroke-width="1.6" stroke-linecap="square"/>'
        )
    elif lvl == 3:
        parts.append(rect(x, y, size, size, fill, 0, extra='stroke="#ffffff" stroke-width="0.7"'))
        pad = size * 0.2
        parts.append(
            f'<line x1="{cx:.1f}" y1="{y + pad:.1f}" x2="{cx:.1f}" y2="{y + size - pad:.1f}" '
            f'stroke="#000000" stroke-width="1.8" stroke-linecap="square"/>'
        )
        parts.append(
            f'<line x1="{x + pad:.1f}" y1="{cy:.1f}" x2="{x + size - pad:.1f}" y2="{cy:.1f}" '
            f'stroke="#000000" stroke-width="1.8" stroke-linecap="square"/>'
        )
    else:
        parts.append(rect(x, y, size, size, "#ffffff", 0, extra='stroke="#00ff00" stroke-width="1.1"'))

    return parts


def _render_hc_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a crisp arcade-style SCORE and HIGH scoreboard footer."""
    accent = sanitize_color(theme.get("accent", "#00ff00"))
    text_color = sanitize_color(theme.get("text", "#ffffff"))
    muted = sanitize_color(theme.get("text_muted", "#cccccc"))
    fs = max(10.0, min(font_size, 11.5))
    box_h = 24.0
    text_y = y + 16.0
    peak_count = stats["peak_day"]["count"] if stats.get("peak_day") else 0

    parts: list[str] = [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'fill="#000000" stroke="{text_color}" stroke-width="1.4"/>',
    ]

    score_text = f"SCORE {stats['total']:06d}"
    high_text = f"HIGH {peak_count:03d}"
    best_text = f"BEST {stats['longest_streak']}D"

    parts.append(
        f'<text x="{x + 10:.1f}" y="{text_y:.1f}" fill="{accent}" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="700" letter-spacing="0.8">'
        f'{esc(score_text)}</text>'
    )
    high_x = x + 10 + len(score_text) * (fs * 0.66) + 18
    parts.append(
        f'<text x="{high_x:.1f}" y="{text_y:.1f}" fill="{text_color}" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="700" letter-spacing="0.8">'
        f'{esc(high_text)}</text>'
    )
    best_x = high_x + len(high_text) * (fs * 0.66) + 18
    parts.append(
        f'<text x="{best_x:.1f}" y="{text_y:.1f}" fill="{accent}" '
        f'font-size="{fs:.1f}" font-family="{esc(font)}" font-weight="700">'
        f'{esc(best_text)}</text>'
    )
    parts.append(
        f'<text x="{x + width - 10:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}" font-weight="700" text-anchor="end">'
        f'ACTIVE {stats["consistency_pct"]}%</text>'
    )
    return parts


# ---------------------------------------------------------------------------
# Custom Gradient — mastery tracker with primary-driven bar & I-V tier pips
# ---------------------------------------------------------------------------

_MASTERY_TIERS = [
    (0,    "I",   250),
    (250,  "II",  750),
    (750,  "III", 1500),
    (1500, "IV",  3000),
    (3000, "V",   None),
]


def _custom_tier(total: int) -> tuple[int, str, int | None, int]:
    """Return (tier_index 0..4, roman, next_goal, tier_floor)."""
    chosen = _MASTERY_TIERS[0]
    idx = 0
    for i, entry in enumerate(_MASTERY_TIERS):
        if total >= entry[0]:
            chosen = entry
            idx = i
    return idx, chosen[1], chosen[2], chosen[0]


def _render_custom_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a mastery tracker footer using the user's chosen primary color."""
    primary = sanitize_color(theme.get("accent", "#39d353"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    tier_idx, roman, next_goal, tier_floor = _custom_tier(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="6" fill="{primary}" fill-opacity="0.06" stroke="{primary}" stroke-opacity="0.35" stroke-width="1"/>'
    )

    # Trophy icon + Mastery label
    parts.append(_svg_icon("trophy", x + 8, y + (box_h - 11) / 2, 11, primary))
    label = f"MASTERY {roman}"
    parts.append(
        f'<text x="{x + 24:.1f}" y="{text_y:.1f}" fill="{primary}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="700">'
        f'{esc(label)}</text>'
    )

    # Tier pips I - V
    pip_x = x + 24 + len(label) * (fs * 0.62) + 14
    pip_w, pip_h, pip_gap = 18.0, 14.0, 4.0
    pip_y = y + (box_h - pip_h) / 2
    for i, (_, pip_roman, _) in enumerate(_MASTERY_TIERS):
        px = pip_x + i * (pip_w + pip_gap)
        earned = i <= tier_idx
        if earned:
            parts.append(
                f'<rect x="{px:.1f}" y="{pip_y:.1f}" width="{pip_w:.1f}" height="{pip_h:.1f}" '
                f'rx="3" fill="{primary}" fill-opacity="0.22" stroke="{primary}" stroke-width="0.9"/>'
            )
            pip_text_color = text_color
        else:
            parts.append(
                f'<rect x="{px:.1f}" y="{pip_y:.1f}" width="{pip_w:.1f}" height="{pip_h:.1f}" '
                f'rx="3" fill="none" stroke="{muted}" stroke-opacity="0.35" stroke-width="0.8"/>'
            )
            pip_text_color = muted
        parts.append(
            f'<text x="{px + pip_w / 2:.1f}" y="{pip_y + 10.5:.1f}" fill="{pip_text_color}" '
            f'font-size="8" font-family="{esc(font)}" font-weight="600" text-anchor="middle">'
            f'{pip_roman}</text>'
        )

    # Right-aligned Mastery progress bar driven by user's primary color
    if next_goal is not None:
        span = max(1, next_goal - tier_floor)
        progress = max(0.0, min(1.0, (stats["total"] - tier_floor) / span))
        status_label = f"{next_goal - stats['total']:,} to {_MASTERY_TIERS[tier_idx + 1][1]}"
    else:
        progress = 1.0
        status_label = "MAXED"

    bar_w = min(130.0, width * 0.22)
    bar_h = 8.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    parts.append(
        f'<text x="{bar_x - 8:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 1:.1f}" font-family="{esc(font)}" text-anchor="end">'
        f'{esc(status_label)}</text>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="{muted}" fill-opacity="0.22"/>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="url(#customMasteryGrad)"/>'
    )

    return parts


# ---------------------------------------------------------------------------
# Pastel — cozy habit journal stamps, washi-tape borders & milestone HUD
# ---------------------------------------------------------------------------

def _render_pastel_cell(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
    radius: float = 6.0,
    is_streak_day: bool = False,
) -> list[str]:
    """Render a soft journal cell with dot/sparkle stamps and washi-tape border."""
    parts: list[str] = []
    lvl = max(0, min(4, level))
    fill = palette[lvl]
    cx = x + size / 2.0
    cy = y + size / 2.0
    # Soft dashed washi-tape style border on longest-streak days
    border = (
        'stroke="#c99aa8" stroke-width="1.1" stroke-dasharray="2.2,1.4"'
        if is_streak_day
        else 'stroke="#e8d5c4" stroke-width="0.4"'
    )
    parts.append(rect(x, y, size, size, fill, radius, extra=border))

    if lvl == 2:
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(1.1, size * 0.14):.1f}" '
            f'fill="#fef7f0" fill-opacity="0.75"/>'
        )
    elif lvl == 3:
        # Four-point sparkle stamp
        r = size * 0.25
        ri = size * 0.08
        parts.append(
            f'<path d="M {cx:.1f} {cy - r:.1f} L {cx + ri:.1f} {cy - ri:.1f} '
            f'L {cx + r:.1f} {cy:.1f} L {cx + ri:.1f} {cy + ri:.1f} '
            f'L {cx:.1f} {cy + r:.1f} L {cx - ri:.1f} {cy + ri:.1f} '
            f'L {cx - r:.1f} {cy:.1f} L {cx - ri:.1f} {cy - ri:.1f} Z" '
            f'fill="#fef7f0" fill-opacity="0.88"/>'
        )
    elif lvl == 4:
        # Bigger sparkle + tiny accent dot stamp
        r = size * 0.30
        ri = size * 0.09
        parts.append(
            f'<path d="M {cx:.1f} {cy - r:.1f} L {cx + ri:.1f} {cy - ri:.1f} '
            f'L {cx + r:.1f} {cy:.1f} L {cx + ri:.1f} {cy + ri:.1f} '
            f'L {cx:.1f} {cy + r:.1f} L {cx - ri:.1f} {cy + ri:.1f} '
            f'L {cx - r:.1f} {cy:.1f} L {cx - ri:.1f} {cy - ri:.1f} Z" '
            f'fill="#fffaf5"/>'
        )
        parts.append(
            f'<circle cx="{x + size * 0.76:.1f}" cy="{y + size * 0.26:.1f}" r="0.9" fill="#fef7f0"/>'
        )
    return parts


def _render_pastel_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render cozy milestone badges in the footer (Cozy Streak, Consistent Week)."""
    text_color = sanitize_color(theme.get("text", "#5c4a3d"))
    muted = sanitize_color(theme.get("text_muted", "#a89080"))
    fs = max(9.0, min(font_size, 10.0))
    box_h = 24.0
    cy = y + 3.0
    pill_h = 18.0
    text_y = y + 15.5
    parts: list[str] = [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="8" fill="#f7ede3" stroke="#e8d5c4" stroke-width="1"/>'
    ]

    badges: list[tuple[str, str, str]] = []
    if stats["longest_streak"] >= 7:
        badges.append(("Cozy Streak", "#f3dce2", "#9e6b78"))
    else:
        badges.append(("First Pages", "#efe4d8", "#8f7560"))

    if stats["consistency_pct"] >= 50:
        badges.append(("Consistent Week", "#dcebe6", "#4f7c6f"))
    else:
        badges.append(("Gentle Pace", "#e7e4f0", "#6f698a"))

    if stats.get("peak_day") and stats["peak_day"]["count"] >= 10:
        badges.append(("Star Day", "#f8ebd2", "#9a7b45"))

    bx = x + 6.0
    for label, bg_fill, fg_fill in badges:
        bw = max(72.0, 22.0 + len(label) * (fs * 0.54))
        parts.append(
            f'<rect x="{bx:.1f}" y="{cy:.1f}" width="{bw:.1f}" height="{pill_h:.1f}" '
            f'rx="9" fill="{bg_fill}" stroke="#e8d5c4" stroke-width="0.7"/>'
        )
        parts.append(f'<circle cx="{bx + 9:.1f}" cy="{cy + pill_h / 2:.1f}" r="2.6" fill="{fg_fill}"/>')
        parts.append(
            f'<text x="{bx + 16:.1f}" y="{text_y - 0.3:.1f}" fill="{text_color}" '
            f'font-size="{fs - 0.8:.1f}" font-family="{esc(font)}" font-weight="600">'
            f'{esc(label)}</text>'
        )
        bx += bw + 6.0

    # Right-aligned gentle progress readout
    parts.append(
        f'<text x="{x + width - 10:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.8:.1f}" font-family="{esc(font)}" text-anchor="end">'
        f'{stats["longest_streak"]}d best · {stats["consistency_pct"]}% logged</text>'
    )
    return parts


# ---------------------------------------------------------------------------
# Winter — icy snowfall tracker, snowflake crystals & Flurry->Blizzard HUD
# ---------------------------------------------------------------------------

def _winter_rank(total: int) -> tuple[str, int | None]:
    if total >= 3000:
        return "Blizzard", None
    if total >= 1000:
        return "Frost", 3000
    return "Flurry", 1000


def _render_winter_cell(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
    radius: float = 4.0,
    is_streak_day: bool = False,
) -> list[str]:
    """Render an icy winter tile with snowflake crystals on level-4 days."""
    parts: list[str] = []
    lvl = max(0, min(4, level))
    fill = palette[lvl]
    cx = x + size / 2.0
    cy = y + size / 2.0
    extra = 'stroke="#e0f2fe" stroke-opacity="0.72" stroke-width="0.9"' if is_streak_day else ""
    parts.append(rect(x, y, size, size, fill, radius, extra=extra))

    if lvl == 3:
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{max(0.9, size * 0.11):.1f}" '
            f'fill="#f0f9ff" fill-opacity="0.7"/>'
        )
    elif lvl == 4:
        # Delicate 6-axis crystal snowflake inside peak white tile
        r = size * 0.30
        d = r * 0.72
        parts.append(
            f'<g stroke="#3878a8" stroke-width="0.9" stroke-linecap="round">'
            f'<line x1="{cx:.1f}" y1="{cy - r:.1f}" x2="{cx:.1f}" y2="{cy + r:.1f}"/>'
            f'<line x1="{cx - r:.1f}" y1="{cy:.1f}" x2="{cx + r:.1f}" y2="{cy:.1f}"/>'
            f'<line x1="{cx - d:.1f}" y1="{cy - d:.1f}" x2="{cx + d:.1f}" y2="{cy + d:.1f}"/>'
            f'<line x1="{cx + d:.1f}" y1="{cy - d:.1f}" x2="{cx - d:.1f}" y2="{cy + d:.1f}"/>'
            f'</g>'
        )
    return parts


def _render_winter_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render a Winter snowfall HUD footer (Flurry -> Frost -> Blizzard)."""
    ice = sanitize_color(theme.get("accent", "#7dd3fc"))
    snow = "#f0f9ff"
    muted = sanitize_color(theme.get("text_muted", "#64748b"))
    rank, next_goal = _winter_rank(stats["total"])
    fs = max(9.0, min(font_size, 10.5))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = [
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'rx="6" fill="#0f1b2b" stroke="#1e3a5f" stroke-width="1"/>'
    ]

    # Rank pill with mini crystal snowflake glyph
    badge_w = max(76.0, 26.0 + len(rank) * (fs * 0.56))
    parts.append(
        f'<rect x="{x + 4:.1f}" y="{y + 3:.1f}" width="{badge_w:.1f}" height="{box_h - 6:.1f}" '
        f'rx="4" fill="{ice}" fill-opacity="0.18"/>'
    )
    scx, scy = x + 14.0, y + box_h / 2.0
    parts.append(
        f'<g stroke="{ice}" stroke-width="1.1" stroke-linecap="round">'
        f'<line x1="{scx:.1f}" y1="{scy - 4.5:.1f}" x2="{scx:.1f}" y2="{scy + 4.5:.1f}"/>'
        f'<line x1="{scx - 4.5:.1f}" y1="{scy:.1f}" x2="{scx + 4.5:.1f}" y2="{scy:.1f}"/>'
        f'<line x1="{scx - 3.2:.1f}" y1="{scy - 3.2:.1f}" x2="{scx + 3.2:.1f}" y2="{scy + 3.2:.1f}"/>'
        f'<line x1="{scx + 3.2:.1f}" y1="{scy - 3.2:.1f}" x2="{scx - 3.2:.1f}" y2="{scy + 3.2:.1f}"/>'
        f'</g>'
    )
    parts.append(
        f'<text x="{x + 24:.1f}" y="{text_y:.1f}" fill="{snow}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}" font-weight="600">'
        f'{esc(rank)}</text>'
    )

    # Stats summary
    sx = x + badge_w + 16
    parts.append(
        f'<text x="{sx:.1f}" y="{text_y:.1f}" fill="{muted}" '
        f'font-size="{fs - 0.5:.1f}" font-family="{esc(font)}">'
        f'{stats["longest_streak"]}d freeze · {stats["consistency_pct"]}% chill</text>'
    )

    # Right-aligned icy consistency / chill meter
    goal = next_goal or max(stats["total"], 3000)
    progress = max(0.0, min(1.0, stats["consistency_pct"] / 100.0)) if next_goal is None else max(0.0, min(1.0, stats["total"] / goal))
    bar_w = min(130.0, width * 0.22)
    bar_h = 8.0
    bar_x = x + width - bar_w - 10
    bar_y = y + (box_h - bar_h) / 2
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="#132032"/>'
    )
    parts.append(
        f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w * progress:.1f}" height="{bar_h:.1f}" '
        f'rx="4" fill="url(#winterIceGrad)"/>'
    )
    return parts


def _next_rank_name(current_level: int) -> str:
    if current_level < len(_RANKS):
        return _RANKS[current_level][1]
    return _RANKS[-1][1]


# ---------------------------------------------------------------------------
# Retro Pixel — 8-bit RPG tile & HUD helpers
# ---------------------------------------------------------------------------

def _render_rpg_tile(
    x: float,
    y: float,
    size: float,
    level: int,
    palette: list[str],
    is_peak: bool = False,
) -> list[str]:
    """Render a single chunky 8-bit RPG dungeon/coin/chest tile."""
    parts: list[str] = []
    p = max(1.0, size / 8.0)  # 1 virtual pixel on an 8x8 tile grid

    def px(gx: float, gy: float, gw: float, gh: float, color: str) -> str:
        return (
            f'<rect x="{x + gx * p:.2f}" y="{y + gy * p:.2f}" '
            f'width="{gw * p:.2f}" height="{gh * p:.2f}" fill="{esc(color)}"/>'
        )

    base = palette[max(0, min(4, level))]

    if level == 0:
        # Dungeon stone floor tile with beveled edges & mortar notch
        parts.append(px(0, 0, 8, 8, base))
        parts.append(px(0, 0, 8, 1, "#3a3d58"))  # top highlight
        parts.append(px(0, 0, 1, 8, "#353852"))  # left highlight
        parts.append(px(0, 7, 8, 1, "#181a29"))  # bottom shadow
        parts.append(px(7, 0, 1, 8, "#1c1e2e"))  # right shadow
        parts.append(px(3, 3, 2, 1, "#232538"))  # subtle brick notch
        parts.append(px(5, 5, 1, 1, "#232538"))
    elif level == 1:
        # Mossy/indigo dungeon tile with small silver coin dot
        parts.append(px(0, 0, 8, 8, base))
        parts.append(px(0, 0, 8, 1, "#52557a"))
        parts.append(px(0, 7, 8, 1, "#26283f"))
        parts.append(px(3, 3, 2, 2, "#8c9eff"))
        parts.append(px(3, 3, 1, 1, "#c5cae9"))
    elif level == 2:
        # Active dungeon floor + golden coin tile
        parts.append(px(0, 0, 8, 8, base))
        parts.append(px(0, 0, 8, 1, "#7986cb"))
        parts.append(px(0, 7, 8, 1, "#3949ab"))
        parts.append(px(2, 2, 4, 4, "#fbc02d"))  # coin body
        parts.append(px(3, 1, 2, 6, "#fbc02d"))
        parts.append(px(1, 3, 6, 2, "#fbc02d"))
        parts.append(px(2, 2, 2, 2, "#fff59d"))  # coin shine
        parts.append(px(3, 3, 2, 2, "#f57f17"))  # center stamp
    elif level == 3:
        # Rare gem / chest floor tile
        parts.append(px(0, 0, 8, 8, base))
        parts.append(px(0, 0, 8, 1, "#90caf9"))
        parts.append(px(0, 7, 8, 1, "#1e88e5"))
        # Mini treasure chest
        parts.append(px(1, 2, 6, 5, "#6d4c41"))  # wood body
        parts.append(px(1, 2, 6, 2, "#8d6e63"))  # lid
        parts.append(px(1, 4, 6, 1, "#ffeb3b"))  # gold band
        parts.append(px(3, 3, 2, 2, "#fff59d"))  # latch
    else:
        # Level 4 — epic golden loot chest tile
        parts.append(px(0, 0, 8, 8, "#4e342e"))
        parts.append(px(0, 0, 8, 1, "#ffeb3b"))  # gold frame
        parts.append(px(0, 7, 8, 1, "#f57f17"))
        parts.append(px(0, 0, 1, 8, "#ffca28"))
        parts.append(px(7, 0, 1, 8, "#f57f17"))
        parts.append(px(1, 1, 6, 2, "#a1887f"))  # open chest lid
        parts.append(px(1, 3, 6, 1, "#fff59d"))  # gleaming rim
        parts.append(px(1, 4, 6, 3, base))       # gold interior glow
        parts.append(px(3, 3, 2, 2, "#ff1744"))  # ruby clasp

    if is_peak:
        # Boss tile highlight border + 8-bit pixel crown
        parts.append(
            f'<rect x="{x - 0.5:.2f}" y="{y - 0.5:.2f}" '
            f'width="{size + 1:.2f}" height="{size + 1:.2f}" '
            f'fill="none" stroke="#ffeb3b" stroke-width="1"/>'
        )
        parts.append(px(1, 5, 6, 2, "#ffca28"))  # crown base
        parts.append(px(1, 2, 1, 3, "#ffeb3b"))  # left spike
        parts.append(px(3, 1, 2, 4, "#ffeb3b"))  # center spike
        parts.append(px(6, 2, 1, 3, "#ffeb3b"))  # right spike
        parts.append(px(3, 2, 1, 1, "#fff9c4"))  # crown glint
        parts.append(px(3, 5, 2, 1, "#ff1744"))  # ruby gem
        parts.append(px(1, 6, 6, 1, "#f57f17"))  # base shade

    return parts


def _render_rpg_hud(
    stats: dict[str, Any],
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
    font_size: float,
) -> list[str]:
    """Render an 8-bit RPG HUD footer with LVL, XP, BEST streak & segmented bar."""
    accent = sanitize_color(theme.get("accent", "#ffeb3b"))
    text_color = sanitize_color(theme.get("text", "#e8e6f0"))
    muted = sanitize_color(theme.get("text_muted", "#8b8ba7"))
    fs = max(7.0, min(font_size, 8.0))
    box_h = 24.0
    text_y = y + 15.5
    parts: list[str] = []

    # Outer RPG dialog box with double pixel border
    parts.append(
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{box_h:.1f}" '
        f'fill="#121426" stroke="#5c6bc0" stroke-width="1.5"/>'
    )
    parts.append(
        f'<rect x="{x + 2:.1f}" y="{y + 2:.1f}" width="{width - 4:.1f}" height="{box_h - 4:.1f}" '
        f'fill="none" stroke="#2d2f45" stroke-width="1"/>'
    )

    # Pixel heart/gem icon before LVL
    ix, iy = x + 8, y + 8
    parts.append(
        f'<g transform="translate({ix:.1f},{iy:.1f})">'
        f'<rect x="1" y="0" width="2" height="2" fill="{accent}"/>'
        f'<rect x="4" y="0" width="2" height="2" fill="{accent}"/>'
        f'<rect x="0" y="1" width="7" height="3" fill="{accent}"/>'
        f'<rect x="1" y="4" width="5" height="2" fill="#f57f17"/>'
        f'<rect x="2" y="6" width="3" height="1" fill="#f57f17"/>'
        f'<rect x="1" y="1" width="1" height="1" fill="#fff9c4"/>'
        f'</g>'
    )

    # LVL · XP · BEST
    lvl_text = f"LVL {stats['level']}"
    xp_text = f"XP {stats['total']:,}"
    best_text = f"BEST {stats['longest_streak']}D"

    parts.append(
        f'<text x="{x + 20:.1f}" y="{text_y:.1f}" fill="{accent}" '
        f'font-size="{fs}" font-family="{esc(font)}">{esc(lvl_text)}</text>'
    )
    xp_x = x + 20 + len(lvl_text) * (fs * 1.05) + 14
    parts.append(
        f'<text x="{xp_x:.1f}" y="{text_y:.1f}" fill="#42a5f5" '
        f'font-size="{fs}" font-family="{esc(font)}">{esc(xp_text)}</text>'
    )
    best_x = xp_x + len(xp_text) * (fs * 1.05) + 14
    parts.append(
        f'<text x="{best_x:.1f}" y="{text_y:.1f}" fill="{text_color}" '
        f'font-size="{fs}" font-family="{esc(font)}">{esc(best_text)}</text>'
    )

    # Segmented 8-bit XP progress bar (right-aligned)
    if stats.get("next_milestone"):
        floor = int(stats.get("rank_floor", 0))
        span = max(1, int(stats["next_milestone"]) - floor)
        progress = max(0.0, min(1.0, (int(stats["total"]) - floor) / span))
        segments = 10
        filled = round(progress * segments)
        seg_w, seg_gap, seg_h = 6.0, 2.0, 9.0
        bar_w = segments * seg_w + (segments - 1) * seg_gap
        bar_x = x + width - bar_w - 8
        bar_y = y + (box_h - seg_h) / 2
        next_label = f"{stats['xp_to_next']:,} XP"
        parts.append(
            f'<text x="{bar_x - 8:.1f}" y="{text_y:.1f}" fill="{muted}" '
            f'font-size="{fs - 1:.1f}" font-family="{esc(font)}" text-anchor="end">'
            f'{esc(next_label)}</text>'
        )
        for s in range(segments):
            sx = bar_x + s * (seg_w + seg_gap)
            seg_fill = accent if s < filled else "#2d2f45"
            parts.append(
                f'<rect x="{sx:.1f}" y="{bar_y:.1f}" width="{seg_w:.1f}" height="{seg_h:.1f}" '
                f'fill="{seg_fill}"/>'
            )
            if s < filled:
                parts.append(
                    f'<rect x="{sx:.1f}" y="{bar_y:.1f}" width="{seg_w:.1f}" height="2" '
                    f'fill="#fff9c4" fill-opacity="0.55"/>'
                )

    return parts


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

    weeks: list[list[dict[str, Any] | None]] = []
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

def _render_card_header(
    username: str,
    tagline: str,
    avatar_url: str,
    x: float,
    y: float,
    width: float,
    theme: dict[str, Any],
    font: str,
) -> list[str]:
    """Render an optional SVG card header with circular avatar/monogram, @username & tagline."""
    accent = sanitize_color(theme.get("accent", "#39d353"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    border = sanitize_color(theme.get("border", "#30363d"))
    parts: list[str] = []

    r = 13.0
    cx, cy = x + r, y + r + 2
    if avatar_url and avatar_url.startswith(("https://", "http://")):
        parts.append(
            f'<clipPath id="headerAvatarClip"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}"/></clipPath>'
            f'<image href="{esc(avatar_url)}" x="{cx - r:.1f}" y="{cy - r:.1f}" '
            f'width="{r * 2:.1f}" height="{r * 2:.1f}" clip-path="url(#headerAvatarClip)" preserveAspectRatio="xMidYMid slice"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{esc(accent)}" stroke-opacity="0.55" stroke-width="1"/>'
        )
    else:
        initial = (username[:1] or "G").upper()
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{esc(accent)}" fill-opacity="0.2" '
            f'stroke="{esc(accent)}" stroke-opacity="0.5" stroke-width="1"/>'
            f'<text x="{cx:.1f}" y="{cy + 4:.1f}" fill="{esc(accent)}" font-size="11" '
            f'font-family="{esc(font)}" font-weight="700" text-anchor="middle">{esc(initial)}</text>'
        )

    tx = cx + r + 10
    display_user = f"@{username.lstrip('@')}" if username else "GitHub Activity"
    if tagline:
        parts.append(text(display_user, tx, cy - 1.5, text_color, 12.5, font, weight="700"))
        parts.append(text(tagline[:80], tx, cy + 11.0, muted, 9.5, font))
    else:
        parts.append(text(display_user, tx, cy + 4.5, text_color, 13, font, weight="700"))

    # Hairline divider below header
    div_y = y + 36.0
    if border != "transparent":
        parts.append(
            f'<line x1="{x:.1f}" y1="{div_y:.1f}" x2="{x + width:.1f}" y2="{div_y:.1f}" '
            f'stroke="{esc(border)}" stroke-opacity="0.55" stroke-width="1"/>'
        )
    return parts


_THEME_ANIM_CSS: dict[str, str] = {
    "classic": (
        "@keyframes gitchWave{0%,100%{transform:translateY(0);opacity:1}50%{transform:translateY(-1.5px);opacity:0.92}}"
        ".gitch-week{transform-box:fill-box;transform-origin:center;animation:gitchWave 2.8s ease-in-out infinite}"
    ),
    "minimal": (
        "@keyframes gitchZen{0%,100%{opacity:1}50%{opacity:0.7}}"
        ".gitch-week{animation:gitchZen 3.6s ease-in-out infinite}"
    ),
    "neon_glow": (
        "@keyframes gitchPulse{0%,100%{opacity:1;filter:brightness(1)}50%{opacity:0.78;filter:brightness(1.35)}}"
        ".gitch-week{animation:gitchPulse 2.0s ease-in-out infinite}"
    ),
    "retro_pixel": (
        "@keyframes gitch8Bit{0%,49%{transform:translateY(0)}50%,100%{transform:translateY(-1.5px)}}"
        ".gitch-week{animation:gitch8Bit 0.9s steps(2,end) infinite}"
    ),
    "terminal_green": (
        "@keyframes gitchCrt{0%,92%,100%{opacity:1}94%{opacity:0.78}96%{opacity:0.95}}"
        ".gitch-week{animation:gitchCrt 3.2s linear infinite}"
    ),
    "monochrome": (
        "@keyframes gitchExpose{0%,100%{opacity:1}50%{opacity:0.72}}"
        ".gitch-week{animation:gitchExpose 3.0s ease-in-out infinite}"
    ),
    "ocean_blue": (
        "@keyframes gitchTide{0%,100%{transform:translateY(0)}50%{transform:translateY(2.2px)}}"
        ".gitch-week{animation:gitchTide 2.6s ease-in-out infinite}"
    ),
    "sunset_gradient": (
        "@keyframes gitchGlowWarm{0%,100%{opacity:1;filter:brightness(1)}50%{opacity:0.86;filter:brightness(1.22)}}"
        ".gitch-week{animation:gitchGlowWarm 2.8s ease-in-out infinite}"
    ),
    "cyberpunk": (
        "@keyframes gitchGlitch{0%,88%,100%{transform:translateX(0);opacity:1}90%{transform:translateX(1.2px);opacity:0.82}93%{transform:translateX(-1px);opacity:0.95}}"
        ".gitch-week{animation:gitchGlitch 2.4s steps(2,end) infinite}"
    ),
    "pastel": (
        "@keyframes gitchTwinkle{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.03);opacity:0.88}}"
        ".gitch-week{transform-box:fill-box;transform-origin:center;animation:gitchTwinkle 3.2s ease-in-out infinite}"
    ),
    "forest": (
        "@keyframes gitchBreeze{0%,100%{transform:translateX(0) rotate(0deg)}50%{transform:translateX(1px) rotate(0.6deg)}}"
        ".gitch-week{transform-box:fill-box;transform-origin:bottom center;animation:gitchBreeze 3.4s ease-in-out infinite}"
    ),
    "aurora": (
        "@keyframes gitchAurora{0%,100%{transform:translateY(0);opacity:1}50%{transform:translateY(-2px);opacity:0.8}}"
        ".gitch-week{animation:gitchAurora 3.0s ease-in-out infinite}"
    ),
    "glassmorphism": (
        "@keyframes gitchSheen{0%,100%{opacity:1;filter:brightness(1)}50%{opacity:0.84;filter:brightness(1.25)}}"
        ".gitch-week{animation:gitchSheen 3.0s ease-in-out infinite}"
    ),
    "material": (
        "@keyframes gitchLift{0%,100%{transform:translateY(0)}50%{transform:translateY(-1.8px)}}"
        ".gitch-week{animation:gitchLift 2.4s ease-in-out infinite}"
    ),
    "high_contrast": (
        "@keyframes gitchArcade{0%,55%,100%{opacity:1}56%,75%{opacity:0.75}}"
        ".gitch-week{animation:gitchArcade 1.4s steps(2,end) infinite}"
    ),
    "winter": (
        "@keyframes gitchSnowDrift{0%,100%{transform:translate(0,0);opacity:1}50%{transform:translate(0.8px,1.8px);opacity:0.88}}"
        ".gitch-week{animation:gitchSnowDrift 3.1s ease-in-out infinite}"
    ),
    "custom_gradient": (
        "@keyframes gitchMastery{0%,100%{opacity:1;filter:brightness(1)}50%{opacity:0.85;filter:brightness(1.25)}}"
        ".gitch-week{animation:gitchMastery 2.6s ease-in-out infinite}"
    ),
}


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
    show_header = bool(options.get("show_header", False))
    tagline = str(options.get("tagline") or "").strip()
    avatar_url = str(options.get("avatar_url") or "").strip()
    stats: dict[str, Any] = options.get("stats") or compute_stats(days)
    show_hud = options.get("show_hud", True)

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
    is_rpg = theme.get("id") == "retro_pixel"
    is_terminal = theme.get("id") == "terminal_green"
    is_cyber = theme.get("id") == "cyberpunk"
    is_neon = theme.get("id") == "neon_glow"
    is_forest = theme.get("id") == "forest"
    is_ocean = theme.get("id") == "ocean_blue"
    is_aurora = theme.get("id") == "aurora"
    is_sunset = theme.get("id") == "sunset_gradient"
    is_glass = theme.get("id") == "glassmorphism"
    is_material = theme.get("id") == "material"
    is_hc = theme.get("id") == "high_contrast"
    is_custom = theme.get("id") == "custom_gradient"
    is_pastel = theme.get("id") == "pastel"
    is_winter = theme.get("id") == "winter"
    animate = bool(options.get("animate", False))
    animate_cursor = bool(options.get("animate_cursor", options.get("animate", True)))
    peak_date = (stats.get("peak_day") or {}).get("date") if (stats.get("peak_day") or {}).get("count", 0) > 0 else None
    streak_dates = _longest_streak_dates(days) if (is_cyber or is_forest or is_ocean or is_aurora or is_sunset or is_pastel or is_winter) else set()
    campfire_date = max(streak_dates) if (is_forest and streak_dates) else None

    if is_neon:
        # Scale glow radius with longest streak length
        glow_blur = round(min(7.5, glow_blur + stats.get("longest_streak", 0) * 0.08), 2)

    weeks = group_by_weeks(days)
    layout = compute_layout(
        weeks, cell_size, cell_gap, show_month, show_weekday, show_legend, show_total, orientation
    )
    header_height = 46 if show_header else 0
    if header_height:
        layout["pad_top"] += header_height
        layout["total_h"] += header_height
    hud_height = (34 if (is_rpg or is_terminal or is_cyber or is_neon or is_forest or is_ocean or is_aurora or is_sunset or is_glass or is_material or is_hc or is_custom or is_pastel or is_winter) else 28) if show_hud else 0

    peak_week_idx: int | None = None
    if is_sunset and weeks:
        wt_list = [sum((d or {}).get("count", 0) for d in wk if d) for wk in weeks]
        if wt_list and max(wt_list) > 0:
            peak_week_idx = wt_list.index(max(wt_list))

    aurora_intense_weeks: set[int] = set()
    if is_aurora and weeks:
        weekly_totals = [sum((d or {}).get("count", 0) for d in wk if d) for wk in weeks]
        max_wt = max(weekly_totals) if weekly_totals else 0
        if max_wt > 0:
            for wi, wt in enumerate(weekly_totals):
                has_streak = any(d is not None and d.get("date") in streak_dates for d in weeks[wi])
                if wt >= max_wt * 0.65 or has_streak:
                    aurora_intense_weeks.add(wi)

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
    w, h = layout["total_w"], layout["total_h"] + hud_height
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="GitHub contribution heatmap'
        f'{(" for " + esc(username)) if username else ""}">'
    )
    parts.append(f"<title>{esc(title or f'Contribution heatmap — {total_contribs} contributions')}</title>")
    # Build a single <defs> block with font + optional glow filter + scanlines
    if is_rpg:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Press+Start+2P&amp;display=swap\');</style>'
        )
    elif is_terminal:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&amp;display=swap\');</style>'
            '<pattern id="scanlines" width="4" height="4" patternUnits="userSpaceOnUse">'
            '<rect width="4" height="2" fill="#000000" fill-opacity="0.22"/>'
            '</pattern>'
        )
    elif is_cyber:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700&amp;display=swap\');</style>'
        )
    elif is_neon:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&amp;display=swap\');</style>'
            '<linearGradient id="neonChargeGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#e040fb"/>'
            '<stop offset="50%" stop-color="#00e5ff"/>'
            '<stop offset="100%" stop-color="#76ff03"/>'
            '</linearGradient>'
        )
    elif is_ocean:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<linearGradient id="oceanDepthGrad" x1="0%" y1="0%" x2="0%" y2="100%">'
            '<stop offset="0%" stop-color="#14919b" stop-opacity="0.16"/>'
            '<stop offset="50%" stop-color="#0e4d64" stop-opacity="0.12"/>'
            '<stop offset="100%" stop-color="#030a14" stop-opacity="0.28"/>'
            '</linearGradient>'
            '<linearGradient id="oceanGaugeGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#0e4d64"/>'
            '<stop offset="50%" stop-color="#0ad4d4"/>'
            '<stop offset="100%" stop-color="#7ef9ff"/>'
            '</linearGradient>'
        )
    elif is_aurora:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<linearGradient id="auroraRibbonGrad" x1="0%" y1="0%" x2="100%" y2="100%">'
            '<stop offset="0%" stop-color="#4ecdc4"/>'
            '<stop offset="50%" stop-color="#a78bfa"/>'
            '<stop offset="100%" stop-color="#34d399"/>'
            '</linearGradient>'
            '<filter id="auroraSoft" x="-30%" y="-30%" width="160%" height="160%">'
            '<feGaussianBlur stdDeviation="8"/>'
            '</filter>'
        )
    elif is_sunset:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<linearGradient id="sunsetHorizonGrad" x1="0%" y1="100%" x2="0%" y2="0%">'
            '<stop offset="0%" stop-color="#c44536" stop-opacity="0.2"/>'
            '<stop offset="50%" stop-color="#e07a5f" stop-opacity="0.06"/>'
            '<stop offset="100%" stop-color="#1a0a0a" stop-opacity="0"/>'
            '</linearGradient>'
            '<linearGradient id="sunsetBarGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#c44536"/>'
            '<stop offset="55%" stop-color="#e07a5f"/>'
            '<stop offset="100%" stop-color="#f2cc8f"/>'
            '</linearGradient>'
        )
    elif is_glass:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<linearGradient id="glassSheenBorder" x1="0%" y1="0%" x2="100%" y2="100%">'
            '<stop offset="0%" stop-color="#e0f2fe" stop-opacity="0.65"/>'
            '<stop offset="50%" stop-color="#818cf8" stop-opacity="0.55"/>'
            '<stop offset="100%" stop-color="#c084fc" stop-opacity="0.65"/>'
            '</linearGradient>'
            '<linearGradient id="glassReflection" x1="0%" y1="0%" x2="60%" y2="100%">'
            '<stop offset="0%" stop-color="#ffffff" stop-opacity="0.09"/>'
            '<stop offset="45%" stop-color="#ffffff" stop-opacity="0.02"/>'
            '<stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>'
            '</linearGradient>'
        )
    elif is_material:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<filter id="matElev1" x="-25%" y="-25%" width="150%" height="160%">'
            '<feDropShadow dx="0" dy="0.8" stdDeviation="0.8" flood-color="#000000" flood-opacity="0.32"/>'
            '</filter>'
            '<filter id="matElev2" x="-30%" y="-30%" width="160%" height="170%">'
            '<feDropShadow dx="0" dy="1.4" stdDeviation="1.3" flood-color="#000000" flood-opacity="0.38"/>'
            '</filter>'
            '<filter id="matElev3" x="-35%" y="-35%" width="170%" height="185%">'
            '<feDropShadow dx="0" dy="2.0" stdDeviation="1.8" flood-color="#000000" flood-opacity="0.44"/>'
            '</filter>'
            '<filter id="matElev4" x="-40%" y="-40%" width="180%" height="200%">'
            '<feDropShadow dx="0" dy="2.6" stdDeviation="2.4" flood-color="#000000" flood-opacity="0.52"/>'
            '</filter>'
        )
    elif is_custom:
        primary_col = sanitize_color(theme.get("accent", "#39d353"))
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<linearGradient id="customMasteryGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
            f'<stop offset="0%" stop-color="{esc(levels[0])}"/>'
            f'<stop offset="55%" stop-color="{esc(levels[2] if len(levels) > 2 else primary_col)}"/>'
            f'<stop offset="100%" stop-color="{esc(primary_col)}"/>'
            '</linearGradient>'
        )
    elif is_winter:
        defs_inner = (
            '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
            '<linearGradient id="winterSkyGrad" x1="0%" y1="0%" x2="0%" y2="100%">'
            '<stop offset="0%" stop-color="#7dd3fc" stop-opacity="0.14"/>'
            '<stop offset="55%" stop-color="#1e3a5f" stop-opacity="0.06"/>'
            '<stop offset="100%" stop-color="#0b1420" stop-opacity="0.22"/>'
            '</linearGradient>'
            '<linearGradient id="winterIceGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
            '<stop offset="0%" stop-color="#3878a8"/>'
            '<stop offset="55%" stop-color="#7dd3fc"/>'
            '<stop offset="100%" stop-color="#f0f9ff"/>'
            '</linearGradient>'
        )
    else:
        defs_inner = '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600&amp;display=swap\');</style>'
    if show_glow:
        defs_inner += (
            f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
            f'<feGaussianBlur stdDeviation="{glow_blur}" result="blur"/>'
            f'<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            f'</filter>'
        )
    if animate:
        theme_anim = _THEME_ANIM_CSS.get(theme.get("id", "classic"), _THEME_ANIM_CSS["classic"])
        defs_inner += f'<style>{theme_anim}</style>'
    parts.append(f'<defs>{defs_inner}</defs>')

    # Background
    parts.append(rect(0, 0, w, h, bg, 12))
    if is_terminal:
        parts.append(
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="12" ry="12" '
            f'fill="url(#scanlines)" pointer-events="none"/>'
        )
    elif is_ocean:
        parts.append(
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="12" ry="12" '
            f'fill="url(#oceanDepthGrad)" pointer-events="none"/>'
        )
    elif is_aurora and aurora_intense_weeks:
        parts.extend(_render_aurora_ribbons(
            layout["pad_left"], layout["pad_top"], layout["grid_h"],
            cell_size, cell_gap, sorted(aurora_intense_weeks),
        ))
    elif is_sunset:
        parts.append(
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="12" ry="12" '
            f'fill="url(#sunsetHorizonGrad)" pointer-events="none"/>'
        )
        if peak_week_idx is not None:
            sun_cx = layout["pad_left"] + peak_week_idx * (cell_size + cell_gap) + cell_size / 2.0
            parts.extend(_render_sunset_sun(sun_cx, layout["pad_top"] - 2))
    elif is_glass:
        parts.append(
            f'<rect x="0.75" y="0.75" width="{w - 1.5:.2f}" height="{h - 1.5:.2f}" rx="12" ry="12" '
            f'fill="url(#glassReflection)" stroke="url(#glassSheenBorder)" stroke-width="1.4" pointer-events="none"/>'
        )
    elif is_winter:
        parts.append(
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="12" ry="12" '
            f'fill="url(#winterSkyGrad)" pointer-events="none"/>'
        )
        # Subtle falling snow dots across the backdrop
        for idx, (fx, fy, fr) in enumerate([
            (0.08, 0.14, 1.1), (0.19, 0.31, 0.8), (0.31, 0.11, 1.0),
            (0.47, 0.22, 0.9), (0.62, 0.09, 1.2), (0.76, 0.28, 0.8),
            (0.88, 0.16, 1.0), (0.94, 0.39, 0.7), (0.12, 0.62, 0.8),
            (0.83, 0.68, 0.9),
        ]):
            parts.append(
                f'<circle cx="{w * fx:.1f}" cy="{h * fy:.1f}" r="{fr}" '
                f'fill="#f0f9ff" fill-opacity="{0.25 if idx % 2 == 0 else 0.15}"/>'
            )

    # Optional card header (avatar, @username, tagline)
    if show_header:
        parts.extend(_render_card_header(
            username=username,
            tagline=tagline,
            avatar_url=avatar_url,
            x=float(layout["pad_left"]),
            y=10.0,
            width=float(w - layout["pad_left"] - layout["pad_right"]),
            theme=theme,
            font=font,
        ))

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
    peak_streak_weeks: list[int] = []
    neon_coords: dict[str, tuple[float, float, int]] = {}
    neon_cells: list[str] = []
    for wi, week in enumerate(weeks):
        if is_cyber and any(d is not None and d.get("date") in streak_dates for d in week):
            peak_streak_weeks.append(wi)
        if animate and not is_neon:
            parts.append(f'<g class="gitch-week" style="animation-delay:{min(wi * 55, 1600)}ms">')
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
            if is_rpg:
                is_peak = bool(peak_date and day.get("date") == peak_date)
                parts.extend(_render_rpg_tile(x, y, cell_size, level, palette, is_peak=is_peak))
            elif is_terminal:
                parts.extend(_render_terminal_cell(x, y, cell_size, level, palette, font, show_glow=show_glow))
            elif is_cyber:
                in_streak = day.get("date") in streak_dates
                if in_streak and level >= 3:
                    # Subtle chromatic glitch offset stroke
                    parts.append(
                        f'<rect x="{x + 1.2:.1f}" y="{y - 0.8:.1f}" width="{cell_size:.1f}" height="{cell_size:.1f}" '
                        f'rx="{cell_radius}" fill="none" stroke="#00f0ff" stroke-opacity="0.55" stroke-width="0.9"/>'
                    )
                if level == 4:
                    parts.append(
                        f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size:.1f}" height="{cell_size:.1f}" '
                        f'fill="{esc(fill)}" rx="{cell_radius}" ry="{cell_radius}" {extra}>'
                        f'<animate attributeName="opacity" values="1;0.6;1" dur="1.8s" repeatCount="indefinite"/>'
                        f'</rect>'
                    )
                else:
                    parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=extra))
            elif is_neon:
                neon_cells.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=extra))
                if day.get("count", 0) > 0:
                    cx, cy = x + cell_size / 2.0, y + cell_size / 2.0
                    neon_coords[day["date"]] = (cx, cy, level)
                    if level >= 2:
                        dot_r = max(1.1, cell_size * 0.14)
                        neon_cells.append(
                            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{dot_r:.1f}" '
                            f'fill="#ffffff" fill-opacity="{0.75 if level >= 4 else 0.45}"/>'
                        )
            elif is_forest:
                parts.extend(_render_forest_cell(
                    x, y, cell_size, level, palette,
                    radius=cell_radius,
                    is_streak_day=(day.get("date") in streak_dates),
                    is_campfire=bool(campfire_date and day.get("date") == campfire_date),
                ))
            elif is_ocean:
                parts.extend(_render_ocean_cell(
                    x, y, cell_size, level, palette,
                    radius=cell_radius,
                    is_streak_day=(day.get("date") in streak_dates),
                ))
            elif is_aurora:
                aurora_glow = 'filter="url(#glow)"' if (show_glow and (level >= 3 or (wi in aurora_intense_weeks and level >= 2))) else ""
                parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=aurora_glow))
            elif is_sunset:
                warm_stroke = 'stroke="#f2cc8f" stroke-opacity="0.65" stroke-width="0.9"' if (day.get("date") in streak_dates) else ""
                parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=warm_stroke))
            elif is_glass:
                if level == 4:
                    parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra='stroke="rgba(255,255,255,0.5)" stroke-width="0.9"'))
                    parts.append(
                        f'<rect x="{x + 1.5:.1f}" y="{y + 1.2:.1f}" width="{max(2.0, cell_size - 3.0):.1f}" height="2" '
                        f'rx="1" fill="#ffffff" fill-opacity="0.45"/>'
                    )
                else:
                    parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra='stroke="rgba(255,255,255,0.08)" stroke-width="0.5"'))
            elif is_material:
                elev_attr = f'filter="url(#matElev{min(4, level)})"' if level >= 1 else ""
                parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=elev_attr))
                if level >= 2:
                    parts.append(
                        f'<line x1="{x + 1.5:.1f}" y1="{y + 0.9:.1f}" x2="{x + cell_size - 1.5:.1f}" y2="{y + 0.9:.1f}" '
                        f'stroke="#ffffff" stroke-opacity="{0.1 + level * 0.03:.2f}" stroke-width="0.8" stroke-linecap="round"/>'
                    )
            elif is_hc:
                parts.extend(_render_hc_cell(x, y, cell_size, level, palette))
            elif is_pastel:
                parts.extend(_render_pastel_cell(
                    x, y, cell_size, level, palette,
                    radius=cell_radius,
                    is_streak_day=(day.get("date") in streak_dates),
                ))
            elif is_winter:
                parts.extend(_render_winter_cell(
                    x, y, cell_size, level, palette,
                    radius=cell_radius,
                    is_streak_day=(day.get("date") in streak_dates),
                ))
            else:
                if style == "pixel":
                    cell_radius = 0
                parts.append(rect(x, y, cell_size, cell_size, fill, cell_radius, extra=extra))
        if animate and not is_neon:
            parts.append("</g>")

    # Render circuit traces beneath Neon Glow cells
    if is_neon:
        if animate:
            parts.append('<g class="gitch-week">')
        if neon_coords:
            parts.extend(_render_neon_traces(neon_coords, glow_active=show_glow))
        parts.extend(neon_cells)
        if animate:
            parts.append("</g>")

    # Cyberpunk angled corner brackets around contiguous peak streak week spans
    if is_cyber and peak_streak_weeks:
        spans: list[tuple[int, int]] = []
        start = end = peak_streak_weeks[0]
        for wi in peak_streak_weeks[1:]:
            if wi == end + 1:
                end = wi
            else:
                spans.append((start, end))
                start = end = wi
        spans.append((start, end))
        for s_wi, e_wi in spans:
            bx = layout["pad_left"] + s_wi * (cell_size + cell_gap)
            bw = (e_wi - s_wi + 1) * cell_size + (e_wi - s_wi) * cell_gap
            parts.extend(_render_cyberpunk_brackets(bx, layout["pad_top"], bw, layout["grid_h"]))

    # Legend + total
    footer_y = layout["pad_top"] + layout["grid_h"] + 18
    if show_legend:
        lx = layout["pad_left"]
        parts.append(text("Less", lx, footer_y, muted, font_size - 1, font))
        lx += 28
        for i, c in enumerate(palette):
            if is_rpg:
                parts.extend(_render_rpg_tile(lx, footer_y - cell_size + 2, cell_size, i, palette))
            elif is_terminal:
                parts.extend(_render_terminal_cell(lx, footer_y - cell_size + 2, cell_size, i, palette, font, show_glow=False))
            elif is_forest:
                parts.extend(_render_forest_cell(lx, footer_y - cell_size + 2, cell_size, i, palette, radius=max(1, cell_radius - 1)))
            elif is_hc:
                parts.extend(_render_hc_cell(lx, footer_y - cell_size + 2, cell_size, i, palette))
            elif is_pastel:
                parts.extend(_render_pastel_cell(lx, footer_y - cell_size + 2, cell_size, i, palette, radius=max(1, cell_radius - 1)))
            elif is_winter:
                parts.extend(_render_winter_cell(lx, footer_y - cell_size + 2, cell_size, i, palette, radius=max(1, cell_radius - 1)))
            else:
                parts.append(rect(lx, footer_y - cell_size + 2, cell_size, cell_size, c, max(1, cell_radius - 1)))
            lx += cell_size + 2
        parts.append(text("More", lx + 4, footer_y, muted, font_size - 1, font))

    if show_total:
        total_x = layout["total_w"] - layout["pad_right"]
        label = f"{total_contribs:,} contributions"
        if show_year and year_label:
            label = f"{label} in {year_label}"
        parts.append(text(label, total_x, footer_y, text_color, font_size, font, anchor="end", weight="500"))

    # Gamified HUD strip
    if show_hud and stats:
        hud_y = layout["total_h"] + 4
        if is_rpg:
            parts.extend(_render_rpg_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_terminal:
            parts.extend(_render_terminal_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
                animate_cursor=animate_cursor,
            ))
        elif is_cyber:
            parts.extend(_render_cyberpunk_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_neon:
            parts.extend(_render_neon_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_forest:
            parts.extend(_render_forest_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_ocean:
            parts.extend(_render_ocean_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_aurora:
            parts.extend(_render_aurora_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_sunset:
            parts.extend(_render_sunset_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_glass:
            parts.extend(_render_glass_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_material:
            parts.extend(_render_material_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_hc:
            parts.extend(_render_hc_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_custom:
            parts.extend(_render_custom_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_pastel:
            parts.extend(_render_pastel_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        elif is_winter:
            parts.extend(_render_winter_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))
        else:
            parts.extend(_render_hud(
                stats=stats,
                x=float(layout["pad_left"]),
                y=hud_y,
                width=float(w - layout["pad_left"] - layout["pad_right"]),
                theme=theme,
                font=font,
                font_size=font_size,
            ))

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
    """UI-rich vertical bar chart of weekly contribution totals."""
    show_month = options.get("show_month_labels", True)
    show_total = options.get("show_total", True)
    show_year = options.get("show_year", False)
    show_legend = options.get("show_legend", True)
    stats: dict[str, Any] = options.get("stats") or compute_stats(days)

    bg = sanitize_color(theme.get("bg", "#0d1117"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    border = sanitize_color(theme.get("border", "#30363d"))
    levels = [sanitize_color(c) for c in theme.get("levels", [])]
    palette = [empty] + levels[:4]
    while len(palette) < 5:
        palette.append(palette[-1] if palette else "#39d353")
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    accent = sanitize_color(theme.get("accent", palette[4]))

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
    weekly_totals: list[int] = [
        sum((d or {}).get("count", 0) for d in week if d) for week in weeks
    ]
    n = max(len(weekly_totals), 1)
    max_val = max(weekly_totals) if weekly_totals else 1
    max_val = max(max_val, 1)
    total = sum(weekly_totals)
    avg_val = total / len(weekly_totals) if weekly_totals else 0.0
    peak_idx = weekly_totals.index(max(weekly_totals)) if weekly_totals and max(weekly_totals) > 0 else None

    # Generous responsive layout
    pad_left = 40
    pad_right = 20
    pad_top = 56
    pad_bottom = 44 if (show_legend or show_total) else 26
    chart_h = 132
    bar_gap = max(3, min(6, int(options.get("cell_gap", 4))))
    desired_bar_w = max(8, min(16, int(options.get("cell_size", 10))))
    chart_w = max(660, n * (desired_bar_w + bar_gap) - bar_gap)
    step = (chart_w + bar_gap) / n
    bar_w = max(4.0, step - bar_gap)
    bar_rx = min(bar_w / 2.0, 4.0)

    total_w = int(round(pad_left + chart_w + pad_right))
    total_h = int(round(pad_top + chart_h + pad_bottom))

    # Build themed gradients + soft glow
    defs = (
        '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700&amp;display=swap\');</style>'
        f'<linearGradient id="barGradPeak" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{esc(palette[4])}"/>'
        f'<stop offset="100%" stop-color="{esc(palette[2])}" stop-opacity="0.82"/>'
        f'</linearGradient>'
        f'<linearGradient id="barGradHigh" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{esc(palette[3])}"/>'
        f'<stop offset="100%" stop-color="{esc(palette[1])}" stop-opacity="0.8"/>'
        f'</linearGradient>'
        f'<linearGradient id="barGradMid" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{esc(palette[2])}"/>'
        f'<stop offset="100%" stop-color="{esc(palette[1])}" stop-opacity="0.72"/>'
        f'</linearGradient>'
        f'<filter id="barGlow" x="-40%" y="-20%" width="180%" height="150%">'
        f'<feGaussianBlur stdDeviation="2.6" result="blur"/>'
        f'<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        f'</filter>'
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}" role="img" aria-label="Weekly contribution bar chart">',
        f"<title>Weekly contributions — {total:,} total</title>",
        f"<defs>{defs}</defs>",
        rect(0, 0, total_w, total_h, bg, 12, extra=f'stroke="{esc(border)}" stroke-width="1"' if border != "transparent" else ""),
    ]

    # Header bar: title + year pill + compact stat chips
    title_x = pad_left
    parts.append(text("Weekly Activity", title_x, 26, text_color, 13, font, weight="700"))
    if show_year and year_label:
        pill_x = title_x + 106
        pill_w = max(46, len(year_label) * 7 + 14)
        parts.append(rect(pill_x, 14, pill_w, 16, accent, 8, extra='fill-opacity="0.16"'))
        parts.append(text(year_label, pill_x + pill_w / 2, 25.5, accent, 9.5, font, anchor="middle", weight="600"))

    # Right-aligned header stat pills
    chips = [
        ("AVG", f"{avg_val:.1f}/wk", muted),
        ("PEAK", f"{max_val:,}/wk", accent),
        ("STREAK", f"{stats.get('longest_streak', 0)}d", text_color),
    ]
    rx_cursor = total_w - pad_right
    for chip_label, chip_val, val_color in reversed(chips):
        content = f"{chip_label} {chip_val}"
        cw = max(66, len(content) * 6.0 + 18)
        cx = rx_cursor - cw
        parts.append(rect(cx, 12, cw, 20, empty, 10, extra=f'stroke="{esc(border)}" stroke-opacity="0.65" stroke-width="0.8"' if border != "transparent" else ""))
        parts.append(text(chip_label, cx + 9, 25.5, muted, 8.5, font, weight="600"))
        parts.append(text(chip_val, cx + cw - 9, 25.5, val_color, 9.5, font, anchor="end", weight="700"))
        rx_cursor = cx - 8

    # Horizontal dashed gridlines + y-axis scale
    base_y = pad_top + chart_h
    for frac in (0.25, 0.5, 0.75, 1.0):
        gy = base_y - frac * chart_h
        parts.append(
            f'<line x1="{pad_left:.1f}" y1="{gy:.1f}" x2="{pad_left + chart_w:.1f}" y2="{gy:.1f}" '
            f'stroke="{esc(muted)}" stroke-opacity="0.16" stroke-dasharray="3,4" stroke-width="1"/>'
        )
        parts.append(
            text(f"{int(round(frac * max_val))}", pad_left - 8, gy + 3.5, muted, 9, font, anchor="end")
        )

    # Background track slots + gradient capsule bars
    for i, val in enumerate(weekly_totals):
        bx = pad_left + i * step
        # Subtle full-height track slot
        parts.append(rect(bx, pad_top, bar_w, chart_h, empty, bar_rx, extra='fill-opacity="0.45"'))
        if val <= 0:
            continue
        ratio = val / max_val
        bh = max(4.0, ratio * chart_h)
        by = base_y - bh
        is_peak = peak_idx is not None and i == peak_idx
        if is_peak or ratio >= 0.78:
            fill = "url(#barGradPeak)"
        elif ratio >= 0.45:
            fill = "url(#barGradHigh)"
        elif ratio >= 0.2:
            fill = "url(#barGradMid)"
        else:
            fill = palette[1]
        extra = 'filter="url(#barGlow)"' if is_peak else ""
        parts.append(rect(bx, by, bar_w, bh, fill, bar_rx, extra=extra))

        # Crisp specular highlight cap inside tall bars
        if bh >= 10:
            parts.append(
                f'<line x1="{bx + 2:.1f}" y1="{by + 1.8:.1f}" x2="{bx + bar_w - 2:.1f}" y2="{by + 1.8:.1f}" '
                f'stroke="#ffffff" stroke-opacity="0.28" stroke-width="1" stroke-linecap="round"/>'
            )

        # Floating peak callout dot & badge
        if is_peak:
            pcx = bx + bar_w / 2.0
            parts.append(f'<circle cx="{pcx:.1f}" cy="{by - 6:.1f}" r="2.6" fill="{esc(accent)}" filter="url(#barGlow)"/>')
            tag = f"{val:,}"
            tw = max(24, len(tag) * 6.2 + 10)
            tx = max(pad_left, min(pad_left + chart_w - tw, pcx - tw / 2.0))
            ty = max(36.0, by - 25.0)
            parts.append(rect(tx, ty, tw, 14, accent, 7))
            parts.append(text(tag, tx + tw / 2.0, ty + 10.2, bg, 8.5, font, anchor="middle", weight="700"))

    # Average dashed reference line
    if avg_val > 0:
        avg_y = base_y - (avg_val / max_val) * chart_h
        parts.append(
            f'<line x1="{pad_left:.1f}" y1="{avg_y:.1f}" x2="{pad_left + chart_w:.1f}" y2="{avg_y:.1f}" '
            f'stroke="{esc(accent)}" stroke-opacity="0.55" stroke-dasharray="5,4" stroke-width="1.1"/>'
        )
        parts.append(
            text("avg", pad_left + chart_w - 2, avg_y - 3, accent, 8, font, anchor="end", weight="600")
        )

    # Crisp baseline
    parts.append(
        f'<line x1="{pad_left:.1f}" y1="{base_y:.1f}" x2="{pad_left + chart_w:.1f}" y2="{base_y:.1f}" '
        f'stroke="{esc(muted)}" stroke-opacity="0.35" stroke-width="1"/>'
    )

    # Month labels along x-axis
    if show_month and weeks:
        last_month = None
        last_label_wi = -4
        for wi, week in enumerate(weeks):
            day = next((d for d in week if d is not None), None)
            if not day:
                continue
            try:
                dt = date.fromisoformat(day["date"])
            except Exception:
                continue
            if dt.month != last_month and wi - last_label_wi >= 3:
                last_month = dt.month
                last_label_wi = wi
                lx = pad_left + wi * step + bar_w / 2.0
                parts.append(text(month_abbr[dt.month], lx, base_y + 14, muted, 9.5, font, anchor="middle"))

    # Footer: mini intensity legend + total contributions
    footer_y = total_h - 10
    if show_legend:
        lx = pad_left
        parts.append(text("Low", lx, footer_y, muted, 9, font))
        lx += 24
        for c in palette:
            parts.append(rect(lx, footer_y - 8, 9, 9, c, 2.5))
            lx += 12
        parts.append(text("High", lx + 3, footer_y, muted, 9, font))

    if show_total:
        label = f"{total:,} contributions"
        if show_year and year_label:
            label = f"{label} in {year_label}"
        parts.append(
            text(label, total_w - pad_right, footer_y, text_color, 10.5, font, anchor="end", weight="600")
        )

    parts.append("</svg>")
    return "\n".join(parts)



def render_circular_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """UI-rich radial contribution ring card with month ticks, inner progress arc & stat strip."""
    import math

    stats: dict[str, Any] = options.get("stats") or compute_stats(days)
    width = int(options.get("width", 340))
    height = int(options.get("height", 392))
    bg = sanitize_color(theme.get("bg", "#0d1117"))
    border = sanitize_color(theme.get("border", "#30363d"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    levels = [sanitize_color(c) for c in theme.get("levels", [])]
    palette = [empty] + levels[:4]
    while len(palette) < 5:
        palette.append(palette[-1] if palette else "#39d353")
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    accent = sanitize_color(theme.get("accent", palette[4]))
    show_year = options.get("show_year", False)

    sorted_days = sorted(days, key=lambda d: d["date"]) if days else []
    n = len(sorted_days) or 1
    total = sum(d.get("count", 0) for d in sorted_days)
    consistency = float(stats.get("consistency_pct", 0.0))
    peak_count = stats["peak_day"]["count"] if stats.get("peak_day") else 0
    longest_streak = stats.get("longest_streak", 0)
    active_days = stats.get("active_days", 0)

    year_label = ""
    if sorted_days:
        try:
            y0 = date.fromisoformat(sorted_days[0]["date"]).year
            y1 = date.fromisoformat(sorted_days[-1]["date"]).year
            year_label = str(y0) if y0 == y1 else f"{y0}–{y1}"
        except Exception:
            pass

    cx = width / 2.0
    cy = 186.0
    base_inner_r = 82.0
    base_outer_r = 104.0
    max_extra_r = 18.0
    label_r = base_outer_r + max_extra_r + 16.0
    ring_r = 69.0

    circ_defs = (
        '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700&amp;display=swap\');</style>'
        f'<radialGradient id="circAura" cx="50%" cy="50%" r="50%">'
        f'<stop offset="0%" stop-color="{esc(accent)}" stop-opacity="0.16"/>'
        f'<stop offset="70%" stop-color="{esc(accent)}" stop-opacity="0.04"/>'
        f'<stop offset="100%" stop-color="{esc(accent)}" stop-opacity="0"/>'
        f'</radialGradient>'
        f'<filter id="circGlow" x="-30%" y="-30%" width="160%" height="160%">'
        f'<feGaussianBlur stdDeviation="2.5" result="blur"/>'
        f'<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
        f'</filter>'
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Circular contribution ring">',
        f"<title>Circular contributions — {total:,} total</title>",
        f"<defs>{circ_defs}</defs>",
        rect(0, 0, width, height, bg, 16, extra=f'stroke="{esc(border)}" stroke-width="1"' if border != "transparent" else ""),
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="142" fill="url(#circAura)"/>',
    ]

    # Top header caption
    header_text = f"ACTIVITY RING · {year_label}" if (show_year and year_label) else "ACTIVITY RING"
    parts.append(
        text(header_text, cx, 26, muted, 9.5, font, anchor="middle", weight="700", extra='letter-spacing="1.2"')
    )

    # Subtle outer guide circle
    parts.append(
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{base_outer_r + max_extra_r + 3:.1f}" '
        f'fill="none" stroke="{esc(muted)}" stroke-opacity="0.14" stroke-dasharray="2,4" stroke-width="1"/>'
    )

    # Radial wedges (grouped cleanly into weekly spokes when dataset > 100 days so it looks crisp!)
    if n > 100:
        groups: list[tuple[int, int, str]] = []
        chunk = max(1, round(n / 72))
        for start in range(0, n, chunk):
            slice_days = sorted_days[start:start + chunk]
            s_sum = sum(d.get("count", 0) for d in slice_days)
            s_max_lvl = max(int(d.get("level", 0)) for d in slice_days)
            groups.append((s_sum, s_max_lvl, slice_days[0]["date"]))
    else:
        groups = [(d.get("count", 0), int(d.get("level", 0)), d["date"]) for d in sorted_days]

    m = len(groups) or 1
    max_g = max((g[0] for g in groups), default=1) or 1
    gap_rad = (2 * math.pi / m) * 0.24

    for i, (g_sum, g_lvl, _) in enumerate(groups):
        fill = palette[max(0, min(4, g_lvl))]
        start_a = (i / m) * 2 * math.pi - math.pi / 2 + gap_rad / 2
        end_a = ((i + 1) / m) * 2 * math.pi - math.pi / 2 - gap_rad / 2
        if end_a <= start_a:
            end_a = start_a + 0.01
        outer_r = base_outer_r + (g_sum / max_g) * max_extra_r if g_sum > 0 else base_outer_r - 8.0
        large = 1 if (end_a - start_a) > math.pi else 0
        x1 = cx + outer_r * math.cos(start_a)
        y1 = cy + outer_r * math.sin(start_a)
        x2 = cx + outer_r * math.cos(end_a)
        y2 = cy + outer_r * math.sin(end_a)
        xi1 = cx + base_inner_r * math.cos(end_a)
        yi1 = cy + base_inner_r * math.sin(end_a)
        xi2 = cx + base_inner_r * math.cos(start_a)
        yi2 = cy + base_inner_r * math.sin(start_a)
        path = (
            f"M {x1:.2f} {y1:.2f} A {outer_r:.2f} {outer_r:.2f} 0 {large} 1 {x2:.2f} {y2:.2f} "
            f"L {xi1:.2f} {yi1:.2f} A {base_inner_r:.2f} {base_inner_r:.2f} 0 {large} 0 {xi2:.2f} {yi2:.2f} Z"
        )
        glow_attr = 'filter="url(#circGlow)"' if g_lvl >= 4 else ""
        parts.append(f'<path d="{path}" fill="{esc(fill)}" {glow_attr}/>')

    # Month labels around outer perimeter
    if sorted_days:
        last_month = None
        placed_angles: list[float] = []
        for i, d in enumerate(sorted_days):
            try:
                dt = date.fromisoformat(d["date"])
            except Exception:
                continue
            if dt.month != last_month and dt.day <= 7:
                ang = (i / n) * 2 * math.pi - math.pi / 2
                if all(abs(ang - pa) > 0.36 for pa in placed_angles):
                    last_month = dt.month
                    placed_angles.append(ang)
                    lx = cx + label_r * math.cos(ang)
                    ly = cy + label_r * math.sin(ang) + 3
                    parts.append(text(month_abbr[dt.month], lx, ly, muted, 8.5, font, anchor="middle", weight="600"))

    # Inner consistency ring track + active arc
    circumference = 2 * math.pi * ring_r
    dash_len = circumference * max(0.0, min(1.0, consistency / 100.0))
    parts.append(
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{ring_r:.1f}" '
        f'fill="none" stroke="{esc(empty)}" stroke-width="4.5"/>'
    )
    if dash_len > 0:
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{ring_r:.1f}" '
            f'fill="none" stroke="{esc(accent)}" stroke-width="4.5" stroke-linecap="round" '
            f'stroke-dasharray="{dash_len:.2f} {circumference:.2f}" '
            f'transform="rotate(-90 {cx:.1f} {cy:.1f})" filter="url(#circGlow)"/>'
        )

    # Center HUD: total + subtitle + consistency pill
    parts.append(
        text(f"{total:,}", cx, cy - 2, text_color, 26, font, anchor="middle", weight="700")
    )
    parts.append(
        text("contributions", cx, cy + 14, muted, 10, font, anchor="middle")
    )
    pill_w = 78.0
    parts.append(rect(cx - pill_w / 2, cy + 24, pill_w, 17, accent, 8.5, extra='fill-opacity="0.16"'))
    parts.append(
        text(f"{consistency:.0f}% active", cx, cy + 35.8, accent, 9, font, anchor="middle", weight="700")
    )

    # Footer stat strip (3 neat columns)
    strip_y = 336.0
    strip_h = 40.0
    strip_x = 18.0
    strip_w = width - 36.0
    parts.append(
        rect(strip_x, strip_y, strip_w, strip_h, empty, 10, extra=f'stroke="{esc(border)}" stroke-opacity="0.6" stroke-width="0.8"' if border != "transparent" else "")
    )
    cols = [
        ("STREAK", f"{longest_streak}d", accent),
        ("PEAK", f"{peak_count:,}", text_color),
        ("ACTIVE", f"{active_days}d", text_color),
    ]
    col_w = strip_w / 3.0
    for idx, (lbl, val, val_color) in enumerate(cols):
        ccx = strip_x + col_w * idx + col_w / 2.0
        parts.append(text(lbl, ccx, strip_y + 15, muted, 8, font, anchor="middle", weight="700", extra='letter-spacing="0.8"'))
        parts.append(text(val, ccx, strip_y + 30.5, val_color, 12, font, anchor="middle", weight="700"))
        if idx > 0:
            dx = strip_x + col_w * idx
            parts.append(
                f'<line x1="{dx:.1f}" y1="{strip_y + 8:.1f}" x2="{dx:.1f}" y2="{strip_y + strip_h - 8:.1f}" '
                f'stroke="{esc(border)}" stroke-opacity="0.6" stroke-width="0.8"/>'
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
    """UI-rich smooth area chart of daily contribution counts over time."""
    from calendar import month_abbr as _month_abbr

    width = int(options.get("width", 800))
    height = int(options.get("height", 236))
    pad_left = 40
    pad_right = 20
    pad_top = 56
    pad_bottom = 44

    bg = sanitize_color(theme.get("bg", "#0d1117"))
    border = sanitize_color(theme.get("border", "#30363d"))
    levels = [sanitize_color(c) for c in theme.get("levels", ["#0e4429", "#006d32", "#26a641", "#39d353"])]
    accent = sanitize_color(theme.get("accent", levels[-1] if levels else "#39d353"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    font_size = float(theme.get("font_size", 11))
    show_month = options.get("show_month_labels", True)
    show_total = options.get("show_total", True)
    show_year = options.get("show_year", False)
    stats: dict[str, Any] = options.get("stats") or compute_stats(days)

    sorted_days = sorted(days, key=lambda d: d["date"])
    if not sorted_days:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
            f'{rect(0, 0, width, height, bg, 12)}</svg>'
        )

    year_label = ""
    try:
        y0 = date.fromisoformat(sorted_days[0]["date"]).year
        y1 = date.fromisoformat(sorted_days[-1]["date"]).year
        year_label = str(y0) if y0 == y1 else f"{y0}–{y1}"
    except Exception:
        pass

    counts = [d.get("count", 0) for d in sorted_days]
    max_count = max(max(counts) if counts else 1, 1)
    total = sum(counts)
    n = len(sorted_days)
    avg_val = total / n if n else 0.0
    peak_idx = counts.index(max(counts)) if counts and max(counts) > 0 else None

    chart_w = width - pad_left - pad_right
    chart_h = height - pad_top - pad_bottom
    base_y = pad_top + chart_h

    def px(i: int) -> float:
        return pad_left + (i / (n - 1)) * chart_w if n > 1 else pad_left + chart_w / 2.0

    def py(v: float) -> float:
        return base_y - (v / max_count) * chart_h

    line_start = levels[1] if len(levels) > 1 else accent
    line_mid = levels[2] if len(levels) > 2 else accent

    tl_defs = (
        '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700&amp;display=swap\');</style>'
        f'<linearGradient id="tlAreaGrad" x1="0%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="{esc(accent)}" stop-opacity="0.36"/>'
        f'<stop offset="65%" stop-color="{esc(accent)}" stop-opacity="0.08"/>'
        f'<stop offset="100%" stop-color="{esc(accent)}" stop-opacity="0"/>'
        f'</linearGradient>'
        f'<linearGradient id="tlLineGrad" x1="0%" y1="0%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="{esc(line_start)}"/>'
        f'<stop offset="50%" stop-color="{esc(line_mid)}"/>'
        f'<stop offset="100%" stop-color="{esc(accent)}"/>'
        f'</linearGradient>'
    )

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Contribution timeline">',
        f"<title>Contribution timeline — {total:,} contributions</title>",
        f"<defs>{tl_defs}</defs>",
        rect(0, 0, width, height, bg, 12, extra=f'stroke="{esc(border)}" stroke-width="1"' if border != "transparent" else ""),
    ]

    # Header bar: title + year pill + right-aligned stat chips
    parts.append(text("Activity Timeline", pad_left, 26, text_color, 13, font, weight="700"))
    if show_year and year_label:
        pill_x = pad_left + 114
        pill_w = max(46, len(year_label) * 7 + 14)
        parts.append(rect(pill_x, 14, pill_w, 16, accent, 8, extra='fill-opacity="0.16"'))
        parts.append(text(year_label, pill_x + pill_w / 2, 25.5, accent, 9.5, font, anchor="middle", weight="600"))

    chips = [
        ("AVG", f"{avg_val:.1f}/d", muted),
        ("PEAK", f"{max_count:,}/d", accent),
        ("STREAK", f"{stats.get('longest_streak', 0)}d", text_color),
    ]
    rx_cursor = width - pad_right
    for chip_label, chip_val, val_color in reversed(chips):
        content = f"{chip_label} {chip_val}"
        cw = max(66, len(content) * 6.0 + 18)
        cx = rx_cursor - cw
        parts.append(rect(cx, 12, cw, 20, empty, 10, extra=f'stroke="{esc(border)}" stroke-opacity="0.65" stroke-width="0.8"' if border != "transparent" else ""))
        parts.append(text(chip_label, cx + 9, 25.5, muted, 8.5, font, weight="600"))
        parts.append(text(chip_val, cx + cw - 9, 25.5, val_color, 9.5, font, anchor="end", weight="700"))
        rx_cursor = cx - 8

    # Dashed horizontal grid lines + y-axis scale
    for frac in (0.25, 0.5, 0.75, 1.0):
        gy = base_y - frac * chart_h
        parts.append(
            f'<line x1="{pad_left:.1f}" y1="{gy:.1f}" x2="{pad_left + chart_w:.1f}" y2="{gy:.1f}" '
            f'stroke="{esc(muted)}" stroke-opacity="0.16" stroke-dasharray="3,4" stroke-width="1"/>'
        )
        parts.append(
            text(f"{int(round(frac * max_count))}", pad_left - 8, gy + 3.5, muted, 9, font, anchor="end")
        )

    # Smooth cubic bezier curve used for BOTH area fill & stroke
    if n == 1:
        cx0, cy0 = px(0), py(counts[0])
        parts.append(f'<circle cx="{cx0:.1f}" cy="{cy0:.1f}" r="4" fill="{esc(accent)}"/>')
    else:
        curve_parts = [f"M {px(0):.1f},{py(counts[0]):.1f}"]
        for i in range(1, n):
            x0, y0 = px(i - 1), py(counts[i - 1])
            x1, y1 = px(i), py(counts[i])
            cpx = (x0 + x1) / 2.0
            curve_parts.append(f"C {cpx:.1f},{y0:.1f} {cpx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}")
        line_path = " ".join(curve_parts)
        area_path = f"{line_path} L {px(n - 1):.1f},{base_y:.1f} L {px(0):.1f},{base_y:.1f} Z"
        parts.append(f'<path d="{area_path}" fill="url(#tlAreaGrad)"/>')
        parts.append(
            f'<path d="{line_path}" fill="none" stroke="url(#tlLineGrad)" '
            f'stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round"/>'
        )

    # Average dashed reference line
    if avg_val > 0:
        avg_y = py(avg_val)
        parts.append(
            f'<line x1="{pad_left:.1f}" y1="{avg_y:.1f}" x2="{pad_left + chart_w:.1f}" y2="{avg_y:.1f}" '
            f'stroke="{esc(accent)}" stroke-opacity="0.5" stroke-dasharray="5,4" stroke-width="1"/>'
        )
        parts.append(text("avg", pad_left + chart_w - 2, avg_y - 3, accent, 8, font, anchor="end", weight="600"))

    # Peak day guide line, dot & floating callout pill
    if peak_idx is not None and n > 1:
        peak_x, peak_y = px(peak_idx), py(counts[peak_idx])
        parts.append(
            f'<line x1="{peak_x:.1f}" y1="{peak_y:.1f}" x2="{peak_x:.1f}" y2="{base_y:.1f}" '
            f'stroke="{esc(accent)}" stroke-opacity="0.35" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        parts.append(f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="5.5" fill="{esc(accent)}" fill-opacity="0.22"/>')
        parts.append(f'<circle cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="3" fill="{esc(accent)}" stroke="{esc(bg)}" stroke-width="1.2"/>')
        tag = f"{counts[peak_idx]:,}"
        tw = max(24, len(tag) * 6.2 + 10)
        tx = max(pad_left, min(pad_left + chart_w - tw, peak_x - tw / 2.0))
        ty = max(36.0, peak_y - 23.0)
        parts.append(rect(tx, ty, tw, 14, accent, 7))
        parts.append(text(tag, tx + tw / 2.0, ty + 10.2, bg, 8.5, font, anchor="middle", weight="700"))

    # Baseline
    parts.append(
        f'<line x1="{pad_left:.1f}" y1="{base_y:.1f}" x2="{pad_left + chart_w:.1f}" y2="{base_y:.1f}" '
        f'stroke="{esc(muted)}" stroke-opacity="0.35" stroke-width="1"/>'
    )

    # Month labels along x-axis (own dedicated row)
    if show_month:
        last_month = None
        last_lx = -40.0
        for i, d in enumerate(sorted_days):
            try:
                dt = date.fromisoformat(d["date"])
            except Exception:
                continue
            lx = px(i)
            if dt.month != last_month and dt.day <= 7 and lx - last_lx >= 38:
                last_month = dt.month
                last_lx = lx
                parts.append(text(_month_abbr[dt.month], lx, base_y + 15, muted, 9.5, font, anchor="middle"))

    # Footer row (separate from month labels — zero overlap)
    footer_y = height - 10
    parts.append(
        text(f"{stats.get('consistency_pct', 0)}% active days", pad_left, footer_y, muted, 9.5, font)
    )
    if show_total:
        total_label = f"{total:,} contributions"
        if show_year and year_label:
            total_label = f"{total_label} in {year_label}"
        parts.append(
            text(total_label, width - pad_right, footer_y, text_color, font_size - 0.5, font, anchor="end", weight="600")
        )

    parts.append("</svg>")
    return "\n".join(parts)



def render_compare_svg(
    days: list[dict[str, Any]],
    theme: dict[str, Any],
    options: dict[str, Any],
) -> str:
    """Year-over-year comparison card showing two stacked calendar grids + delta badges."""
    bg = sanitize_color(theme.get("bg", "#0d1117"))
    border = sanitize_color(theme.get("border", "#30363d"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    levels = [sanitize_color(c) for c in theme.get("levels", ["#0e4429", "#006d32", "#26a641", "#39d353"])]
    palette = [empty] + levels[:4]
    while len(palette) < 5:
        palette.append(palette[-1])
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")
    accent = sanitize_color(theme.get("accent", palette[4]))

    cell_size = max(7, min(12, int(options.get("cell_size", 10))))
    cell_gap = max(1, min(4, int(options.get("cell_gap", 2))))
    cell_radius = float(options.get("cell_radius", theme.get("cell_radius", 2)))

    # Group normalized days by calendar year
    by_year: dict[str, list[dict[str, Any]]] = {}
    for d in days:
        yr = str(d.get("date", ""))[:4]
        if yr.isdigit():
            by_year.setdefault(yr, []).append(d)

    years_sorted = sorted(by_year.keys())
    if len(years_sorted) >= 2:
        prev_yr, curr_yr = years_sorted[-2], years_sorted[-1]
        prev_days, curr_days = by_year[prev_yr], by_year[curr_yr]
    elif len(years_sorted) == 1:
        prev_yr, curr_yr = None, years_sorted[0]
        prev_days, curr_days = [], by_year[curr_yr]
    else:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="600" height="120">'
            f'{rect(0, 0, 600, 120, bg, 12)}'
            f'{text("Load 2Y+ contributions to compare years", 300, 64, muted, 12, font, anchor="middle")}'
            f'</svg>'
        )

    curr_stats = compute_stats(curr_days)
    prev_stats = compute_stats(prev_days) if prev_days else None

    curr_weeks = group_by_weeks(curr_days)
    prev_weeks = group_by_weeks(prev_days) if prev_days else []
    max_weeks = max(len(curr_weeks), len(prev_weeks), 1)
    grid_w = max_weeks * cell_size + (max_weeks - 1) * cell_gap
    grid_h = 7 * cell_size + 6 * cell_gap

    pad_x = 20
    header_h = 46
    row_label_h = 20
    row_gap = 18
    n_rows = 2 if prev_days else 1
    total_w = max(560, pad_x * 2 + grid_w)
    total_h = header_h + n_rows * (row_label_h + grid_h) + (n_rows - 1) * row_gap + 22

    def delta_pct(curr_v: float, prev_v: float) -> str:
        if prev_v <= 0:
            return "+100%" if curr_v > 0 else "0%"
        pct = round(((curr_v - prev_v) / prev_v) * 100)
        return f"+{pct}%" if pct >= 0 else f"{pct}%"

    def delta_days(curr_v: int, prev_v: int) -> str:
        diff = curr_v - prev_v
        return f"+{diff}d" if diff >= 0 else f"{diff}d"

    defs = '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700&amp;display=swap\');</style>'
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}" role="img" aria-label="Year-over-year contribution comparison">',
        f"<title>Year-over-Year Comparison</title>",
        f"<defs>{defs}</defs>",
        rect(0, 0, total_w, total_h, bg, 12, extra=f'stroke="{esc(border)}" stroke-width="1"' if border != "transparent" else ""),
    ]

    # Header title
    title = f"{prev_yr} vs {curr_yr}" if prev_yr else f"{curr_yr} Overview"
    parts.append(text("Year-over-Year", pad_x, 23, text_color, 13, font, weight="700"))
    parts.append(text(title, pad_x + 104, 23, muted, 11, font, weight="500"))

    # Right-aligned delta badges
    if prev_stats:
        total_delta = delta_pct(curr_stats["total"], prev_stats["total"])
        streak_delta = delta_days(curr_stats["longest_streak"], prev_stats["longest_streak"])
        active_delta = delta_pct(curr_stats["active_days"], prev_stats["active_days"])
        badges = [
            ("TOTAL", total_delta, curr_stats["total"] >= prev_stats["total"]),
            ("STREAK", streak_delta, curr_stats["longest_streak"] >= prev_stats["longest_streak"]),
            ("ACTIVE", active_delta, curr_stats["active_days"] >= prev_stats["active_days"]),
        ]
        rx = total_w - pad_x
        for lbl, val, positive in reversed(badges):
            content = f"{lbl} {val}"
            bw = max(66, len(content) * 6.0 + 16)
            bx = rx - bw
            val_col = accent if positive else "#f87171"
            parts.append(rect(bx, 11, bw, 20, empty, 10, extra=f'stroke="{esc(val_col)}" stroke-opacity="0.45" stroke-width="0.9"'))
            parts.append(text(lbl, bx + 8, 24.5, muted, 8, font, weight="700"))
            parts.append(text(val, bx + bw - 8, 24.5, val_col, 9.5, font, anchor="end", weight="700"))
            rx = bx - 8
    else:
        parts.append(
            text("Tip: switch to 2Y+ to compare years", total_w - pad_x, 23, muted, 9.5, font, anchor="end")
        )

    # Render stacked year grids (most recent on top)
    rows: list[tuple[str, list[list[dict[str, Any] | None]], dict[str, Any]]] = [
        (curr_yr, curr_weeks, curr_stats)
    ]
    if prev_yr and prev_stats:
        rows.append((prev_yr, prev_weeks, prev_stats))

    y_cursor = float(header_h)
    for yr_label, yr_weeks, yr_stats in rows:
        # Row header: year pill + totals
        parts.append(rect(pad_x, y_cursor, 44, 15, accent if yr_label == curr_yr else empty, 4, extra='fill-opacity="0.18"' if yr_label == curr_yr else ""))
        parts.append(
            text(yr_label, pad_x + 22, y_cursor + 11, accent if yr_label == curr_yr else muted, 9.5, font, anchor="middle", weight="700")
        )
        summary = f"{yr_stats['total']:,} contributions · {yr_stats['active_days']} active days · {yr_stats['longest_streak']}d best"
        parts.append(text(summary, pad_x + 54, y_cursor + 11, muted, 9.5, font))

        grid_y = y_cursor + row_label_h
        for wi, wk in enumerate(yr_weeks):
            for di, day in enumerate(wk):
                if day is None:
                    continue
                x = pad_x + wi * (cell_size + cell_gap)
                y = grid_y + di * (cell_size + cell_gap)
                lvl = max(0, min(4, int(day.get("level", 0))))
                parts.append(rect(x, y, cell_size, cell_size, palette[lvl], cell_radius))

        y_cursor = grid_y + grid_h + row_gap

    parts.append("</svg>")
    return "\n".join(parts)


def generate_languages_card_svg(
    breakdown: dict[str, Any],
    theme_id: str = "classic",
    theme_overrides: dict[str, Any] | None = None,
) -> str:
    """Render a theme-matched companion card showing top languages & top repositories."""
    theme = merge_theme_overrides(get_theme(theme_id), theme_overrides)
    bg = sanitize_color(theme.get("bg", "#0d1117"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    border = sanitize_color(theme.get("border", "#30363d"))
    accent = sanitize_color(theme.get("accent", "#39d353"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")

    username = str(breakdown.get("username") or "developer")
    total_stars = int(breakdown.get("total_stars") or 0)
    languages = list(breakdown.get("languages") or [])[:6]
    repos = list(breakdown.get("repos") or [])[:4]

    width = 460
    pad = 20
    inner_w = width - pad * 2
    lang_rows = (len(languages) + 1) // 2
    header_h = 54
    bar_section_h = 26 if languages else 0
    lang_legend_h = lang_rows * 20 + (10 if lang_rows else 0)
    repos_h = (len(repos) * 26 + 22) if repos else 24
    height = header_h + bar_section_h + lang_legend_h + repos_h + 18

    defs = (
        '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700&amp;display=swap\');</style>'
        f'<clipPath id="langBarClip"><rect x="{pad}" y="{header_h}" width="{inner_w}" height="10" rx="5"/></clipPath>'
    )
    stroke_attr = f'stroke="{esc(border)}" stroke-width="1"' if border != "transparent" else ""

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Top languages and repositories for {esc(username)}">',
        f"<title>@{esc(username)} — Top Languages &amp; Repos</title>",
        f"<defs>{defs}</defs>",
        rect(0, 0, width, height, bg, 14, extra=stroke_attr),
    ]

    # Header
    parts.append(text(f"@{username}", pad, 26, text_color, 13.5, font, weight="700"))
    parts.append(text("Top Languages & Repos", pad, 41, muted, 9.5, font))

    star_label = f"{total_stars:,} stars"
    pill_w = max(68.0, 18.0 + len(star_label) * 6.0)
    parts.append(rect(width - pad - pill_w, 16, pill_w, 22, accent, 11, extra='fill-opacity="0.16"'))
    parts.append(text(star_label, width - pad - pill_w / 2, 30.5, accent, 9.5, font, anchor="middle", weight="700"))

    # Stacked proportional language bar
    y_cursor = float(header_h)
    if languages:
        parts.append(rect(pad, y_cursor, inner_w, 10, empty, 5))
        total_pct = sum(float(l.get("pct", 0)) for l in languages) or 100.0
        bx = float(pad)
        parts.append('<g clip-path="url(#langBarClip)">')
        for idx, lang in enumerate(languages):
            seg_w = (float(lang.get("pct", 0)) / total_pct) * inner_w
            if idx == len(languages) - 1:
                seg_w = (pad + inner_w) - bx
            col = sanitize_color(lang.get("color") or accent)
            parts.append(f'<rect x="{bx:.2f}" y="{y_cursor:.1f}" width="{max(0.5, seg_w):.2f}" height="10" fill="{esc(col)}"/>')
            bx += seg_w
        parts.append("</g>")
        y_cursor += 26

        # 2-column language legend
        col_w = inner_w / 2.0
        for i, lang in enumerate(languages):
            col_i = i % 2
            row_i = i // 2
            lx = pad + col_i * col_w
            ly = y_cursor + row_i * 20
            col = sanitize_color(lang.get("color") or accent)
            parts.append(f'<circle cx="{lx + 5:.1f}" cy="{ly + 4:.1f}" r="4" fill="{esc(col)}"/>')
            parts.append(text(str(lang.get("name", "Other")), lx + 15, ly + 7.5, text_color, 10.5, font, weight="600"))
            parts.append(text(f"{lang.get('pct', 0)}%", lx + col_w - 12, ly + 7.5, muted, 10, font, anchor="end"))
        y_cursor += lang_rows * 20 + 10

    # Top repositories section
    if border != "transparent":
        parts.append(
            f'<line x1="{pad}" y1="{y_cursor:.1f}" x2="{width - pad}" y2="{y_cursor:.1f}" '
            f'stroke="{esc(border)}" stroke-opacity="0.5" stroke-width="1"/>'
        )
    y_cursor += 16
    parts.append(text("TOP REPOSITORIES", pad, y_cursor, muted, 8.5, font, weight="700", extra='letter-spacing="0.8"'))
    y_cursor += 10

    if not repos:
        parts.append(text("No public non-fork repositories found.", pad, y_cursor + 10, muted, 10, font))
    else:
        for repo in repos:
            ry = y_cursor
            parts.append(rect(pad, ry, inner_w, 22, empty, 6))
            col = sanitize_color(repo.get("language_color") or accent)
            parts.append(f'<circle cx="{pad + 10}" cy="{ry + 11:.1f}" r="3.2" fill="{esc(col)}"/>')
            parts.append(text(str(repo.get("name", ""))[:30], pad + 20, ry + 14.5, text_color, 10.5, font, weight="600"))
            parts.append(text(f"★ {int(repo.get('stars', 0)):,}", width - pad - 10, ry + 14.5, accent, 10, font, anchor="end", weight="600"))
            y_cursor += 26

    parts.append("</svg>")
    return "\n".join(parts)


RENDERERS = {
    "calendar": render_calendar_svg,
    "compact": render_compact_svg,
    "circular": render_circular_svg,
    "bars": render_bars_svg,
    "pixel": render_pixel_svg,
    "timeline": render_timeline_svg,
    "compare": render_compare_svg,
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

    # Compute stats once and inject into options so every renderer can use them
    if "stats" not in options:
        options["stats"] = compute_stats(days)

    renderer = RENDERERS.get(visualization_type, render_calendar_svg)
    return renderer(days, theme, options)


def generate_badge_svg(
    stats: dict[str, Any],
    kind: str = "rank",
    theme_id: str = "classic",
    theme_overrides: dict[str, Any] | None = None,
    custom_value: str | None = None,
) -> str:
    """Render a compact standalone theme-matched achievement badge SVG.

    Supported `kind` values: rank | streak | peak | weekend | consistency | total | score
    """
    theme = merge_theme_overrides(get_theme(theme_id), theme_overrides)
    bg = sanitize_color(theme.get("bg", "#0d1117"))
    empty = sanitize_color(theme.get("empty", "#161b22"))
    border = sanitize_color(theme.get("border", "#30363d"))
    accent = sanitize_color(theme.get("accent", "#39d353"))
    text_color = sanitize_color(theme.get("text", "#e6edf3"))
    muted = sanitize_color(theme.get("text_muted", "#7d8590"))
    font = theme.get("font_family", "sans-serif")

    peak_count = (stats.get("peak_day") or {}).get("count", 0)
    weekend_pct = round(float(stats.get("weekend_ratio", 0.0)) * 100)

    badge_map: dict[str, tuple[str, str, str]] = {
        "rank": (stats.get("rank_icon", "wand"), "RANK", f"{stats.get('rank_name', 'Lurker')} Lv.{stats.get('level', 1)}"),
        "streak": ("flame", "STREAK", f"{stats.get('longest_streak', 0)}d best"),
        "peak": ("zap", "PEAK DAY", f"{peak_count:,}"),
        "weekend": ("calendar", "WEEKEND", f"{weekend_pct}% warrior" if weekend_pct >= 25 else f"{weekend_pct}%"),
        "consistency": ("trophy", "ACTIVE", f"{stats.get('consistency_pct', 0)}%"),
        "total": ("code", "COMMITS", f"{stats.get('total', 0):,}"),
        "score": ("trophy", "HIGH SCORE", str(custom_value or "0")[:16]),
    }
    icon_name, label, value = badge_map.get(kind.lower(), badge_map["rank"])

    h = 28.0
    left_w = max(68.0, 28.0 + len(label) * 6.2)
    right_w = max(56.0, 20.0 + len(value) * 6.5)
    total_w = int(round(left_w + right_w))

    defs = (
        '<style>@import url(\'https://fonts.googleapis.com/css2?family=Nunito:wght@600;700&amp;display=swap\');</style>'
        f'<clipPath id="badgeClip"><rect width="{total_w}" height="{h:.0f}" rx="8"/></clipPath>'
    )
    stroke_attr = f'stroke="{esc(border)}" stroke-width="1"' if border != "transparent" else ""

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h:.0f}" '
        f'viewBox="0 0 {total_w} {h:.0f}" role="img" aria-label="{esc(label)}: {esc(value)}">',
        f"<title>{esc(label)}: {esc(value)}</title>",
        f"<defs>{defs}</defs>",
        f'<g clip-path="url(#badgeClip)">',
        f'<rect x="0" y="0" width="{left_w:.1f}" height="{h:.0f}" fill="{esc(empty)}"/>',
        f'<rect x="{left_w:.1f}" y="0" width="{right_w:.1f}" height="{h:.0f}" fill="{esc(accent)}" fill-opacity="0.22"/>',
        _svg_icon(icon_name, 8.5, (h - 12) / 2.0, 12, accent),
        text(label, 25.0, 17.5, muted, 9.5, font, weight="700", extra='letter-spacing="0.6"'),
        text(value, left_w + right_w / 2.0, 17.5, text_color, 10.5, font, anchor="middle", weight="700"),
        "</g>",
        f'<rect x="0.5" y="0.5" width="{total_w - 1}" height="{h - 1:.0f}" rx="8" fill="none" {stroke_attr}/>',
        "</svg>",
    ]
    return "\n".join(parts)
