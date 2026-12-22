import uuid
from typing import Any

from sqlalchemy.orm import Session

from database.models import AuditLog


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
