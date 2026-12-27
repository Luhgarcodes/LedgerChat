import logging

from fastapi import APIRouter, Depends, HTTPException, status

from agents.coordinator import answer_customer_question
from api.dependencies.auth import get_current_customer, oauth2_scheme
from api.schemas import ChatReply, ChatRequest, PendingTransfer
from database.models import Customer
from llm.gateway import message_text

router = APIRouter(tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("/chat", response_model=ChatReply)
async def chat(
    body: ChatRequest,
    token: str = Depends(oauth2_scheme),
    customer: Customer = Depends(get_current_customer),
):
    """Answer a banking question for the logged-in customer."""
    try:
        reply, pending = await answer_customer_question(
            body.message,
            token,
            str(customer.id),
        )
    except Exception:
        logger.exception("Chat coordinator failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The banking assistant could not answer right now.",
        )

    reply = message_text(reply)
    if isinstance(pending, dict):
        pending = PendingTransfer.model_validate(pending)

    return ChatReply(reply=reply, pending=pending)
