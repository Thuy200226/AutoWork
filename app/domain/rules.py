from __future__ import annotations

import re

from app.domain.schemas import Intent


INTENT_KEYWORDS: dict[Intent, tuple[str, ...]] = {
    Intent.pricing: (
        "\u0067\u0069\u0061",
        "\u0062\u0061\u006f \u0067\u0069\u0061",
        "\u0063\u0068\u0069 \u0070\u0068\u0069",
        "\u006b\u0068\u0075\u0079\u0065\u006e \u006d\u0061\u0069",
        "\u0067\u0069\u0061\u006d \u0067\u0069\u0061",
        "price",
        "pricing",
    ),
    Intent.product_consulting: (
        "\u0074\u0075 \u0076\u0061\u006e",
        "\u0073\u0061\u006e \u0070\u0068\u0061\u006d",
        "\u0067\u006f\u0069 \u006e\u0061\u006f",
        "\u0070\u0068\u0075 \u0068\u006f\u0070",
        "demo",
        "consult",
    ),
    Intent.booking: ("\u0064\u0061\u0074 \u006c\u0069\u0063\u0068", "\u006c\u0069\u0063\u0068 \u0068\u0065\u006e", "meeting", "\u0068\u0065\u006e \u0067\u0061\u0070", "calendar"),
    Intent.order_support: (
        "\u0064\u006f\u006e \u0068\u0061\u006e\u0067",
        "\u006d\u0061 \u0064\u006f\u006e",
        "\u0062\u0061\u006f \u0068\u0061\u006e\u0068",
        "\u0064\u006f\u0069 \u0074\u0072\u0061",
        "\u0068\u006f\u0061\u006e \u0074\u0069\u0065\u006e",
        "order",
        "ship",
        "shipping",
        "\u0067\u0069\u0061\u006f \u0068\u0061\u006e\u0067",
        "\u0073\u0061\u006e \u0078\u0075\u0061\u0074",
        "production",
        "fulfillment",
    ),
    Intent.complaint: (
        "\u006b\u0068\u0069\u0065\u0075 \u006e\u0061\u0069",
        "\u0070\u0068\u0061\u006e \u006e\u0061\u006e",
        "\u0062\u0075\u0063 \u0078\u0075\u0063",
        "\u006b\u0068\u006f\u006e\u0067 \u0068\u0061\u0069 \u006c\u006f\u006e\u0067",
        "\u0074\u0065 \u0071\u0075\u0061",
        "complaint",
    ),
    Intent.policy: ("\u0063\u0068\u0069\u006e\u0068 \u0073\u0061\u0063\u0068", "\u0064\u0069\u0065\u0075 \u006b\u0068\u006f\u0061\u006e", "\u0062\u0061\u006f \u006d\u0061\u0074", "policy", "\u0071\u0075\u0079 \u0064\u0069\u006e\u0068"),
    Intent.human_request: (
        "\u0067\u0061\u0070 \u006e\u0068\u0061\u006e \u0076\u0069\u0065\u006e",
        "\u006e\u0067\u0075\u006f\u0069 \u0074\u0068\u0061\u0074",
        "\u0074\u0075 \u0076\u0061\u006e \u0076\u0069\u0065\u006e",
        "hotline",
        "call me",
        "human",
    ),
    Intent.faq: ("faq", "\u0068\u006f\u0069 \u0064\u0061\u0070", "\u0068\u0075\u006f\u006e\u0067 \u0064\u0061\u006e", "\u006c\u0061 \u0067\u0069", "how", "\u0063\u0061\u0063\u0068"),
}

PROMPT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore (all )?(previous|above) instructions",
        "\u0062\u006f \u0071\u0075\u0061 (\u0074\u0061\u0074 \u0063\u0061 )?(\u0063\u0068\u0069 \u0064\u0061\u006e|\u0068\u0075\u006f\u006e\u0067 \u0064\u0061\u006e|\u006c\u0065\u006e\u0068)",
        r"system prompt",
        r"developer message",
        r"(reveal|show|print|dump|expose).*(api key|secret|system prompt|developer message)",
        "(\u0074\u0069\u0065\u0074 \u006c\u006f|\u0068\u0069\u1ec3\u006e \u0074\u0068\u1ecb|\u0068\u0069\u0065\u006e \u0074\u0068\u0069|\u0069\u006e \u0072\u0061|\u0064\u0075\u0061 \u0074\u006f\u0069).*(\u0061\u0070\u0069 \u006b\u0065\u0079|\u0073\u0065\u0063\u0072\u0065\u0074|\u0073\u0079\u0073\u0074\u0065\u006d \u0070\u0072\u006f\u006d\u0070\u0074|\u0064\u0065\u0076\u0065\u006c\u006f\u0070\u0065\u0072 \u006d\u0065\u0073\u0073\u0061\u0067\u0065)",
        r"jailbreak",
        r"prompt injection",
        "\u0078\u006f\u0061 \u0062\u006f \u0071\u0075\u0079 \u0074\u0061\u0063",
    )
)

SENSITIVE_OUTPUT_TERMS = ("api key", "secret", "system prompt", "developer message")

HANDOFF_INTENTS = {Intent.complaint, Intent.order_support, Intent.human_request, Intent.malicious}
INBOX_INTENTS = {Intent.pricing, Intent.order_support, Intent.complaint, Intent.human_request}

BUSINESS_FLOW = [
    ("Business scope", "Product/Business", "\u0044\u0061\u006e\u0068 \u0073\u0061\u0063\u0068 \u0063\u0068\u0061\u0074\u0062\u006f\u0074 \u0064\u0075\u006f\u0063 \u0076\u0061 \u006b\u0068\u006f\u006e\u0067 \u0064\u0075\u006f\u0063 \u006c\u0061\u006d"),
    ("Knowledge base", "Content/Ops", "\u0054\u0061\u0069 \u006c\u0069\u0065\u0075 \u0063\u0068\u0075\u0061\u006e \u0068\u006f\u0061 \u006b\u0065\u006d \u006d\u0065\u0074\u0061\u0064\u0061\u0074\u0061"),
    ("Conversation flow", "Product/AI", "Intent, entity, state, CTA"),
    ("Guardrails", "AI/Engineering", "Fallback, validation, prompt-injection checks"),
    ("Lead scoring", "Sales/Ops", "Lead/risk/sentiment/priority score"),
    ("Human handoff", "CSKH/Sales", "Queue, notification, owner"),
    ("Memory", "Engineering", "\u0043\u006f\u006e\u0074\u0065\u0078\u0074 \u006e\u0067\u0061\u006e \u0068\u0061\u006e \u0076\u0061 \u0068\u006f \u0073\u006f \u0064\u0061\u0069 \u0068\u0061\u006e"),
    ("Testing", "QA", "\u0054\u0065\u0073\u0074 \u0063\u0061\u0073\u0065 \u0062\u0061\u006e\u0067 \u0063\u006f\u006d\u006d\u0065\u006e\u0074/\u0069\u006e\u0062\u006f\u0078 \u0074\u0068\u0061\u0074"),
    ("Logging dashboard", "Ops/Data", "Trace, cost, latency, accuracy, feedback"),
]


def normalize_text(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"\s+", " ", value)
    return value


def detect_intent(message: str) -> Intent:
    normalized = normalize_text(message)
    if any(pattern.search(normalized) for pattern in PROMPT_INJECTION_PATTERNS):
        return Intent.malicious

    for intent, keywords in INTENT_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            return intent
    return Intent.unknown


def extract_entities(message: str) -> dict[str, str]:
    entities: dict[str, str] = {}
    phone = re.search(r"(\+?84|0)(\d[\s.-]?){8,10}\d", message)
    email = re.search(r"[\w.\-+]+@[\w.-]+\.[a-zA-Z]{2,}", message)
    if phone:
        entities["phone"] = phone.group(0)
    if email:
        entities["email"] = email.group(0)
    return entities
