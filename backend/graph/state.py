from dataclasses import dataclass
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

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

@dataclass
class ChatContext:
    """Per-request auth. Kept off ChatState so checkpoints and traces never store the JWT."""

    access_token: str


class ChatState(TypedDict):
    messages: Annotated[list[AnyMessage],add_messages]
    message: str
    pending: PendingTransfer | None
    routesIntentDecisions: list[RouteIntentDecision]
    reply: str
    summarizer: SummarizerState
    approval_decision: str | None
    input_blocked: bool
