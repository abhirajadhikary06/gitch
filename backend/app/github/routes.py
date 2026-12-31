"""GitHub utility routes."""
from flask import Blueprint, jsonify
from app.extensions import rate_limit
from app.github.client import GitHubClient, GitHubAPIError

bp = Blueprint("github", __name__)


@bp.get("/user/<username>")
@rate_limit("20 per minute")
def get_user(username: str):
    try:
        with GitHubClient() as client:
            user = client.get_user(username.strip().lstrip("@"))
        return jsonify({"ok": True, "user": user})
    except GitHubAPIError as e:
        status = e.status_code or 502
        return jsonify({"ok": False, "error": str(e)}), status
