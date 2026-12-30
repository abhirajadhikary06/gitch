"""Heatmap design and public share models."""
from datetime import datetime, timezone
from typing import Optional, Any
from uuid import uuid4

from sqlalchemy import String, DateTime, ForeignKey, Boolean, Text, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def gen_share_id() -> str:
    return uuid4().hex[:12]


class HeatmapDesign(db.Model):
    __tablename__ = "heatmap_designs"

    id: Mapped[int] = mapped_column(primary_key=True)
    public_id: Mapped[str] = mapped_column(String(16), unique=True, default=gen_share_id, index=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    github_username: Mapped[str] = mapped_column(String(100), index=True)
    name: Mapped[str] = mapped_column(String(120), default="Untitled Design")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Core visualization settings
    theme_id: Mapped[str] = mapped_column(String(50), default="classic")
    visualization_type: Mapped[str] = mapped_column(String(50), default="calendar")
    # Full config blob: colors, sizes, labels, layout etc.
    config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    view_count: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped[Optional["User"]] = relationship(back_populates="designs")
    shares: Mapped[list["PublicShare"]] = relationship(
        back_populates="design", cascade="all, delete-orphan"
    )


class PublicShare(db.Model):
    """Public embedding configuration for a design."""

    __tablename__ = "public_shares"

    id: Mapped[int] = mapped_column(primary_key=True)
    design_id: Mapped[int] = mapped_column(ForeignKey("heatmap_designs.id"), index=True)
    share_slug: Mapped[str] = mapped_column(String(64), unique=True, default=gen_share_id, index=True)
    username: Mapped[str] = mapped_column(String(100), index=True)
    # Override config for public render (optional)
    render_config: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    cache_ttl: Mapped[int] = mapped_column(Integer, default=3600)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_rendered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    design: Mapped["HeatmapDesign"] = relationship(back_populates="shares")


from app.models.user import User  # noqa: E402
