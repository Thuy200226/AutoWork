from __future__ import annotations

from app.core.config import Settings
from app.domain.rules import HANDOFF_INTENTS, INBOX_INTENTS
from app.domain.schemas import GuardrailCheck, HandoffDecision, Intent, LeadScore


class HandoffService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def decide(
        self,
        intent: Intent,
        lead_score: LeadScore,
        guardrail: GuardrailCheck,
        confidence: float,
    ) -> HandoffDecision:
        if guardrail.blocked:
            return HandoffDecision(
                required=True,
                inbox_required=False,
                reason=guardrail.reason or "guardrail_blocked",
                queue="security",
                priority="urgent",
            )

        if guardrail.requires_handoff:
            return HandoffDecision(
                required=True,
                inbox_required=True,
                reason=guardrail.reason or "guardrail_requires_handoff",
                queue="support",
                priority=lead_score.priority,
            )

        if intent in HANDOFF_INTENTS:
            return HandoffDecision(
                required=True,
                inbox_required=intent in INBOX_INTENTS,
                reason=f"{intent.value}_requires_human",
                queue="support",
                priority=lead_score.priority,
            )

        if confidence < self.settings.handoff_confidence_threshold:
            return HandoffDecision(
                required=True,
                inbox_required=False,
                reason="low_confidence",
                queue="support",
                priority=lead_score.priority,
            )

        if lead_score.priority in {"hot", "urgent"} and intent in INBOX_INTENTS:
            return HandoffDecision(
                required=True,
                inbox_required=True,
                reason="high_priority_lead",
                queue="sales",
                priority=lead_score.priority,
            )

        return HandoffDecision(
            required=False,
            inbox_required=intent in INBOX_INTENTS and lead_score.lead_score >= 50,
            priority=lead_score.priority,
        )

