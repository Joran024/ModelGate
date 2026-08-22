import hashlib
import json
import time

from fastapi import HTTPException
from redis.asyncio import Redis

from app.core.config import settings

redis_client = Redis.from_url(settings.redis_url, decode_responses=True)


async def enforce_rate_limit(identity: str) -> None:
    key = f"rl:{identity}:{int(time.time() // 60)}"
    count = await redis_client.incr(key)
    if count == 1:
        await redis_client.expire(key, 70)
    if count > settings.rate_limit_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")


def cache_key(payload: dict) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return "chat:" + hashlib.sha256(raw.encode()).hexdigest()


async def cache_get(key: str) -> dict | None:
    raw = await redis_client.get(key)
    return json.loads(raw) if raw else None


async def cache_set(key: str, value: dict, ttl_seconds: int = 300) -> None:
    await redis_client.setex(key, ttl_seconds, json.dumps(value))
