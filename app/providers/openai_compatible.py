import asyncio
import json
from collections.abc import AsyncIterator

import httpx

from app.providers.base import ChatProvider, ProviderError
from app.schemas.chat import ChatRequest


class OpenAICompatibleProvider(ChatProvider):
    def __init__(self, name: str, base_url: str, api_key: str, default_model: str):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.default_model = default_model

    def _payload(self, request: ChatRequest, stream: bool) -> dict:
        return {
            "model": self.default_model if request.model == "auto" else request.model,
            "messages": [message.model_dump() for message in request.messages],
            "temperature": request.temperature,
            "stream": stream,
        }

    async def complete(self, request: ChatRequest) -> str:
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        json=self._payload(request, False),
                    )
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
            except Exception as exc:
                last_error = exc
                if attempt == 0:
                    await asyncio.sleep(0.25)
        raise ProviderError(f"{self.name} request failed: {last_error}") from last_error

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=self._payload(request, True),
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data: ") or line == "data: [DONE]":
                            continue
                        data = json.loads(line[6:])
                        text = data["choices"][0].get("delta", {}).get("content")
                        if text:
                            yield text
        except Exception as exc:
            raise ProviderError(f"{self.name} stream failed: {exc}") from exc
