from typing import Literal

from pydantic import BaseModel, Field

from graph.state import ChatState
from llm.gateway import get_chat_model

ROUTER_PROMPT = """
You route a banking chat message to exactly one specialist.
Choose:
- accounts: account list, account type, status, currency, or balance
- transactions: transaction history, a transaction reference, amount, or status
- services: profile, name, email, KYC status, or saved beneficiaries
- transfer: send money, pay a beneficiary, or move funds between the customer's own accounts
- unsupported: adding or deleting beneficiaries, banking policies, minimum-balance rules, or anything else
"""


class RouteDecision(BaseModel):
    route: Literal["accounts", "transactions", "services", "unsupported", "transfer"] = Field(
        description="The specialist that should handle this message."
    )


async def classify_route(message: str, state: ChatState) -> str:
    model = get_chat_model().with_structured_output(RouteDecision, method="json_schema")
    decision = await model.ainvoke(
        [
            {"role": "system", "content": ROUTER_PROMPT},
            {"role": "user", "content": message},
        ]
    )
    if isinstance(decision, RouteDecision):
        return decision.route
    return RouteDecision(route=decision).route
