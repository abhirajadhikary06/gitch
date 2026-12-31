"""Heatmap generation and public SVG embedding routes."""
from __future__ import annotations

import hashlib
import io
from flask import Blueprint, request, jsonify, Response, make_response
from app.extensions import rate_limit
from app.heatmaps.engine import (
    generate_heatmap_svg,
    generate_badge_svg,
    generate_languages_card_svg,
    compute_stats,
)
from app.contributions.services import ContributionService
from app.github.client import GitHubAPIError, GitHubClient
from app.themes.presets import get_theme, list_themes
from app.config import get_settings

bp = Blueprint("heatmaps", __name__)
public_bp = Blueprint("public_heatmaps", __name__)


def _parse_options(args) -> dict:
    def b(key, default=False):
        v = args.get(key)
        if v is None:
            return default
        return str(v).lower() in ("1", "true", "yes", "on")

    def i(key, default):
        try:
            return int(args.get(key, default))
        except (TypeError, ValueError):
            return default

    return {
        "cell_size": i("cell_size", 12),
        "cell_gap": i("cell_gap", 3),
        "cell_radius": i("cell_radius", 2),
        "show_month_labels": b("show_month_labels", True),
        "show_weekday_labels": b("show_weekday_labels", True),
        "show_legend": b("show_legend", True),
        "show_total": b("show_total", True),
        "show_year": b("show_year", False),
        "show_hud": b("show_hud", True),
        "show_header": b("show_header", False),
        "tagline": args.get("tagline") or "",
        "animate": b("animate", False),
        "orientation": args.get("orientation", "horizontal"),
        "username": args.get("username"),
        "title": args.get("title"),
    }


def _parse_overrides(args) -> dict:
    overrides = {}
    for key in ("bg", "empty", "text", "text_muted", "border", "accent", "primary", "secondary", "font_family", "glow_color"):
        if args.get(key):
            overrides[key] = args.get(key)
    if args.get("levels"):
        # comma-separated
        overrides["levels"] = [c.strip() for c in args.get("levels").split(",") if c.strip()]
    for key in ("cell_radius", "cell_gap", "font_size", "glow_blur"):
        if args.get(key) is not None:
            try:
                overrides[key] = float(args.get(key))
            except ValueError:
                pass
    if args.get("show_glow") is not None:
        overrides["show_glow"] = str(args.get("show_glow")).lower() in ("1", "true", "yes")
    return overrides


@bp.post("/generate")
@rate_limit("60 per minute")
def generate():
    """Generate SVG from provided contribution data + config (JSON body)."""
    body = request.get_json(silent=True) or {}
    days = body.get("days") or []
    theme_id = body.get("theme_id") or body.get("theme") or "classic"
    viz = body.get("visualization_type") or body.get("type") or "calendar"
    options = body.get("options") or {}
    overrides = body.get("theme_overrides") or body.get("overrides") or {}

    if not days:
        return jsonify({"ok": False, "error": "days array is required"}), 400

    try:
        from app.heatmaps.engine import normalize_calendar
        norm_days = normalize_calendar(days)
        stats = compute_stats(norm_days)
        options["stats"] = stats
        svg = generate_heatmap_svg(
            contribution_days=days,
            theme_id=theme_id,
            visualization_type=viz,
            options=options,
            theme_overrides=overrides,
        )
        return jsonify({"ok": True, "svg": svg, "stats": stats})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@bp.get("/preview/<username>")
@rate_limit("30 per minute")
def preview(username: str):
    """Fetch contributions + generate SVG preview in one call."""
    theme_id = request.args.get("theme", "classic")
    viz = request.args.get("type", "calendar")
    years = request.args.get("years", 1, type=int)
    years = max(1, min(years, 3))
    options = _parse_options(request.args)
    options["username"] = username
    overrides = _parse_overrides(request.args)

    try:
        svc = ContributionService()
        data = svc.fetch_and_cache(username, years=years)
        from app.heatmaps.engine import normalize_calendar
        norm_days = normalize_calendar(data["days"])
        stats = compute_stats(norm_days)
        options["stats"] = stats
        svg = generate_heatmap_svg(
            contribution_days=data["days"],
            theme_id=theme_id,
            visualization_type=viz,
            options=options,
            theme_overrides=overrides,
        )
        return jsonify({
            "ok": True,
            "svg": svg,
            "stats": stats,
            "meta": {
                "username": data["username"],
                "total_contributions": data["total_contributions"],
                "cached": data.get("cached", False),
            },
        })
    except GitHubAPIError as e:
        status = 429 if e.rate_limited else (e.status_code or 502)
        return jsonify({"ok": False, "error": str(e)}), status
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


# ---------------------------------------------------------------------------
# Public embedding endpoints — cacheable, no auth
# ---------------------------------------------------------------------------

def _svg_response(svg: str, cache_control: str = "public, max-age=3600, s-maxage=3600"):
    """Return an SVG response with strong ETag and 304 Not Modified handling."""
    etag = f'"{hashlib.sha256(svg.encode("utf-8")).hexdigest()[:32]}"'
    if_none_match = request.headers.get("If-None-Match", "")
    if if_none_match:
        candidates = [c.strip() for c in if_none_match.split(",")]
        if etag in candidates or "*" in candidates or etag.strip('"') in [c.strip('W/"') for c in candidates]:
            resp = make_response("", 304)
            resp.headers["ETag"] = etag
            resp.headers["Cache-Control"] = cache_control
            resp.headers["Access-Control-Allow-Origin"] = "*"
            return resp

    resp = make_response(svg, 200)
    resp.headers["Content-Type"] = "image/svg+xml; charset=utf-8"
    resp.headers["ETag"] = etag
    resp.headers["Cache-Control"] = cache_control
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


@public_bp.get("/<username>.svg")
@rate_limit("120 per minute")
def public_svg(username: str):
    """Dynamic public SVG for README embedding."""
    theme_id = request.args.get("theme", "classic")
    viz = request.args.get("type", "calendar")
    years = request.args.get("years", 1, type=int)
    years = max(1, min(years, 2))
    options = _parse_options(request.args)
    options["username"] = username
    overrides = _parse_overrides(request.args)

    try:
        svc = ContributionService()
        data = svc.fetch_and_cache(username, years=years)
        svg = generate_heatmap_svg(
            contribution_days=data["days"],
            theme_id=theme_id,
            visualization_type=viz,
            options=options,
            theme_overrides=overrides,
        )
        return _svg_response(svg, "public, max-age=3600, s-maxage=3600")
    except GitHubAPIError as e:
        # Return a minimal error SVG so README doesn't break
        err_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="40">'
            f'<text x="10" y="25" fill="#f85149" font-family="sans-serif" font-size="12">'
            f'gitch: {str(e)[:80]}</text></svg>'
        )
        status = 429 if e.rate_limited else 404
        resp = make_response(err_svg, status)
        resp.headers["Content-Type"] = "image/svg+xml; charset=utf-8"
        resp.headers["Cache-Control"] = "public, max-age=60"
        return resp
    except Exception:
        err_svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="40">'
            '<text x="10" y="25" fill="#f85149" font-family="sans-serif" font-size="12">'
            "gitch: unable to generate heatmap</text></svg>"
        )
        resp = make_response(err_svg, 500)
        resp.headers["Content-Type"] = "image/svg+xml; charset=utf-8"
        return resp



@public_bp.get("/<username>.png")
@rate_limit("60 per minute")
def public_png(username: str):
    """PNG export via CairoSVG (optional dependency)."""
    theme_id = request.args.get("theme", "classic")
    viz = request.args.get("type", "calendar")
    options = _parse_options(request.args)
    options["username"] = username
    overrides = _parse_overrides(request.args)

    try:
        svc = ContributionService()
        data = svc.fetch_and_cache(username, years=1)
        svg = generate_heatmap_svg(
            contribution_days=data["days"],
            theme_id=theme_id,
            visualization_type=viz,
            options=options,
            theme_overrides=overrides,
        )
        try:
            import cairosvg
            png_bytes = cairosvg.svg2png(bytestring=svg.encode("utf-8"), output_width=None)
        except ImportError:
            return jsonify({"ok": False, "error": "PNG export requires cairosvg"}), 501

        resp = make_response(png_bytes)
        resp.headers["Content-Type"] = "image/png"
        resp.headers["Cache-Control"] = "public, max-age=3600"
        resp.headers["Access-Control-Allow-Origin"] = "*"
        return resp
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@public_bp.get("/<username>/badge.svg")
@rate_limit("120 per minute")
def public_badge_svg(username: str):
    """Standalone theme-matched achievement badge SVG for GitHub READMEs."""
    kind = request.args.get("kind", "rank")
    theme_id = request.args.get("theme", "classic")
    years = max(1, min(request.args.get("years", 1, type=int), 5))
    custom_score = request.args.get("score")
    overrides = _parse_overrides(request.args)

    try:
        if kind.lower() == "score" and custom_score is not None:
            svg = generate_badge_svg(
                stats={},
                kind="score",
                theme_id=theme_id,
                theme_overrides=overrides,
                custom_value=custom_score,
            )
            return _svg_response(svg, "public, max-age=300")
        svc = ContributionService()
        data = svc.fetch_and_cache(username, years=years)
        stats = compute_stats(data["days"])
        svg = generate_badge_svg(
            stats=stats,
            kind=kind,
            theme_id=theme_id,
            theme_overrides=overrides,
        )
        return _svg_response(svg, "public, max-age=3600")
    except Exception as e:
        err_svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="220" height="28">'
            f'<rect width="220" height="28" rx="8" fill="#161b22"/>'
            f'<text x="12" y="18" fill="#f85149" font-family="sans-serif" font-size="11">gitch badge error</text></svg>'
        )
        resp = make_response(err_svg, 500)
        resp.headers["Content-Type"] = "image/svg+xml; charset=utf-8"
        return resp


@public_bp.get("/<username>/languages.svg")
@rate_limit("60 per minute")
def public_languages_card(username: str):
    """Theme-matched companion SVG card showing top languages & repositories."""
    theme_id = request.args.get("theme", "classic")
    overrides = _parse_overrides(request.args)
    clean_user = username.strip().lstrip("@").lower()

    try:
        from app.cache.redis_cache import get_cache

        cache = get_cache()
        cache_key = f"gitch:langs:{clean_user}"
        breakdown = cache.get_json(cache_key)
        if not breakdown:
            with GitHubClient() as client:
                breakdown = client.get_top_languages_and_repos(clean_user)
            cache.set_json(cache_key, breakdown, ttl_seconds=3600)

        svg = generate_languages_card_svg(
            breakdown=breakdown,
            theme_id=theme_id,
            theme_overrides=overrides,
        )
        return _svg_response(svg, "public, max-age=3600")
    except Exception:
        err_svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="40">'
            '<rect width="320" height="40" rx="8" fill="#161b22"/>'
            '<text x="12" y="24" fill="#f85149" font-family="sans-serif" font-size="11">'
            'gitch: unable to load languages card</text></svg>'
        )
        resp = make_response(err_svg, 500)
        resp.headers["Content-Type"] = "image/svg+xml; charset=utf-8"
        return resp
