"""Contribution API routes."""
import logging
from flask import Blueprint, request, jsonify
from app.contributions.services import ContributionService
from app.extensions import rate_limit
from app.github.client import GitHubAPIError

logger = logging.getLogger(__name__)

bp = Blueprint("contributions", __name__)


@bp.get("/<username>")
@rate_limit("30 per minute")
def get_contributions(username: str):
    """Fetch contribution calendar for a GitHub username."""
    years = request.args.get("years", 1, type=int)
    years = max(1, min(years, 5))
    force = request.args.get("refresh", "false").lower() in ("1", "true", "yes")

    try:
        svc = ContributionService()
        data = svc.fetch_and_cache(username, years=years, force_refresh=force)
        return jsonify({"ok": True, "data": data})
    except ValueError as e:
        return jsonify({"ok": False, "error": str(e)}), 400
    except GitHubAPIError as e:
        status = e.status_code or 502
        if e.rate_limited:
            status = 429
        return jsonify({"ok": False, "error": str(e), "rate_limited": e.rate_limited}), status
    except Exception as e:
        logger.exception("Unhandled error fetching contributions for %s: %s", username, e)
        return jsonify({"ok": False, "error": f"Internal error: {type(e).__name__}: {e}"}), 500
