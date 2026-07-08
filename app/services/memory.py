from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.domain.schemas import UserContextResponse, UserConversationSummary


class MemoryService:
    def __init__(self, settings: Settings):
        self.memory_dir = settings.memory_dir

    async def load(self, conversation_id: str, bot_id: str = "autowork") -> list[dict[str, Any]]:
        path = self._path(conversation_id, bot_id=bot_id)
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))

    async def append(
        self,
        conversation_id: str,
        role: str,
        content: str,
        bot_id: str = "autowork",
        metadata: dict[str, Any] | None = None,
    ) -> None:
        history = await self.load(conversation_id, bot_id=bot_id)
        history.append(
            {
                "role": role,
                "content": content,
                "metadata": metadata or {},
                "created_at": datetime.now(UTC).isoformat(),
            }
        )
        keep_last = history[-30:]
        path = self._path(conversation_id, bot_id=bot_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(keep_last, ensure_ascii=True, indent=2), encoding="utf-8")
        tmp.replace(path)

    async def load_user_context(self, bot_id: str, user_id: str) -> UserContextResponse:
        bot_dir = self.memory_dir / self._safe(bot_id)
        if not bot_dir.exists():
            return UserContextResponse(bot_id=bot_id, user_id=user_id, conversation_count=0)

        conversations: list[UserConversationSummary] = []
        for path in sorted(bot_dir.glob("*.json")):
            history = json.loads(path.read_text(encoding="utf-8"))
            user_items = [
                item
                for item in history
                if item.get("metadata", {}).get("user_id") == user_id
                or item.get("metadata", {}).get("request_user_id") == user_id
            ]
            if not user_items:
                continue

            intents = sorted(
                {
                    str(item.get("metadata", {}).get("intent"))
                    for item in history
                    if item.get("metadata", {}).get("intent")
                }
            )
            last_seen = max(
                (str(item.get("created_at")) for item in user_items if item.get("created_at")),
                default=None,
            )
            conversations.append(
                UserConversationSummary(
                    conversation_id=path.stem,
                    turns=len(history),
                    last_seen=last_seen,
                    intents=intents,
                    last_messages=history[-6:],
                )
            )

        conversations.sort(key=lambda item: item.last_seen or "", reverse=True)
        return UserContextResponse(
            bot_id=bot_id,
            user_id=user_id,
            conversation_count=len(conversations),
            conversations=conversations,
        )

    def _path(self, conversation_id: str, bot_id: str = "autowork") -> Path:
        return self.memory_dir / self._safe(bot_id) / f"{self._safe(conversation_id)}.json"

    @staticmethod
    def _safe(value: str) -> str:
        safe = "".join(ch for ch in value if ch.isalnum() or ch in ("-", "_"))
        return safe or "default"
