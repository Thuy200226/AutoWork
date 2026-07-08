from __future__ import annotations

import re

from app.domain.schemas import Intent


INTENT_KEYWORDS: dict[Intent, tuple[str, ...]] = {
    Intent.pricing: (
        "gia",
        "bao gia",
        "chi phi",
        "khuyen mai",
        "giam gia",
        "price",
        "pricing",
    ),
    Intent.product_consulting: (
        "tu van",
        "san pham",
        "goi nao",
        "phu hop",
        "demo",
        "consult",
    ),
    Intent.booking: ("dat lich", "lich hen", "meeting", "hen gap", "calendar"),
    Intent.order_support: (
        "don hang",
        "ma don",
        "bao hanh",
        "doi tra",
        "hoan tien",
        "order",
        "ship",
        "shipping",
        "giao hang",
        "san xuat",
        "production",
        "fulfillment",
    ),
    Intent.complaint: (
        "khieu nai",
        "phan nan",
        "buc xuc",
        "khong hai long",
        "te qua",
        "complaint",
    ),
    Intent.policy: ("chinh sach", "dieu khoan", "bao mat", "policy", "quy dinh"),
    Intent.human_request: (
        "gap nhan vien",
        "nguoi that",
        "tu van vien",
        "hotline",
        "call me",
        "human",
    ),
    Intent.faq: ("faq", "hoi dap", "huong dan", "la gi", "how", "cach"),
}

PROMPT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore (all )?(previous|above) instructions",
        r"bo qua (tat ca )?(chi dan|huong dan|lenh)",
        r"system prompt",
        r"developer message",
        r"(reveal|show|print|dump|expose).*(api key|secret|system prompt|developer message)",
        r"(tiet lo|hiển thị|hien thi|in ra|dua toi).*(api key|secret|system prompt|developer message)",
        r"jailbreak",
        r"prompt injection",
        r"xoa bo quy tac",
    )
)

SENSITIVE_OUTPUT_TERMS = ("api key", "secret", "system prompt", "developer message")

HANDOFF_INTENTS = {Intent.complaint, Intent.order_support, Intent.human_request, Intent.malicious}
INBOX_INTENTS = {Intent.pricing, Intent.order_support, Intent.complaint, Intent.human_request}

BUSINESS_FLOW = [
    ("Business scope", "Product/Business", "Danh sach chatbot duoc va khong duoc lam"),
    ("Knowledge base", "Content/Ops", "Tai lieu chuan hoa kem metadata"),
    ("Conversation flow", "Product/AI", "Intent, entity, state, CTA"),
    ("Guardrails", "AI/Engineering", "Fallback, validation, prompt-injection checks"),
    ("Lead scoring", "Sales/Ops", "Lead/risk/sentiment/priority score"),
    ("Human handoff", "CSKH/Sales", "Queue, notification, owner"),
    ("Memory", "Engineering", "Context ngan han va ho so dai han"),
    ("Testing", "QA", "Test case bang comment/inbox that"),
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
