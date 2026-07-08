from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.graph.workflow import ChatWorkflow


@lru_cache
def get_workflow() -> ChatWorkflow:
    return ChatWorkflow(get_settings())

