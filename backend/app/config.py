"""Application configuration using pydantic-settings."""
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Flask
    flask_env: str = "development"
    flask_debug: bool = True
    secret_key: str = "dev-secret-change-in-production"

    # Database
    database_url: str = "sqlite:///./gitch.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_enabled: bool = True
    cache_ttl_seconds: int = 3600

    # GitHub
    github_token: Optional[str] = None
    github_client_id: Optional[str] = None
    github_client_secret: Optional[str] = None
    github_oauth_redirect_uri: Optional[str] = None
    github_api_base: str = "https://api.github.com"
    github_graphql_url: str = "https://api.github.com/graphql"

    # App
    app_name: str = "gitch"
    app_url: str = "http://localhost:5000"
    frontend_url: str = "http://localhost:3000"
    public_svg_base_url: str = "http://localhost:5000/heatmap"

    # Rate limiting
    ratelimit_default: str = "100 per hour"
    ratelimit_storage_url: str = "memory://"

    # Logging
    log_level: str = "INFO"

    @property
    def is_production(self) -> bool:
        return self.flask_env == "production"

    @property
    def sqlalchemy_database_uri(self) -> str:
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
