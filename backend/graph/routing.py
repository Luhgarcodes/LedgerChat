from typing import Literal

from pydantic import BaseModel,Field

from graph.state import ChatState
from llm.gateway import get_chat_model

ROUTER_PROMPT = """
You route a banking chat message to exactly one specialist.
Choose:
- accounts: account list, account type, status, currency, or balance
- transactions: transaction history, a transaction reference, amount, or status
- services: profile, name, email, KYC status, or saved beneficiaries
- unsupported: transfers, adding or deleting beneficiaries, policies, or anything else
"""

class RouteDecision(BaseModel):
    route: Literal["accounts", "transactions", "services", "unsupported", "transfer"] = Field(
        description="The specialist that should handle this message."
    )
 
async def classify_route(message:str, state:ChatState) -> RouteDecision:
    model = get_chat_model().with_structured_output(RouteDecision,method="json_schema")
    decision = await model.ainvoke(
        [
            {"role": "system", "content": ROUTER_PROMPT},
            {"role": "user", "content": message},
        ]
    )
    return decision.route if isinstance(decision, RouteDecision) else RouteDecision(route=decision)