

from sqlalchemy import select
from database.models import Account, Transaction
from mcp_servers.auth import _current_customer
from api.schemas import TransactionOut
from database.session import SessionLocal
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("transactions_server")


@mcp.tool()
async def list_transactions(account_number:str, limit:int = 20) -> list[TransactionOut]:
    """List the logged-in customer's transactions."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        accounts = db.scalars(
            select(Transaction).join(Account,Transaction.account_id == Account.id).where(Account.account_number == account_number)
            .where(Account.customer_id == customer.id)
            .order_by(Transaction.created_at.desc()).limit(limit)
        ).all()
        return [TransactionOut.model_validate(account) for account in accounts]

@mcp.tool()
async def get_transaction(reference:str) -> TransactionOut:
    """Get a transaction by reference."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        transaction = db.scalar(
            select(Transaction).join(Account, Transaction.account_id == Account.id)
            .where(Account.customer_id == customer.id, Transaction.reference == reference)
        )
        if not transaction:
            raise ValueError("Transaction not found")
        return TransactionOut.model_validate(transaction)
@mcp.tool()
async def get_transaction_by_account(account_number:str) -> TransactionOut:
    """Get a transaction by account number."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        transactions = db.scalar(
            select(Transaction).join(Account, Transaction.account_id == Account.id)
            .where(Account.customer_id == customer.id, Account.account_number == account_number)
        ).order_by(Transaction.created_at.desc()).all()
        if not transactions:
            raise ValueError("Transaction not found")
        return [TransactionOut.model_validate(transaction) for transaction in transactions]



if __name__ == "__main__":
    mcp.run()