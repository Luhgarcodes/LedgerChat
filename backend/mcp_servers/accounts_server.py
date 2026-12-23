import os
import uuid

from sqlalchemy import select
from backend.api.schemas import AccountOut, TransactionOut
from backend.security.authentication import decode_access_token
from mcp.server.fastmcp import FastMCP
from database.models import Account, Customer, Transaction
from database.session import SessionLocal

mcp = FastMCP("accounts_server")

def _current_customer(db) -> Customer:
    """Identity comes from the environment (set by the agent layer), never from tool args."""
    subject = decode_access_token(os.environ.get("MCP_ACCESS_TOKEN", ""))
    customer = db.get(Customer, uuid.UUID(subject)) if subject else None
    if customer is None or customer.status != "active":
        raise PermissionError("Not authenticated")
    return customer


@mcp.tool()
async def get_account(account_number:str) -> list[AccountOut]:
    """Get one of the logged-in customer's accounts by account number."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        accounts = db.scalars(
            select(Account).where(Account.customer_id == customer.id)
        ).all()
        return [AccountOut.model_validate(a) for a in accounts]

@mcp.tool()
async def get_balance(account_number:str) -> list[TransactionOut]:
    """Get the balance for a given account number."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        account = db.scalar(select(Account).where(Account.account_number == account_number))
        if not account:
            raise ValueError(f"Account {account_number} not found")
        return account.balance



if __name__ == "__main__":
    mcp.run()