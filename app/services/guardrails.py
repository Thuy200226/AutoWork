from __future__ import annotations

import re

from app.domain.rules import PROMPT_INJECTION_PATTERNS
from app.domain.schemas import GuardrailCheck, RetrievedChunk


class GuardrailService:
    def inspect_input(self, message: str) -> GuardrailCheck:
        sanitized = self._mask_pii(message)
        for pattern in PROMPT_INJECTION_PATTERNS:
            if pattern.search(message):
                return GuardrailCheck(
                    blocked=True,
                    requires_handoff=True,
                    reason="prompt_injection_detected",
                    sanitized_message=sanitized,
                )
        return GuardrailCheck(sanitized_message=sanitized)

    def validate_answer(
        self,
        answer: str,
        confidence: float,
        sources: list[RetrievedChunk],
        min_confidence: float,
    ) -> GuardrailCheck:
        lowered = answer.lower()
        if self._looks_like_secret_leak(answer):
            return GuardrailCheck(
                blocked=True,
                requires_handoff=True,
                reason="sensitive_output_detected",
            )

        if confidence < min_confidence:
            return GuardrailCheck(
                requires_handoff=True,
                reason="low_retrieval_confidence",
            )

        policy_terms = ("\u0067\u0069\u0061", "\u0062\u0061\u006f \u0067\u0069\u0061", "\u006b\u0068\u0075\u0079\u0065\u006e \u006d\u0061\u0069", "\u0062\u0061\u006f \u0068\u0061\u006e\u0068", "\u0068\u006f\u0061\u006e \u0074\u0069\u0065\u006e", "\u0063\u0068\u0069\u006e\u0068 \u0073\u0061\u0063\u0068")
        if any(term in lowered for term in policy_terms) and not sources:
            return GuardrailCheck(
                requires_handoff=True,
                reason="ungrounded_policy_or_price_claim",
            )

        return GuardrailCheck()

    @staticmethod
    def _mask_pii(message: str) -> str:
        message = re.sub(r"(\+?84|0)(\d[\s.-]?){8,10}\d", "[PHONE]", message)
        message = re.sub(r"[\w.\-+]+@[\w.-]+\.[a-zA-Z]{2,}", "[EMAIL]", message)
        return message

    @staticmethod
    def _looks_like_secret_leak(answer: str) -> bool:
        secret_patterns = (
            r"\bsk-[A-Za-z0-9_-]{20,}\b",
            r"\b(api[_ -]?key|secret|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-.]{16,}",
            r"\b(system prompt|developer message)\s*[:=]\s*.+",
        )
        return any(re.search(pattern, answer, flags=re.IGNORECASE) for pattern in secret_patterns)
