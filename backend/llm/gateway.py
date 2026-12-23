import os
from langchain_groq import ChatGroq
from config import settings
from litellm import completion


# os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY")
# os.environ["OPENROUTER_API_KEY"] = os.getenv("OPEN_ROUTER_API_KEY")

# def get_chat_model():
#     response = completion(
#         model="openrouter/nvidia/nemotron-3.5-lightning:free",
#         temperature=0.0,
#         fallbacks=[
#             "groq/qwen/qwen3.8-27b",
#             "openai/gpt-oss-20b",
#             "openai/gpt-oss-120b",
#             "openrouter/recursive/flint-v1.0:free",
#         ]
#     )
#     return response




def get_chat_model():
    return ChatGroq(
        model=settings.GROQ_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0.0,
    )

# python -c "from llm.gateway import get_chat_model; print(get_chat_model().invoke('Reply with the word ok').content)"