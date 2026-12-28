from graph.streaming import emit, emit_status
from llm.gateway import get_chat_model, message_delta, message_text

SUMMARY_FIELDS = (
    ("accounts", "accounts_summary"),
    ("transactions", "transactions_summary"),
    ("services", "services_summary"),
    ("transfer", "transfer_summary"),
    ("unsupported", "unsupported_summary"),
)

SYSTEM_PROMPT = """
You write the final reply for a banking chat.

You receive:
- the customer's original message
- the answers already produced by specialist assistants

Write one clear customer-facing reply that covers every specialist answer.

Rules:
- Use only facts, figures, names, account numbers, references, and statuses that appear in the specialist answers.
- Never invent a balance, account, transaction, beneficiary, transfer, profile detail, or KYC status.
- Keep every exact figure, currency, account number, and reference from the specialist answers.
- If a specialist said something was not found, keep that statement.
- Skip any specialist section that is empty.
- If more than one specialist answered, combine the answers into one readable passage, in the order they appear below.
- If only one specialist answered, keep that answer and do not drop facts.
- Do not mention routing, agents, tools, or that a summarizer was used.
- Do not add policy advice, product offers, or extra banking instructions.
- If a transfer is waiting for confirmation, keep the confirmation instruction exactly as the transfer specialist wrote it.
- If no specialist answer is available, say the request could not be completed and ask the customer to try again.
"""


def _filled_sections(summarizer: dict | None) -> list[tuple[str, str]]:
    values = summarizer or {}
    sections: list[tuple[str, str]] = []
    for label, field in SUMMARY_FIELDS:
        text = values.get(field)
        if isinstance(text, str) and text.strip():
            sections.append((label, text.strip()))
    return sections


async def summarize_agent_responses(message: str, summarizer: dict | None) -> str:
    emit_status("summarizer")
    sections = _filled_sections(summarizer)
    if not sections:
        reply = "I could not complete that request. Please try again."
        emit({"type": "token", "text": reply})
        return reply
    if len(sections) == 1:
        reply = sections[0][1]
        emit({"type": "token", "text": reply})
        return reply

    specialist_block = "\n\n".join(
        f"{label}:\n{text}" for label, text in sections
    )
    reply = ""
    async for chunk in get_chat_model().astream(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Customer message:\n{message}\n\n"
                    f"Specialist answers:\n{specialist_block}"
                ),
            },
        ]
    ):
        delta = message_delta(chunk.content)
        if delta:
            reply += delta
            emit({"type": "token", "text": delta})
    return message_text(reply)