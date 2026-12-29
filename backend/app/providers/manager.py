"""AIProvider factory, status aggregator, and cancellation registry."""

import asyncio
from typing import Dict
from sqlalchemy.orm import Session

from app.core.config import app_settings
from app.db.models import Setting
from app.providers.base import AIProvider, ProviderStatus
from app.providers.gemini_provider import GeminiProvider
from app.providers.groq_provider import GroqProvider
from app.providers.llamacpp_provider import LlamaCppProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.lmstudio_provider import LMStudioProvider
from app.providers.remote_provider import RemoteAPIProvider


# Active cancellation events keyed by task_id
_ACTIVE_CANCELLATIONS: Dict[str, asyncio.Event] = {}


def register_cancel_token(task_id: str) -> asyncio.Event:
    ev = asyncio.Event()
    _ACTIVE_CANCELLATIONS[task_id] = ev
    return ev


def trigger_cancel(task_id: str) -> bool:
    ev = _ACTIVE_CANCELLATIONS.get(task_id)
    if ev:
        ev.set()
        return True
    return False


def clear_cancel_token(task_id: str) -> None:
    _ACTIVE_CANCELLATIONS.pop(task_id, None)


def get_provider_from_settings(setting: Setting, provider_override: str | None = None) -> AIProvider:
    """Instantiate the configured AIProvider based on database settings."""
    choice = (provider_override or setting.ai_provider or "llamacpp").lower()

    if choice == "ollama":
        return OllamaProvider(
            base_url=setting.ollama_url,
            model=setting.ai_model or "qwen3:4b",
            embedding_model=setting.embedding_model or "nomic-embed-text",
        )
    if choice == "lmstudio":
        return LMStudioProvider(
            base_url=setting.lmstudio_url,
            model=setting.ai_model or "local-model",
        )
    if choice == "groq":
        key = app_settings.GROQ_API_KEY or getattr(setting, "groq_api_key", "") or ""
        return GroqProvider(
            api_key=key,
            model=setting.ai_model or "llama-3.3-70b-versatile",
        )
    if choice == "gemini":
        key = app_settings.GEMINI_API_KEY or getattr(setting, "gemini_api_key", "") or ""
        return GeminiProvider(
            api_key=key,
            model=setting.ai_model or "gemini-2.5-flash",
        )
    if choice == "remote":
        return RemoteAPIProvider(
            enabled=bool(setting.remote_api_enabled),
            api_url=setting.remote_api_url or "",
        )
    return LlamaCppProvider(
        model_path=setting.llamacpp_model_path or "",
        threads=setting.llamacpp_threads or 4,
        ctx_size=setting.llamacpp_ctx_size or 4096,
        gpu_layers=setting.llamacpp_gpu_layers or 0,
    )


async def get_all_providers_status(db: Session) -> dict[str, ProviderStatus]:
    """Check status of all local providers concurrently."""
    setting = db.query(Setting).first()
    if not setting:
        setting = Setting()

    llamacpp = get_provider_from_settings(setting, "llamacpp")
    ollama = get_provider_from_settings(setting, "ollama")
    lmstudio = get_provider_from_settings(setting, "lmstudio")
    gemini = get_provider_from_settings(setting, "gemini")
    groq = get_provider_from_settings(setting, "groq")
    remote = get_provider_from_settings(setting, "remote")

    results = await asyncio.gather(
        llamacpp.get_status(),
        ollama.get_status(),
        lmstudio.get_status(),
        gemini.get_status(),
        groq.get_status(),
        remote.get_status(),
    )
    return {st.provider: st for st in results}
