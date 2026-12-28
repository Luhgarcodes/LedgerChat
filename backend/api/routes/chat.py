import json
import logging

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from agents.coordinator import stream_customer_question
from api.dependencies.auth import get_current_customer, oauth2_scheme
from api.schemas import ChatRequest
from database.models import Customer

router = APIRouter(tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("/chat/stream")
async def chat_stream(
    body: ChatRequest,
    token: str = Depends(oauth2_scheme),
    customer: Customer = Depends(get_current_customer),
):
    """Stream agent status, tool calls, tokens, and the final chat reply."""

    async def events():
        try:
            async for event in stream_customer_question(
                body.message,
                token,
                str(customer.id),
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
