from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class InitiativeChange(Base):
    __tablename__ = "initiative_change"

    __table_args__ = (
        CheckConstraint(
            "change_kind IN ('TYPE', 'STATUS')",
            name="ck_initiative_change_kind",
        ),
        Index("ix_change_initiative", "initiative_id", "changed_at"),
        Index("ix_change_actor", "changed_by_user_id"),
    )

    change_id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    initiative_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("initiative.initiative_id", ondelete="CASCADE"),
        nullable=False,
    )
    changed_by_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("app_user.user_id"), nullable=False
    )
    change_kind: Mapped[str] = mapped_column(String(10), nullable=False)
    old_value: Mapped[str] = mapped_column(String(50), nullable=False)
    new_value: Mapped[str] = mapped_column(String(50), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )

    initiative: Mapped["Initiative"] = relationship(back_populates="changes")
    changed_by: Mapped["AppUser"] = relationship(back_populates="changes_made")