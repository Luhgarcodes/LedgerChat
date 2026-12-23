from api.schemas import BeneficiaryOut, CustomerOut
from database.models import Beneficiary
from mcp.server.mcpserver import MCPServer
from sqlalchemy import select
from mcp_servers.auth import _current_customer
from database.session import SessionLocal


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



        
if __name__ == "__main__":
    mcp.run()