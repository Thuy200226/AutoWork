from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import bots, chat, health, knowledge
from app.core.config import get_settings
from app.core.logging import configure_logging


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    get_settings().ensure_storage()
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def api_index() -> dict:
    return {
        "app": settings.app_name,
        "status": "ok",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "endpoints": [
            {"method": "GET", "path": "/api/health"},
            {"method": "GET", "path": "/api/bots"},
            {"method": "GET", "path": "/api/bots/{bot_id}"},
            {"method": "GET", "path": "/api/bots/{bot_id}/products/categories"},
            {"method": "POST", "path": "/api/chat"},
            {"method": "GET", "path": "/api/business-flow"},
            {"method": "POST", "path": "/api/knowledge/reindex"},
        ],
    }


app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(bots.router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)
app.include_router(knowledge.router, prefix=settings.api_prefix)
