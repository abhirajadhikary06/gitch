"""Redis-backed cache client with safe graceful fallback."""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


class RedisCache:
    """Thin JSON wrapper around redis-py that degrades safely if Redis is unavailable."""

    def __init__(
        self,
        url: Optional[str] = None,
        enabled: Optional[bool] = None,
        default_ttl: Optional[int] = None,
        socket_timeout: float = 3.0,
    ) -> None:
        settings = get_settings()
        self.url = url if url is not None else settings.redis_url
        self.enabled = enabled if enabled is not None else settings.cache_enabled
        self.default_ttl = default_ttl if default_ttl is not None else settings.cache_ttl_seconds
        self._socket_timeout = socket_timeout
        self._client: Any = None
        self._unavailable = False

    def _get_client(self) -> Any:
        if not self.enabled or not self.url or self._unavailable:
            return None
        if self._client is not None:
            return self._client
        try:
            import redis

            client = redis.Redis.from_url(
                self.url,
                decode_responses=True,
                socket_connect_timeout=self._socket_timeout,
                socket_timeout=self._socket_timeout,
            )
            client.ping()
            self._client = client
            logger.info("Connected to Redis cache at %s", self.url)
            return self._client
        except Exception as exc:
            self._unavailable = True
            logger.warning("Redis unavailable (%s); falling back without Redis cache", exc)
            return None

    @property
    def available(self) -> bool:
        return self._get_client() is not None

    def ping(self) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            return bool(client.ping())
        except Exception as exc:
            logger.warning("Redis ping failed: %s", exc)
            return False

    def get_json(self, key: str) -> Optional[dict[str, Any]]:
        client = self._get_client()
        if client is None:
            return None
        try:
            raw = client.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        except Exception as exc:
            logger.warning("Redis get failed for %s: %s", key, exc)
            return None

    def set_json(
        self,
        key: str,
        value: dict[str, Any],
        ttl_seconds: Optional[int] = None,
    ) -> bool:
        client = self._get_client()
        if client is None:
            return False
        ttl = self.default_ttl if ttl_seconds is None else ttl_seconds
        try:
            payload = json.dumps(value)
            if ttl and ttl > 0:
                client.setex(key, int(ttl), payload)
            else:
                client.set(key, payload)
            return True
        except Exception as exc:
            logger.warning("Redis set failed for %s: %s", key, exc)
            return False

    def delete(self, key: str) -> bool:
        client = self._get_client()
        if client is None:
            return False
        try:
            client.delete(key)
            return True
        except Exception as exc:
            logger.warning("Redis delete failed for %s: %s", key, exc)
            return False


_cache_instance: Optional[RedisCache] = None


def get_cache() -> RedisCache:
    """Return the process-wide RedisCache singleton."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = RedisCache()
    return _cache_instance


def reset_cache() -> None:
    """Reset the singleton (useful in tests)."""
    global _cache_instance
    _cache_instance = None
