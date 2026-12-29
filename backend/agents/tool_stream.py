from graph.streaming import emit, emit_status, safe_args
from llm.gateway import message_text

# Each model turn costs ~10 graph steps (PII before/after_model nodes + model + tools).
AGENT_RECURSION_LIMIT = 60


async def run_tool_agent(agent_name: str, agent, message: str,history: list|None=None) -> str:
    messages = [ *(history or []), {"role": "user", "content": message}]
    """Run a specialist agent and stream tool activity."""
    emit_status(agent_name)
    final_text = ""

    async for event in agent.astream_events(
        {"messages": messages},
        config={"recursion_limit": AGENT_RECURSION_LIMIT},
        version="v2",
    ):
        kind = event.get("event")
        name = event.get("name") or ""
        data = event.get("data") or {}

        if kind == "on_tool_start":
            emit(
                {
                    "type": "tool_start",
                    "agent": agent_name,
                    "tool": name,
                    "args": safe_args(data.get("input") or {}),
                }
            )
        elif kind == "on_tool_end":
            emit(
                {
                    "type": "tool_end",
                    "agent": agent_name,
                    "tool": name,
                    "ok": True,
                }
            )
        elif kind == "on_tool_error":
            emit(
                {
                    "type": "tool_end",
                    "agent": agent_name,
                    "tool": name,
                    "ok": False,
                }
            )
        elif kind == "on_chat_model_end":
            output = data.get("output")
            tool_calls = getattr(output, "tool_calls", None) or []
            if tool_calls:
                continue
            text = message_text(getattr(output, "content", "") if output is not None else "")
            if text:
                final_text = text
        elif kind == "on_chain_end" and not event.get("parent_ids"):
            output = data.get("output")
            if isinstance(output, dict) and output.get("messages"):
                last = output["messages"][-1]
                text = message_text(getattr(last, "content", ""))
                if text:
                    final_text = text

    return final_text
