import uuid
from typing import Any

from sqlalchemy.orm import Session

from database.models import AuditLog
from database.session import SessionLocal
from security.authentication import decode_access_token


def record_audit(
    db: Session,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    actor_type: str = "customer",
) -> None:
    """Add an audit row to the current session (caller commits).

    Never put raw PII (full account numbers, names, emails) in `details`.
    """
    db.add(
        AuditLog(
            actor_id=actor_id,
            actor_type=actor_type,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
        )
    )


def actor_id_from_token(access_token: str) -> uuid.UUID | None:
    subject = decode_access_token(access_token)
    if not subject:
        return None
    try:
        return uuid.UUID(subject)
    except ValueError:
        return None


def pending_audit_details(pending) -> dict[str, str]:
    if pending is None:
        return {}
    amount = pending.amount if hasattr(pending, "amount") else pending.get("amount")
    details = {"amount": str(amount)} if amount is not None else {}
    key = (
        pending.idempotency_key
        if hasattr(pending, "idempotency_key")
        else pending.get("idempotency_key")
        if isinstance(pending, dict)
        else None
    )
    if key:
        details["idempotency_key"] = str(key)
    return details


def record_customer_event(
    access_token: str,
    action: str,
    details: dict[str, Any] | None = None,
    entity_type: str = "transfer",
) -> None:
    """Write a customer audit row in its own committed session."""
    with SessionLocal() as db:
        record_audit(
            db,
            actor_id=actor_id_from_token(access_token),
            action=action,
            entity_type=entity_type,
            details=details,
        )
        db.commit()
