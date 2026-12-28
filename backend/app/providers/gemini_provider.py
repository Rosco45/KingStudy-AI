"""Google Gemini API provider (Google AI Studio & Vertex AI Express) using httpx."""

import asyncio
import re
from typing import Optional
import httpx

from app.providers.base import AICancellationError, AIProvider, AIProviderError, ProviderStatus


GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]


def _redact_key(text: str) -> str:
    """Ensure API keys are never exposed in error messages or logs."""
    return re.sub(r"([?&]key=)[^&\s'\"]+", r"\1***", text)


class GeminiProvider(AIProvider):
    """Official Google Gemini API provider (supports AIza... AI Studio keys and AQ.... Vertex AI keys)."""

    name = "gemini"
    AI_STUDIO_BASE = "https://generativelanguage.googleapis.com/v1beta"
    VERTEX_EXPRESS_BASE = "https://aiplatform.googleapis.com/v1/publishers/google"

    def __init__(self, api_key: str = "", model: str = "gemini-2.5-flash"):
        self.api_key = api_key.strip()
        self.model = model.strip() if model and "gemini" in model else "gemini-2.5-flash"

    def _is_vertex_key(self) -> bool:
        return self.api_key.startswith("AQ.")

    def _generate_url(self) -> str:
        base = self.VERTEX_EXPRESS_BASE if self._is_vertex_key() else self.AI_STUDIO_BASE
        return f"{base}/models/{self.model}:generateContent"

    async def list_models(self) -> list[str]:
        if not self.api_key or self._is_vertex_key():
            return GEMINI_MODELS
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    f"{self.AI_STUDIO_BASE}/models",
                    params={"key": self.api_key},
                )
                if resp.status_code != 200:
                    return GEMINI_MODELS
                models = [
                    m["name"].replace("models/", "")
                    for m in resp.json().get("models", [])
                    if "generateContent" in m.get("supportedGenerationMethods", [])
                    and "gemini" in m.get("name", "")
                ]
                return models or GEMINI_MODELS
        except Exception:
            return GEMINI_MODELS

    async def get_status(self) -> ProviderStatus:
        if not self.api_key:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=True,
                running=False,
                active_model=self.model,
                models=GEMINI_MODELS,
                message="Clé API Google Gemini non configurée.",
                setup_instructions=(
                    "Créez une clé API gratuite (AIza...) sur https://aistudio.google.com "
                    "et renseignez-la dans les Paramètres ou via KINGSTUDY_GEMINI_API_KEY."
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
            message=f"Google Gemini prêt ({self.model})",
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
                "Clé API Gemini manquante. Configurez-la dans Paramètres ou via KINGSTUDY_GEMINI_API_KEY."
            )
        if cancel_event and cancel_event.is_set():
            raise AICancellationError("Génération annulée par l'utilisateur.")

        url = self._generate_url()
        generation_config: dict = {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload: dict = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                task = asyncio.create_task(
                    client.post(url, params={"key": self.api_key}, json=payload)
                )
                while not task.done():
                    if cancel_event and cancel_event.is_set():
                        task.cancel()
                        raise AICancellationError("Génération annulée par l'utilisateur.")
                    await asyncio.sleep(0.1)
                resp = await task
                if resp.status_code == 429:
                    raise AIProviderError(
                        "Limite de requêtes Gemini atteinte (quota temporaire). Réessayez dans quelques secondes."
                    )
                if resp.status_code in (400, 401, 403, 404):
                    try:
                        detail = resp.json().get("error", {}).get("message", resp.text)
                    except Exception:
                        detail = resp.text
                    raise AIProviderError(
                        f"Erreur Gemini ({resp.status_code}) pour le modèle '{self.model}' : {_redact_key(detail)}"
                    )
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    raise AIProviderError("Gemini n'a renvoyé aucun résultat.")
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()
                if not text:
                    raise AIProviderError("Gemini a renvoyé une réponse vide.")
                return text
        except AICancellationError:
            raise
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(f"Erreur de communication Gemini : {_redact_key(str(exc))}") from exc

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts or not self.api_key or self._is_vertex_key():
            return []
        url = f"{self.AI_STUDIO_BASE}/models/text-embedding-004:embedContent"
        vectors: list[list[float]] = []
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                for text in texts:
                    resp = await client.post(
                        url,
                        params={"key": self.api_key},
                        json={"content": {"parts": [{"text": text}]}},
                    )
                    if resp.status_code != 200:
                        return []
                    vec = resp.json().get("embedding", {}).get("values", [])
                    if not vec:
                        return []
                    vectors.append(vec)
            return vectors
        except Exception:
            return []
