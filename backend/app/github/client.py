"""GitHub API client for contribution data.

Uses the GraphQL API for contribution calendar (the only reliable source).
Falls back gracefully on rate limits and errors.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import get_settings

logger = logging.getLogger(__name__)

CONTRIBUTION_CALENDAR_QUERY = """
query($username: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $username) {
    login
    name
    avatarUrl
    url
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            color
            weekday
          }
        }
      }
    }
  }
}
"""

USER_QUERY = """
query($username: String!) {
  user(login: $username) {
    login
    name
    avatarUrl
    url
    repositories { totalCount }
    followers { totalCount }
  }
}
"""


class GitHubAPIError(Exception):
    def __init__(self, message: str, status_code: int | None = None, rate_limited: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.rate_limited = rate_limited


class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        settings = get_settings()
        self.token = token or settings.github_token
        self.graphql_url = settings.github_graphql_url
        self.api_base = settings.github_api_base
        self._client = httpx.Client(timeout=30.0)

    def _headers(self) -> dict[str, str]:
        h = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "gitch/1.0 (GitHub Contribution Heatmap Studio)",
        }
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    )
    def _graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        resp = self._client.post(
            self.graphql_url,
            json={"query": query, "variables": variables},
            headers=self._headers(),
        )
        if resp.status_code == 401:
            raise GitHubAPIError("Invalid or missing GitHub token", 401)
        if resp.status_code == 403:
            remaining = resp.headers.get("X-RateLimit-Remaining", "?")
            raise GitHubAPIError(
                f"GitHub API rate limited (remaining={remaining})",
                403,
                rate_limited=True,
            )
        if resp.status_code >= 400:
            raise GitHubAPIError(f"GitHub API error: {resp.status_code} {resp.text[:200]}", resp.status_code)

        data = resp.json()
        if "errors" in data:
            msg = data["errors"][0].get("message", "GraphQL error")
            if "Could not resolve to a User" in msg or "Could not resolve to a Repository" in msg:
                raise GitHubAPIError(f"User not found: {variables.get('username')}", 404)
            raise GitHubAPIError(msg, 400)
        return data.get("data") or {}

    def get_user(self, username: str) -> dict[str, Any]:
        data = self._graphql(USER_QUERY, {"username": username})
        user = data.get("user")
        if not user:
            raise GitHubAPIError(f"User not found: {username}", 404)
        return {
            "login": user["login"],
            "name": user.get("name"),
            "avatar_url": user.get("avatarUrl"),
            "profile_url": user.get("url"),
            "public_repos": (user.get("repositories") or {}).get("totalCount", 0),
            "followers": (user.get("followers") or {}).get("totalCount", 0),
        }

    def get_top_languages_and_repos(
        self,
        username: str,
        limit_repos: int = 4,
        limit_langs: int = 6,
    ) -> dict[str, Any]:
        """Fetch top non-fork public repositories and aggregate primary language share."""
        data = self._graphql(TOP_REPOS_QUERY, {"username": username})
        user = data.get("user")
        if not user:
            raise GitHubAPIError(f"User not found: {username}", 404)

        nodes = (user.get("repositories") or {}).get("nodes") or []
        lang_counts: dict[str, dict[str, Any]] = {}
        repos: list[dict[str, Any]] = []
        total_stars = 0

        for repo in nodes:
            if not repo:
                continue
            stars = int(repo.get("stargazerCount") or 0)
            total_stars += stars
            pl = repo.get("primaryLanguage") or {}
            lang_name = pl.get("name")
            lang_color = pl.get("color") or "#8b949e"
            if lang_name:
                entry = lang_counts.setdefault(
                    lang_name, {"name": lang_name, "color": lang_color, "count": 0}
                )
                entry["count"] += 1
            if len(repos) < limit_repos:
                repos.append({
                    "name": repo.get("name") or "",
                    "description": (repo.get("description") or "")[:90],
                    "stars": stars,
                    "forks": int(repo.get("forkCount") or 0),
                    "language": lang_name or "Other",
                    "language_color": lang_color,
                })

        total_lang_repos = sum(v["count"] for v in lang_counts.values()) or 1
        sorted_langs = sorted(
            lang_counts.values(), key=lambda x: x["count"], reverse=True
        )[:limit_langs]
        languages = [
            {
                "name": l["name"],
                "color": l["color"],
                "count": l["count"],
                "pct": round((l["count"] / total_lang_repos) * 100, 1),
            }
            for l in sorted_langs
        ]

        return {
            "username": user["login"],
            "total_stars": total_stars,
            "languages": languages,
            "repos": repos,
        }

    def get_contribution_calendar(
        self,
        username: str,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> dict[str, Any]:
        """
        Fetch contribution calendar for a user.

        GitHub GraphQL returns ~1 year of data per request when from/to span a year.
        For multi-year, callers should loop.
        """
        if to_date is None:
            to_date = date.today()
        if from_date is None:
            from_date = to_date - timedelta(days=365)

        # GraphQL expects DateTime
        from_dt = datetime.combine(from_date, datetime.min.time(), tzinfo=timezone.utc).isoformat()
        to_dt = datetime.combine(to_date, datetime.max.time().replace(microsecond=0), tzinfo=timezone.utc).isoformat()

        data = self._graphql(
            CONTRIBUTION_CALENDAR_QUERY,
            {"username": username, "from": from_dt, "to": to_dt},
        )
        user = data.get("user")
        if not user:
            raise GitHubAPIError(f"User not found: {username}", 404)

        collection = user.get("contributionsCollection") or {}
        calendar = collection.get("contributionCalendar") or {}
        weeks = calendar.get("weeks") or []

        days: list[dict[str, Any]] = []
        for week in weeks:
            for d in week.get("contributionDays") or []:
                days.append({
                    "date": d["date"],
                    "count": int(d.get("contributionCount") or 0),
                    "level": _color_to_level(d.get("color")),
                    "weekday": d.get("weekday"),
                })

        return {
            "username": user["login"],
            "name": user.get("name"),
            "avatar_url": user.get("avatarUrl"),
            "profile_url": user.get("url"),
            "total_contributions": int(calendar.get("totalContributions") or 0),
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "days": days,
            "breakdown": {
                "commits": collection.get("totalCommitContributions", 0),
                "issues": collection.get("totalIssueContributions", 0),
                "pull_requests": collection.get("totalPullRequestContributions", 0),
                "reviews": collection.get("totalPullRequestReviewContributions", 0),
            },
        }

    def get_contribution_years(
        self,
        username: str,
        years: int = 1,
    ) -> dict[str, Any]:
        """Fetch multiple years of contribution data (most recent first)."""
        to_date = date.today()
        all_days: list[dict[str, Any]] = []
        total = 0
        user_meta: dict[str, Any] = {}

        for i in range(years):
            segment_to = to_date - timedelta(days=365 * i)
            segment_from = segment_to - timedelta(days=365)
            try:
                result = self.get_contribution_calendar(username, segment_from, segment_to)
            except GitHubAPIError as e:
                if e.rate_limited and all_days:
                    logger.warning("Rate limited mid-fetch; returning partial data")
                    break
                raise
            if not user_meta:
                user_meta = {
                    "username": result["username"],
                    "name": result.get("name"),
                    "avatar_url": result.get("avatar_url"),
                    "profile_url": result.get("profile_url"),
                }
            # Avoid duplicate dates
            existing = {d["date"] for d in all_days}
            for d in result["days"]:
                if d["date"] not in existing:
                    all_days.append(d)
            total += result["total_contributions"]

        all_days.sort(key=lambda x: x["date"])
        return {
            **user_meta,
            "total_contributions": total,
            "from_date": all_days[0]["date"] if all_days else None,
            "to_date": all_days[-1]["date"] if all_days else None,
            "days": all_days,
            "years_fetched": years,
        }

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "GitHubClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


TOP_REPOS_QUERY = """
query($username: String!) {
  user(login: $username) {
    login
    repositories(
      first: 30
      isFork: false
      privacy: PUBLIC
      orderBy: { field: STARGAZERS, direction: DESC }
    ) {
      nodes {
        name
        description
        stargazerCount
        forkCount
        primaryLanguage {
          name
          color
        }
      }
    }
  }
}
"""


def _color_to_level(color: str | None) -> int:
    """Map GitHub's contribution color to 0-4 level (approximate)."""
    if not color:
        return 0
    # GitHub dark theme greens (approximate)
    mapping = {
        "#ebedf0": 0, "#9be9a8": 1, "#40c463": 2, "#30a14e": 3, "#216e39": 4,
        "#161b22": 0, "#0e4429": 1, "#006d32": 2, "#26a641": 3, "#39d353": 4,
    }
    c = color.lower()
    if c in mapping:
        return mapping[c]
    # Fallback by brightness
    try:
        c = c.lstrip("#")
        if len(c) == 6:
            r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
            brightness = (r + g + b) / 3
            if brightness < 30:
                return 0
            if brightness < 80:
                return 1
            if brightness < 130:
                return 2
            if brightness < 180:
                return 3
            return 4
    except Exception:
        pass
    return 0
