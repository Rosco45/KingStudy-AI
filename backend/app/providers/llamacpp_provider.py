"""llama.cpp local AI provider using llama-cpp-python and local GGUF models."""

import asyncio
from pathlib import Path
from typing import Optional

from app.core.config import MODELS_DIR
from app.providers.base import AICancellationError, AIProvider, AIProviderError, ProviderStatus


class LlamaCppProvider(AIProvider):
    """Local GGUF inference via llama-cpp-python with memory and thread optimization."""

    name = "llamacpp"
    _cached_model_path: Optional[str] = None
    _cached_llm = None

    def __init__(
        self,
        model_path: str = "",
        threads: int = 4,
        ctx_size: int = 4096,
        gpu_layers: int = 0,
    ):
        self.model_path = model_path.strip()
        self.threads = max(1, threads)
        self.ctx_size = max(512, ctx_size)
        self.gpu_layers = gpu_layers

    @staticmethod
    def scan_local_gguf_models() -> list[str]:
        """Scan KingStudy-AI/data/models/ for existing .gguf files."""
        if not MODELS_DIR.exists():
            return []
        return sorted(str(p) for p in MODELS_DIR.rglob("*.gguf") if p.is_file())

    def _is_library_installed(self) -> bool:
        try:
            import llama_cpp  # noqa: F401
            return True
        except ImportError:
            return False

    def _resolve_model_file(self) -> Optional[Path]:
        if self.model_path:
            p = Path(self.model_path).expanduser()
            if p.is_file() and p.suffix.lower() == ".gguf":
                return p
        local_models = self.scan_local_gguf_models()
        if local_models:
            return Path(local_models[0])
        return None

    async def get_status(self) -> ProviderStatus:
        installed = self._is_library_installed()
        models = self.scan_local_gguf_models()
        resolved = self._resolve_model_file()

        if not installed:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=False,
                running=False,
                active_model=self.model_path,
                models=models,
                message="Le module llama-cpp-python n'est pas installé dans l'environnement Python.",
                setup_instructions=(
                    "Installez llama-cpp-python (pip install llama-cpp-python) ou basculez vers Ollama "
                    "ou LM Studio dans les Paramètres. Placez un fichier .gguf (ex: Qwen3-4B-Q4_K_M.gguf) "
                    f"dans {MODELS_DIR} ou sélectionnez son chemin."
                ),
            )

        if not resolved:
            return ProviderStatus(
                provider=self.name,
                available=False,
                installed=True,
                running=False,
                active_model="",
                models=models,
                message="Aucun modèle GGUF sélectionné ou trouvé.",
                setup_instructions=(
                    f"Placez un fichier .gguf compatible (ex: Qwen3-4B-Instruct-Q4_K_M.gguf) dans {MODELS_DIR} "
                    "ou indiquez le chemin complet du fichier GGUF dans les Paramètres."
                ),
            )

        return ProviderStatus(
            provider=self.name,
            available=True,
            installed=True,
            running=True,
            active_model=str(resolved),
            models=models or [str(resolved)],
            message=f"llama.cpp prêt avec le modèle {resolved.name}",
        )

    async def list_models(self) -> list[str]:
        return self.scan_local_gguf_models()

    def _get_or_load_llm(self, model_file: Path):
        from llama_cpp import Llama

        key = f"{model_file}:{self.threads}:{self.ctx_size}:{self.gpu_layers}"
        if LlamaCppProvider._cached_model_path != key or LlamaCppProvider._cached_llm is None:
            # Release previous model from RAM before loading a new one
            LlamaCppProvider._cached_llm = None
            LlamaCppProvider._cached_llm = Llama(
                model_path=str(model_file),
                n_ctx=self.ctx_size,
                n_threads=self.threads,
                n_threads_batch=self.threads,
                n_batch=512,
                n_gpu_layers=self.gpu_layers,
                use_mmap=True,
                verbose=False,
            )
            LlamaCppProvider._cached_model_path = key
        return LlamaCppProvider._cached_llm

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        cancel_event: Optional[asyncio.Event] = None,
    ) -> str:
        if not self._is_library_installed():
            raise AIProviderError(
                "llama-cpp-python n'est pas installé. Configurez llama-cpp-python ou choisissez Ollama / LM Studio."
            )
        model_file = self._resolve_model_file()
        if not model_file:
            raise AIProviderError(
                "Aucun fichier modèle .gguf valide n'est configuré pour llama.cpp."
            )

        if cancel_event and cancel_event.is_set():
            raise AICancellationError("Génération annulée par l'utilisateur.")

        def _run_sync() -> str:
            llm = self._get_or_load_llm(model_file)
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            kwargs = {
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            result = llm.create_chat_completion(**kwargs)
            return result["choices"][0]["message"]["content"]

        output = await asyncio.to_thread(_run_sync)
        if cancel_event and cancel_event.is_set():
            raise AICancellationError("Génération annulée par l'utilisateur.")
        return output

    async def embed(self, texts: list[str]) -> list[list[float]]:
        # Embeddings with llama.cpp require embedding=True; return [] so RAG uses Ollama or local fallback
        return []
