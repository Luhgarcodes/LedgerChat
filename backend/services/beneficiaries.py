import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.models import Beneficiary, Customer
from services.audit import record_audit
from services.errors import ConflictError, NotFoundError


def list_beneficiaries(db: Session, customer: Customer) -> list[Beneficiary]:
    return list(
        db.scalars(
            select(Beneficiary)
            .where(Beneficiary.customer_id == customer.id)
            .order_by(Beneficiary.created_at.desc())
        )
    )


def add_beneficiary(
    db: Session,
    customer: Customer,
    *,
    name: str,
    account_number: str,
    bank_name: str | None,
    ifsc_code: str | None,
    nickname: str | None,
    ip_address: str | None = None,
) -> Beneficiary:
    exists = db.scalar(
        select(Beneficiary.id).where(
            Beneficiary.customer_id == customer.id,
            Beneficiary.account_number == account_number,
        )
    )
    if exists:
        raise ConflictError("Beneficiary already exists", code="beneficiary_exists")

    beneficiary = Beneficiary(
        customer_id=customer.id,
        name=name,
        account_number=account_number,
        bank_name=bank_name,
        ifsc_code=ifsc_code,
        nickname=nickname,
    )
    db.add(beneficiary)
    try:
        db.flush()  # surfaces a concurrent duplicate via the unique constraint
    except IntegrityError:
        db.rollback()
        raise ConflictError("Beneficiary already exists", code="beneficiary_exists")

    record_audit(
        db,
        actor_id=customer.id,
        action="beneficiary.added",
        entity_type="beneficiary",
        entity_id=beneficiary.id,
        ip_address=ip_address,
    )
    db.commit()
    return beneficiary


def delete_beneficiary(
    db: Session,
    customer: Customer,
    beneficiary_id: uuid.UUID,
    ip_address: str | None = None,
) -> None:
    beneficiary = db.scalar(
        select(Beneficiary).where(
            Beneficiary.id == beneficiary_id,
            Beneficiary.customer_id == customer.id,
        )
    )
    if beneficiary is None:
        raise NotFoundError("Beneficiary not found")

    db.delete(beneficiary)
    record_audit(
        db,
        actor_id=customer.id,
        action="beneficiary.deleted",
        entity_type="beneficiary",
        entity_id=beneficiary_id,
        ip_address=ip_address,
    )
    db.commit()
