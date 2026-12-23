from typing import Literal, TypedDict

from backend.api.schemas import PendingTransfer

RouteName = Literal["accounts", "transactions", "services", "transfer","unsupported"]


class ChatState(TypedDict):
    message: str
    access_token: str
    pending: PendingTransfer | None
    route: RouteName
    reply: str