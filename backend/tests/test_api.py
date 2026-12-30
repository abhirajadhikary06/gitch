"""API integration tests (no live GitHub calls)."""
from app.heatmaps.engine import generate_heatmap_svg


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json["status"] == "ok"


def test_api_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json["version"] == "1.0.0"


def test_list_themes(client):
    r = client.get("/api/v1/themes")
    assert r.status_code == 200
    assert r.json["ok"] is True
    assert len(r.json["themes"]) >= 10


def test_generate_endpoint(client):
    days = [{"date": f"2024-01-{i:02d}", "count": i % 5} for i in range(1, 28)]
    r = client.post(
        "/api/v1/heatmaps/generate",
        json={"days": days, "theme_id": "ocean_blue", "visualization_type": "calendar"},
    )
    assert r.status_code == 200
    assert r.json["ok"] is True
    assert r.json["svg"].startswith("<svg")


def test_markdown_export(client):
    r = client.get("/api/v1/exports/markdown?username=octocat&theme=classic")
    assert r.status_code == 200
    assert "octocat" in r.json["markdown"]
    assert ".svg" in r.json["url"]
