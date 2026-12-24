from typing import Literal
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from agents.accounts_agent import answer_account_question
from agents.service_agent import answer_service_question
from agents.transaction_agent import answer_transaction_question
from agents.transfer_agent import execute_chat_transfer, preview_chat_transfer
from graph.routing import classify_route
from graph.state import ChatState
from graph.checkpoints import checkpointer
from services.audit import pending_audit_details, record_customer_event



CONFIRM = {"confirm"}
CANCEL = {"cancel"}



async def route_node(state: ChatState) -> dict:
    
    if state.get("pending") is not None:
        return {"route": "approval"}

    route = await classify_route(state["message"], state)
    return {"route": route}


async def accounts_node(state: ChatState) -> dict:
    reply = await answer_account_question(state["message"], state["access_token"])
    return {"reply": reply}


async def transactions_node(state: ChatState) -> dict:
    reply = await answer_transaction_question(state["message"], state["access_token"])
    return {"reply": reply}


async def services_node(state: ChatState) -> dict:
    reply = await answer_service_question(state["message"], state["access_token"])
    return {"reply": reply}


async def transfer_node(state: ChatState) -> dict:
    try:
        reply, pending = await preview_chat_transfer(
            state["message"],
            state["access_token"],
        )
        return {"reply": reply, "pending": pending, "approval_decision": None}
    except Exception as exc:
        return {
            "reply": str(exc) or "The transfer could not be prepared.",
            "pending": None,
            "approval_decision": None,
        }


async def approval_decision(state: ChatState) -> Literal["execute", "cancel", "__end__"]:
    if state.get("pending") is None:
        return END

    decision = state.get("approval_decision")
    if decision in CONFIRM:
        return "execute"
    if decision in CANCEL:
        return "cancel"
    return END

async def approval_node(state: ChatState) -> dict:
    pending = state.get("pending")
    if pending is None:
        return {
            "reply": "There is no transfer waiting for confirmation.",
            "approval_decision": None,
            "pending": None,
        }

    if hasattr(pending, "model_dump"):
        payload = pending.model_dump(mode="json")
    else:
        payload = pending

    decision = str(
        interrupt(
            {
                "type":"transfer_approval",
                "pending":payload,
                "reply":state.get("reply"),
            }
        )
    ).strip().lower()



    if decision in CONFIRM:
        return {"approval_decision": "confirm"}
    if decision in CANCEL:
        return {"approval_decision": "cancel"}

    return {
        "reply": "Please reply confirm to send this transfer, or cancel to stop.",
        "approval_decision": None,
    }

async def execute_node(state: ChatState) -> dict:
    try:
        record_customer_event(
            state["access_token"],
            "transfer.approved",
            pending_audit_details(state.get("pending")),
        )
        reply = await execute_chat_transfer(state.get("pending"), state["access_token"])
        return {"reply": reply, "pending": None}
    except Exception as exc:
        return {
            "reply": str(exc) or "The transfer could not be completed.",
            "pending": state.get("pending"),
        }



async def cancel_node(state: ChatState) -> dict:
    record_customer_event(
        state["access_token"],
        "transfer.cancelled",
        pending_audit_details(state.get("pending")),
    )
    return {
        "reply": "The transfer was cancelled.",
        "pending": None,
    }


async def unsupported_node(state: ChatState) -> dict:
    return {
        "reply": (
            "I can help with accounts, transactions, profile, KYC, "
            "saved beneficiaries, and transfers. Policy questions "
            "are not available in chat yet."
        )
    }


def choose_route(state: ChatState) -> str:
    return state["route"]


def after_transfer(state: ChatState) -> Literal["approval", "__end__"]:
    if state.get("pending") is not None:
        return "approval"
    return END

ROUTE_MAP = {
    "accounts": "accounts",
    "transactions": "transactions",
    "services": "services",
    "transfer": "transfer",
    "approval": "approval",
    "execute": "execute",
    "cancel": "cancel",
    "unsupported": "unsupported",
}


def build_chat_graph():
    graph = StateGraph(ChatState)
    graph.add_node("route", route_node)
    graph.add_node("accounts", accounts_node)
    graph.add_node("transactions", transactions_node)
    graph.add_node("services", services_node)
    graph.add_node("transfer", transfer_node)
    graph.add_node("approval", approval_node)
    graph.add_node("execute", execute_node)
    graph.add_node("cancel", cancel_node)
    graph.add_node("unsupported", unsupported_node)

    graph.add_edge(START, "route")
    graph.add_conditional_edges("route", choose_route, ROUTE_MAP)
    graph.add_edge("accounts", END)
    graph.add_edge("transactions", END)
    graph.add_edge("services", END)

    graph.add_conditional_edges(
        "transfer",
        after_transfer,
        {"approval": "approval", END: END},
    )
    graph.add_conditional_edges(
        "approval",
        approval_decision,
        {"execute": "execute", "cancel": "cancel", END: END},
    )

    graph.add_edge("execute", END)
    graph.add_edge("cancel", END)
    graph.add_edge("unsupported", END)

    return graph.compile(checkpointer=checkpointer)
