SHELL := /bin/bash
PY := backend/.venv/bin/python
WEB := frontend

.PHONY: up down install seed test test-backend test-e2e lint guard dev

up:            ## Start api + web in Docker (http://localhost:5173)
	docker compose up --build -d

down:
	docker compose down

install:       ## Local dev install without Docker
	python3 -m venv backend/.venv
	backend/.venv/bin/pip install -q -e "backend[dev]"
	cd $(WEB) && npm ci

seed:          ## Migrate the database and load seed/ (idempotent)
	cd backend && .venv/bin/alembic upgrade head && .venv/bin/python -m app.seed.loader

dev:           ## Run api and web locally
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000 & cd $(WEB) && npm run dev

test: guard test-backend test-e2e

test-backend:
	cd backend && .venv/bin/python -m pytest

test-e2e:      ## Browser tests; starts Vite itself, expects the api on :8000
	cd $(WEB) && npm run test:e2e

lint: guard
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .
	cd $(WEB) && npm run lint

guard:         ## No facility numbers, item groups or GTC codes in source
	$(PY) scripts/check_factory_codes.py
