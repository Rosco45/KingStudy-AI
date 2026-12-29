"""Groq Cloud API provider (OpenAI-compatible, free tier without credit card) using httpx."""

import asyncio
from typing import Optional
import httpx

from app.providers.base import AICancellationError, AIProvider, AIProviderError, ProviderStatus


GROQ_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "qwen/qwen3-32b",
]


class GroqProvider(AIProvider):
    """Fast inference via Groq API (https://console.groq.com)."""

    name = "groq"
    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self, api_key: str = "", model: str = "openai/gpt-oss-20b"):
        self.api_key = api_key.strip()
        self.model = model.strip() or "openai/gpt-oss-20b"

    async def list_models(self) -> list[str]:
        if not self.api_key:
            return GROQ_MODELS
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{self.BASE_URL}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                if resp.status_code != 200:
                    return GROQ_MODELS
                ids = [m["id"] for m in resp.json().get("data", []) if "id" in m]
                return sorted(ids) or GROQ_MODELS
        except Exception:
            return GROQ_MODELS

    async def get_status(self) -> ProviderStatus:
        if not self.api_key:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=True,
                running=False,
                active_model=self.model,
                models=GROQ_MODELS,
                message="Clé API Groq non configurée.",
                setup_instructions=(
                    "Créez une clé API gratuite sans carte bancaire (gsk_...) sur "
                    "https://console.groq.com et renseignez-la dans Paramètres ou via KINGSTUDY_GROQ_API_KEY."
                ),
            )
        models = await self.list_models()
        return ProviderStatus(
            provider=self.name,
            available=True,
            installed=True,
            running=True,
            active_model=self.model,
            models=models,
            message=f"Groq prêt ({self.model})",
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
        if not self.api_key:
            raise AIProviderError(
                "Clé API Groq manquante. Configurez-la dans Paramètres ou via KINGSTUDY_GROQ_API_KEY."
            )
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
        # Note: Groq's strict response_format={"type": "json_object"} often returns HTTP 400
        # on reasoning/OSS models or long outputs; our Pydantic + _repair_json_text pipeline
        # handles JSON extraction and validation reliably without triggering 400s.

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                for rate_attempt in range(2):
                    task = asyncio.create_task(
                        client.post(
                            f"{self.BASE_URL}/chat/completions",
                            headers={"Authorization": f"Bearer {self.api_key}"},
                            json=payload,
                        )
                    )
                    while not task.done():
                        if cancel_event and cancel_event.is_set():
                            task.cancel()
                            raise AICancellationError("Génération annulée par l'utilisateur.")
                        await asyncio.sleep(0.1)
                    resp = await task
                    if resp.status_code == 429:
                        retry_after = float(resp.headers.get("retry-after", "0") or 0)
                        try:
                            err_msg = resp.json().get("error", {}).get("message", "")
                        except Exception:
                            err_msg = ""
                        if rate_attempt == 0 and 0 < retry_after <= 15:
                            await asyncio.sleep(retry_after + 0.5)
                            continue
                        raise AIProviderError(
                            f"Limite Groq atteinte ({self.model}) : {err_msg or 'réessayez dans quelques secondes.'}"
                        )
                    break
                if resp.status_code in (400, 401, 403, 404):
                    try:
                        detail = resp.json().get("error", {}).get("message", resp.text)
                    except Exception:
                        detail = resp.text
                    if resp.status_code == 404:
                        avail = await self.list_models()
                        detail = f"{detail} — Modèles disponibles sur votre clé : {', '.join(avail[:8])}"
                    raise AIProviderError(f"Erreur Groq ({resp.status_code}) : {detail}")
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                if not content:
                    raise AIProviderError("Groq a renvoyé une réponse vide.")
                return content
        except AICancellationError:
            raise
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"Erreur de communication Groq : {exc}") from exc

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return []
