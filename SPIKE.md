# B0 Spike — Findings & Decision (2026-06-25)

## Question
Is a from-scratch multi-tool AI-usage observability project justified, or does OSS already cover it?
And: upstream into `claude-code-otel`, or build standalone?

## Findings

| Tool | Native/OSS path to Prometheus | Gap? |
|---|---|---|
| **Claude Code** | Native OTEL → `ColeMurray/claude-code-otel` (MIT) | **No** — adopt |
| **OpenAI / Codex** | `foxdalas/openai-exporter` (token + daily cost/project, labels org/key/model/project); `aiwasaki126/chatgpt_api_usage_exporter` | **No** — adopt (verify it targets the current Usage/Costs API, not the deprecated `/v1/usage`) |
| **Cursor** | `ofershap/cursor-usage-tracker` has its **own web UI**, not a Prometheus exporter. No dedicated Cursor→Prometheus exporter found. | **YES — the real gap** |
| **Unified pane / normalization** | Observal (AGPL, trace-centric); Git AI (vendor) | **YES** — no permissive metrics-first unifier |

## Decision

**Standalone MIT repo (`ai-observability`)** — a "meta-distribution" that:
- Reuses **claude-code-otel**'s pattern (native OTEL → Collector → Prometheus + Loki → Grafana).
- Reuses **foxdalas/openai-exporter** for Codex/OpenAI.
- Adds the **new piece**: a **Cursor Admin API → Prometheus exporter** (the genuine gap).
- Adds a **normalization layer** + **unified Grafana dashboards** so all three tools share one pane
  using common labels (`tool`, `team`, `user`, `model`).
- Adds **LiteLLM** for gateway spend-control + plugin governance.

Rationale for standalone over upstreaming: `claude-code-otel` is Claude-Code-scoped by name/intent;
OpenAI is already served by existing exporters; the value-add is the **Cursor exporter + cross-tool
normalization + one-command deploy**, which is its own coherent project. We can still offer the
Cursor exporter upstream/standalone-published separately later.

## Build surface (narrowed)
1. Cursor → Prometheus exporter (new).
2. Unified Grafana dashboards on normalized labels.
3. One-command compose/Helm wiring claude-code-otel + openai-exporter + cursor-exporter + LiteLLM.
4. Claude Code enablement assets (managed-settings + bootstrap).
5. Skills-governance marketplace repo.
