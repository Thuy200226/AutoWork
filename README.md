# AutoWork

AutoWork la scaffold chatbot AI doanh nghiep cho CSKH/Sales, bam theo 15 hang muc trong anh: business flow, knowledge base/RAG, conversation flow, guardrails, lead scoring, human handoff, memory, logging, cost routing va policy nen tang.

## Stack

- API: FastAPI
- Workflow: LangGraph, co fallback sequential runner de chay local
- RAG: LlamaIndex + Qdrant khi bat `RAG_PROVIDER=qdrant`, local lexical retriever khi dev
- Memory/cache: Redis adapter-ready, local JSON memory mac dinh
- Audit/business data: PostgreSQL schema kem san, local JSONL audit mac dinh
- Guardrails: input/output validation, prompt-injection checks, low-confidence handoff
- LLM: mock local mac dinh; OpenAI/LangChain adapter khi cau hinh `LLM_PROVIDER=openai`
- Multi-bot: registry trong `data/bots/*/bot.json`, da co bot `burgerprints`
- BurgerPrints connector: public catalog API, private read-only order/balance/status khi co `BURGERPRINTS_API_KEY`

## Chay nhanh local

```bash
cd /Users/daothuy/Documents/AutoWork
python3.12 -m venv .venv312
source .venv312/bin/activate
pip install -e ".[dev]"
cp .env.example .env
.venv312/bin/uvicorn app.main:app --reload --port 8088
```

Thu API:

```bash
curl -X POST http://localhost:8088/api/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id":"demo-1","user_id":"u1","channel":"website","message":"toi muon hoi gia va de lai so 0901234567"}'
```

Thu BurgerPrints bot:

```bash
curl -X POST http://localhost:8088/api/chat \
  -H "Content-Type: application/json" \
  -d '{"bot_id":"burgerprints","conversation_id":"bp-1","user_id":"seller-1","channel":"website","message":"BurgerPrints co nhung nhom san pham nao?"}'

curl http://localhost:8088/api/bots/burgerprints/products/categories
```

## Chay ha tang production-like

```bash
docker compose up -d postgres redis qdrant
.venv312/bin/uvicorn app.main:app --reload --port 8088
```

Neu muon chay ca API trong Docker:

```bash
docker compose up --build
```

## Cau hinh AI that

Trong `.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=<model-ban-chon-theo-tai-khoan-cua-ban>
RAG_PROVIDER=qdrant
BURGERPRINTS_API_KEY=<optional-private-api-key>
```

Sau do index knowledge base:

```bash
.venv312/bin/python scripts/ingest_knowledge.py
```

## Business Flow

```text
User
  -> API Gateway/FastAPI
  -> Normalize + Guardrail input
  -> Intent Detection + Entity Extraction
  -> Memory Context
  -> RAG Retrieval
  -> Lead/Risk/Sentiment Scoring
  -> Prompt Builder
  -> LLM Router
  -> Output Guardrails
  -> Human Handoff Decision
  -> Audit Logging + Dashboard-ready data
```

## Source chinh

- `app/graph/workflow.py`: workflow tong the.
- `app/services/rag.py`: retrieval local va adapter Qdrant/LlamaIndex.
- `app/services/guardrails.py`: chong prompt injection, hallucination fallback.
- `app/services/lead_scoring.py`: lead/risk/sentiment/priority score.
- `app/services/handoff.py`: quy tac chuyen nguoi that/inbox.
- `data/knowledge_base/`: knowledge base mau, co the thay bang tai lieu doanh nghiep.
- `data/bots/burgerprints/`: profile, fallback catalog va knowledge base BurgerPrints.
- `docs/API.md`: danh sach API, request va response format.
- `docs/DEPLOYMENT.md`: checklist trien khai tiep den production.
