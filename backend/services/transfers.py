import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import Account, Beneficiary, Customer, Transaction
from services.audit import record_audit
from services.errors import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)

MAX_TRANSFER_AMOUNT = Decimal("1000000.00")
PENDING_TRANSFER_TTL = timedelta(minutes=5)
_IDEMPOTENCY_NAMESPACE = uuid.UUID("6f1c2f1e-5b0a-4c53-9d0b-3b1f4a2d7e11")


@dataclass
class TransferResult:
    reference: str
    from_account_number: str
    to_account_number: str
    amount: Decimal
    currency: str
    status: str
    balance_after: Decimal
    created_at: datetime


def _transfer_id(customer: Customer, idempotency_key: str | None) -> uuid.UUID:
    """Deterministic per (customer, key) so a retried request maps to the same transfer."""
    if idempotency_key:
        return uuid.uuid5(_IDEMPOTENCY_NAMESPACE, f"{customer.id}:{idempotency_key}")
    return uuid.uuid4()


def transfer_funds(
    db: Session,
    customer: Customer,
    *,
    from_account_number: str,
    to_account_number: str,
    amount: Decimal,
    description: str | None = None,
    idempotency_key: str | None = None,
    ip_address: str | None = None,
) -> tuple[TransferResult, bool]:
    """Move money between accounts atomically.

    Returns (result, created). `created` is False when an identical request with the
    same idempotency key was already processed and its original result is returned.
    Raises ServiceError subclasses on rule violations; the caller must roll back.
    """
    amount = amount.quantize(Decimal("0.01"))

    if from_account_number == to_account_number:
        raise BusinessRuleError("Cannot transfer to the same account", code="same_account")
    if amount <= 0:
        raise BusinessRuleError("Amount must be greater than zero", code="invalid_amount")
    if amount > MAX_TRANSFER_AMOUNT:
        raise BusinessRuleError(
            f"Amount exceeds the per-transfer limit of {MAX_TRANSFER_AMOUNT}",
            code="limit_exceeded",
        )
    if customer.kyc_status != "verified":
        raise ForbiddenError("KYC verification is required to transfer funds", code="kyc_required")

    # Lock both rows in a fixed order (by id) so two opposite transfers can't deadlock.
    locked = db.scalars(
        select(Account)
        .where(Account.account_number.in_([from_account_number, to_account_number]))
        .order_by(Account.id)
        .with_for_update()
    ).all()
    by_number = {a.account_number: a for a in locked}

    source = by_number.get(from_account_number)
    if source is None or source.customer_id != customer.id:
        raise NotFoundError("Source account not found", code="source_not_found")

    # Destination must be one of the customer's own accounts or a saved beneficiary.
    destination = by_number.get(to_account_number)
    own_destination = destination is not None and destination.customer_id == customer.id
    if not own_destination:
        is_beneficiary = db.scalar(
            select(Beneficiary.id).where(
                Beneficiary.customer_id == customer.id,
                Beneficiary.account_number == to_account_number,
            )
        )
        if not is_beneficiary:
            raise BusinessRuleError(
                "Destination must be one of your accounts or a saved beneficiary",
                code="destination_not_allowed",
            )
        if destination is None:
            raise BusinessRuleError(
                "Transfers to other banks are not supported yet", code="external_not_supported"
            )

    # Idempotent replay: checked after locking, so concurrent duplicates serialise here.
    transfer_id = _transfer_id(customer, idempotency_key)
    reference = f"TRF-{transfer_id.hex}"
    debit_ref, credit_ref = f"{reference}-D", f"{reference}-C"
    if idempotency_key:
        existing = db.scalar(select(Transaction).where(Transaction.reference == debit_ref))
        if existing is not None:
            same_request = (
                existing.account_id == source.id
                and existing.amount == amount
                and existing.counterparty_account_number == to_account_number
            )
            if not same_request:
                raise ConflictError(
                    "Idempotency-Key was already used with a different request",
                    code="idempotency_key_reused",
                )
            return (
                TransferResult(
                    reference=reference,
                    from_account_number=from_account_number,
                    to_account_number=to_account_number,
                    amount=existing.amount,
                    currency=existing.currency,
                    status=existing.status,
                    balance_after=existing.balance_after,
                    created_at=existing.created_at,
                ),
                False,
            )

    if source.status != "active":
        raise BusinessRuleError("Source account is not active", code="source_inactive")
    if destination.status != "active":
        raise BusinessRuleError("Destination account is not active", code="destination_inactive")
    if source.currency != destination.currency:
        raise BusinessRuleError("Currency mismatch between accounts", code="currency_mismatch")
    if source.balance < amount:
        raise BusinessRuleError("Insufficient funds", code="insufficient_funds")

    source.balance -= amount
    destination.balance += amount

    debit = Transaction(
        account_id=source.id,
        transaction_type="debit",
        amount=amount,
        balance_after=source.balance,
        currency=source.currency,
        reference=debit_ref,
        description=description or f"Transfer to {to_account_number}",
        counterparty_account_number=to_account_number,
    )
    credit = Transaction(
        account_id=destination.id,
        transaction_type="credit",
        amount=amount,
        balance_after=destination.balance,
        currency=destination.currency,
        reference=credit_ref,
        description=description or f"Transfer from {from_account_number}",
        counterparty_account_number=from_account_number,
    )
    db.add_all([debit, credit])
    db.flush()  # populates ids and server-generated created_at

    record_audit(
        db,
        actor_id=customer.id,
        action="transfer.completed",
        entity_type="transaction",
        entity_id=debit.id,
        details={"reference": reference, "amount": str(amount), "currency": source.currency},
        ip_address=ip_address,
    )
    db.commit()

    return (
        TransferResult(
            reference=reference,
            from_account_number=from_account_number,
            to_account_number=to_account_number,
            amount=amount,
            currency=source.currency,
            status=debit.status,
            balance_after=debit.balance_after,
            created_at=debit.created_at,
        ),
        True,
    )
