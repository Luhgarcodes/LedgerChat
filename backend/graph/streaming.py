from typing import Any

from langgraph.config import get_stream_writer

SENSITIVE_KEYS = {
    "access_token",
    "authorization",
    "password",
    "token",
    "mcp_access_token",
}

NODE_LABELS = {
    "guard": "Checking your message",
    "route": "Routing your request",
    "accounts": "Accounts assistant is working",
    "transactions": "Transactions assistant is working",
    "services": "Services assistant is working",
    "transfer": "Preparing the transfer",
    "approval": "Waiting for confirm or cancel",
    "execute": "Sending the transfer",
    "cancel": "Cancelling the transfer",
    "summarizer": "Writing the reply",
    "output_guard": "Checking the reply",
    "unsupported": "Checking what I can help with",
}


def emit(event: dict[str, Any]) -> None:
    """Send a custom stream event when the graph is running."""
    try:
        writer = get_stream_writer()
    except RuntimeError:
        return
    writer(event)


def emit_status(node: str, label: str | None = None) -> None:
    emit(
        {
            "type": "status",
            "node": node,
            "label": label or NODE_LABELS.get(node, f"Running {node}"),
        }
    )


MAX_ARG_STRING = 200
MAX_ARG_ITEMS = 20
MAX_ARG_DEPTH = 4


def _cap_string(text: str) -> str:
    if len(text) <= MAX_ARG_STRING:
        return text
    return text[:MAX_ARG_STRING] + "..."


def safe_args(value: Any, _depth: int = 0) -> Any:
    """Drop secrets, cap size, and convert values so stream events stay JSON-safe."""
    if _depth >= MAX_ARG_DEPTH:
        return "..."
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if str(key).lower() in SENSITIVE_KEYS:
                continue
            if len(cleaned) >= MAX_ARG_ITEMS:
                cleaned["..."] = f"{len(value) - MAX_ARG_ITEMS} more"
                break
            cleaned[_cap_string(str(key))] = safe_args(item, _depth + 1)
        return cleaned
    if isinstance(value, (list, tuple)):
        items = [safe_args(item, _depth + 1) for item in value[:MAX_ARG_ITEMS]]
        if len(value) > MAX_ARG_ITEMS:
            items.append(f"... {len(value) - MAX_ARG_ITEMS} more")
        return items
    if isinstance(value, str):
        return _cap_string(value)
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return _cap_string(str(value))
