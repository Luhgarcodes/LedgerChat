import os

# Keep LiteLLM from fetching the remote cost map on first local-model call.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from langchain_litellm import ChatLiteLLM

from config import settings


def _ollama_openai_base_url() -> str:
    base = settings.OLLAMA_BASE_URL.rstrip("/")
    if base.endswith("/v1"):
        return base
    return f"{base}/v1"


def get_chat_model():
    # Ollama's OpenAI-compatible API keeps tool calling working with system prompts.
    return ChatLiteLLM(
        model=f"openai/{settings.OLLAMA_MODEL}",
        api_base=_ollama_openai_base_url(),
        api_key="ollama",
        temperature=0,
    )


def message_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
            else:
                text = getattr(block, "text", None)
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts).strip()
    return str(content)


# python -c "from llm.gateway import get_chat_model, message_text; print(message_text(get_chat_model().invoke('Reply with the word ok').content))"
