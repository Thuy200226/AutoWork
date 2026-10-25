# AutoWork API

Local base URL:

```text
http://127.0.0.1:8088
```

Interactive docs:

```text
http://127.0.0.1:8088/docs
```

## GET /

Purpose:

- Quickly check whether the API container is online.
- Return the documentation URL and key public endpoints.

Response:

```json
{
  "app": "AutoWork AI Chatbot",
  "status": "ok",
  "docs": "/docs",
  "openapi": "/openapi.json",
  "endpoints": [
    {"method": "GET", "path": "/api/health"},
    {"method": "GET", "path": "/api/bots"},
    {"method": "GET", "path": "/api/bots/{bot_id}"},
    {"method": "GET", "path": "/api/bots/{bot_id}/products/categories"},
    {"method": "POST", "path": "/api/chat"},
    {"method": "GET", "path": "/api/business-flow"},
    {"method": "POST", "path": "/api/knowledge/reindex"}
  ]
}
```

## GET /api/health

Purpose:

- Health checks for Docker, Kubernetes and reverse proxies.
- Report the running app, environment, RAG provider and LLM provider.

Response:

```json
{
  "status": "ok",
  "app": "AutoWork AI Chatbot",
  "environment": "local",
  "rag_provider": "local",
  "llm_provider": "mock"
}
```

## POST /api/chat

Purpose:

- Main endpoint for customer-facing chatbot answers.
- Support multiple chatbots through `bot_id`: `autowork` by default, or `burgerprints` for BurgerPrints.
- Run the full flow: intent, guardrails, memory, RAG, lead scoring, prompt, LLM/mock, output guardrails, handoff and audit.
- Return sources, lead/risk scores, a handoff decision and next actions for the frontend/CRM.

Request:

```json
{
  "bot_id": "burgerprints",
  "conversation_id": "bp-demo-1",
  "user_id": "seller-1",
  "channel": "website",
  "message": "What product groups does BurgerPrints have?",
  "metadata": {
    "page_url": "https://burgerprints.com/catalog/"
  }
}
```

Accepted `channel` values:

```text
website, messenger, zalo, whatsapp, api
```

Response:

```json
{
  "trace_id": "uuid",
  "conversation_id": "bp-demo-1",
  "answer": "Dua tren thong tin hien co...",
  "intent": "product_consulting",
  "confidence": 0.5413,
  "sources": [
    {
      "source_id": "burgerprints:products_catalog.md:1",
      "title": "Main product group",
      "content": "The public BurgerPrints catalog includes these categories...",
      "score": 0.5413,
      "metadata": {
        "path": "data/bots/burgerprints/knowledge_base/products_catalog.md",
        "file_name": "products_catalog.md",
        "bot_id": "burgerprints",
        "intents": "product_consulting"
      }
    }
  ],
  "lead_score": {
    "lead_score": 15,
    "risk_score": 0,
    "sentiment": "neutral",
    "priority": "normal",
    "tags": ["product_consulting"]
  },
  "handoff": {
    "required": false,
    "inbox_required": false,
    "reason": null,
    "queue": "support",
    "priority": "normal"
  },
  "guardrail": {
    "blocked": false,
    "requires_handoff": false,
    "reason": null,
    "sanitized_message": null
  },
  "next_actions": ["continue_conversation"],
  "metadata": {
    "bot_id": "burgerprints",
    "bot_name": "BurgerPrints Support Bot",
    "bot_domain": "burgerprints.com",
    "entities": {},
    "llm_provider": "mock",
    "rag_provider": "local"
  }
}
```

Possible returned intents:

```text
faq, product_consulting, pricing, booking, order_support, complaint,
policy, human_request, malicious, unknown
```

## GET /api/bots

Purpose:

- List every chatbot configured in the deployment.
- Allow an admin UI to select a bot/domain.

Response:

```json
[
  {
    "bot_id": "burgerprints",
    "name": "BurgerPrints Support Bot",
    "domain": "burgerprints.com",
    "language": "vi",
    "description": "Chatbot tu van BurgerPrints...",
    "knowledge_base_dirs": ["data/bots/burgerprints/knowledge_base"],
    "allowed_topics": ["BurgerPrints product catalog and print-on-demand categories"],
    "disallowed_actions": ["Do not invent price, shipping fee, promotion, tax, SKU availability or SLA"],
    "handoff_triggers": ["Customer asks for private quote"],
    "prompt_rules": ["Answer as BurgerPrints support/sales assistant"],
    "sources": [],
    "api_capabilities": [],
    "metadata": {"provider": "burgerprints"}
  }
]
```

## GET /api/bots/{bot_id}

Purpose:

- Retrieve a chatbot’s detailed profile.
- Return HTTP 404 when `bot_id` does not exist.

Response shape: a `BotProfile` object, as returned by `/api/bots`.

## GET /api/bots/{bot_id}/sources

Purpose:

- List a bot’s sources: official website, policies, API documentation and public APIs.
- Display source provenance in the admin interface.

Response:

```json
[
  {
    "source_id": "burgerprints_catalog_api",
    "title": "BurgerPrints public catalog menu API",
    "kind": "public_api",
    "url": "https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu",
    "refresh": "runtime",
    "notes": "Used by AutoWork endpoint /api/bots/burgerprints/products/categories."
  }
]
```

## GET /api/bots/{bot_id}/products/categories

Purpose:

- Retrieve product categories for a bot with a product connector.
- For `burgerprints`, call the BurgerPrints public catalog menu API.
- If the external API fails or `ENABLE_EXTERNAL_CONNECTORS=false`, return `data/bots/burgerprints/catalog_fallback.json` as a local fallback.
- Support category guidance in the chatbot/frontend; this does not replace quotes, inventory or live SKU information.

Response:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "live": true,
  "source_url": "https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu",
  "count": 10,
  "categories": [
    {
      "category_id": "accessories",
      "name": "Accessories",
      "path": ["Accessories"],
      "parent_id": null,
      "source": "burgerprints_catalog_api",
      "metadata": {
        "slug": "accessories",
        "url": null
      }
    }
  ],
  "message": "Loaded categories from BurgerPrints public catalog API."
}
```

## GET /api/bots/{bot_id}/integrations/burgerprints/status

Purpose:

- Check whether a key is configured for the private BurgerPrints API.
- If `BURGERPRINTS_API_KEY` is present, call `GET https://api.burgerprints.com/v2/authenticated`.
- Return the BurgerPrints bot’s API capabilities.

Response without a configured key:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": false,
  "authenticated": null,
  "capabilities": [
    {
      "capability_id": "orders_read",
      "method": "GET",
      "path": "https://api.burgerprints.com/v2/order",
      "auth_required": true,
      "description": "Read order list/status with filters.",
      "request_shape": {},
      "response_shape": {}
    }
  ],
  "message": "BURGERPRINTS_API_KEY is not configured.",
  "raw_status": {}
}
```

Response with a valid key:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": true,
  "authenticated": true,
  "capabilities": [],
  "message": "The API key is valid.",
  "raw_status": {
    "code": 200,
    "message": "success",
    "data": {
      "is_success": true,
      "message": "The API key is valid."
    }
  }
}
```

## GET /api/bots/{bot_id}/integrations/burgerprints/orders

Purpose:

- Read-only passthrough for order lists/status from the private BurgerPrints API.
- Require `BURGERPRINTS_API_KEY`.
- Do not expose order creation, cancellation or refunds through chat, to avoid sensitive actions.

Query:

```text
sandbox=true|false
reference=<optional>
store_id=<optional>
state=<optional>
start_date=<optional>
end_date=<optional>
page=1
page_size=50
```

Response without a configured key:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": false,
  "message": "BURGERPRINTS_API_KEY is not configured.",
  "data": null
}
```

Response after a successful API call:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": true,
  "message": "ok",
  "data": {
    "code": 200,
    "message": "success",
    "data": {
      "items": []
    }
  }
}
```

## GET /api/bots/{bot_id}/integrations/burgerprints/balance

Purpose:

- Read-only passthrough for balances from the private BurgerPrints API.
- Require `BURGERPRINTS_API_KEY`.

Response:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": true,
  "message": "ok",
  "data": {
    "code": 200,
    "message": "success",
    "data": {
      "current_balance": 0,
      "fulfillment_cost_paid": 0,
      "fulfillment_cost_pending": 0,
      "pending_deposit": 0
    }
  }
}
```

## GET /api/bots/{bot_id}/users/{user_id}/context

Purpose:

- Read a user’s stored memory within one bot’s scope.
- Let CRM/admin tools personalize subsequent conversations.
- In local mode, read `storage/memory/{bot_id}/{conversation_id}.json`.

Response:

```json
{
  "bot_id": "burgerprints",
  "user_id": "seller-1",
  "conversation_count": 1,
  "conversations": [
    {
      "conversation_id": "bp-demo-1",
      "turns": 2,
      "last_seen": "2026-07-04T10:00:00+00:00",
      "intents": ["product_consulting"],
      "last_messages": [
        {
          "role": "user",
          "content": "What product groups does BurgerPrints have?",
          "metadata": {"user_id": "seller-1"},
          "created_at": "2026-07-04T10:00:00+00:00"
        }
      ]
    }
  ]
}
```

## GET /api/business-flow

Purpose:

- Return business-flow steps mapped from the infographic.
- Support admin dashboards, team onboarding or chatbot pipeline displays.

Response:

```json
[
  {
    "order": 1,
    "name": "Business scope",
    "owner": "Product/Business",
    "output": "List of chatbots that can and can't be used"
  }
]
```

## POST /api/knowledge/reindex

Purpose:

- Reindex the knowledge base after adding or editing documents.
- With `RAG_PROVIDER=local`, read Markdown directly and return chunk statistics.
- With `RAG_PROVIDER=qdrant`, index the shared knowledge base in Qdrant through LlamaIndex.

Request:

```json
{
  "force_rebuild": true
}
```

Response:

```json
{
  "provider": "local",
  "indexed_documents": 8,
  "indexed_chunks": 30,
  "message": "Local lexical retriever uses markdown files directly."
}
```
