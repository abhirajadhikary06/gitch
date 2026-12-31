"""Export helpers — markdown snippets, PNG rasterization, etc."""
import io
import re
from flask import Blueprint, request, jsonify, Response
from app.config import get_settings

bp = Blueprint("exports", __name__)


def _safe_filename(name: str, default: str = "gitch-heatmap") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", (name or "").strip()).strip("-")
    return cleaned or default


@bp.post("/png")
def export_png():
    """Rasterize an SVG string to a high-DPI PNG using cairosvg + Pillow."""
    body = request.get_json(silent=True) or {}
    svg = body.get("svg") or ""
    if not svg or "<svg" not in svg:
        return jsonify({"ok": False, "error": "Valid SVG string required"}), 400

    try:
        scale = float(body.get("scale", 2))
    except (TypeError, ValueError):
        scale = 2.0
    scale = max(1.0, min(scale, 4.0))
    filename = _safe_filename(body.get("filename", "gitch-heatmap"))

    try:
        import cairosvg
        from PIL import Image
    except Exception as exc:
        return jsonify({
            "ok": False,
            "error": f"Server PNG renderer unavailable: {exc}",
        }), 501

    try:
        png_bytes = cairosvg.svg2png(
            bytestring=svg.encode("utf-8"),
            scale=scale,
        )
        # Re-save with Pillow optimization for smaller shareable PNGs
        img = Image.open(io.BytesIO(png_bytes))
        out = io.BytesIO()
        img.save(out, format="PNG", optimize=True)
        out.seek(0)
        return Response(
            out.getvalue(),
            mimetype="image/png",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}.png"',
            },
        )
    except Exception as exc:
        return jsonify({
            "ok": False,
            "error": f"Failed to render PNG: {exc}",
        }), 500


@bp.get("/markdown")
def markdown_snippet():
    """Generate a Markdown embed snippet for a username + theme."""
    username = request.args.get("username", "").strip().lstrip("@")
    theme = request.args.get("theme", "classic")
    viz = request.args.get("type", "calendar")
    if not username:
        return jsonify({"ok": False, "error": "username required"}), 400

    settings = get_settings()
    base = settings.public_svg_base_url.rstrip("/")
    params = f"theme={theme}&type={viz}"
    url = f"{base}/{username}.svg?{params}"
    alt = f"{username}'s GitHub contributions"
    md = f"[![{alt}]({url})]({settings.frontend_url})"
    html = f'<a href="{settings.frontend_url}"><img src="{url}" alt="{alt}" /></a>'

    return jsonify({
        "ok": True,
        "markdown": md,
        "html": html,
        "url": url,
        "alt": alt,
    })
