"""Import every model so Base.metadata is fully populated (needed by Alembic)."""

from database.models.account import Account
from database.models.audit_log import AuditLog
from database.models.beneficiary import Beneficiary
from database.models.customer import Customer
from database.models.transaction import Transaction

__all__ = ["Account", "AuditLog", "Beneficiary", "Customer", "Transaction"]
