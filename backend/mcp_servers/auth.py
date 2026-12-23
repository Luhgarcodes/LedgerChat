import os
import uuid
from database.models import Customer
from security.authentication import decode_access_token


def _current_customer(db) -> Customer:
    """Identity comes from the environment, never from tool arguments."""
    token = os.environ.get("MCP_ACCESS_TOKEN", "")
    subject = decode_access_token(token)
    if not subject:
        raise PermissionError("Not authenticated")
    try:
        customer_id = uuid.UUID(subject)
    except ValueError:
        raise PermissionError("Not authenticated")
    customer = db.get(Customer, customer_id)
    if customer is None or customer.status != "active":
        raise PermissionError("Not authenticated")
    return customer