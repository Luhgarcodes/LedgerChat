import os
import sys
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter

from llm.gateway import get_chat_model

BACKEND_DIR = Path(__file__).resolve().parent.parent

SYSTEM_PROMPT = """
You are the service assistant for a banking app.
Answer only questions about the logged-in customer's profile, KYC status,
and saved beneficiaries.

Rules:
- Call a tool before stating profile or beneficiary details.
- Never invent a beneficiary or KYC status.
- If a tool returns no beneficiaries, say that no beneficiaries are saved.
- Do not discuss another customer's data.
- Account balances are handled by the accounts assistant.
- Transaction history is handled by the transaction assistant.
- Do not add or delete beneficiaries.
- Quote the exact values returned by the tool.
"""


async def answer_service_question(message: str, access_token: str) -> str:
    env = {
        **os.environ,
        "MCP_ACCESS_TOKEN": access_token,
        "PYTHONPATH": str(BACKEND_DIR),
    }
    transport = StdioTransport(
        command=sys.executable,
        args=["-m", "mcp_servers.services_server"],
        env=env,
        cwd=str(BACKEND_DIR),
    )

    async with MCPAdapter(Client(transport)) as adapter:
        tools = await adapter.list_tools()
        agent = create_agent(
            get_chat_model(),
            tools,
            system_prompt=SYSTEM_PROMPT,
        )
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": message}]}
        )

    content = result["messages"][-1].content
    return content if isinstance(content, str) else str(content)