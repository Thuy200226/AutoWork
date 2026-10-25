# AutoWork

AutoWork is an enterprise AI chatbot scaffold for customer support and sales, following the 15 areas in the reference image: business flow, knowledge base/RAG, conversation flow, guardrails, lead scoring, human handoff, memory, logging, cost routing and platform policies.

## Stack

- API: FastAPI
- Workflow: LangGraph, with a sequential fallback runner for local use
- RAG: LlamaIndex + Qdrant when `RAG_PROVIDER=qdrant` is enabled; local lexical retrieval during development
- Memory/cache: Redis adapter-ready, local JSON memory by default
- Audit/business data: included PostgreSQL schema; local JSONL audit by default
- Guardrails: input/output validation, prompt-injection checks, low-confidence handoff
- LLM: local mock by default; OpenAI/LangChain adapter when configured with `LLM_PROVIDER=openai`
- Multi-bot: registry in `data/bots/*/bot.json`, including bot `burgerprints`
- BurgerPrints connector: public catalog API, private read-only order/balance/status when available `BURGERPRINTS_API_KEY`

## Quick local start

```bash
cd /path/to/AutoWork
python3.12 -m venv .venv312
source .venv312/bin/activate
pip install -e ".[dev]"
cp .env.example .env
.venv312/bin/uvicorn app.main:app --reload --port 8088
```

Try the API:

```bash
curl -X POST http://localhost:8088/api/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id":"demo-1","user_id":"u1","channel":"website","message":"I would like a price quote; my phone number is 0901234567"}'
```

Try the BurgerPrints bot:

```bash
curl -X POST http://localhost:8088/api/chat \
  -H "Content-Type: application/json" \
  -d '{"bot_id":"burgerprints","conversation_id":"bp-1","user_id":"seller-1","channel":"website","message":"What product categories does BurgerPrints offer?"}'

curl http://localhost:8088/api/bots/burgerprints/products/categories
```

## Run production-like infrastructure

```bash
docker compose up -d postgres redis qdrant
.venv312/bin/uvicorn app.main:app --reload --port 8088
```

If you want to run an API in Docker:

```bash
docker compose up --build
```

## Configure a live AI provider

In `.env`:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=<model-available-to-your-account>
RAG_PROVIDER=qdrant
BURGERPRINTS_API_KEY=<optional-private-api-key>
```

Then index the knowledge base:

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

## Main source

- `app/graph/workflow.py`: overall workflow.
- `app/services/rag.py`: retrieval local and adapter Qdrant/LlamaIndex.
- `app/services/guardrails.py`: prompt-injection protection and hallucination fallback.
- `app/services/lead_scoring.py`: lead/risk/sentiment/priority score.
- `app/services/handoff.py`: user/inbox transfer rules.
- `data/knowledge_base/`: sample knowledge base; replace it with business documents.
- `data/bots/burgerprints/`: profile, fallback catalog and knowledge base BurgerPrints.
- `docs/API.md`: list of API, request and response formats.
- `docs/DEPLOYMENT.md`: checklist for further deployment to production.

## Source language

Documentation and source comments are written in English. Vietnamese runtime strings and matching fixtures use Unicode escapes to preserve their behavior.
