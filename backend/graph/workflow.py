from langgraph.graph import StateGraph, START, END

from agents.accounts_agent import answer_account_question
from agents.service_agent import answer_service_question
from agents.transaction_agent import answer_transaction_question
from graph.routing import classify_route
from graph.state import ChatState


async def route_node(state:ChatState)->dict:
    route = await classify_route(state["message"], state)
    return {"route": route}

async def accounts_node(state:ChatState)->dict:
    reply = await answer_account_question(state["message"], state["access_token"])
    return {"reply": reply}


async def transactions_node(state: ChatState) -> dict:
    reply = await answer_transaction_question(state["message"], state["access_token"])
    return {"reply": reply}

async def services_node(state: ChatState) -> dict:
    reply = await answer_service_question(state["message"], state["access_token"])
    return {"reply": reply}

async def unsupported_node(state: ChatState) -> dict:
    return {
        "reply": (
            "I can help with accounts, transactions, profile, KYC, "
            "and saved beneficiaries. Transfers and policy questions "
            "are not available in chat yet."
        )
    }

def choose_route(state: ChatState) -> str:
    return state["route"]

ROUTE_MAP={
    "accounts": "accounts",
    "transactions": "transactions",
    "services": "services",
    "unsupported": "unsupported",
   
}


def build_chat_graph():
    graph = StateGraph(ChatState)
    graph.add_node("route", route_node)
    graph.add_node("accounts", accounts_node)
    graph.add_node("transactions", transactions_node)
    graph.add_node("services", services_node)
    graph.add_node("unsupported", unsupported_node)


    graph.add_edge(START, "route")
    graph.add_conditional_edges("route", choose_route, ROUTE_MAP)
    graph.add_edge("accounts", END)
    graph.add_edge("transactions", END)
    graph.add_edge("services", END)
    graph.add_edge("unsupported", END)

    return graph.compile()


if __name__ == "__main__":
    graph = build_chat_graph()
    graph.compile()
    graph.invoke({"message": "I want to know my account balance.", "access_token": "1234567890"})