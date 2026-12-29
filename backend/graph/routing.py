from typing import Literal

from langchain_core.messages import SystemMessage
from pydantic import BaseModel, Field

from llm.gateway import get_chat_model

HISTORY_LIMIT = 10

ROUTER_PROMPT = """
You route a banking chat message to every specialist that must act on it.
Return one or more items in selectedRoute. Split compound requests.
Each item is a RouteIntentDecision: route + the intent that specialist should perform.

Choose route from:
- accounts: account list, account type, status, currency, or balance
- services: profile, name, email, KYC status, or saved beneficiaries
- transactions: transaction history, a transaction reference, amount, status,
  or any question that asks to show/list/check a past transfer
- transfer: ONLY when the customer wants to send money now, pay a beneficiary,
  or move funds between their own accounts
- unsupported: adding or deleting beneficiaries, banking policies, minimum-balance rules, or anything else

Rules:
- Use only the route values listed above.
- Put a distinct intent string on each item: what that specialist should do, based on the customer message.
- Preserve the order the customer asked for.
- If the message needs two or more specialists, include all of them.
- If none of the specialists can handle it, return a single unsupported item.
- Do not add extra routes that the message does not need.
- "show", "what was", "how much was transferred", "history" -> transactions.
- "transfer", "send", "pay", "move" with an amount to send now -> transfer.

Conversation context:
- Earlier turns of the conversation may appear before the latest customer message.
- Route ONLY the latest customer message. Earlier turns are context, not new requests.
- If the latest message refers to something from earlier ("above transaction",
  "that transfer", "it", "same account", "that beneficiary"), copy the exact
  identifier (transaction reference, account number, beneficiary name) from the
  earlier turns into the intent, so the specialist can act without the history.

Follow-up example:
Earlier: "get the date of transaction TRF-123-C"
Latest: "what amount was transferred in above transaction"
-> {"selectedRoute": [{"route": "transactions",
     "intent": "show the amount of transaction TRF-123-C"}]}

Expected output, matching RouteDecision:
{
  "selectedRoute": [
    {
      "route": "accounts",
      "intent": "show current account balance"
    }
  ]
}

Compound example:
{
  "selectedRoute": [
    {
      "route": "accounts",
      "intent": "show current account balance"
    },
    {
      "route": "transactions",
      "intent": "list recent transactions"
    }
  ]
}
"""


class RouteIntentDecision(BaseModel):
    route: Literal["accounts", "transactions", "services", "unsupported", "transfer"] = Field(
        description="The specialist that should handle this message."
    )
    intent:str = Field(
        description="The intent of the message. that need to do by the specialist."
    )

class RouteDecision(BaseModel):
    selectedRoute: list[RouteIntentDecision] = Field(
        description="The list of routes that are available to handle the message."
    )
# class RouteDecision(BaseModel):
#     route: Literal["accounts", "transactions", "services", "unsupported", "transfer"] = Field(
#         description="The specialist that should handle this message."
#     )


async def classify_route(message: str, state) -> list[RouteIntentDecision]:
    history = (state.get("messages") or [])[-HISTORY_LIMIT:]
    if not history:
      history = [{"role": "user", "content": message}]
    model = get_chat_model().with_structured_output(RouteDecision, method="json_schema")
    decision = await model.ainvoke([SystemMessage(content=ROUTER_PROMPT), *history])
    if isinstance(decision, RouteDecision):
        return decision.selectedRoute
    return RouteDecision(decision).selectedRoute
