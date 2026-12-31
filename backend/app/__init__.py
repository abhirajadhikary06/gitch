"""Gitch Flask application factory."""
from flask import Flask
from flask_cors import CORS

from app.config import get_settings
from app.extensions import db, init_limiter
from app.utils.logging import setup_logging


def create_app(config_override: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    settings = get_settings()
    app = Flask(__name__)

    app.config["SECRET_KEY"] = settings.secret_key
    app.config["SQLALCHEMY_DATABASE_URI"] = settings.sqlalchemy_database_uri
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    if config_override:
        app.config.update(config_override)

    # Extensions
    db.init_app(app)
    limiter = init_limiter(app)

    CORS(
        app,
        origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
        supports_credentials=True,
        resources={r"/api/*": {"origins": "*"}, r"/heatmap/*": {"origins": "*"}},
    )

    setup_logging(settings.log_level)

    # Blueprints
    from app.auth.routes import bp as auth_bp
    from app.contributions.routes import bp as contributions_bp
    from app.heatmaps.routes import bp as heatmaps_bp
    from app.themes.routes import bp as themes_bp
    from app.designs.routes import bp as designs_bp
    from app.exports.routes import bp as exports_bp
    from app.github.routes import bp as github_bp

    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(contributions_bp, url_prefix="/api/v1/contributions")
    app.register_blueprint(heatmaps_bp, url_prefix="/api/v1/heatmaps")
    app.register_blueprint(themes_bp, url_prefix="/api/v1/themes")
    app.register_blueprint(designs_bp, url_prefix="/api/v1/designs")
    app.register_blueprint(exports_bp, url_prefix="/api/v1/exports")
    app.register_blueprint(github_bp, url_prefix="/api/v1/github")

    # Public SVG embedding routes (no auth required)
    from app.heatmaps.routes import public_bp
    app.register_blueprint(public_bp, url_prefix="/heatmap")

    # Health check
    @app.get("/health")
    def health():
        return {"status": "ok", "service": settings.app_name}

    @app.get("/api/v1/health")
    def api_health():
        return {"status": "ok", "service": settings.app_name, "version": "1.0.0"}

    # Auto-create tables only outside production (production uses Alembic migrations)
    if not settings.is_production:
        with app.app_context():
            db.create_all()

    return app
