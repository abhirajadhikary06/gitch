"""Theme listing API."""
from flask import Blueprint, jsonify
from app.themes.presets import list_themes, get_theme, THEMES

bp = Blueprint("themes", __name__)


@bp.get("")
def get_themes():
    return jsonify({"ok": True, "themes": list_themes()})


@bp.get("/<theme_id>")
def get_one_theme(theme_id: str):
    if theme_id not in THEMES:
        return jsonify({"ok": False, "error": "Theme not found"}), 404
    return jsonify({"ok": True, "theme": get_theme(theme_id)})
