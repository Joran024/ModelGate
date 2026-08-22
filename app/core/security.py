from fastapi import Header, HTTPException

from app.core.config import settings


async def require_api_key(x_api_key: str = Header(..., alias="X-Api-Key")):
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key
