import uuid
from datetime import datetime, timezone
from decimal import Decimal

from api.schemas import BeneficiaryOut, CustomerOut, PendingTransfer, TransferOut
from database.models import Account, Beneficiary
from database.session import SessionLocal
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_servers.auth import _current_customer
from services.audit import record_audit
from services.errors import ServiceError
from services.transfers import MAX_TRANSFER_AMOUNT, PENDING_TRANSFER_TTL, transfer_funds
from sqlalchemy import select


mcp = MCPServer("services_server")



@mcp.tool()
async def get_profile() -> CustomerOut:
    """Return the logged-in customer's name, email, and KYC status."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        return CustomerOut.model_validate(customer)

@mcp.tool()
async def list_beneficiaries() -> list[BeneficiaryOut]:
    """List the logged-in customer's beneficiaries."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        beneficiaries = db.scalars(
            select(Beneficiary)
            .where(Beneficiary.customer_id == customer.id)
            .order_by(Beneficiary.name)
        ).all()
        return [BeneficiaryOut.model_validate(benf) for benf in beneficiaries]


@mcp.tool()
async def preview_transfer(
    from_account_number: str,
    to_account_number: str,
    amount: Decimal,
    description: str | None = None,
) -> PendingTransfer:
    """Validate a transfer and return a pending confirmation payload. Does not move money."""
    amount = Decimal(amount).quantize(Decimal("0.01"))
    with SessionLocal() as db:
        customer = _current_customer(db)
        if from_account_number == to_account_number:
            raise ToolError("Cannot transfer to the same account")
        if amount <= 0:
            raise ToolError("Amount must be greater than zero")
        if amount > MAX_TRANSFER_AMOUNT:
            raise ToolError(
                f"Amount exceeds the per-transfer limit of {MAX_TRANSFER_AMOUNT}"
            )
        if customer.kyc_status != "verified":
            raise ToolError("KYC verification is required to transfer funds")

        from_account = db.scalar(
            select(Account).where(
                Account.customer_id == customer.id,
                Account.account_number == from_account_number,
            )
        )
        if from_account is None:
            raise ToolError("Source account not found")

        to_account = db.scalar(
            select(Account).where(Account.account_number == to_account_number)
        )
        beneficiary = db.scalar(
            select(Beneficiary).where(
                Beneficiary.customer_id == customer.id,
                Beneficiary.account_number == to_account_number,
            )
        )
        own_destination = (
            to_account is not None and to_account.customer_id == customer.id
        )
        if not own_destination:
            if beneficiary is None:
                raise ToolError(
                    "Destination must be one of your accounts or a saved beneficiary"
                )
            if to_account is None:
                raise ToolError("Transfers to other banks are not supported yet")

        if from_account.status != "active":
            raise ToolError("Source account is not active")
        if to_account.status != "active":
            raise ToolError("Destination account is not active")
        if from_account.currency != to_account.currency:
            raise ToolError("Currency mismatch between accounts")
        if from_account.balance < amount:
            raise ToolError("Insufficient funds")

        from_label = f"{from_account.account_type} {from_account.account_number}"
        if beneficiary is not None:
            to_label = beneficiary.nickname or beneficiary.name
        else:
            to_label = f"{to_account.account_type} {to_account.account_number}"

        pending = PendingTransfer(
            from_account_number=from_account_number,
            to_account_number=to_account_number,
            amount=amount,
            description=description,
            to_label=to_label,
            from_label=from_label,
            idempotency_key=str(uuid.uuid4()),
            expires_at=datetime.now(timezone.utc) + PENDING_TRANSFER_TTL,
        )
        record_audit(
            db,
            actor_id=customer.id,
            action="transfer.previewed",
            entity_type="transfer",
            details={
                "amount": str(pending.amount),
                "currency": from_account.currency,
                "idempotency_key": pending.idempotency_key,
            },
        )
        db.commit()
        return pending


@mcp.tool()
async def execute_transfer(
    from_account_number: str,
    to_account_number: str,
    amount: Decimal,
    description: str | None = None,
    idempotency_key: str | None = None,
) -> TransferOut:
    """Execute a confirmed transfer for the logged-in customer."""
    with SessionLocal() as db:
        customer = _current_customer(db)
        try:
            result, _created = transfer_funds(
                db,
                customer,
                from_account_number=from_account_number,
                to_account_number=to_account_number,
                amount=amount,
                description=description,
                idempotency_key=idempotency_key,
            )
        except ServiceError as exc:
            db.rollback()
            raise ToolError(exc.message) from exc
        return TransferOut.model_validate(result)





if __name__ == "__main__":
    mcp.run()