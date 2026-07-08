from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AutoWork AI Chatbot"
    environment: str = "local"
    api_prefix: str = "/api"

    llm_provider: str = "mock"
    openai_api_key: str | None = None
    openai_model: str | None = None
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    llm_temperature: float = 0.2

    rag_provider: str = "local"
    knowledge_base_dir: Path = Path("data/knowledge_base")
    bots_dir: Path = Path("data/bots")
    max_retrieval_chunks: int = 4
    min_rag_confidence: float = 0.35
    handoff_confidence_threshold: float = 0.3

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "autowork_knowledge"
    qdrant_api_key: str | None = None

    redis_url: str = "redis://localhost:6379/0"
    postgres_dsn: str | None = None

    storage_dir: Path = Path("storage")
    enable_langgraph: bool = True
    enable_external_connectors: bool = True
    external_http_timeout: float = 8.0

    burgerprints_api_key: str | None = None
    burgerprints_api_base_url: str = "https://api.burgerprints.com/v2"
    burgerprints_catalog_menu_url: str = (
        "https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu"
    )
    burgerprints_catalog_products_url: str = (
        "https://catalog-api.burgerprints.com/api/v1/catalogsV2/products"
    )

    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def audit_dir(self) -> Path:
        return self.storage_dir / "audit"

    @property
    def memory_dir(self) -> Path:
        return self.storage_dir / "memory"

    @property
    def handoff_dir(self) -> Path:
        return self.storage_dir / "handoffs"

    def ensure_storage(self) -> None:
        for path in (self.storage_dir, self.audit_dir, self.memory_dir, self.handoff_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_storage()
    return settings
