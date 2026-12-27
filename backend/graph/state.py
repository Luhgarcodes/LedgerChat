from typing import Literal, TypedDict

from api.schemas import PendingTransfer
from graph.routing import RouteIntentDecision

RouteName = Literal[
    "accounts",
    "transactions",
    "services",
    "transfer",
    "approval",
    "execute",
    "cancel",
    "unsupported",
]


class SummarizerState(TypedDict):
    accounts_summary: str
    transactions_summary: str
    services_summary: str
    transfer_summary: str
    unsupported_summary: str

class ChatState(TypedDict):
    message: str
    access_token: str
    pending: PendingTransfer | None
    routesIntentDecisions: list[RouteIntentDecision]
    reply: str
    summarizer: SummarizerState
    approval_decision: str | None
