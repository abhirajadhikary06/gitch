"""GitHub utility routes."""
from flask import Blueprint, jsonify
from app.github.client import GitHubClient, GitHubAPIError
from functools import wraps

def rate_limit(spec):
    """Safe rate limit decorator that works even if limiter is not ready."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            return f(*args, **kwargs)
        # Attach real limiter when available
        try:
            from app.extensions import limiter
            if limiter is not None and hasattr(limiter, "limit"):
                return limiter.limit(spec)(f)
        except Exception:
            pass
        return wrapped
    return decorator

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
