"""Flask extensions initialization."""
from functools import wraps
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)

# Lazy limiter — initialized in create_app
limiter = None


def rate_limit(spec: str):
    """Shared safe rate limit decorator that works even if limiter is unavailable."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            return f(*args, **kwargs)
        try:
            if limiter is not None and hasattr(limiter, "limit"):
                return limiter.limit(spec)(f)
        except Exception:
            pass
        return wrapped
    return decorator


def init_limiter(app):
    global limiter
    try:
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address
        from app.cache.redis_cache import get_cache
        from app.config import get_settings

        settings = get_settings()
        storage_uri = settings.ratelimit_storage_url or "memory://"

        # Prefer Redis storage when configured or available, with safe fallback to memory://
        if storage_uri.startswith(("redis://", "rediss://")):
            if not get_cache().ping():
                storage_uri = "memory://"
        elif storage_uri == "memory://" and settings.cache_enabled and settings.redis_url:
            if get_cache().ping():
                storage_uri = settings.redis_url

        default_limits = [settings.ratelimit_default] if settings.ratelimit_default else []
        limiter = Limiter(
            key_func=get_remote_address,
            default_limits=default_limits,
            storage_uri=storage_uri,
            app=app,
        )
        return limiter
    except Exception:
        # Fallback no-op decorator
        class NoopLimiter:
            def limit(self, *a, **k):
                def deco(f):
                    return f
                return deco
        limiter = NoopLimiter()
        return limiter
