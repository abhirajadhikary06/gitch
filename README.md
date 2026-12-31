# Gitch

**Your contributions. Your colors. Your style.**

Gitch is a customizable GitHub contribution heatmap studio. Transform your contribution activity into gamified, theme-matched visualizations, play theme-specific mini-games right inside the Studio, and embed live SVGs, badges, and language cards in your README.

![Gitch](https://img.shields.io/badge/Gitch-heatmap%20studio-22c55e?style=flat-square)

## Features

- **Real GitHub data** — fetches contribution calendars and top repositories via the GitHub GraphQL API (`1Y–5Y` ranges, optional private contributions via GitHub OAuth)
- **17 gamified themes** — every theme has its own distinct visual identity, SVG HUD, and **unique playable arcade game** inside the Studio
- **7 visualization styles** — `calendar`, `compact`, `pixel`, `bars`, `circular`, `timeline`, and year-over-year `compare`
- **Live design studio** — collapsible sidebars, mobile slide-over drawers, live custom color & glow controls, saved custom presets, optional card header/tagline, and global **Animate SVG** toggle
- **Live Canvas tabs** — preview **Heatmap**, **Badges**, and **Top Languages & Repos Card** right inside Studio
- **Export & README embeds** — download **SVG** or **PNG (2x)**, copy synced Markdown or adaptive dark/light `<picture>` snippets, and generate shareable links (`/design/[public_id]` & `/gallery`)
- **Production-ready backend** — Redis caching with graceful fallback, strong `ETag` / `304 Not Modified` SVG responses, signed `X-Design-Token` ownership protection for saved designs, and PostgreSQL CI

## Quick start

### Backend (Flask)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Optional: set GITHUB_TOKEN for higher rate limits
# Optional: set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET for GitHub OAuth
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

- Landing: http://localhost:3000
- Studio: http://localhost:3000/studio
- Gallery: http://localhost:3000/gallery

### Docker Compose

```bash
export GITHUB_TOKEN=ghp_your_token   # optional
docker compose up --build
```

## Themes & Playable Arcade Games

| ID | Name | Gamified Visual | Arcade Game |
|----|------|-----------------|-------------|
| `classic` | Classic GitHub | Achievement badges & rank HUD | Commit Push Sprint |
| `minimal` | Minimal | Clean zen focus layout | Zen Timing Ring |
| `neon_glow` | Neon Glow | Circuit traces & Charge % bar | Circuit Snake |
| `retro_pixel` | Retro Pixel | 8-bit dungeon/coin/chest tiles & pixel crown | Asteroid Dodger |
| `terminal_green` | Terminal Green | ASCII density (`· ░ ▒ ▓ █`), scanlines & blinking cursor | CLI Speedrun |
| `monochrome` | Monochrome | High-contrast monochrome log | Film Shutter Focus |
| `ocean_blue` | Ocean Blue | Depth zones, bubbles, wave crests & `Depth: Xm` | Bubble Pop |
| `sunset_gradient` | Sunset Gradient | Horizon glow, sun motif & Golden Hour tier | Flappy Sun |
| `cyberpunk` | Cyberpunk | Glitch brackets, pulsing peak cells & `SYS_LOAD` | Netrunner Hex Breach |
| `pastel` | Pastel | Sparkle stamps, washi borders & cozy milestones | Cozy Lights Out |
| `forest` | Forest | Soil → sprout → canopy & campfire streak marker | Sprout Guardian |
| `aurora` | Aurora | Translucent sky ribbons & Kp-Index meter | Aurora Simon |
| `glassmorphism` | Glassmorphism | Sheen border & rarity card (`Frost` → `Iridescent`) | Prism Pair Match |
| `material` | Material | Scaled drop-shadow elevation & stat chips | 2048 Elevation Merge |
| `high_contrast` | High Contrast | Accessible shapes (`●`, `/`, `+`, `■`) & scoreboard | Shape Matcher |
| `winter` | Winter | Snowfall sky, crystal flakes & `Flurry` → `Blizzard` | Snowflake Catcher |
| `custom_gradient` | Custom Gradient | Primary-driven Mastery bar & `I–V` tier pips | Palette Eye Test |

## SVG Embedding

```markdown
[![my contributions](http://localhost:5000/heatmap/USERNAME.svg?theme=neon_glow&type=calendar&show_year=1)](http://localhost:3000)
```

Supported query params include `theme`, `type` (`calendar|compact|pixel|bars|circular|timeline|compare`), `years`, `cell_size`, `cell_gap`, `cell_radius`, `show_month_labels`, `show_weekday_labels`, `show_legend`, `show_total`, `show_year`, `show_hud`, `show_header`, `tagline`, `animate`, `primary`, `secondary`, `bg`, `show_glow`, `glow_color`, and `glow_blur`.

## API Overview

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/contributions/<user>` | Multi-year contribution calendar (`?years=1..5&refresh=true&include_private=true`) |
| `GET /api/v1/themes` | List all 17 built-in themes |
| `POST /api/v1/heatmaps/generate` | Generate SVG + stats from contribution data |
| `GET /heatmap/<user>.svg` | Public embeddable SVG (with `ETag` / `304`) |
| `GET /heatmap/<user>/badge.svg` | Standalone badge SVG (`?kind=rank\|streak\|peak\|weekend\|consistency\|total\|score`) |
| `GET /heatmap/<user>/languages.svg` | Top languages & repositories companion card |
| `POST /api/v1/exports/png` | Rasterize SVG to optimized PNG (`scale=1..4`) |
| `GET/POST/PATCH/DELETE /api/v1/designs` | Saved designs CRUD (`X-Design-Token` required for `PATCH`/`DELETE`) |
| `GET /api/v1/auth/status` | Check OAuth config & active signed session |
| `GET /api/v1/auth/github/login` | Start GitHub OAuth (`?private=1` for private repos) |

## Running Tests

```bash
cd backend
pytest tests/ -v --tb=short
```

## Notes on GitHub API

- Contribution calendars and repository breakdowns use the **GitHub GraphQL** API.
- Set `GITHUB_TOKEN` in `backend/.env` for higher rate limits.
- Public SVG endpoints return `ETag` headers and support `If-None-Match` (`304 Not Modified`).
- Gitch never fabricates contribution counts.

## License

MIT
