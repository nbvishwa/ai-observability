---
description: Scaffold a new service following org conventions (structure, CI, observability, ownership).
---

Scaffold a new service named `$1` following org standards:

1. Create the standard layout: `src/`, `tests/`, `Dockerfile`, `README.md`, `CODEOWNERS`.
2. Add the org CI workflow (lint, test, security scan, build).
3. Wire OpenTelemetry: emit metrics/traces to the org collector (`OTEL_EXPORTER_OTLP_ENDPOINT`).
4. Add a `SERVICE.md` with owner team, on-call, SLOs, and runbook links.
5. Apply the [[secure-coding]] checklist to any generated handlers.

Confirm the service name and target language before generating, then summarize what was created.
