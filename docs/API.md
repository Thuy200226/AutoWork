# AutoWork API

Base URL local:

```text
http://127.0.0.1:8088
```

Interactive docs:

```text
http://127.0.0.1:8088/docs
```

## GET /

Chuc nang:

- Kiem tra nhanh API container da online.
- Tra ve docs URL va danh sach endpoint public quan trong.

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

Chuc nang:

- Health check cho Docker/Kubernetes/reverse proxy.
- Cho biet app, environment, RAG provider va LLM provider dang chay.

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

Chuc nang:

- Endpoint chinh de chatbot tra loi khach hang.
- Ho tro nhieu chatbot bang `bot_id`; mac dinh `autowork`, bot BurgerPrints la `burgerprints`.
- Chay day du flow: intent, guardrails, memory, RAG, lead scoring, prompt, LLM/mock, output guardrail, handoff va audit.
- Tra ve nguon tai lieu, diem lead/risk, handoff decision va next action cho frontend/CRM.

Request:

```json
{
  "bot_id": "burgerprints",
  "conversation_id": "bp-demo-1",
  "user_id": "seller-1",
  "channel": "website",
  "message": "BurgerPrints co nhung nhom san pham nao?",
  "metadata": {
    "page_url": "https://burgerprints.com/catalog/"
  }
}
```

`channel` chap nhan:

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
      "title": "Nhom san pham chinh",
      "content": "BurgerPrints catalog co cac nhom cong khai...",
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

Intent co the tra ve:

```text
faq, product_consulting, pricing, booking, order_support, complaint,
policy, human_request, malicious, unknown
```

## GET /api/bots

Chuc nang:

- Liet ke tat ca chatbot dang cau hinh trong deployment.
- Dung cho admin UI de chon bot/domain.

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

Chuc nang:

- Lay profile chi tiet cua mot chatbot.
- Neu `bot_id` khong ton tai, tra HTTP 404.

Response shape: mot object `BotProfile` nhu endpoint `/api/bots`.

## GET /api/bots/{bot_id}/sources

Chuc nang:

- Liet ke nguon tai lieu cua bot: official site, policy, API docs, public API.
- Dung de hien thi provenance/source trong admin.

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

Chuc nang:

- Lay danh muc/category san pham cho bot co product connector.
- Voi `burgerprints`, endpoint goi public catalog menu API cua BurgerPrints.
- Neu API ngoai loi hoac `ENABLE_EXTERNAL_CONNECTORS=false`, tra fallback local tu `data/bots/burgerprints/catalog_fallback.json`.
- Dung cho chatbot/front-end tu van nhom san pham; khong thay the bao gia, stock hoac live SKU.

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

Chuc nang:

- Kiem tra private BurgerPrints API da cau hinh key chua.
- Neu co `BURGERPRINTS_API_KEY`, goi `GET https://api.burgerprints.com/v2/authenticated`.
- Tra ve danh sach capability API cua BurgerPrints bot.

Response khi chua co key:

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

Response khi co key hop le:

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

Chuc nang:

- Read-only passthrough de lay order list/status tu BurgerPrints private API.
- Yeu cau `BURGERPRINTS_API_KEY`.
- Khong expose create/cancel/refund order tu chat de tranh thao tac nhay cam.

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

Response khi chua co key:

```json
{
  "bot_id": "burgerprints",
  "provider": "burgerprints",
  "configured": false,
  "message": "BURGERPRINTS_API_KEY is not configured.",
  "data": null
}
```

Response khi goi duoc API:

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

Chuc nang:

- Read-only passthrough de lay balance tu BurgerPrints private API.
- Yeu cau `BURGERPRINTS_API_KEY`.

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

Chuc nang:

- Doc memory da luu cua mot user trong pham vi mot bot.
- Dung cho CRM/admin de ca nhan hoa hoi thoai tiep theo.
- Du lieu lay tu `storage/memory/{bot_id}/{conversation_id}.json` trong local mode.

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
          "content": "BurgerPrints co nhung nhom san pham nao?",
          "metadata": {"user_id": "seller-1"},
          "created_at": "2026-07-04T10:00:00+00:00"
        }
      ]
    }
  ]
}
```

## GET /api/business-flow

Chuc nang:

- Tra ve cac buoc business flow mapping tu infographic.
- Dung cho admin dashboard, onboarding team hoac hien thi pipeline chatbot.

Response:

```json
[
  {
    "order": 1,
    "name": "Business scope",
    "owner": "Product/Business",
    "output": "Danh sach chatbot duoc va khong duoc lam"
  }
]
```

## POST /api/knowledge/reindex

Chuc nang:

- Index lai knowledge base sau khi them/sua tai lieu.
- Voi `RAG_PROVIDER=local`, endpoint doc Markdown truc tiep va tra thong ke chunk.
- Voi `RAG_PROVIDER=qdrant`, index vao Qdrant qua LlamaIndex cho knowledge base chung.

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
