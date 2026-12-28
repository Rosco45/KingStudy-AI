"""LM Studio local AI provider via its OpenAI-compatible HTTP API."""

import asyncio
from typing import Optional
import httpx

from app.providers.base import AICancellationError, AIProvider, AIProviderError, ProviderStatus


class LMStudioProvider(AIProvider):
    """Communicates with LM Studio local server (OpenAI-compatible /v1 API)."""

    name = "lmstudio"

    def __init__(self, base_url: str = "http://127.0.0.1:1234/v1", model: str = "local-model"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.base_url}/models")
                resp.raise_for_status()
                return [m["id"] for m in resp.json().get("data", []) if "id" in m]
        except Exception:
            return []

    async def get_status(self) -> ProviderStatus:
        models = await self.list_models()
        if not models:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=False,
                running=False,
                active_model=self.model,
                models=[],
                message=f"Serveur LM Studio inaccessible sur {self.base_url}.",
                setup_instructions=(
                    "Ouvrez LM Studio, chargez un modèle local, puis démarrez le serveur local "
                    f"(Local Server) sur {self.base_url}."
                ),
            )
        return ProviderStatus(
            provider=self.name,
            available=True,
            installed=True,
            running=True,
            active_model=self.model or models[0],
            models=models,
            message=f"LM Studio actif ({len(models)} modèle(s) chargé(s))",
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        cancel_event: Optional[asyncio.Event] = None,
    ) -> str:
        if cancel_event and cancel_event.is_set():
            raise AICancellationError("Génération annulée par l'utilisateur.")

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                task = asyncio.create_task(client.post(f"{self.base_url}/chat/completions", json=payload))
                while not task.done():
                    if cancel_event and cancel_event.is_set():
                        task.cancel()
                        raise AICancellationError("Génération annulée par l'utilisateur.")
                    await asyncio.sleep(0.15)
                resp = await task
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]
        except AICancellationError:
            raise
        except Exception as exc:
            raise AIProviderError(f"Erreur LM Studio : {exc}") from exc

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{self.base_url}/embeddings",
                    json={"model": self.model, "input": texts},
                )
                if resp.status_code != 200:
                    return []
                return [item["embedding"] for item in resp.json().get("data", [])]
        except Exception:
            return []
