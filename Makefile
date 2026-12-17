UV ?= uv
COMPOSE ?= docker compose

.PHONY: help up down run test lint fmt typecheck migrate revision check

help: ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-10s %s\n", $$1, $$2}'

up: ## Start Postgres
	$(COMPOSE) up -d --wait

down: ## Stop Postgres (keeps data)
	$(COMPOSE) down

run: ## Run the API with reload
	$(UV) run uvicorn app.main:create_app --factory --reload --no-access-log

test: ## Run the test suite
	$(UV) run pytest

lint: ## Lint and check formatting
	$(UV) run ruff check .
	$(UV) run ruff format --check .

fmt: ## Format code
	$(UV) run ruff format .
	$(UV) run ruff check --fix .

typecheck: ## Type-check app/
	$(UV) run mypy app

migrate: ## Apply migrations
	$(UV) run alembic upgrade head

revision: ## Autogenerate a migration: make revision m="message"
	$(UV) run alembic revision --autogenerate -m "$(m)"

check: lint typecheck test ## Everything CI runs
