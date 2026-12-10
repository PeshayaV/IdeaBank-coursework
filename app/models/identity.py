from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, Identity, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Role(Base):
    __tablename__ = "role"

    role_id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    users: Mapped[list[AppUser]] = relationship(back_populates="role")


class AppUser(Base):
    __tablename__ = "app_user"

    user_id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    # Nullable for accounts created before authentication was added.
    # New registrations always store a non-plaintext password hash here.
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("role.role_id"), nullable=False
    )

    role: Mapped[Role] = relationship(back_populates="users")
    initiatives: Mapped[list["Initiative"]] = relationship(
        back_populates="author"
    )
    messages: Mapped[list["Message"]] = relationship(back_populates="sender")
    changes_made: Mapped[list["InitiativeChange"]] = relationship(
        back_populates="changed_by"
    )