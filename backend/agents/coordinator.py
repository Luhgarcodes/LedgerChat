from api.schemas import PendingTransfer
from graph.workflow import build_chat_graph

chat_graph = build_chat_graph()


async def answer_customer_question(
    message: str,
    access_token: str,
    pending: PendingTransfer | None = None,
) -> tuple[str, PendingTransfer | None]:
    result = await chat_graph.ainvoke(
        {
            "message": message,
            "access_token": access_token,
            "pending": pending,
            "route": "unsupported",
            "reply": "",
        }
    )
    reply = result.get("reply", "")
    if not isinstance(reply, str):
        reply = str(reply)

    pending_out = result.get("pending")
    if isinstance(pending_out, dict):
        pending_out = PendingTransfer.model_validate(pending_out)
    return reply, pending_out


if __name__ == "__main__":
    import asyncio

    result = asyncio.run(
        answer_customer_question("I want to know my account balance.", "1234567890")
    )
    print(result)
