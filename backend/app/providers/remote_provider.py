"""Remote API provider placeholder (disabled by default for local-only v1)."""

import asyncio
from typing import Optional

from app.providers.base import AIProvider, AIProviderError, ProviderStatus


class RemoteAPIProvider(AIProvider):
    """Reserved for future cloud/SaaS deployment. Disabled by default."""

    name = "remote"

    def __init__(self, enabled: bool = False, api_url: str = ""):
        self.enabled = enabled
        self.api_url = api_url

    async def get_status(self) -> ProviderStatus:
        return ProviderStatus(
            provider=self.name,
            available=False,
            installed=False,
            running=False,
            message="Fournisseur d'API distante désactivé par défaut (mode 100% local).",
            setup_instructions=(
                "KingStudy AI v1 fonctionne uniquement en local sans clé API externe. "
                "Ce fournisseur est réservé à une évolution SaaS ultérieure."
            ),
        )

    async def list_models(self) -> list[str]:
        return []

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        cancel_event: Optional[asyncio.Event] = None,
    ) -> str:
        raise AIProviderError(
            "Le fournisseur d'API distante est désactivé. Utilisez llama.cpp, Ollama ou LM Studio."
        )

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return []
