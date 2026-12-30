"""Unit tests for the SVG generation engine."""
from datetime import date, timedelta

from app.heatmaps.engine import (
    generate_heatmap_svg,
    normalize_calendar,
    group_by_weeks,
    render_calendar_svg,
)
from app.themes.presets import THEMES, get_theme, list_themes


def _sample_days(n: int = 28, start: date | None = None) -> list[dict]:
    start = start or date(2024, 1, 1)
    days = []
    for i in range(n):
        d = start + timedelta(days=i)
        count = (i * 3) % 12
        days.append({"date": d.isoformat(), "count": count})
    return days


def test_normalize_calendar():
    raw = [{"date": "2024-06-01", "contributionCount": 5}, {"date": "2024-06-02", "count": 0}]
    out = normalize_calendar(raw)
    assert len(out) == 2
    assert out[0]["count"] == 5
    assert out[0]["level"] >= 1
    assert out[1]["level"] == 0


def test_group_by_weeks():
    days = _sample_days(21)
    weeks = group_by_weeks(normalize_calendar(days))
    assert len(weeks) >= 3
    for week in weeks:
        assert len(week) == 7


def test_generate_calendar_svg():
    days = _sample_days(60)
    svg = generate_heatmap_svg(days, theme_id="classic", visualization_type="calendar")
    assert svg.startswith("<svg")
    assert "</svg>" in svg
    assert 'xmlns="http://www.w3.org/2000/svg"' in svg
    assert "role=\"img\"" in svg


def test_all_themes_render():
    days = _sample_days(30)
    for theme_id in THEMES:
        svg = generate_heatmap_svg(days, theme_id=theme_id, visualization_type="calendar")
        assert svg.startswith("<svg"), f"Theme {theme_id} failed"
        assert "rect" in svg


def test_all_visualization_types():
    days = _sample_days(40)
    for viz in ("calendar", "compact", "circular", "bars", "pixel", "timeline"):
        svg = generate_heatmap_svg(days, theme_id="classic", visualization_type=viz)
        assert svg.startswith("<svg"), f"Viz {viz} failed"


def test_theme_overrides():
    days = _sample_days(14)
    svg = generate_heatmap_svg(
        days,
        theme_id="classic",
        theme_overrides={"bg": "#ff0000", "cell_radius": 8},
    )
    assert "#ff0000" in svg or "ff0000" in svg


def test_list_themes():
    themes = list_themes()
    assert len(themes) >= 15
    ids = {t["id"] for t in themes}
    assert "classic" in ids
    assert "neon_glow" in ids
    assert "cyberpunk" in ids


def test_empty_days():
    svg = generate_heatmap_svg([], theme_id="minimal")
    assert svg.startswith("<svg")


def test_svg_escapes_user_input():
    days = [{"date": "2024-01-01", "count": 1}]
    svg = generate_heatmap_svg(
        days,
        options={"username": '<script>alert(1)</script>', "title": 'Foo & Bar "baz"'},
    )
    assert "<script>" not in svg
    assert "&amp;" in svg or "Foo" in svg
