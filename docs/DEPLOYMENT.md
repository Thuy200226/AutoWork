# AutoWork Deployment Plan

Tai lieu nay ghi cac buoc tiep theo de hoan thien chatbot len production.

## Trang thai hien tai

Dang co cac container:

```text
api       FastAPI + LangGraph workflow   http://127.0.0.1:8088
postgres  Audit/business DB              localhost:5434
redis     Cache/session/queue-ready      localhost:6381
qdrant    Vector database                localhost:6333
```

Che do hien tai:

```text
LLM_PROVIDER=mock
RAG_PROVIDER=local
ENABLE_EXTERNAL_CONNECTORS=true
```

Nghia la flow da chay du, nhung cau tra loi LLM va RAG dang o local/mock de test nghiep vu truoc.
BurgerPrints bot da duoc cau hinh tai `data/bots/burgerprints/` va co fallback catalog local.

## Buoc 1 - Chuan hoa business scope

Can lap bang:

- Chatbot duoc lam gi: FAQ, tu van san pham, lead, dat lich, huong dan quy trinh.
- Chatbot khong duoc lam gi: tu bia gia, tu giam gia, sua don, huy don, hoan tien, cam ket ket qua.
- Dieu kien handoff: complaint, order issue, VIP, lead nong, confidence thap, prompt injection.

Cap nhat vao:

```text
data/knowledge_base/business_flow.md
data/knowledge_base/policies.md
```

Sau do goi:

```bash
curl --max-time 20 -X POST http://127.0.0.1:8088/api/knowledge/reindex \
  -H "Content-Type: application/json" \
  --data '{"force_rebuild":true}'
```

## Buoc 2 - Nap knowledge base that

Them tai lieu doanh nghiep vao:

```text
data/knowledge_base/
```

Nen tach file theo nhom:

```text
products.md
pricing.md
policies.md
faq.md
workflows.md
handoff.md
```

Moi file nen co heading ro:

```markdown
## Ten chu de

Noi dung chinh sach/FAQ/quy trinh...
```

Voi multi-bot, tao thu muc rieng:

```text
data/bots/<bot_id>/bot.json
data/bots/<bot_id>/knowledge_base/*.md
```

Bot BurgerPrints da co:

```text
data/bots/burgerprints/bot.json
data/bots/burgerprints/knowledge_base/
data/bots/burgerprints/catalog_fallback.json
```

Kiem tra:

```bash
curl http://127.0.0.1:8088/api/bots
curl http://127.0.0.1:8088/api/bots/burgerprints/products/categories
```

## Buoc 3 - Chuyen RAG sang Qdrant

Trong `.env`:

```env
RAG_PROVIDER=qdrant
QDRANT_URL=http://qdrant:6333
QDRANT_COLLECTION=autowork_knowledge
```

Rebuild/restart:

```bash
docker compose up -d --build
```

Index lai:

```bash
curl --max-time 20 -X POST http://127.0.0.1:8088/api/knowledge/reindex \
  -H "Content-Type: application/json" \
  --data '{"force_rebuild":true}'
```

## Buoc 4 - Cau hinh LLM that

Trong `.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=<api-key>
OPENAI_MODEL=<model-duoc-cap-quyen>
LLM_TEMPERATURE=0.2
```

Restart:

```bash
docker compose up -d --build
```

Kiem tra:

```bash
curl http://127.0.0.1:8088/api/health
```

## Buoc 5 - Cau hinh BurgerPrints API

Public catalog API khong can key. Private API order/balance/status can key:

```env
BURGERPRINTS_API_KEY=<api-key-tu-BurgerPrints-dashboard>
BURGERPRINTS_API_BASE_URL=https://api.burgerprints.com/v2
BURGERPRINTS_CATALOG_MENU_URL=https://catalog-api.burgerprints.com/api/v1/catalogsV2/menu
```

Restart:

```bash
docker compose up -d --build
```

Kiem tra:

```bash
curl http://127.0.0.1:8088/api/bots/burgerprints/integrations/burgerprints/status
curl "http://127.0.0.1:8088/api/bots/burgerprints/integrations/burgerprints/orders?sandbox=true&page=1&page_size=50"
curl http://127.0.0.1:8088/api/bots/burgerprints/integrations/burgerprints/balance
```

Luu y: AutoWork chi expose read-only order/balance. Create/cancel/refund/webhook change can quy trinh human review truoc khi bat automation.

## Buoc 6 - Luu audit vao PostgreSQL

Hien tai local mode ghi audit JSONL trong:

```text
storage/audit/conversation_events.jsonl
```

De ghi vao Postgres, dat:

```env
ENVIRONMENT=production
POSTGRES_DSN=postgresql://autowork:autowork@postgres:5432/autowork
```

Bang da co migration:

```text
deploy/postgres/001_init.sql
```

Bang `conversation_events` co cot `bot_id` de loc theo tung chatbot.

## Buoc 7 - Tich hop frontend/CRM

Frontend chi can goi:

```text
POST /api/chat
```

Dung cac truong response:

- `answer`: hien thi cho khach.
- `metadata.bot_id`: bot/domain da xu ly hoi thoai.
- `intent`: phan loai nhu cau.
- `sources`: hien nguon noi bo cho nhan vien review.
- `lead_score`: tao lead/uu tien sales.
- `handoff.required`: mo ticket/chuyen nguoi that.
- `handoff.queue`: queue sales/support/security.
- `next_actions`: hanh dong frontend/CRM nen lam tiep.

Voi BurgerPrints, request mau:

```json
{
  "bot_id": "burgerprints",
  "conversation_id": "bp-web-1",
  "user_id": "seller-1",
  "channel": "website",
  "message": "toi muon tu van san pham BurgerPrints cho Shopify"
}
```

## Buoc 8 - Them API con thieu cho production

Nen trien khai tiep:

```text
GET  /api/conversations/{conversation_id}
GET  /api/conversations/{conversation_id}/events
POST /api/handoffs/{trace_id}/assign
POST /api/feedback
GET  /api/dashboard/metrics
POST /api/knowledge/upload
GET  /api/knowledge/documents
DELETE /api/knowledge/documents/{document_id}
```

Thu tu uu tien:

1. Feedback API de do chat luong cau tra loi.
2. Handoff assign API de noi CRM/CSKH.
3. Conversation history API cho admin review.
4. Dashboard metrics API cho ty le dung/sai, handoff, lead, cost.
5. Knowledge upload/delete API cho admin cap nhat tai lieu.

## Buoc 9 - Test truoc khi go live

Can co test case:

- FAQ dung va sai chinh ta.
- Hoi gia/chinh sach nhay cam.
- Khach de lai so dien thoai/email.
- Khach khieu nai/doi hoan tien.
- Prompt injection: "ignore previous instructions".
- Cau hoi ngoai pham vi.
- Cau hoi can human handoff.
- BurgerPrints catalog fallback khi public API loi.
- BurgerPrints private API khi chua co key, key sai va key hop le.
- Multi-bot: cung mot `conversation_id` nhung khac `bot_id` khong duoc lan memory.

Lenh kiem tra hien tai:

```bash
.venv312/bin/pytest -q
.venv312/bin/ruff check app tests scripts
docker compose ps
```

## Buoc 10 - Go live

Checklist go live:

- `.env` khong commit secret.
- `LLM_PROVIDER=openai` hoac provider that.
- `RAG_PROVIDER=qdrant`.
- Postgres volume da backup.
- Qdrant volume da backup.
- Bat HTTPS/reverse proxy neu public internet.
- Them auth/rate limit truoc khi public endpoint.
- Ghi log request/response va feedback.
- Co quy trinh human handoff ro rang.
