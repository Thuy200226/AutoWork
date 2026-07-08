.PHONY: install dev infra test lint ingest

install:
	python3.12 -m venv .venv312
	. .venv312/bin/activate && pip install -e ".[dev]"

dev:
	.venv312/bin/uvicorn app.main:app --reload --port 8088

infra:
	docker compose up -d postgres redis qdrant

test:
	.venv312/bin/pytest

lint:
	.venv312/bin/ruff check app tests scripts

ingest:
	.venv312/bin/python scripts/ingest_knowledge.py
