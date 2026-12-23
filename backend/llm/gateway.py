from langchain_groq import ChatGroq
from config import settings


def get_chat_model():
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0.0,
    )

# python -c "from llm.gateway import get_chat_model; print(get_chat_model().invoke('Reply with the word ok').content)"