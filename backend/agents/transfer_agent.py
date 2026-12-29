import os
import sys
from decimal import Decimal
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from langsmith import traceable
from pydantic import BaseModel, Field, field_validator

from api.schemas import AccountOut, BeneficiaryOut, PendingTransfer, TransferOut
from graph.streaming import emit, emit_status, safe_args
from llm.gateway import get_chat_model

BACKEND_DIR = Path(__file__).resolve().parent.parent
EXPIRED_REPLY = "This transfer request has expired. Please start a new transfer."

EXTRACT_PROMPT = """
Extract a transfer request from the customer's message.
Return only values that are explicitly present.
- from_account_number: source account number, if stated
- to_account_number: destination account number, if stated
- to_name: beneficiary name or nickname, if the destination is a person
- amount: transfer amount as a number only, without currency words
- description: optional note
Do not invent account numbers or amounts.
"""


class TransferDraft(BaseModel):
    from_account_number: str | None = Field(default=None)
    to_account_number: str | None = Field(default=None)
    to_name: str | None = Field(default=None)
    amount: Decimal | None = Field(default=None)
    description: str | None = Field(default=None)

    @field_validator("amount", mode="before")
    @classmethod
    def parse_amount(cls, value):
        if value is None or value == "":
            return None
        if isinstance(value, (Decimal, int, float)):
            return value
        text = str(value).strip().lower().replace(",", "")
        for token in ("₹", "rs.", "rs", "inr", "rupees", "rupee"):
            text = text.replace(token, " ")
        cleaned = " ".join(text.split())
        return cleaned or None


def _transport(module: str, access_token: str) -> StdioTransport:
    return StdioTransport(
        command=sys.executable,
        args=["-m", module],
        env={
            **os.environ,
            "MCP_ACCESS_TOKEN": access_token,
            "PYTHONPATH": str(BACKEND_DIR),
        },
        cwd=str(BACKEND_DIR),
    )


def _tool_error(result) -> str:
    texts = []
    for block in result.content or []:
        text = getattr(block, "text", None)
        if text:
            texts.append(text)
    message = " ".join(texts) if texts else "The transfer could not be completed."
    prefix = "Error executing tool "
    if message.startswith(prefix) and ": " in message:
        return message.split(": ", 1)[1]
    return message


@traceable(
    name="transfer_tool",
    run_type="tool",
    process_inputs=lambda inputs: {
        "module": inputs.get("module"),
        "tool": inputs.get("name"),
        "arguments": inputs.get("arguments"),
    },
)
async def _call_tool(module: str, access_token: str, name: str, arguments: dict | None = None):
    emit(
        {
            "type": "tool_start",
            "agent": "transfer",
            "tool": name,
            "args": safe_args(arguments or {}),
        }
    )
    try:
        async with Client(_transport(module, access_token)) as client:
            result = await client.call_tool(name, arguments or {}, raise_on_error=False)
            if result.is_error:
                raise ValueError(_tool_error(result))
            emit({"type": "tool_end", "agent": "transfer", "tool": name, "ok": True})
            return result.data
    except Exception:
        emit({"type": "tool_end", "agent": "transfer", "tool": name, "ok": False})
        raise


def _looks_like_account_number(value: str | None) -> bool:
    return bool(value) and value.isalnum() and 6 <= len(value) <= 34 and any(ch.isdigit() for ch in value)


def _unwrap(data):
    if data is None or isinstance(data, (str, int, float, bool)):
        return data
    if isinstance(data, list):
        return [_unwrap(item) for item in data]
    if isinstance(data, dict):
        unwrapped = {key: _unwrap(value) for key, value in data.items()}
        if set(unwrapped) in ({"result"}, {"root"}):
            return unwrapped[next(iter(unwrapped))]
        return unwrapped
    if hasattr(data, "model_dump"):
        return _unwrap(data.model_dump())
    if hasattr(data, "root"):
        return _unwrap(data.root)
    if hasattr(data, "result") and not isinstance(data, type):
        return _unwrap(data.result)
    if hasattr(data, "__dict__"):
        values = {
            key: _unwrap(value)
            for key, value in vars(data).items()
            if not key.startswith("_")
        }
        if set(values) in ({"result"}, {"root"}):
            return values[next(iter(values))]
        return values
    return data


def _as_pending(data) -> PendingTransfer:
    if isinstance(data, PendingTransfer):
        return data
    return PendingTransfer.model_validate(_unwrap(data))


def _as_transfer(data) -> TransferOut:
    if isinstance(data, TransferOut):
        return data
    return TransferOut.model_validate(_unwrap(data))


def _as_pending_state(pending) -> PendingTransfer | None:
    if pending is None:
        return None
    if isinstance(pending, PendingTransfer):
        return pending
    return PendingTransfer.model_validate(pending)


def is_pending_expired(pending) -> bool:
    state = _as_pending_state(pending)
    return state is not None and state.is_expired()


async def extract_transfer_draft(message: str) -> TransferDraft:
    model = get_chat_model().with_structured_output(TransferDraft, method="json_schema")
    draft = await model.ainvoke(
        [
            {"role": "system", "content": EXTRACT_PROMPT},
            {"role": "user", "content": message},
        ]
    )
    if isinstance(draft, TransferDraft):
        return draft
    return TransferDraft.model_validate(draft)


async def resolve_transfer_draft(draft: TransferDraft, access_token: str) -> TransferDraft:
    to_account_number = (draft.to_account_number or "").strip() or None
    to_name = (draft.to_name or "").strip() or None

    if to_account_number and not _looks_like_account_number(to_account_number):
        to_name = to_name or to_account_number
        to_account_number = None

    if not to_account_number and to_name:
        beneficiaries = _unwrap(
            await _call_tool(
                "mcp_servers.services_server",
                access_token,
                "list_beneficiaries",
            )
        ) or []
        matches = []
        needle = to_name.lower()
        for item in beneficiaries:
            beneficiary = (
                item if isinstance(item, BeneficiaryOut) else BeneficiaryOut.model_validate(item)
            )
            labels = {
                beneficiary.name.lower(),
                (beneficiary.nickname or "").lower(),
            }
            if needle in labels:
                matches.append(beneficiary)
        if len(matches) == 1:
            to_account_number = matches[0].account_number
        elif len(matches) > 1:
            raise ValueError("Several saved beneficiaries match that name. Use the account number.")
        else:
            raise ValueError("Destination must be one of your accounts or a saved beneficiary")

    from_account_number = (draft.from_account_number or "").strip() or None
    if not from_account_number:
        accounts = _unwrap(
            await _call_tool(
                "mcp_servers.accounts_server",
                access_token,
                "list_accounts",
            )
        ) or []
        active = []
        for item in accounts:
            account = item if isinstance(item, AccountOut) else AccountOut.model_validate(item)
            if account.status == "active":
                active.append(account)
        if len(active) == 1:
            from_account_number = active[0].account_number

    return TransferDraft(
        from_account_number=from_account_number,
        to_account_number=to_account_number,
        to_name=to_name,
        amount=draft.amount,
        description=draft.description,
    )


async def preview_chat_transfer(message: str, access_token: str) -> tuple[str, PendingTransfer | None]:
    emit_status("transfer", "Extracting transfer details")
    draft = await resolve_transfer_draft(await extract_transfer_draft(message), access_token)
    missing = []
    if not draft.from_account_number:
        missing.append("the source account number")
    if not draft.to_account_number:
        missing.append("the destination account or saved beneficiary")
    if draft.amount is None:
        missing.append("the amount")
    if missing:
        return (
            "I can prepare that transfer after you provide " + ", ".join(missing) + ".",
            None,
        )

    pending = _as_pending(
        await _call_tool(
            "mcp_servers.services_server",
            access_token,
            "preview_transfer",
            {
                "from_account_number": draft.from_account_number,
                "to_account_number": draft.to_account_number,
                "amount": str(draft.amount),
                "description": draft.description,
            },
        )
    )
    reply = (
        f"Please confirm a transfer of {pending.amount} from {pending.from_label} "
        f"to {pending.to_label}. Reply confirm to send it, or cancel to stop."
    )
    return reply, pending


async def execute_chat_transfer(pending: PendingTransfer | dict | None, access_token: str) -> str:
    emit_status("execute")
    confirmed = _as_pending_state(pending)
    if confirmed is None:
        raise ValueError("There is no transfer waiting for confirmation.")
    if confirmed.is_expired():
        raise ValueError(EXPIRED_REPLY)

    receipt = _as_transfer(
        await _call_tool(
            "mcp_servers.services_server",
            access_token,
            "execute_transfer",
            {
                "from_account_number": confirmed.from_account_number,
                "to_account_number": confirmed.to_account_number,
                "amount": str(confirmed.amount),
                "description": confirmed.description,
                "idempotency_key": confirmed.idempotency_key,
            },
        )
    )
    return (
        f"Transfer complete. {receipt.amount} {receipt.currency} moved from "
        f"{receipt.from_account_number} to {receipt.to_account_number}. "
        f"Reference {receipt.reference}. Balance after: {receipt.balance_after}."
    )
