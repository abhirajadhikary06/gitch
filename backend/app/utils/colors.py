"""Color utilities and validation for SVG generation."""
from __future__ import annotations

import re
from typing import Sequence

HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
RGB_RE = re.compile(
    r"^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(?:\s*,\s*(0|1|0?\.\d+))?\s*\)$"
)


def is_valid_color(value: str) -> bool:
    if not value or not isinstance(value, str):
        return False
    v = value.strip()
    if HEX_RE.match(v):
        return True
    if RGB_RE.match(v):
        return True
    # Named SVG colors (subset for safety)
    named = {
        "none", "transparent", "black", "white", "red", "green", "blue",
        "yellow", "cyan", "magenta", "gray", "grey", "orange", "purple",
        "pink", "brown", "navy", "teal", "lime", "olive", "maroon", "silver",
        "gold", "indigo", "violet", "coral", "salmon", "khaki", "azure",
    }
    return v.lower() in named


def sanitize_color(value: str, fallback: str = "#161b22") -> str:
    if is_valid_color(value):
        return value.strip()
    return fallback


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) >= 6:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return 0, 0, 0


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"


def lerp_color(c1: str, c2: str, t: float) -> str:
    """Linear interpolate between two hex colors. t in [0,1]."""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return rgb_to_hex(r, g, b)


def build_intensity_scale(
    empty: str,
    levels: Sequence[str],
    count: int = 5,
) -> list[str]:
    """Return a list of colors for contribution levels 0..count-1."""
    if not levels:
        return [empty] + ["#239a3b"] * (count - 1)
    scale = [sanitize_color(empty)]
    for i in range(1, count):
        idx = min(i - 1, len(levels) - 1)
        scale.append(sanitize_color(levels[idx]))
    return scale


def level_from_count(count: int, thresholds: Sequence[int] | None = None) -> int:
    """Map contribution count to intensity level 0-4 (GitHub style)."""
    if thresholds is None:
        thresholds = [1, 3, 6, 10]
    if count <= 0:
        return 0
    for i, t in enumerate(thresholds):
        if count < t:
            return i
    return len(thresholds)
