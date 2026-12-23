import logging

from fastapi import APIRouter, Depends, HTTPException, status
from groq import RateLimitError

from agents.coordinator import answer_customer_question
from api.dependencies.auth import get_current_customer, oauth2_scheme
from api.schemas import ChatReply, ChatRequest
from database.models import Customer

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatReply)
async def chat(
    body: ChatRequest,
    token: str = Depends(oauth2_scheme),
    customer: Customer = Depends(get_current_customer),
):
    """Answer an accounts question for the logged-in customer."""
    try:
        reply = await answer_customer_question(body.message, token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The accounts assistant could not answer right now.",
        )

    if not isinstance(reply, str):
        reply = str(reply)

    return ChatReply(reply=reply)