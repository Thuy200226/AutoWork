from __future__ import annotations

from typing import Any, TypedDict

from app.domain.schemas import (
    BotProfile,
    ChatRequest,
    ChatResponse,
    GuardrailCheck,
    HandoffDecision,
    Intent,
    LeadScore,
    RetrievedChunk,
)


class WorkflowState(TypedDict, total=False):
    trace_id: str
    request: ChatRequest
    bot_profile: BotProfile
    normalized_message: str
    entities: dict[str, str]
    intent: Intent
    history: list[dict[str, Any]]
    input_guardrail: GuardrailCheck
    retrieved_chunks: list[RetrievedChunk]
    retrieval_confidence: float
    lead_score: LeadScore
    prompt: str
    draft_answer: str
    output_guardrail: GuardrailCheck
    handoff: HandoffDecision
    response: ChatResponse
