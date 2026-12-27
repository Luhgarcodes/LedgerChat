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


class ChatState(TypedDict):
    message: str
    access_token: str
    pending: PendingTransfer | None
    routesIntentDecisions: list[RouteIntentDecision]
    reply: str
    approval_decision: str | None
