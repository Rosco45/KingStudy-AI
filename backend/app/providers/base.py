"""Abstract AIProvider interface and shared data structures."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional
import asyncio


class AIProviderError(Exception):
    """Raised when an AI provider is unavailable, misconfigured, or fails generation."""
    pass


class AICancellationError(AIProviderError):
    """Raised when the user cancels an ongoing generation."""
    pass


@dataclass
class ProviderStatus:
    provider: str
    available: bool
    installed: bool
    running: bool
    active_model: str = ""
    models: list[str] = field(default_factory=list)
    message: str = ""
    setup_instructions: str = ""


class AIProvider(ABC):
    """Common interface for all local and future remote AI engines."""

    name: str = "base"

    @abstractmethod
    async def get_status(self) -> ProviderStatus:
        """Return availability, installed models, and setup guidance if unavailable."""
        raise NotImplementedError

    @abstractmethod
    async def list_models(self) -> list[str]:
        """List locally available models for this provider."""
        raise NotImplementedError

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        cancel_event: Optional[asyncio.Event] = None,
    ) -> str:
        """Generate a text response (optionally JSON-structured)."""
        raise NotImplementedError

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts. Return empty list if unsupported."""
        raise NotImplementedError
