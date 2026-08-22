import json
import time
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_api_key
from app.db.session import get_session
from app.db.tables import RequestLog
from app.providers.base import ProviderError
from app.redis_store import enforce_rate_limit
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.gateway import GatewayService
from app.services.router import ProviderRouter

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
):
    await enforce_rate_limit(api_key)
    if body.stream:
        raise HTTPException(status_code=400, detail="Use /api/chat/stream for streaming")
    try:
        return await GatewayService(session).complete(body)
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/chat/stream")
async def stream_chat(
    body: ChatRequest,
    api_key: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
):
    await enforce_rate_limit(api_key)
    provider = ProviderRouter().ordered(body.model)[0]
    request_id = str(uuid4())
    prompt = "\n".join(message.content for message in body.messages)
    started = time.perf_counter()
    gateway = GatewayService(session)

    async def event_source():
        content_parts: list[str] = []
        try:
            async for chunk in provider.stream(body):
                content_parts.append(chunk)
                event = {"request_id": request_id, "provider": provider.name, "delta": chunk}
                yield f"data: {json.dumps(event)}\n\n"
            content = "".join(content_parts)
            await gateway.log(
                request_id,
                body.model,
                provider.name,
                "Completed",
                prompt,
                content,
                started,
                None,
            )
            yield "data: [DONE]\n\n"
        except ProviderError as exc:
            await gateway.log(
                request_id,
                body.model,
                provider.name,
                "Failed",
                prompt,
                "".join(content_parts),
                started,
                str(exc),
            )
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"

    return StreamingResponse(event_source(), media_type="text/event-stream")


@router.get("/usage")
async def usage(
    _: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
):
    rows = (
        await session.scalars(
            select(RequestLog).order_by(RequestLog.created_at.desc()).limit(100)
        )
    ).all()
    return {
        "requests": len(rows),
        "estimated_tokens": sum(row.estimated_tokens for row in rows),
        "recent": [
            {
                "request_id": row.request_id,
                "provider": row.provider,
                "status": row.status,
                "latency_ms": row.latency_ms,
            }
            for row in rows[:20]
        ],
    }
