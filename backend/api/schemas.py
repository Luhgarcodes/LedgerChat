import uuid
from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    kyc_status: str


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_number: str
    account_type: str
    currency: str
    balance: Decimal
    status: str


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reference: str
    transaction_type: str
    amount: Decimal
    balance_after: Decimal
    currency: str
    description: str | None
    counterparty_account_number: str | None
    status: str
    created_at: datetime


class BeneficiaryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150)
    account_number: str = Field(pattern=r"^[A-Za-z0-9]{6,34}$")
    bank_name: str | None = Field(default=None, max_length=150)
    ifsc_code: str | None = Field(default=None, pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")
    nickname: str | None = Field(default=None, max_length=50)

    @field_validator("ifsc_code", mode="before")
    @classmethod
    def upper_ifsc(cls, v):
        return v.strip().upper() if isinstance(v, str) else v


class BeneficiaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    account_number: str
    bank_name: str | None
    ifsc_code: str | None
    nickname: str | None
    created_at: datetime


class TransferRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    from_account_number: str = Field(min_length=1, max_length=20)
    to_account_number: str = Field(min_length=1, max_length=34)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str | None = Field(default=None, max_length=200)


class TransferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reference: str
    from_account_number: str
    to_account_number: str
    amount: Decimal
    currency: str
    status: str
    balance_after: Decimal
    created_at: datetime

class PendingTransfer(BaseModel):
    type: str = "transfer"
    from_account_number: str
    to_account_number: str
    amount: Decimal
    description: str | None = None
    to_label: str
    from_label: str
    idempotency_key: str
    expires_at: datetime | None = None

    def is_expired(self) -> bool:
        if self.expires_at is None:
            return True
        expires_at = self.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= expires_at


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)
    conversation_id: uuid.UUID
    pending: PendingTransfer | None = None