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
    "route": "Routing your request",
    "accounts": "Accounts assistant is working",
    "transactions": "Transactions assistant is working",
    "services": "Services assistant is working",
    "transfer": "Preparing the transfer",
    "approval": "Waiting for confirm or cancel",
    "execute": "Sending the transfer",
    "cancel": "Cancelling the transfer",
    "summarizer": "Writing the reply",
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


def safe_args(value: Any) -> Any:
    """Drop secrets and convert values so stream events stay JSON-safe."""
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            if str(key).lower() in SENSITIVE_KEYS:
                continue
            cleaned[str(key)] = safe_args(item)
        return cleaned
    if isinstance(value, (list, tuple)):
        return [safe_args(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)
