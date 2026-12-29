from sqlalchemy import select
from database.models import Account, Transaction
from mcp_servers.auth import _current_customer
from api.schemas import TransactionOut
from database.session import SessionLocal
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("transactions_server")

MIN_LIMIT = 1
MAX_LIMIT = 100
DEFAULT_LIMIT = 20
_IGNORED_ACCOUNT_VALUES = {"all", "none", "null"}


def _clamp_limit(limit: int) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError) as exc:
        raise ValueError("limit must be an integer") from exc
    if value < MIN_LIMIT or value > MAX_LIMIT:
        raise ValueError(f"limit must be between {MIN_LIMIT} and {MAX_LIMIT}")
    return value


def _normalize_account_number(account_number: str | None) -> str | None:
    if account_number is None:
        return None
    value = account_number.strip()
    if not value or value.lower() in _IGNORED_ACCOUNT_VALUES:
        return None
    return value


def _own_account(db, customer, account_number: str) -> Account:
    account = db.scalar(
        select(Account).where(
            Account.account_number == account_number,
            Account.customer_id == customer.id,
        )
    )
    if account is None:
        raise ValueError("Account not found")
    return account


@mcp.tool()
async def list_transactions(
    account_number: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> list[TransactionOut]:
    """List the logged-in customer's transactions.
    If account_number is omitted, return transactions across all of their accounts.
    If account_number is given, return transactions for that account only.
    """
    limit = _clamp_limit(limit)
    account_number = _normalize_account_number(account_number)

    with SessionLocal() as db:
        customer = _current_customer(db)
        stmt = (
            select(Transaction)
            .join(Account, Transaction.account_id == Account.id)
            .where(Account.customer_id == customer.id)
        )

        if account_number:
            account = _own_account(db, customer, account_number)
            stmt = stmt.where(Transaction.account_id == account.id)

        transactions = db.scalars(
            stmt.order_by(Transaction.created_at.desc()).limit(limit)
        ).all()
        return [TransactionOut.model_validate(transaction) for transaction in transactions]


@mcp.tool()
async def get_transaction(reference: str) -> TransactionOut:
    """Get a transaction by reference."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        transaction = db.scalar(
            select(Transaction)
            .join(Account, Transaction.account_id == Account.id)
            .where(
                Account.customer_id == customer.id,
                Transaction.reference == reference,
            )
        )
        if not transaction:
            raise ValueError("Transaction not found")
        return TransactionOut.model_validate(transaction)


@mcp.tool()
async def get_transaction_by_account(
    account_number: str,
    limit: int = DEFAULT_LIMIT,
) -> list[TransactionOut]:
    """List recent transactions for one of the logged-in customer's accounts."""
    return await list_transactions(account_number=account_number, limit=limit)


if __name__ == "__main__":
    mcp.run()
