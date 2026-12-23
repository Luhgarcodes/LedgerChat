
from decimal import Decimal


from mcp.server.mcpserver import MCPServer
from sqlalchemy import select
from pydantic import BaseModel

from api.schemas import AccountOut
from database.models import Account, Customer
from database.session import SessionLocal
from mcp_servers.auth import _current_customer


mcp = MCPServer("accounts_server")
class BalanceOut(BaseModel):
    account_number: str
    currency: str
    balance: Decimal
    status: str


def _own_account(db, customer: Customer, account_number: str) -> Account:
    account = db.scalar(
        select(Account).where(
            Account.account_number == account_number,
            Account.customer_id == customer.id,
        )
    )
    # payload = AccountOut.model_validate(account).model_dump(mode="json")
    # with open("account.txt", "a", encoding="utf-8") as f:
    #     f.write(json.dumps(payload) + "\n")
    if account is None:
        raise ValueError("Account not found")
    return account


@mcp.tool()
async def list_accounts() -> list[AccountOut]:
    """List the logged-in customer's accounts."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        accounts = db.scalars(
            select(Account)
            .where(Account.customer_id == customer.id)
            .order_by(Account.account_number)
        ).all()
        return [AccountOut.model_validate(account) for account in accounts]


@mcp.tool()
async def get_account(account_number: str) -> AccountOut:
    """Get one of the logged-in customer's accounts by account number."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        account = _own_account(db, customer, account_number)
        return AccountOut.model_validate(account)


@mcp.tool()
async def get_balance(account_number: str) -> BalanceOut:
    """Get the balance of one of the logged-in customer's accounts."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        account = _own_account(db, customer, account_number)
        return BalanceOut(
            account_number=account.account_number,
            currency=account.currency,
            balance=account.balance,
            status=account.status,
        )


if __name__ == "__main__":
    mcp.run()