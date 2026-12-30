"""Export helpers — markdown snippets, etc."""
from flask import Blueprint, request, jsonify
from app.config import get_settings

bp = Blueprint("exports", __name__)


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
