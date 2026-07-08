from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Channel(str, Enum):
    website = "website"
    messenger = "messenger"
    zalo = "zalo"
    whatsapp = "whatsapp"
    api = "api"


class Intent(str, Enum):
    faq = "faq"
    product_consulting = "product_consulting"
    pricing = "pricing"
    booking = "booking"
    order_support = "order_support"
    complaint = "complaint"
    policy = "policy"
    human_request = "human_request"
    malicious = "malicious"
    unknown = "unknown"


class ChatRequest(BaseModel):
    bot_id: str = Field(default="autowork", min_length=1, max_length=80)
    conversation_id: str = Field(min_length=1)
    user_id: str | None = None
    channel: Channel = Channel.website
    message: str = Field(min_length=1, max_length=8000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievedChunk(BaseModel):
    source_id: str
    title: str
    content: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class LeadScore(BaseModel):
    lead_score: int = 0
    risk_score: int = 0
    sentiment: str = "neutral"
    priority: str = "normal"
    tags: list[str] = Field(default_factory=list)


class GuardrailCheck(BaseModel):
    blocked: bool = False
    requires_handoff: bool = False
    reason: str | None = None
    sanitized_message: str | None = None


class HandoffDecision(BaseModel):
    required: bool = False
    inbox_required: bool = False
    reason: str | None = None
    queue: str = "support"
    priority: str = "normal"


class ChatResponse(BaseModel):
    trace_id: str
    conversation_id: str
    answer: str
    intent: Intent
    confidence: float
    sources: list[RetrievedChunk] = Field(default_factory=list)
    lead_score: LeadScore
    handoff: HandoffDecision
    guardrail: GuardrailCheck
    next_actions: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeIngestRequest(BaseModel):
    force_rebuild: bool = False


class KnowledgeIngestResponse(BaseModel):
    provider: str
    indexed_documents: int
    indexed_chunks: int
    message: str


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    rag_provider: str
    llm_provider: str


class BusinessFlowStep(BaseModel):
    order: int
    name: str
    owner: str
    output: str


class BotSource(BaseModel):
    source_id: str
    title: str
    kind: str = "knowledge_base"
    url: str | None = None
    refresh: str | None = None
    notes: str | None = None


class BotApiCapability(BaseModel):
    capability_id: str
    method: str
    path: str
    auth_required: bool = False
    description: str
    request_shape: dict[str, Any] = Field(default_factory=dict)
    response_shape: dict[str, Any] = Field(default_factory=dict)


class BotProfile(BaseModel):
    bot_id: str
    name: str
    domain: str | None = None
    language: str = "vi"
    description: str = ""
    knowledge_base_dirs: list[str] = Field(default_factory=list)
    allowed_topics: list[str] = Field(default_factory=list)
    disallowed_actions: list[str] = Field(default_factory=list)
    handoff_triggers: list[str] = Field(default_factory=list)
    prompt_rules: list[str] = Field(default_factory=list)
    sources: list[BotSource] = Field(default_factory=list)
    api_capabilities: list[BotApiCapability] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProductCategory(BaseModel):
    category_id: str
    name: str
    path: list[str] = Field(default_factory=list)
    parent_id: str | None = None
    source: str = "fallback"
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProductCatalogResponse(BaseModel):
    bot_id: str
    provider: str
    live: bool
    source_url: str | None = None
    count: int
    categories: list[ProductCategory] = Field(default_factory=list)
    message: str


class BotIntegrationStatus(BaseModel):
    bot_id: str
    provider: str
    configured: bool
    authenticated: bool | None = None
    capabilities: list[BotApiCapability] = Field(default_factory=list)
    message: str
    raw_status: dict[str, Any] = Field(default_factory=dict)


class UserConversationSummary(BaseModel):
    conversation_id: str
    turns: int
    last_seen: str | None = None
    intents: list[str] = Field(default_factory=list)
    last_messages: list[dict[str, Any]] = Field(default_factory=list)


class UserContextResponse(BaseModel):
    bot_id: str
    user_id: str
    conversation_count: int
    conversations: list[UserConversationSummary] = Field(default_factory=list)
