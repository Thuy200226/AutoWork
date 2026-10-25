# AutoWork Deployment Plan

This document describes the next steps for preparing the chatbot for production.

## Current status

The following containers are available:

```text
api FastAPI + LangGraph workflow http://127.0.0.1:8088
postgres Audit/business DB localhost:5434
redis Cache/session/queue-ready localhost:6381
qdrant Vector database localhost:6333
```

Current mode:

```text
LLM_PROVIDER=mock
RAG_PROVIDER=local
ENABLE_EXTERNAL_CONNECTORS=true
```

The complete flow runs, but the LLM and RAG use local/mock mode to test the business workflow first.
The BurgerPrints bot is configured in `data/bots/burgerprints/` and includes a local catalog fallback.

## Step 1 - Define business scope

Create a table covering:

- Allowed actions: FAQs, product guidance, lead capture, bookings and process guidance.
- Prohibited actions: invented prices/discounts, order changes/cancellations, refunds and outcome commitments.
- Handoff conditions: complaints, order issues, VIPs, hot leads, low confidence and prompt injection.

Update:

```text
data/knowledge_base/business_flow.md
data/knowledge_base/policies.md
```

Then call:

```bash
curl --max-time 20 -X POST http://127.0.0.1:8088/api/knowledge/reindex \
  -H "Content-Type: application/json" \
  --data '{"force_rebuild":true}'
```

## Step 2 - Load real business knowledge

Add business documents to:

```text
data/knowledge_base/
```

Split documents by topic:

```text
products.md
pricing.md
policies.md
faq.md
workflows.md
handoff.md
```

Use clear headings in each file:

```markdown
## Topic name

Policy, FAQ or process content...
```

For multiple bots, create separate directories:

```text
data/bots/<bot_id>/bot.json
data/bots/<bot_id>/knowledge_base/*.md
```

The BurgerPrints bot already includes:

```text
data/bots/burgerprints/bot.json
data/bots/burgerprints/knowledge_base/
data/bots/burgerprints/catalog_fallback.json
```

Verify:

```bash
curl http://127.0.0.1:8088/api/bots
curl http://127.0.0.1:8088/api/bots/burgerprints/products/categories
```

## Step 3 - Switch RAG to Qdrant

In `.env`:

```env
RAG_PROVIDER=qdrant
QDRANT_URL=http://qdrant:6333
QDRANT_COLLECTION=autowork_knowledge
```

Rebuild/restart:

```bash
docker compose up -d --build
```

Reindex:

```bash
curl --max-time 20 -X POST http://127.0.0.1:8088/api/knowledge/reindex \
  -H "Content-Type: application/json" \
  --data '{"force_rebuild":true}'
```

## Step 4 - Configure a live LLM

In `.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=<api-key>
OPENAI_MODEL=<authorized-model>
LLM_TEMPERATURE=0.2
```

Restart:

```bash
docker compose up -d --build
```

Verify:

```bash
curl http://127.0.0.1:8088/api/health
```

## Step 5 - Configure the BurgerPrints API

The public catalog API needs no key. Private order/balance/status APIs require one:

```env
BURGERPRINTS_API_KEY=<api-key-tu-BurgerPrints-dashboard>
BURGERPRINTS_API_BASE_URL=https://api.burgerprints.com/v2
BURGERPRINTS_CATALOG_MENU_URL=https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu
```

Restart:

```bash
docker compose up -d --build
```

Verify:

```bash
curl http://127.0.0.1:8088/api/bots/burgerprints/integrations/burgerprints/status
curl "http://127.0.0.1:8088/api/bots/burgerprints/integrations/burgerprints/orders?sandbox=true&page=1&page_size=50"
curl http://127.0.0.1:8088/api/bots/burgerprints/integrations/burgerprints/balance
```

Note: AutoWork exposes only read-only orders/balances. Order creation, cancellation, refunds and webhook changes require a human review process before enabling automation.

## Step 6 - Store audit events in PostgreSQL

Local mode currently writes audit JSONL to:

```text
storage/audit/conversation_events.jsonl
```

To write to PostgreSQL, set:

```env
ENVIRONMENT=production
POSTGRES_DSN=postgresql://autowork:autowork@postgres:5432/autowork
```

The table migration is available at:

```text
deploy/postgres/001_init.sql
```

The `conversation_events` table includes `bot_id` for filtering events by chatbot.

## Step 7 - Integrate the frontend/CRM

The frontend calls:

```text
POST /api/chat
```

Use the response fields:

- `answer`: display to the customer.
- `metadata.bot_id`: identify the bot/domain that handled the conversation.
- `intent`: classify the customer’s need.
- `sources`: show internal sources for staff review.
- `lead_score`: create leads and prioritize sales follow-up.
- `handoff.required`: open a ticket/hand over to a human.
- `handoff.queue`: sales/support/security queue.
- `next_actions`: subsequent frontend/CRM actions.

Example BurgerPrints request:

```json
{
  "bot_id": "burgerprints",
  "conversation_id": "bp-web-1",
  "user_id": "seller-1",
  "channel": "website",
  "message": "I want to install BurgerPrints product for Shopify"
}
```

## Step 8 - Add APIs still needed for production

Suggested next endpoints:

```text
GET /api/conversations/{conversation_id}
GET /api/conversations/{conversation_id}/events
POST /api/handoffs/{trace_id}/assign
POST /api/feedback
GET /api/dashboard/metrics
POST /api/knowledge/upload
GET /api/knowledge/documents
DELETE /api/knowledge/documents/{document_id}
```

Priority order:

1. Feedback API to measure answer quality.
2. Handoff assignment API to connect CRM/customer support.
3. Conversation history API for admin review.
4. Dashboard metrics API for accuracy, handoffs, leads and cost.
5. Knowledge upload/delete API for administrators to maintain documents.

## Step 9 - Test before going live

Required test cases:

- FAQs with correct spelling and typos.
- Pricing and sensitive policy questions.
- Customers providing phone numbers/email addresses.
- Complaints and refund requests.
- Prompt injection: "ignore previous instructions".
- Out-of-scope questions.
- Questions requiring human handoff.
- BurgerPrints catalog fallback when the public API fails.
- Private BurgerPrints API with missing, invalid and valid keys.
- Multiple bots sharing a `conversation_id` must not share memory across different `bot_id` values.

Current verification commands:

```bash
.venv312/bin/pytest -q
.venv312/bin/ruff check app tests scripts
docker compose ps
```

## Step 10 - Go live

Go-live checklist:

- Keep secrets in `.env` out of Git.
- Set `LLM_PROVIDER=openai` or another live provider.
- Set `RAG_PROVIDER=qdrant`.
- Back up the PostgreSQL volume.
- Back up the Qdrant volume.
- Enable HTTPS/a reverse proxy for public internet access.
- Add authentication and rate limits before exposing endpoints.
- Log requests/responses and feedback.
- Establish a clear human handoff process.
