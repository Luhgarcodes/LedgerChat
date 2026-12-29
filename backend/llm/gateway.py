from llm.model_router import get_chat_model as build_chat_model


def get_chat_model():
    return build_chat_model()


def message_text(content) -> str:
    return _message_parts(content).strip()


def message_delta(content) -> str:
    """Return streamed token text without stripping surrounding spaces."""
    return _message_parts(content)


def _message_parts(content) -> str:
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
        return "".join(parts)
    return str(content)


# python -c "from llm.gateway import get_chat_model, message_text; print(message_text(get_chat_model().invoke('Reply with the word ok').content))"
