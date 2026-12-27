from langchain.chat_models import init_chat_model

from config import settings


def get_chat_model():
    return init_chat_model(
        settings.GEMINI_MODEL,
        model_provider="google_genai",
        api_key=settings.GEMINI_API_KEY,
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
