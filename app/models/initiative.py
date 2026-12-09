from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Initiative(Base):
    __tablename__ = "initiative"

    __table_args__ = (
        CheckConstraint(
            "initiative_type IN ('DISCUSSION', 'PROPOSAL')",
            name="ck_initiative_type",
        ),
        CheckConstraint(
            "initiative_type <> 'PROPOSAL' OR expected_result IS NOT NULL",
            name="ck_proposal_expected_result",
        ),
    )

    initiative_id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    expected_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    initiative_type: Mapped[str] = mapped_column(String(20), nullable=False)
    current_status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=text("'рассматривается'")
    )
    author_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("app_user.user_id"), nullable=False
    )

    author: Mapped[AppUser] = relationship(back_populates="initiatives")
    discussion: Mapped[Discussion | None] = relationship(
        back_populates="initiative", uselist=False, cascade="all, delete-orphan"
    )
    proposal: Mapped[Proposal | None] = relationship(
        back_populates="initiative", uselist=False, cascade="all, delete-orphan"
    )
    messages: Mapped[list[Message]] = relationship(
        back_populates="initiative",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    changes: Mapped[list[InitiativeChange]] = relationship(
        back_populates="initiative",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Discussion(Base):
    __tablename__ = "discussion"

    initiative_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("initiative.initiative_id", ondelete="CASCADE"),
        primary_key=True,
    )
    initiative: Mapped[Initiative] = relationship(back_populates="discussion")


class Proposal(Base):
    __tablename__ = "proposal"

    initiative_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("initiative.initiative_id", ondelete="CASCADE"),
        primary_key=True,
    )
    initiative: Mapped[Initiative] = relationship(back_populates="proposal")