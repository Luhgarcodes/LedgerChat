from typing import Literal, TypedDict

RouteName = Literal["accounts", "transactions", "services", "unsupported"]


class ChatState(TypedDict):
    message: str
    access_token: str
    route: RouteName
    reply: str