from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Message(Base):
    __tablename__ = "message"

    __table_args__ = (
        Index("ix_message_initiative", "initiative_id"),
        Index("ix_message_sender", "sender_id"),
    )

    message_id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    initiative_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("initiative.initiative_id", ondelete="CASCADE"),
        nullable=False,
    )
    sender_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("app_user.user_id"), nullable=False
    )

    initiative: Mapped["Initiative"] = relationship(back_populates="messages")
    sender: Mapped["AppUser"] = relationship(back_populates="messages")