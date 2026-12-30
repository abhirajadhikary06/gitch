# Gitch

**Your contributions. Your colors. Your style.**

Gitch is a customizable GitHub contribution heatmap studio. Transform your contribution activity into beautiful, personalized visualizations and embed them in READMEs, portfolios, and sites.

![Gitch](https://img.shields.io/badge/Gitch-heatmap%20studio-39d353?style=flat-square)

## Features

- **Real GitHub data** — fetches your actual contribution calendar via the GitHub GraphQL API
- **16+ distinct themes** — Classic, Neon Glow, Terminal Green, Cyberpunk, Aurora, Glassmorphism, and more
- **Multiple visualizations** — Calendar grid, compact, pixel, bars, circular, timeline
- **Live design studio** — interactive editor with instant preview
- **Export** — SVG, PNG, Markdown embed snippet
- **Public embed URLs** — `https://your-domain/heatmap/username.svg?theme=neon_glow`
- **Saved designs** — persist and share configurations

## Quick start

### Backend (Flask)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Optional but recommended: set GITHUB_TOKEN in .env for higher rate limits
python run.py
```

API runs at http://localhost:5000

### Frontend (Next.js)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Studio at http://localhost:3000/studio

### Docker Compose

```bash
export GITHUB_TOKEN=ghp_your_token   # optional
docker compose up --build
```

## Architecture

```
gitch/
├── backend/                 # Flask REST API + SVG engine
│   ├── app/
│   │   ├── heatmaps/        # SVG generation engine (framework-agnostic)
│   │   ├── github/          # GitHub GraphQL client
│   │   ├── contributions/   # Fetch, normalize, cache
│   │   ├── themes/          # Built-in theme presets
│   │   ├── designs/         # Saved design CRUD
│   │   ├── exports/         # Markdown / embed helpers
│   │   └── models/          # SQLAlchemy models
│   ├── tests/
│   └── requirements.txt
├── frontend/                # Next.js App Router + Tailwind
│   ├── app/
│   │   ├── page.tsx         # Landing
│   │   └── studio/          # Interactive design studio
│   └── components/
└── docker-compose.yml
```

## SVG embedding

```markdown
[![my contributions](http://localhost:5000/heatmap/USERNAME.svg?theme=classic)](http://localhost:3000)
```

Query params: `theme`, `type` (calendar|compact|pixel|bars|circular|timeline), `cell_size`, `show_legend`, etc.

## Themes

| ID | Name |
|----|------|
| classic | Classic GitHub |
| minimal | Minimal |
| neon_glow | Neon Glow |
| retro_pixel | Retro Pixel |
| terminal_green | Terminal Green |
| monochrome | Monochrome |
| ocean_blue | Ocean Blue |
| sunset_gradient | Sunset Gradient |
| cyberpunk | Cyberpunk |
| pastel | Pastel |
| forest | Forest |
| aurora | Aurora |
| glassmorphism | Glassmorphism |
| material | Material |
| high_contrast | High Contrast |
| custom_gradient | Custom Gradient |

## API overview

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/contributions/<user>` | Contribution calendar |
| `GET /api/v1/themes` | List themes |
| `POST /api/v1/heatmaps/generate` | Generate SVG from data |
| `GET /heatmap/<user>.svg` | Public embeddable SVG |
| `GET /api/v1/exports/markdown` | Markdown snippet |

## Development priorities implemented

1. Project structure & environment
2. GitHub contribution retrieval (GraphQL)
3. Contribution normalization & caching
4. SVG generation engine (independent of Flask)
5. 16 built-in themes with distinct identities
6. Interactive frontend studio
7. Export (SVG download, Markdown, public URL)
8. Public embedding endpoints
9. Saved designs API
10. Unit tests for SVG engine + API health/theme/generate tests

## Notes on GitHub API

- Contribution calendars are fetched via the **GraphQL** `contributionsCollection` API.
- Without a token, unauthenticated rate limits are low (~60/hour). Set `GITHUB_TOKEN`.
- Data is cached in the database; use `?refresh=true` to force re-fetch.
- Gitch never fabricates contribution counts.

## License

MIT
