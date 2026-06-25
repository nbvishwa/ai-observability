.PHONY: help up down core demo demo-stop test logs ps urls clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

core: ## Start core stack (collector, prometheus, loki, grafana) — no API keys needed
	docker compose up -d otel-collector prometheus loki grafana

up: ## Start everything incl. exporters + gateway (needs .env keys)
	docker compose --profile cursor --profile codex --profile gateway up -d

down: ## Stop all containers
	docker compose down

clean: ## Stop and delete all data volumes
	docker compose down -v

demo: ## Push continuous synthetic Claude Code usage so dashboards populate
	python3 tools/demo_feed.py

demo-stop: ## Stop the demo feed
	-pkill -f demo_feed.py

test: ## Run exporter unit tests
	cd exporter && python3 -m venv .venv && . .venv/bin/activate && \
		pip -q install -r requirements.txt pytest && python -m pytest -q

logs: ## Tail collector logs
	docker compose logs -f otel-collector

ps: ## Show container status
	docker compose ps

urls: ## Print the local UIs
	@echo "Grafana:    http://localhost:3000  (admin / see .env)"
	@echo "Prometheus: http://localhost:9090"
	@echo "Loki:       http://localhost:3100"
