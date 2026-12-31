"""Tests for new Gitch features: OAuth status, PNG export, badges, languages card, ETag, and design tokens."""
from __future__ import annotations

from unittest.mock import patch

from app.heatmaps.engine import (
    compute_stats,
    generate_badge_svg,
    generate_heatmap_svg,
    generate_languages_card_svg,
)
from app.heatmaps.routes import _svg_response
from app.themes.presets import list_themes


def test_winter_theme_present_and_renders():
    ids = {t["id"] for t in list_themes()}
    assert "winter" in ids
    assert len(ids) >= 17

    days = [
        {"date": f"2026-12-{i:02d}", "count": (i % 6) * 4, "level": i % 5}
        for i in range(1, 22)
    ]
    svg = generate_heatmap_svg(days, "winter", "calendar")
    assert "winterSkyGrad" in svg
    assert "% chill" in svg


def test_auth_status_and_unconfigured_login(client):
    res = client.get("/api/v1/auth/status")
    assert res.status_code == 200
    body = res.get_json()
    assert body["ok"] is True
    assert body["authenticated"] is False

    me = client.get("/api/v1/auth/me")
    assert me.status_code == 401

    login = client.get("/api/v1/auth/github/login")
    assert login.status_code in (302, 501)


def test_export_png_validation(client):
    res = client.post("/api/v1/exports/png", json={"svg": ""})
    assert res.status_code == 400


def test_score_badge_endpoint_returns_svg_with_etag(client):
    res = client.get("/heatmap/octocat/badge.svg?kind=score&score=1250&theme=cyberpunk")
    assert res.status_code == 200
    assert "image/svg+xml" in res.headers.get("Content-Type", "")
    assert "ETag" in res.headers
    text = res.get_data(as_text=True)
    assert "HIGH SCORE" in text
    assert "1250" in text

    res_304 = client.get(
        "/heatmap/octocat/badge.svg?kind=score&score=1250&theme=cyberpunk",
        headers={"If-None-Match": res.headers["ETag"]},
    )
    assert res_304.status_code == 304


def test_languages_card_endpoint_mocked(client):
    fake = {
        "username": "torvalds",
        "total_stars": 185000,
        "languages": [
            {"name": "C", "color": "#555555", "count": 10, "pct": 80.0},
            {"name": "Shell", "color": "#89e051", "count": 2, "pct": 20.0},
        ],
        "repos": [
            {"name": "linux", "stars": 180000, "language_color": "#555555"},
        ],
    }
    with patch("app.heatmaps.routes.GitHubClient") as mock_cls:
        mock_cls.return_value.__enter__.return_value.get_top_languages_and_repos.return_value = fake
        res = client.get("/heatmap/torvalds/languages.svg?theme=classic")
    assert res.status_code == 200
    assert "ETag" in res.headers
    body = res.get_data(as_text=True)
    assert "linux" in body
    assert "185,000 stars" in body


def test_svg_response_etag_304(app):
    with app.test_request_context("/heatmap/demo.svg"):
        r1 = _svg_response("<svg></svg>")
        assert r1.status_code == 200
        etag = r1.headers["ETag"]
    with app.test_request_context("/heatmap/demo.svg", headers={"If-None-Match": etag}):
        r2 = _svg_response("<svg></svg>")
        assert r2.status_code == 304


def test_design_owner_token_protection(client):
    create_res = client.post(
        "/api/v1/designs",
        json={
            "github_username": "octocat",
            "name": "My Theme",
            "theme_id": "classic",
            "visualization_type": "calendar",
            "config": {"cell_size": 12},
        },
    )
    assert create_res.status_code == 201
    created = create_res.get_json()
    public_id = created["design"]["public_id"]
    token = created["edit_token"]
    assert token

    # Missing token must be rejected
    assert client.patch(f"/api/v1/designs/{public_id}", json={"name": "Hacked"}).status_code == 403
    assert client.delete(f"/api/v1/designs/{public_id}").status_code == 403

    # Invalid token must be rejected
    assert client.delete(
        f"/api/v1/designs/{public_id}", headers={"X-Design-Token": "invalid"}
    ).status_code == 403

    # Valid token succeeds
    ok_patch = client.patch(
        f"/api/v1/designs/{public_id}",
        json={"name": "Renamed"},
        headers={"X-Design-Token": token},
    )
    assert ok_patch.status_code == 200
    assert ok_patch.get_json()["design"]["name"] == "Renamed"

    ok_del = client.delete(
        f"/api/v1/designs/{public_id}",
        headers={"X-Design-Token": token},
    )
    assert ok_del.status_code == 200


def test_badge_and_languages_engine_helpers():
    stats = compute_stats([{"date": "2026-12-01", "count": 12}])
    for kind in ("rank", "streak", "peak", "weekend", "consistency", "total"):
        svg = generate_badge_svg(stats, kind=kind, theme_id="classic")
        assert "<svg" in svg
    card = generate_languages_card_svg(
        {"username": "demo", "total_stars": 42, "languages": [], "repos": []},
        theme_id="classic",
    )
    assert "@demo" in card
