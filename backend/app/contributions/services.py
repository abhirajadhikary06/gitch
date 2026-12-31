"""Contribution data service: fetch, normalize, cache."""
from __future__ import annotations

import logging
from datetime import datetime, timezone, date, timedelta
from typing import Any, Optional

from app.cache.redis_cache import get_cache
from app.config import get_settings
from app.extensions import db
from app.github.client import GitHubClient, GitHubAPIError
from app.models.contribution import ContributionSnapshot
from app.models.user import GitHubAccount

logger = logging.getLogger(__name__)


class ContributionService:
    def __init__(self, github_client: Optional[GitHubClient] = None):
        self.client = github_client or GitHubClient()
        self.settings = get_settings()

    def _cache_key(self, username: str, years: int) -> str:
        return f"gitch:contrib:{username}:{years}"

    def fetch_and_cache(
        self,
        username: str,
        years: int = 1,
        force_refresh: bool = False,
    ) -> dict[str, Any]:
        """
        Retrieve contribution calendar for username.
        Checks Redis first, then DB cache when fresh; otherwise hits GitHub API.
        """
        username = username.strip().lstrip("@").lower()
        if not username or len(username) > 39:
            raise ValueError("Invalid GitHub username")

        cache = get_cache()
        cache_key = self._cache_key(username, years)

        # Check Redis, then DB cache
        if not force_refresh:
            redis_hit = cache.get_json(cache_key)
            if redis_hit:
                redis_hit["cached"] = True
                logger.info("Redis cache hit for %s (%sy)", username, years)
                return redis_hit

            cached = self._get_cached(username, years)
            if cached:
                logger.info("DB cache hit for %s", username)
                cache.set_json(cache_key, cached, ttl_seconds=self.settings.cache_ttl_seconds)
                return cached

        # Fetch from GitHub
        try:
            raw = self.client.get_contribution_years(username, years=years)
        except GitHubAPIError as e:
            # Return stale cache if available on rate limit
            if e.rate_limited:
                stale = self._get_cached(username, years, max_age_hours=72)
                if stale:
                    stale["stale"] = True
                    stale["warning"] = "Rate limited; showing cached data"
                    return stale
            raise

        # Upsert GitHub account
        account = GitHubAccount.query.filter_by(username=username).first()
        if not account:
            account = GitHubAccount(
                username=username,
                github_id=None,
                name=raw.get("name"),
                avatar_url=raw.get("avatar_url"),
                profile_url=raw.get("profile_url"),
            )
            db.session.add(account)
        else:
            account.name = raw.get("name") or account.name
            account.avatar_url = raw.get("avatar_url") or account.avatar_url
            account.profile_url = raw.get("profile_url") or account.profile_url
            account.last_fetched_at = datetime.now(timezone.utc)
        db.session.flush()

        # Store snapshot
        snapshot = ContributionSnapshot(
            github_account_id=account.id,
            username=username,
            year=None if years > 1 else date.today().year,
            total_contributions=raw["total_contributions"],
            calendar_data={"days": raw["days"]},
            meta={
                "years_fetched": raw.get("years_fetched", years),
                "from_date": raw.get("from_date"),
                "to_date": raw.get("to_date"),
            },
            from_date=date.fromisoformat(raw["from_date"]) if raw.get("from_date") else None,
            to_date=date.fromisoformat(raw["to_date"]) if raw.get("to_date") else None,
            source="github_api",
        )
        db.session.add(snapshot)
        db.session.commit()

        formatted = self._format_response(raw, cached=False)
        cache.set_json(cache_key, formatted, ttl_seconds=self.settings.cache_ttl_seconds)
        return formatted

    def _get_cached(
        self,
        username: str,
        years: int,
        max_age_hours: int | None = None,
    ) -> dict[str, Any] | None:
        max_age = max_age_hours or (self.settings.cache_ttl_seconds // 3600) or 1
        cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age)

        snaps = (
            ContributionSnapshot.query.filter_by(username=username)
            .order_by(ContributionSnapshot.fetched_at.desc())
            .limit(20)
            .all()
        )
        snap = next(
            (s for s in snaps if int((s.meta or {}).get("years_fetched", 1)) == int(years)),
            None,
        )
        if not snap:
            return None
        # Handle naive vs aware
        fetched = snap.fetched_at
        if fetched.tzinfo is None:
            fetched = fetched.replace(tzinfo=timezone.utc)
        if fetched < cutoff:
            return None

        days = (snap.calendar_data or {}).get("days") or []
        return self._format_response(
            {
                "username": snap.username,
                "total_contributions": snap.total_contributions,
                "from_date": snap.from_date.isoformat() if snap.from_date else None,
                "to_date": snap.to_date.isoformat() if snap.to_date else None,
                "days": days,
                "years_fetched": (snap.meta or {}).get("years_fetched", 1),
            },
            cached=True,
            fetched_at=fetched.isoformat(),
        )

    def _format_response(
        self,
        raw: dict[str, Any],
        cached: bool = False,
        fetched_at: str | None = None,
    ) -> dict[str, Any]:
        return {
            "username": raw.get("username"),
            "name": raw.get("name"),
            "avatar_url": raw.get("avatar_url"),
            "profile_url": raw.get("profile_url"),
            "total_contributions": raw.get("total_contributions", 0),
            "from_date": raw.get("from_date"),
            "to_date": raw.get("to_date"),
            "days": raw.get("days") or [],
            "years_fetched": raw.get("years_fetched", 1),
            "cached": cached,
            "fetched_at": fetched_at or datetime.now(timezone.utc).isoformat(),
        }
