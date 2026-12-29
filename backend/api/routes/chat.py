import json
import logging
import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from agents.coordinator import stream_customer_question
from api.dependencies.auth import get_current_customer, oauth2_scheme
from api.schemas import ChatRequest
from database.models import Customer

router = APIRouter(tags=["chat"])
logger = logging.getLogger(__name__)


def owned_thread_id(customer_id: uuid.UUID, conversation_id: uuid.UUID) -> str:
    """Bind a conversation to the signed-in customer for checkpoint ownership."""
    return f"{customer_id}:{conversation_id}"


@router.post("/chat/stream")
async def chat_stream(
    body: ChatRequest,
    token: str = Depends(oauth2_scheme),
    customer: Customer = Depends(get_current_customer),
):
    """Stream agent status, tool calls, tokens, and the final chat reply."""
    thread_id = owned_thread_id(customer.id, body.conversation_id)

    async def events():
        try:
            async for event in stream_customer_question(
                body.message,
                token,
                thread_id,
            ):
                yield f"data: {json.dumps(event, default=str)}\n\n"
        except Exception:
            logger.exception("Chat stream failed")
            error = {
                "type": "error",
                "detail": "The banking assistant could not answer right now.",
            }
            yield f"data: {json.dumps(error)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
