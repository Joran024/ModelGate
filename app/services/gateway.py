import time
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import RequestLog
from app.providers.base import ProviderError
from app.redis_store import cache_get, cache_key, cache_set
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.router import ProviderRouter
from app.services.usage import estimate_tokens


class GatewayService:
    def __init__(self, session: AsyncSession, router: ProviderRouter | None = None):
        self.session = session
        self.router = router or ProviderRouter()

    async def complete(self, request: ChatRequest) -> ChatResponse:
        key = cache_key(request.model_dump(mode="json"))
        cached = await cache_get(key)
        if cached:
            return ChatResponse(**cached)

        request_id = str(uuid4())
        prompt = "\n".join(message.content for message in request.messages)
        started = time.perf_counter()
        last_error = "No provider available"

        for provider in self.router.ordered(request.model):
            try:
                content = await provider.complete(request)
                tokens = estimate_tokens(prompt + content)
                result = ChatResponse(
                    request_id=request_id,
                    provider=provider.name,
                    model=request.model,
                    content=content,
                    estimated_tokens=tokens,
                )
                await self.log(
                    request_id,
                    request.model,
                    provider.name,
                    "Completed",
                    prompt,
                    content,
                    started,
                    None,
                )
                await cache_set(key, result.model_dump(mode="json"))
                return result
            except ProviderError as exc:
                last_error = str(exc)

        await self.log(
            request_id,
            request.model,
            "none",
            "Failed",
            prompt,
            "",
            started,
            last_error,
        )
        raise ProviderError(last_error)

    async def log(
        self,
        request_id: str,
        model: str,
        provider: str,
        status: str,
        prompt: str,
        response: str,
        started: float,
        error: str | None,
    ) -> None:
        log = RequestLog(
            request_id=request_id,
            requested_model=model,
            provider=provider,
            status=status,
            prompt_chars=len(prompt),
            response_chars=len(response),
            estimated_tokens=estimate_tokens(prompt + response),
            latency_ms=int((time.perf_counter() - started) * 1000),
            error=error,
        )
        self.session.add(log)
        await self.session.commit()
