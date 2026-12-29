import os
from pathlib import Path
import sys

from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from llm.gateway import get_chat_model
from fastmcp.client.transports import StdioTransport
from fastmcp import Client

from agents.tool_stream import run_tool_agent
from security.guardrails import TOOL_DATA_RULES, tool_output_guard
from security.pii_redaction import pii_middleware


BACKEND_DIR = Path(__file__).resolve().parent.parent


SYSTEM_PROMPT="""
You are the transaction assistant for a banking app.
Answer only questions about the logged-in customer's transactions:
transaction list, transaction type, amount, currency, and status.

Rules:
- Call a tool before stating any transaction reference.
- Never invent a transaction.
- If a tool says the transaction was not found, say the transaction was not found.
- If a tool says the account was not found, say the account was not found.
- Do not discuss another customer's transactions.
- Say that, and do not guess.
- Quote the exact figures returned by the tool.
"""

async def answer_transaction_question(message: str, access_token: str) -> str:
    env={
        **os.environ,
        "MCP_ACCESS_TOKEN": access_token,
        "PYTHONPATH": str(BACKEND_DIR),
    }
    transport = StdioTransport(
        command = sys.executable,
        args = ["-m", "mcp_servers.transactions_server"],
        env = env,
        cwd = str(BACKEND_DIR),
    )
    async with MCPAdapter(Client(transport)) as adapter:
        tools = await adapter.list_tools()
        agent = create_agent(
            get_chat_model(),
            tools,
            system_prompt = SYSTEM_PROMPT + TOOL_DATA_RULES,
            middleware = [*pii_middleware(), tool_output_guard],
        )
        return await run_tool_agent("transactions", agent, message)
