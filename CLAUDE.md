# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repo layout note

The git root is `ai-observability/`, but Claude Code is often invoked from the `claude-code/`
subdirectory (which holds only telemetry-enablement assets). Most work touches files at the
repo root or in sibling directories — run commands and reference paths from the git root.

## What this is

Self-hosted, single-pane observability for AI coding tools (Claude Code, Cursor, OpenAI/Codex)
on Prometheus + Loki + Grafana, plus a LiteLLM gateway for spend control. Read `SPIKE.md` for
the project's rationale: the genuine contribution is the **Cursor Admin API → Prometheus
exporter** (`exporter/`) plus the **cross-tool normalization layer** — everything else reuses
existing OSS (claude-code native OTEL, `foxdalas/openai-exporter`, LiteLLM).

## Commands

```bash
make core      # start collector + prometheus + loki + grafana (no API keys needed)
make up        # also start cursor + openai exporters + litellm (needs .env)
make demo      # push synthetic Claude Code usage so dashboards populate
make test      # exporter unit tests (offline; creates exporter/.venv)
make urls      # print local UIs (Grafana :3000, Prometheus :9090, Loki :3100)
make down      # stop; `make clean` also deletes data volumes
```

Run a single exporter test (after `make test` once, or with deps installed):
```bash
cd exporter && python -m pytest test_cursor_exporter.py::test_latest_day_wins_per_user -q
```

The OTel Collector listens on `:4317` (OTLP gRPC) — Claude Code points here. Enable Claude Code
telemetry with `./claude-code/bootstrap.sh <otlp-endpoint>` (idempotent; takes effect next session).

## Architecture: the normalization contract

Everything hinges on all tools landing on one **common label schema** so a single set of Grafana
dashboards works across every tool. The shared series are `ai_cost_usd_total` and `ai_tokens_total`,
with labels `tool`, `team`, `user`, `model`. When adding or changing a metric, preserve this schema.

Data flows through **two normalization points** — know which one applies:

1. **OTel Collector** (`collector/config.yaml`) — for Claude Code's native OTLP. The
   `resource/claude` processor stamps `tool=claude_code`; metrics fan to Prometheus (scraped at
   `:8889`), and Claude Code's event logs go to Loki for the audit pane. `session.id` is dropped
   from metrics to bound cardinality but kept on logs.
2. **Prometheus recording rules** (`prometheus/normalize.yml`) — map each tool's native series into
   the `ai_*` schema. Claude Code's `claude_code_cost_usage_USD_total` → `ai_cost_usd_total`;
   LiteLLM's `litellm_spend_metric_total` → `ai_cost_usd_total`; etc. The Cursor and OpenAI
   exporters emit `ai_*` directly, so they need no rule.

The **Cursor exporter** (`exporter/cursor_exporter.py`) is a custom-collector design: a background
thread polls the Cursor Admin API at most hourly into a thread-safe `_Snapshot`; each Prometheus
scrape builds metric families from the latest snapshot. It emits the normalized `ai_cost_usd`
counter plus `cursor_*` productivity gauges. Tests feed `SNAP` directly — no network.

`prometheus/prometheus.yml` defines one scrape job per source; `prometheus/alerts.yml` alerts on the
normalized `ai_*` series (so alerts are inherently cross-tool).

## Compose profiles

`docker-compose.yml` gates the credentialed pieces behind profiles: `cursor`, `codex`, `gateway`.
`make core` starts none of them; `make up` enables all three. Adding a service that needs API keys?
Put it behind a profile so the core stack stays runnable with zero secrets.

## Scope boundary (gateway vs. telemetry)

LiteLLM (`litellm/config.yaml`) only sees traffic routed through it (org API keys). Subscription
seats (Claude Code Max, Cursor seats) bypass it — their data comes via the OTEL/exporter pipelines.
Don't assume gateway metrics cover all usage.

## Data governance

Prompt-content logging (`OTEL_LOG_USER_PROMPTS`) is **off** by default in both `bootstrap.sh` and
`managed-settings.json` — prompts can carry secrets/PII. Keep it off unless a governance policy says
otherwise. `claude-code/managed-settings.json` is the MDM-deployed, non-bypassable org enforcement
path; `bootstrap.sh` is the self-service opt-in path.

## skills-repo/ is a separate artifact

`skills-repo/` is a sample Claude Code **plugin marketplace** (org conventions, a `secure-coding`
skill, a `/new-service` command) meant to be distributed to developer machines — it is not tooling
for this repo. Its own `CLAUDE.md` is the org conventions payload, not guidance for working here.
