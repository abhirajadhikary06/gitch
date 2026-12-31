"""GitHub OAuth authentication routes."""
from __future__ import annotations

import secrets
from flask import Blueprint, jsonify, make_response, redirect, request

from app.auth.services import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE,
    STATE_COOKIE_NAME,
    build_authorize_url,
    exchange_code_for_token,
    fetch_github_profile,
    generate_state,
    oauth_configured,
    sign_session,
    verify_session,
)
from app.config import get_settings

bp = Blueprint("auth", __name__)


@bp.get("/status")
def auth_status():
    """Return whether OAuth is configured and whether the caller is signed in."""
    user = verify_session(request.cookies.get(SESSION_COOKIE_NAME))
    return jsonify({
        "ok": True,
        "configured": oauth_configured(),
        "authenticated": user is not None,
        "user": user,
    })


@bp.get("/github/login")
def github_login():
    """Redirect the browser to GitHub's OAuth authorization screen."""
    if not oauth_configured():
        return jsonify({
            "ok": False,
            "error": "GitHub OAuth is not configured (set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET)",
        }), 501

    include_private = request.args.get("private", "0").lower() in ("1", "true", "yes")
    state = generate_state()
    url = build_authorize_url(state, include_private=include_private)
    settings = get_settings()
    resp = make_response(redirect(url))
    resp.set_cookie(
        STATE_COOKIE_NAME,
        state,
        httponly=True,
        samesite="Lax",
        secure=settings.is_production,
        max_age=600,
    )
    resp.set_cookie(
        "gitch_oauth_private",
        "1" if include_private else "0",
        httponly=True,
        samesite="Lax",
        secure=settings.is_production,
        max_age=600,
    )
    return resp


@bp.get("/github/callback")
def github_callback():
    """Handle GitHub OAuth callback, set signed session cookie, return to Studio."""
    settings = get_settings()
    if not oauth_configured():
        return jsonify({"ok": False, "error": "GitHub OAuth is not configured"}), 501

    expected_state = request.cookies.get(STATE_COOKIE_NAME) or ""
    received_state = request.args.get("state") or ""
    code = request.args.get("code") or ""

    if not code or not expected_state or not secrets.compare_digest(expected_state, received_state):
        return jsonify({"ok": False, "error": "Invalid OAuth state or missing code"}), 400

    try:
        access_token = exchange_code_for_token(code)
        if not access_token:
            return jsonify({"ok": False, "error": "Failed to obtain GitHub access token"}), 400
        profile = fetch_github_profile(access_token)
    except Exception as exc:
        return jsonify({"ok": False, "error": f"OAuth exchange failed: {exc}"}), 502

    has_private = request.cookies.get("gitch_oauth_private") == "1"
    session_token = sign_session(profile, access_token=access_token, has_private_scope=has_private)
    redirect_target = f"{settings.frontend_url.rstrip('/')}/studio"
    resp = make_response(redirect(redirect_target))
    resp.delete_cookie(STATE_COOKIE_NAME)
    resp.delete_cookie("gitch_oauth_private")
    resp.set_cookie(
        SESSION_COOKIE_NAME,
        session_token,
        httponly=True,
        samesite="Lax",
        secure=settings.is_production,
        max_age=SESSION_MAX_AGE,
    )
    return resp


@bp.get("/me")
def current_user():
    """Return the currently authenticated GitHub profile."""
    user = verify_session(request.cookies.get(SESSION_COOKIE_NAME))
    if not user:
        return jsonify({"ok": False, "error": "Not authenticated"}), 401
    return jsonify({"ok": True, "user": user})


@bp.post("/logout")
def logout():
    """Clear the signed session cookie."""
    resp = make_response(jsonify({"ok": True}))
    resp.delete_cookie(SESSION_COOKIE_NAME)
    return resp
