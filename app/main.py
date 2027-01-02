from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine
from app.routers import users


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


app = FastAPI(
    title="PR Guardian",
    description="AI-powered code review that finds bugs, security issues and missing tests.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(users.router, prefix="/api/users", tags=["users"])


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}