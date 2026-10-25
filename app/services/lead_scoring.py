from __future__ import annotations

from app.domain.schemas import Intent, LeadScore


class LeadScoringService:
    def score(self, message: str, intent: Intent, entities: dict[str, str]) -> LeadScore:
        normalized = message.lower()
        lead = 0
        risk = 0
        tags: list[str] = []

        if intent == Intent.pricing:
            lead += 20
            tags.append("asked_pricing")
        if intent == Intent.product_consulting:
            lead += 15
            tags.append("needs_consulting")
        if intent == Intent.booking:
            lead += 30
            tags.append("booking_intent")
        if "phone" in entities or "email" in entities:
            lead += 50
            tags.append("contact_provided")
        if any(term in normalized for term in ("\u006d\u0075\u0061", "\u0063\u0068\u006f\u0074", "\u0064\u0061\u006e\u0067 \u006b\u0079", "buy", "purchase")):
            lead += 25
            tags.append("buying_signal")

        if intent == Intent.complaint:
            risk += 50
            tags.append("complaint")
        if any(term in normalized for term in ("\u0068\u006f\u0061\u006e \u0074\u0069\u0065\u006e", "\u006c\u0075\u0061 \u0064\u0061\u006f", "\u006b\u0068\u006f\u006e\u0067 \u0068\u0061\u0069 \u006c\u006f\u006e\u0067", "angry")):
            risk += 35
            tags.append("high_risk")
        if intent == Intent.malicious:
            risk += 80
            tags.append("security_risk")

        sentiment = "neutral"
        if risk >= 50:
            sentiment = "negative"
        elif lead >= 50:
            sentiment = "positive"

        priority = "normal"
        if risk >= 50:
            priority = "urgent"
        elif lead >= 70:
            priority = "hot"
        elif lead >= 35:
            priority = "warm"

        return LeadScore(
            lead_score=min(100, lead),
            risk_score=min(100, risk),
            sentiment=sentiment,
            priority=priority,
            tags=tags,
        )

