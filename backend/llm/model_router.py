import logging
from functools import lru_cache

from langchain_litellm import ChatLiteLLMRouter
from litellm import Router

from config import settings

logger = logging.getLogger(__name__)

PRIMARY_ALIAS = "banking-chat"

# LiteLLM model strings are "<provider>/<provider-model-id>".
PROVIDERS = {
    "groq": {
        "prefix": "groq",
        "model": lambda: settings.GROQ_MODEL,
        "api_key": lambda: settings.GROQ_API_KEY,
    },
    "openrouter": {
        "prefix": "openrouter",
        "model": lambda: settings.OPEN_ROUTER_MODEL,
        "api_key": lambda: settings.OPEN_ROUTER_API_KEY,
    },
    "gemini": {
        "prefix": "gemini",
        "model": lambda: settings.GEMINI_MODEL,
        "api_key": lambda: settings.GEMINI_API_KEY,
    },
}

# Primary first, then backups.
FALLBACK_ORDER = {
    "gemini": ["gemini", "groq", "openrouter"],
    "groq": ["groq", "gemini", "openrouter"],
    "openrouter": ["openrouter", "gemini", "groq"],
}


def _litellm_model(provider: str, model: str) -> str:
    prefix = PROVIDERS[provider]["prefix"]
    model = (model or "").strip()
    if not model:
        raise RuntimeError(f"No model configured for provider '{provider}'")
    if model.startswith(f"{prefix}/"):
        return model
    return f"{prefix}/{model}"


def _available_providers() -> list[str]:
    primary = (settings.LLM_PROVIDER or "gemini").strip().lower()
    if primary not in PROVIDERS:
        supported = ", ".join(PROVIDERS)
        raise RuntimeError(
            f"Unsupported LLM_PROVIDER '{settings.LLM_PROVIDER}'. Use one of: {supported}"
        )
    if not PROVIDERS[primary]["api_key"]():
        raise RuntimeError(f"API key for LLM_PROVIDER '{primary}' is not configured")

    available = [primary]
    for name in FALLBACK_ORDER[primary]:
        if name == primary:
            continue
        if PROVIDERS[name]["api_key"]() and PROVIDERS[name]["model"]():
            available.append(name)
    return available


@lru_cache
def get_chat_model() -> ChatLiteLLMRouter:
    providers = _available_providers()
    model_list = []
    aliases: list[str] = []

    for index, name in enumerate(providers):
        alias = PRIMARY_ALIAS if index == 0 else f"{PRIMARY_ALIAS}-{name}"
        aliases.append(alias)
        model_list.append(
            {
                "model_name": alias,
                "litellm_params": {
                    "model": _litellm_model(name, PROVIDERS[name]["model"]()),
                    "api_key": PROVIDERS[name]["api_key"](),
                    "max_tokens": settings.LLM_MAX_TOKENS,
                },
            }
        )

    fallbacks = [{aliases[0]: aliases[1:]}] if len(aliases) > 1 else []
    logger.info(
        "LLM router ready: primary=%s fallbacks=%s",
        providers[0],
        providers[1:] or "none",
    )
    router = Router(
        model_list=model_list,
        fallbacks=fallbacks,
        num_retries=1,
        timeout=30,
    )
    return ChatLiteLLMRouter(
        router=router,
        model=aliases[0],
        max_tokens=settings.LLM_MAX_TOKENS,
    )
