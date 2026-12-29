import logging
from typing import Literal
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.types import Command, interrupt

from agents.accounts_agent import answer_account_question
from agents.service_agent import answer_service_question
from agents.transaction_agent import answer_transaction_question
from agents.transfer_agent import (
    EXPIRED_REPLY,
    execute_chat_transfer,
    is_pending_expired,
    preview_chat_transfer,
)
from agents.summarizer_agent import summarize_agent_responses
from graph.routing import RouteIntentDecision, classify_route
from graph.state import ChatContext, ChatState
from graph.checkpoints import checkpointer
from graph.streaming import emit, emit_status
from security.guardrails import BLOCKED_REPLY, check_input, check_output
from services.audit import pending_audit_details, record_customer_event

logger = logging.getLogger(__name__)

CONFIRM = {"confirm"}
CANCEL = {"cancel"}
AGENT_ORDER = ["accounts",
    "transactions",
    "services",
    "transfer",
    "summarizer",
    "unsupported",]


AVAILABLE_ROUTES = [
    "accounts",
    "transactions",
    "services",
    "transfer",
    "summarizer",
]

ROUTE_MAP = {
    "accounts": "accounts",
    "transactions": "transactions",
    "services": "services",
    "transfer": "transfer",
    "approval": "approval",
    "execute": "execute",
    "cancel": "cancel",
    "summarizer": "summarizer",
    "unsupported": "unsupported",
}


def _access_token(runtime: Runtime[ChatContext]) -> str:
    token = runtime.context.access_token if runtime.context else ""
    if not token:
        raise RuntimeError("Chat access token is missing from runtime context")
    return token


async def guard_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    emit_status("guard")
    verdict = check_input(state["message"])
    if verdict.allowed:
        return {"input_blocked": False}

    logger.warning("Chat input blocked: %s", verdict.reason)
    try:
        record_customer_event(
            _access_token(runtime),
            "chat.input_blocked",
            {"reason": verdict.reason},
            entity_type="chat",
        )
    except Exception:
        logger.exception("Could not audit blocked chat input")

    emit({"type": "token", "text": BLOCKED_REPLY})
    messages = [AIMessage(content=BLOCKED_REPLY)]
    history = state.get("messages") or []
    if history and isinstance(history[-1], HumanMessage) and history[-1].id:
        # Same id replaces the stored text so later routing never re-reads the injection.
        messages.insert(0, HumanMessage(content="[message blocked]", id=history[-1].id))
    return {
        "input_blocked": True,
        "reply": BLOCKED_REPLY,
        "routesIntentDecisions": [],
        "messages": messages,
    }


def after_guard(state: ChatState) -> Literal["route", "__end__"]:
    if state.get("input_blocked"):
        return END
    return "route"


async def route_node(state: ChatState) -> dict:
    emit_status("route")
    pending = state.get("pending")
    expired = is_pending_expired(pending)
    if pending is not None and not expired:
        emit({"type": "route", "routes": ["approval"]})
        return {"routesIntentDecisions": "approval"}
    routesIntentDecisions = await classify_route(state["message"], state)
    if len(routesIntentDecisions) == 0:
        routesIntentDecisions = [RouteIntentDecision(route="unsupported", intent="unsupported")]
    routesIntentDecisions = sorted(
        routesIntentDecisions,
        key=lambda item: AGENT_ORDER.index(item.route),
    )
    emit({"type": "route", "routes": [item.route for item in routesIntentDecisions]})
    update = {"routesIntentDecisions": routesIntentDecisions}
    if expired:
        update["pending"] = None
    return update


async def accounts_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    ripped_route_msg = rippedRouteMsg("accounts", state)
    reply = await answer_account_question(ripped_route_msg, _access_token(runtime))
    summarizer_state = state["summarizer"]
    summarizer_state["accounts_summary"] = reply
    return {"reply": reply, "summarizer": summarizer_state}


async def transactions_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    ripped_route_msg = rippedRouteMsg("transactions", state)
    reply = await answer_transaction_question(ripped_route_msg, _access_token(runtime))
    summarizer_state = state["summarizer"]
    summarizer_state["transactions_summary"] = reply
    return {"reply": reply, "summarizer": summarizer_state}


async def summarizer_node(state: ChatState) -> dict:
    reply = await summarize_agent_responses(
        state["message"],
        state.get("summarizer"),
    )
    return {"reply": reply}


async def output_guard_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    emit_status("output_guard")
    verdict = check_output(state.get("reply") or "")
    if not verdict.allowed:
        logger.warning("Chat output blocked: %s", verdict.reason)
        try:
            record_customer_event(
                _access_token(runtime),
                "chat.output_blocked",
                {"reason": verdict.reason},
                entity_type="chat",
            )
        except Exception:
            logger.exception("Could not audit blocked chat output")

    emit({"type": "token", "text": verdict.reply})
    return {
        "reply": verdict.reply,
        "messages": [AIMessage(content=verdict.reply)],
    }


async def services_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    ripped_route_msg = rippedRouteMsg("services", state)
    reply = await answer_service_question(ripped_route_msg, _access_token(runtime))
    summarizer_state = state["summarizer"]
    summarizer_state["services_summary"] = reply
    return {"reply": reply, "summarizer": summarizer_state}


async def transfer_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    ripped_route_msg = rippedRouteMsg("transfer", state)
    try:
        reply, pending = await preview_chat_transfer(
            ripped_route_msg,
            _access_token(runtime),
        )
        summarizer_state = state["summarizer"]
        summarizer_state["transfer_summary"] = reply
        return {"reply": reply, "pending": pending, "approval_decision": None, "summarizer": summarizer_state}
    except Exception:
        logger.exception("Transfer preview failed")
        reply = "The transfer could not be prepared. Please try again."
        summarizer_state = state["summarizer"]
        summarizer_state["transfer_summary"] = reply
        return {
            "reply": reply,
            "pending": None,
            "approval_decision": None,
            "summarizer": summarizer_state,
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

async def approval_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    emit_status("approval")
    pending = state.get("pending")
    if pending is None:
        return {
            "reply": "There is no transfer waiting for confirmation.",
            "approval_decision": None,
            "pending": None,
        }

    if is_pending_expired(pending):
        record_customer_event(
            _access_token(runtime),
            "transfer.expired",
            pending_audit_details(pending),
        )
        return {
            "reply": EXPIRED_REPLY,
            "approval_decision": None,
            "pending": None,
            "messages": [AIMessage(content=EXPIRED_REPLY)],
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

async def execute_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    try:
        record_customer_event(
            _access_token(runtime),
            "transfer.approved",
            pending_audit_details(state.get("pending")),
        )
        reply = await execute_chat_transfer(state.get("pending"), _access_token(runtime))
        return {"reply": reply, "pending": None,"messages": [AIMessage(content=reply)]}
    except Exception as exc:
        pending = state.get("pending")
        return {
            "reply": str(exc) or "The transfer could not be completed.",
            "pending": None if is_pending_expired(pending) else pending,
            "messages": [AIMessage(content=str(exc) or "The transfer could not be completed.")],
        }



async def cancel_node(state: ChatState, runtime: Runtime[ChatContext]) -> dict:
    emit_status("cancel")
    record_customer_event(
        _access_token(runtime),
        "transfer.cancelled",
        pending_audit_details(state.get("pending")),
    )
    return {
        "reply": "The transfer was cancelled.",
        "pending": None,
        "messages": [AIMessage(content="The transfer was cancelled.")],
    }


async def unsupported_node(state: ChatState) -> dict:
    emit_status("unsupported")
    reply = (
        "I can help with accounts, transactions, profile, KYC, "
        "saved beneficiaries, and transfers. Policy questions "
        "are not available in chat yet."
    )
    emit({"type": "token", "text": reply})
    return {
        "reply": reply,
        "messages": [AIMessage(content=reply)]
    }


def choose_route(state: ChatState) -> str:

    for routeIntentDecision in state["routesIntentDecisions"]:
        if routeIntentDecision.route in AVAILABLE_ROUTES:
            return routeIntentDecision.route
    return "unsupported"

    # return state["route"]


def after_transfer(state: ChatState) -> Literal["approval", "__end__"]:
    if state.get("pending") is not None:
        return "approval"
    return END

# def merge_route_intents(items: list[RouteIntentDecision]) -> list[RouteIntentDecision]:
#     merged: list[RouteIntentDecision] = []
#     index_by_route: dict[str, int] = {}
#     for item in items:
#         existing_index = index_by_route.get(item.route)
#         if existing_index is None:
#             index_by_route[item.route] = len(merged)
#             merged.append(item.model_copy())
#             continue
#         current = merged[existing_index]
#         intent = item.intent.strip()
#         if intent and intent not in current.intent:
#             current.intent = f"{current.intent}; {intent}"
#     return merged


def route_after_agent(current_agent:str) -> str:

    def route(state:ChatState) -> str:
        selected_route = state["routesIntentDecisions"]
        ripped_routes = [route.route for route in selected_route]
        current_index = ripped_routes.index(current_agent)
        next_index = current_index + 1
        while next_index < len(ripped_routes) and ripped_routes[next_index] == current_agent:
            next_index += 1
        if next_index >= len(ripped_routes):
            return "summarizer"
        return ripped_routes[next_index]
    return route


def rippedRouteMsg(current_agent:str, state:ChatState) -> str:
    selected_routes = state["routesIntentDecisions"]
    intents = [
        route.intent.strip()
        for route in selected_routes
        if route.route == current_agent and route.intent.strip()
    ]
    return "; ".join(intents)

def after_output_guard(state: ChatState) -> Literal["approval", "__end__"]:
    if state.get("pending") is not None:
        return "approval"
    return END

def build_chat_graph():
    graph = StateGraph(ChatState, context_schema=ChatContext)
    graph.add_node("guard", guard_node)
    graph.add_node("route", route_node)
    graph.add_node("accounts", accounts_node)
    graph.add_node("transactions", transactions_node)
    graph.add_node("services", services_node)
    graph.add_node("transfer", transfer_node)
    graph.add_node("approval", approval_node)
    graph.add_node("execute", execute_node)
    graph.add_node("cancel", cancel_node)
    graph.add_node("summarizer", summarizer_node)
    graph.add_node("output_guard", output_guard_node)
    graph.add_node("unsupported", unsupported_node)

    graph.add_edge(START, "guard")
    graph.add_conditional_edges("guard", after_guard, {"route": "route", END: END})
    graph.add_conditional_edges("route", choose_route, ROUTE_MAP)
    graph.add_conditional_edges("accounts",route_after_agent('accounts'), ROUTE_MAP)
    graph.add_conditional_edges("transactions",route_after_agent('transactions'), ROUTE_MAP)
    graph.add_conditional_edges("services",route_after_agent('services'), ROUTE_MAP)
    # graph.add_edge("summarizer", END)
    # graph.add_conditional_edges(
    #     "transfer",
    #     after_transfer,
    #     {"approval": "approval", END: END},
    # )
    graph.add_edge("transfer", "summarizer")
    graph.add_edge("summarizer", "output_guard")
    graph.add_edge("unsupported", "output_guard")
    graph.add_conditional_edges(
        "output_guard",
        after_output_guard,
        {"approval": "approval", END: END},
    )
    graph.add_conditional_edges(
        "approval",
        approval_decision,
        {"execute": "execute", "cancel": "cancel", END: END},
    )

    graph.add_edge("execute", END)
    graph.add_edge("cancel", END)

    return graph.compile(checkpointer=checkpointer)
