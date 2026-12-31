"""GitHub OAuth service helpers and signed session tokens."""
from __future__ import annotations

import secrets
from typing import Any, Optional
from urllib.parse import urlencode

import httpx
from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import get_settings

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
SESSION_COOKIE_NAME = "gitch_session"
STATE_COOKIE_NAME = "gitch_oauth_state"
SESSION_MAX_AGE = 60 * 60 * 24 * 7  # 7 days


def oauth_configured() -> bool:
    s = get_settings()
    return bool(s.github_client_id and s.github_client_secret)


def _serializer() -> URLSafeTimedSerializer:
    secret = current_app.config.get("SECRET_KEY") or get_settings().secret_key
    return URLSafeTimedSerializer(secret, salt="gitch-oauth-session")


def generate_state() -> str:
    return secrets.token_urlsafe(24)


def build_authorize_url(state: str, include_private: bool = False) -> str:
    s = get_settings()
    scope = "read:user repo" if include_private else "read:user"
    redirect_uri = s.github_oauth_redirect_uri or f"{s.app_url.rstrip('/')}/api/v1/auth/github/callback"
    params = {
        "client_id": s.github_client_id or "",
        "redirect_uri": redirect_uri,
        "scope": scope,
        "state": state,
    }
    return f"{AUTHORIZE_URL}?{urlencode(params)}"


def exchange_code_for_token(code: str) -> Optional[str]:
    s = get_settings()
    redirect_uri = s.github_oauth_redirect_uri or f"{s.app_url.rstrip('/')}/api/v1/auth/github/callback"
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(
            TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": s.github_client_id,
                "client_secret": s.github_client_secret,
                "code": code,
                "redirect_uri": redirect_uri,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("access_token")


def fetch_github_profile(access_token: str) -> dict[str, Any]:
    s = get_settings()
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(
            f"{s.github_api_base.rstrip('/')}/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        resp.raise_for_status()
        u = resp.json()
        return {
            "id": u.get("id"),
            "login": u.get("login"),
            "name": u.get("name"),
            "avatar_url": u.get("avatar_url"),
            "profile_url": u.get("html_url"),
        }


def sign_session(
    profile: dict[str, Any],
    access_token: Optional[str] = None,
    has_private_scope: bool = False,
) -> str:
    payload: dict[str, Any] = {
        "id": profile.get("id"),
        "login": profile.get("login"),
        "name": profile.get("name"),
        "avatar_url": profile.get("avatar_url"),
        "profile_url": profile.get("profile_url"),
        "has_private_scope": bool(has_private_scope),
    }
    if access_token:
        payload["_gh_token"] = access_token
    return _serializer().dumps(payload)


def verify_session_raw(token: Optional[str]) -> Optional[dict[str, Any]]:
    """Return full signed session payload including internal _gh_token."""
    if not token:
        return None
    try:
        return _serializer().loads(token, max_age=SESSION_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None


def verify_session(token: Optional[str]) -> Optional[dict[str, Any]]:
    """Return public user profile from signed session (never exposes _gh_token)."""
    data = verify_session_raw(token)
    if not data:
        return None
    return {k: v for k, v in data.items() if k != "_gh_token"}
