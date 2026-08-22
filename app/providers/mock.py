import asyncio
from collections.abc import AsyncIterator

from app.providers.base import ChatProvider
from app.schemas.chat import ChatRequest


class MockProvider(ChatProvider):
    def __init__(self, name: str):
        self.name = name

    async def complete(self, request: ChatRequest) -> str:
        text = request.messages[-1].content
        return f"[{self.name}] {text}"

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        content = await self.complete(request)
        for token in content.split(" "):
            yield token + " "
            await asyncio.sleep(0.02)
