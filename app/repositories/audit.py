from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import Settings
from app.domain.schemas import ChatRequest, ChatResponse


class AuditLogRepository:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.path: Path = settings.audit_dir / "conversation_events.jsonl"

    async def write_event(self, request: ChatRequest, response: ChatResponse) -> None:
        if self.settings.postgres_dsn and self.settings.environment not in {"local", "test"}:
            await self._write_postgres(request, response)
            return
        self._write_jsonl(request, response)

    def _write_jsonl(self, request: ChatRequest, response: ChatResponse) -> None:
        event = {
            "created_at": datetime.now(UTC).isoformat(),
            "trace_id": response.trace_id,
            "bot_id": request.bot_id,
            "conversation_id": request.conversation_id,
            "user_id": request.user_id,
            "channel": request.channel.value,
            "intent": response.intent.value,
            "lead_score": response.lead_score.lead_score,
            "risk_score": response.lead_score.risk_score,
            "handoff_required": response.handoff.required,
            "message": request.message,
            "answer": response.answer,
            "metadata": response.metadata,
        }
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=True) + "\n")

    async def _write_postgres(self, request: ChatRequest, response: ChatResponse) -> None:
        import asyncpg

        conn = await asyncpg.connect(self.settings.postgres_dsn)
        try:
            await conn.execute(
                """
                INSERT INTO conversation_events (
                    trace_id, bot_id, conversation_id, user_id, channel, intent,
                    lead_score, risk_score, handoff_required, message, answer, metadata
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12::jsonb)
                """,
                response.trace_id,
                request.bot_id,
                request.conversation_id,
                request.user_id,
                request.channel.value,
                response.intent.value,
                response.lead_score.lead_score,
                response.lead_score.risk_score,
                response.handoff.required,
                request.message,
                response.answer,
                json.dumps(response.metadata),
            )
        finally:
            await conn.close()
