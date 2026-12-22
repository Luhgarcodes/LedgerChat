from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from database.models.account import Account
    from database.models.beneficiary import Beneficiary


class Customer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "customers"

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)  # argon2 hash
    kyc_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", server_default="pending"
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active", server_default="active"
    )

    accounts: Mapped[list[Account]] = relationship(
        back_populates="customer", cascade="save-update, merge", passive_deletes=True
    )
    beneficiaries: Mapped[list[Beneficiary]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "kyc_status IN ('pending', 'verified', 'rejected')", name="kyc_status_valid"
        ),
        CheckConstraint(
            "status IN ('active', 'suspended', 'closed')", name="status_valid"
        ),
    )