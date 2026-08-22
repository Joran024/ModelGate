from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.db.session import engine
from app.db.tables import Base
from app.redis_store import redis_client


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await redis_client.aclose()
    await engine.dispose()


app = FastAPI(title="ModelGate", version="1.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api")


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok"}
