# ai-observability

Self-hosted, **one-pane** observability for AI coding tools — **Claude Code, Cursor,
and OpenAI/Codex** — on Prometheus + Loki + Grafana, plus a **LiteLLM** gateway for
spend control and a **central skills marketplace** for config governance.

> **Why this exists.** Claude Code observability ([claude-code-otel]), Cursor analytics
> ([cursor-usage-tracker]), and OpenAI exporters ([openai-exporter]) all exist separately.
> What's missing (June 2026) is a **permissively-licensed, metrics-first unifier**: a
> Cursor→Prometheus exporter normalized to a common schema so all three tools share one
> dashboard. That exporter + the normalization layer + one-command deploy is the
> contribution here. See [SPIKE.md](./SPIKE.md).

## Architecture
```
Claude Code ──native OTLP──┐
Cursor Admin API ──exporter─┤──▶ OTel Collector ─metrics▶ Prometheus ─┐
OpenAI Usage  ──exporter────┤        (+ normalize rules)   ─logs▶ Loki ─┼─▶ Grafana
LiteLLM gateway ────────────┘                                          │   (one pane)
```
All tools land on a common label schema (`tool`, `team`, `user`, `model`) via the
Prometheus **normalization recording rules** (`prometheus/normalize.yml`), so one set
of dashboards works across every tool.

## Quick start
```bash
cp .env.example .env          # fill keys for cursor/codex/gateway (optional)
make core                     # collector + prometheus + loki + grafana
make demo                     # (optional) synthetic feed so dashboards light up
make urls                     # print UIs
```
Grafana → http://localhost:3000 → **AI Usage → Cross-Tool Overview**.

Add the credentialed pieces when ready:
```bash
make up                       # also starts cursor + openai exporters + LiteLLM
```

## Capture real Claude Code usage
Enable telemetry (self-service), then start a **new** `claude` session:
```bash
./claude-code/bootstrap.sh http://localhost:4317
```
Org-wide enforcement: deploy `claude-code/managed-settings.json` via MDM (non-bypassable).

## Components
| Path | What |
|---|---|
| `docker-compose.yml` | Full stack; exporters/gateway behind compose profiles |
| `collector/` | OTel Collector — OTLP in, normalizes, fans to Prometheus + Loki |
| `prometheus/` | Scrape config, **normalize.yml** (cross-tool schema), **alerts.yml** |
| `exporter/` | **Cursor Admin API → Prometheus exporter** (the new piece) + tests |
| `grafana/` | Provisioned datasources + cross-tool dashboard |
| `litellm/` | Gateway: virtual keys, budgets, plugin governance |
| `claude-code/` | Telemetry enablement (managed-settings + bootstrap) |
| `skills-repo/` | Central plugin marketplace: shared skills, conventions, governance |

## Scope note (gateway vs telemetry)
LiteLLM only sees traffic routed through it (org API keys). Subscription seats
(Claude Code Max, Cursor seats) bypass it — their telemetry comes from the OTEL/exporter
pipelines. Gateway = spend control where keys are centralized; telemetry = universal coverage.

## Data governance
Prompt-content logging (`OTEL_LOG_USER_PROMPTS`) is **off** by default — prompts can carry
secrets/PII. Get sign-off, set Loki retention + RBAC, and secure the collector endpoint
before enabling it.

## Tests
```bash
make test     # exporter unit tests (offline)
```

## License
MIT (intended).

[claude-code-otel]: https://github.com/ColeMurray/claude-code-otel
[cursor-usage-tracker]: https://github.com/ofershap/cursor-usage-tracker
[openai-exporter]: https://github.com/foxdalas/openai-exporter
