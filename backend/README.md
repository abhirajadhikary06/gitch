# Gitch Backend

Flask REST API + SVG generation engine for **Gitch** — the GitHub contribution heatmap studio.

## Quick start (local, SQLite)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env
# Optional: set GITHUB_TOKEN for higher rate limits
python run.py
```

API: http://localhost:5000  
Health: http://localhost:5000/health

## Key endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/contributions/<username>` | Fetch contribution calendar |
| GET | `/api/v1/themes` | List built-in themes |
| POST | `/api/v1/heatmaps/generate` | Generate SVG from days + config |
| GET | `/api/v1/heatmaps/preview/<username>` | Fetch + generate in one call |
| GET | `/heatmap/<username>.svg` | **Public embeddable SVG** |
| GET | `/heatmap/<username>.png` | Public PNG (requires cairosvg) |
| GET | `/api/v1/exports/markdown?username=` | Markdown embed snippet |
| CRUD | `/api/v1/designs` | Saved designs |

## SVG engine

```python
from app.heatmaps.engine import generate_heatmap_svg

svg = generate_heatmap_svg(
    contribution_days=[{"date": "2024-01-01", "count": 5}, ...],
    theme_id="neon_glow",
    visualization_type="calendar",  # calendar|compact|circular|bars|pixel|timeline
    options={"cell_size": 12, "show_legend": True},
    theme_overrides={"primary": "#ff00aa"},
)
```

## Tests

```bash
pytest tests/ -v
```

## Production

```bash
gunicorn -b 0.0.0.0:5000 -w 4 wsgi:app
```

Or use Docker Compose from the repo root.
