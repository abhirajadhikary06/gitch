"""Contribution snapshot models."""
from datetime import datetime, timezone, date
from typing import Optional, Any

from sqlalchemy import String, DateTime, ForeignKey, Integer, Date, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ContributionSnapshot(db.Model):
    """Cached contribution calendar data for a GitHub user."""

    __tablename__ = "contribution_snapshots"
    __table_args__ = (
        Index("ix_snapshot_username_year", "username", "year"),
        Index("ix_snapshot_account_fetched", "github_account_id", "fetched_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    github_account_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("github_accounts.id"), nullable=True, index=True
    )
    username: Mapped[str] = mapped_column(String(100), index=True)
    year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # None = full history
    total_contributions: Mapped[int] = mapped_column(Integer, default=0)
    # Normalized calendar data: list of {date, count, level}
    calendar_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # Weekly totals, monthly summaries etc.
    meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    from_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    to_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    source: Mapped[str] = mapped_column(String(50), default="github_api")  # github_api | scrape | cache

    github_account: Mapped[Optional["GitHubAccount"]] = relationship(back_populates="snapshots")


from app.models.user import GitHubAccount  # noqa: E402
