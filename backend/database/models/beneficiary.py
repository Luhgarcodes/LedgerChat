from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from database.models.customer import Customer


class Beneficiary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "beneficiaries"

    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    account_number: Mapped[str] = mapped_column(String(34), nullable=False)
    bank_name: Mapped[str | None] = mapped_column(String(150))
    ifsc_code: Mapped[str | None] = mapped_column(String(11))
    nickname: Mapped[str | None] = mapped_column(String(50))

    customer: Mapped[Customer] = relationship(back_populates="beneficiaries")

    __table_args__ = (
        UniqueConstraint("customer_id", "account_number", name="uq_beneficiaries_customer_account"),
        Index("ix_beneficiaries_customer_id", "customer_id"),
    )
