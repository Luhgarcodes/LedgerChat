from langgraph.types import Command

from api.schemas import PendingTransfer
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


def _thread_config(thread_id: str | None) -> dict:
    if not thread_id:
        raise ValueError("A chat thread id is required.")
    return {"configurable": {"thread_id": str(thread_id)}}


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


async def answer_customer_question(
    message: str,
    access_token: str,
    thread_id: str | None = None,
) -> tuple[str, PendingTransfer | None]:
    config = _thread_config(thread_id)
    snapshot = await chat_graph.aget_state(config)
    waiting = bool(snapshot.next)
    values = snapshot.values or {}

    if waiting:
        if message.strip().lower() not in CONFIRM_OR_CANCEL:
            return WAITING_REPLY, _pending_out(values.get("pending"))
        result = await chat_graph.ainvoke(
            Command(
                resume=message.strip().lower(),
                update={"access_token": access_token, "message": message},
            ),
            config,
        )
        return _reply_and_pending(result)

    result = await chat_graph.ainvoke(
        {
            "message": message,
            "access_token": access_token,
            "pending": values.get("pending"),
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
        },
        config,
    )
    return _reply_and_pending(result)


if __name__ == "__main__":
    import asyncio

    result = asyncio.run(
        answer_customer_question(
            "I want to know my account balance.",
            "1234567890",
            "debug-thread",
        )
    )
    print(result)
