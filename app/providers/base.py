from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from app.schemas.chat import ChatRequest


class ProviderError(RuntimeError):
    pass


class ChatProvider(ABC):
    name: str

    @abstractmethod
    async def complete(self, request: ChatRequest) -> str: ...

    @abstractmethod
    async def stream(self, request: ChatRequest) -> AsyncIterator[str]: ...
