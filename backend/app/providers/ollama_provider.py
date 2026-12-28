"""Ollama local AI provider via httpx."""

import asyncio
from typing import Optional
import httpx

from app.providers.base import AICancellationError, AIProvider, AIProviderError, ProviderStatus


class OllamaProvider(AIProvider):
    """Communicates with a local Ollama instance over HTTP."""

    name = "ollama"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "qwen3:4b",
        embedding_model: str = "nomic-embed-text",
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.embedding_model = embedding_model

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
                return [m["name"] for m in data.get("models", []) if "name" in m]
        except Exception:
            return []

    async def get_status(self) -> ProviderStatus:
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [m["name"] for m in resp.json().get("models", []) if "name" in m]
        except Exception as exc:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=False,
                running=False,
                active_model=self.model,
                models=[],
                message=f"Ollama inaccessible sur {self.base_url} ({exc}).",
                setup_instructions=(
                    "1. Installez Ollama depuis https://ollama.com\n"
                    "2. Lancez le service : ollama serve\n"
                    f"3. Téléchargez un modèle léger : ollama pull {self.model}"
                ),
            )

        model_installed = any(
            m == self.model or m.split(":")[0] == self.model.split(":")[0] for m in models
        )
        if not models:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=True,
                running=True,
                active_model=self.model,
                models=[],
                message="Ollama est actif mais aucun modèle n'est installé.",
                setup_instructions=f"Exécutez dans un terminal : ollama pull {self.model}",
            )

        if not model_installed:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=True,
                running=True,
                active_model=self.model,
                models=models,
                message=f"Le modèle '{self.model}' n'est pas installé dans Ollama.",
                setup_instructions=(
                    f"Exécutez : ollama pull {self.model} ou sélectionnez un modèle installé dans les Paramètres."
                ),
            )

        return ProviderStatus(
            provider=self.name,
            available=True,
            installed=True,
            running=True,
            active_model=self.model,
            models=models,
            message=f"Ollama actif ({self.model})",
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

        payload: dict = {
            "model": self.model,
            "messages": [],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if system_prompt:
            payload["messages"].append({"role": "system", "content": system_prompt})
        payload["messages"].append({"role": "user", "content": prompt})
        if json_mode:
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                task = asyncio.create_task(client.post(f"{self.base_url}/api/chat", json=payload))
                while not task.done():
                    if cancel_event and cancel_event.is_set():
                        task.cancel()
                        raise AICancellationError("Génération annulée par l'utilisateur.")
                    await asyncio.sleep(0.15)
                resp = await task
                if resp.status_code == 404:
                    raise AIProviderError(
                        f"Modèle '{self.model}' introuvable dans Ollama. Installez-le avec : ollama pull {self.model}"
                    )
                resp.raise_for_status()
                data = resp.json()
                content = data.get("message", {}).get("content", "")
                if not content:
                    raise AIProviderError("Ollama a renvoyé une réponse vide.")
                return content
        except AICancellationError:
            raise
        except AIProviderError:
            raise
        except httpx.ConnectError as exc:
            raise AIProviderError(
                f"Impossible de se connecter à Ollama ({self.base_url}). Vérifiez qu'Ollama est démarré."
            ) from exc
        except Exception as exc:
            raise AIProviderError(f"Erreur Ollama : {exc}") from exc

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        embeddings: list[list[float]] = []
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                for text in texts:
                    resp = await client.post(
                        f"{self.base_url}/api/embeddings",
                        json={"model": self.embedding_model, "prompt": text},
                    )
                    if resp.status_code != 200:
                        return []
                    vec = resp.json().get("embedding", [])
                    if not vec:
                        return []
                    embeddings.append(vec)
            return embeddings
        except Exception:
            return []
