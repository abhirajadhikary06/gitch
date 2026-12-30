"""Flask extensions initialization."""
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)

# Lazy limiter — initialized in create_app
limiter = None


def init_limiter(app):
    global limiter
    try:
        from flask_limiter import Limiter
        from flask_limiter.util import get_remote_address
        limiter = Limiter(
            key_func=get_remote_address,
            default_limits=[],
            storage_uri="memory://",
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
