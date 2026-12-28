import os
import sys
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter

from agents.tool_stream import run_tool_agent
from llm.gateway import get_chat_model
from security.guardrails import TOOL_DATA_RULES, tool_output_guard
from security.pii_redaction import pii_middleware

BACKEND_DIR = Path(__file__).resolve().parent.parent

SYSTEM_PROMPT = """
You are the accounts assistant for a banking app.
Answer only questions about the logged-in customer's own accounts:
account list, account type, status, currency, and current balance.

Rules:
- Call a tool before stating any account number or balance.
- Never invent a balance or an account.
- If a tool says the account was not found, say the account was not found.
- Do not discuss another customer's accounts.
- Transactions, transfers, and banking policies are handled by other assistants.
  Say that, and do not guess.
- Quote the exact figures returned by the tool.
"""


async def answer_account_question(message: str, access_token: str) -> str:
    env = {
        **os.environ,
        "MCP_ACCESS_TOKEN": access_token,
        "PYTHONPATH": str(BACKEND_DIR),
    }
    transport = StdioTransport(
        command=sys.executable,
        args=["-m", "mcp_servers.accounts_server"],
        env=env,
        cwd=str(BACKEND_DIR),
    )

    async with MCPAdapter(Client(transport)) as adapter:
        tools = await adapter.list_tools()
        agent = create_agent(
            get_chat_model(),
            tools,
            system_prompt=SYSTEM_PROMPT + TOOL_DATA_RULES,
            middleware=[*pii_middleware(), tool_output_guard],
        )
        return await run_tool_agent("accounts", agent, message)
