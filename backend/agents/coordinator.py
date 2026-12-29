from collections.abc import AsyncIterator

from langchain_core.messages import HumanMessage
from langgraph.types import Command

from agents.transfer_agent import is_pending_expired
from api.schemas import PendingTransfer
from config import settings
from graph.state import ChatContext
from graph.streaming import NODE_LABELS
from graph.workflow import build_chat_graph
from llm.gateway import message_text


chat_graph = build_chat_graph()
CONFIRM_OR_CANCEL = {"confirm", "cancel"}
WAITING_REPLY = (
    "A transfer is waiting for your approval. Reply confirm to send it, or cancel to stop."
)


def _pending_out(value):
    if value is None or isinstance(value, PendingTransfer):
        return value
    return PendingTransfer.model_validate(value)


def _pending_json(value):
    pending = _pending_out(value)
    if pending is None:
        return None
    return pending.model_dump(mode="json")


def _thread_config(thread_id: str | None) -> dict:
    if not thread_id:
        raise ValueError("A chat thread id is required.")
    thread_id = str(thread_id)
    return {
        "configurable": {"thread_id": thread_id},
        "run_name": "banking-chat",
        "tags": [f"provider:{settings.LLM_PROVIDER}"],
        "metadata": {"thread_id": thread_id},
    }


def _reply_and_pending(result) -> tuple[str, PendingTransfer | None]:
    values = result if isinstance(result, dict) else {}
    reply = message_text(values.get("reply", ""))

    pending = _pending_out(values.get("pending"))
    interrupts = values.get("__interrupt__") or ()
    if interrupts:
        payload = getattr(interrupts[0], "value", None)
        if isinstance(payload, dict):
            if not reply:
                interrupt_reply = payload.get("reply")
                if isinstance(interrupt_reply, str):
                    reply = interrupt_reply
            if pending is None and payload.get("pending") is not None:
                pending = _pending_out(payload.get("pending"))

    return reply, pending


def _chat_input(message: str, pending) -> dict:
    return {
        "messages": [HumanMessage(content=message)],
        "message": message,
        "pending": pending,
        "routesIntentDecisions": [],
        "reply": "",
        "summarizer": {
            "accounts_summary": "",
            "transactions_summary": "",
            "services_summary": "",
            "transfer_summary": "",
            "unsupported_summary": "",
        },
        "approval_decision": None,
        "input_blocked": False,
    }


async def _snapshot_result(config: dict) -> dict:
    snapshot = await chat_graph.aget_state(config)
    result = dict(snapshot.values or {})
    interrupts = []
    for task in snapshot.tasks or ():
        interrupts.extend(getattr(task, "interrupts", None) or ())
    if interrupts:
        result["__interrupt__"] = interrupts
    return result


async def stream_customer_question(
    message: str,
    access_token: str,
    thread_id: str | None = None,
) -> AsyncIterator[dict]:
    config = _thread_config(thread_id)
    snapshot = await chat_graph.aget_state(config)
    waiting = bool(snapshot.next)
    values = snapshot.values or {}

    yield {"type": "status", "node": "chat", "label": "Starting"}

    if waiting:
        expired = is_pending_expired(values.get("pending"))
        if not expired and message.strip().lower() not in CONFIRM_OR_CANCEL:
            yield {
                "type": "status",
                "node": "approval",
                "label": NODE_LABELS["approval"],
            }
            yield {
                "type": "final",
                "reply": WAITING_REPLY,
                "pending": _pending_json(values.get("pending")),
            }
            return
        graph_input = Command(
            resume=message.strip().lower(),
            update={"message": message},
        )
    else:
        graph_input = _chat_input(message, values.get("pending"))

    async for part in chat_graph.astream(
        graph_input,
        config,
        context=ChatContext(access_token=access_token),
        stream_mode=["custom"],
        version="v2",
    ):
        data = part.get("data")
        if part.get("type") == "custom" and isinstance(data, dict) and data.get("type"):
            yield data

    reply, pending = _reply_and_pending(await _snapshot_result(config))
    yield {
        "type": "final",
        "reply": reply,
        "pending": _pending_json(pending),
    }
