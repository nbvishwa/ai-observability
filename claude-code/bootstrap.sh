#!/usr/bin/env bash
# Self-service Claude Code telemetry enablement.
# Merges the OTEL env block into ~/.claude/settings.json (backs up first).
# Re-run safe (idempotent). Takes effect on the NEXT `claude` session.
#
# Usage:  ./bootstrap.sh [OTLP_ENDPOINT]
#         ./bootstrap.sh http://otel-collector.internal:4317
set -euo pipefail

ENDPOINT="${1:-http://localhost:4317}"
SETTINGS="${HOME}/.claude/settings.json"

command -v python3 >/dev/null || { echo "python3 required"; exit 1; }
mkdir -p "$(dirname "$SETTINGS")"
[ -f "$SETTINGS" ] || echo '{}' > "$SETTINGS"
cp "$SETTINGS" "${SETTINGS}.bak.$(date +%s)"

python3 - "$SETTINGS" "$ENDPOINT" <<'PY'
import json, sys
path, endpoint = sys.argv[1], sys.argv[2]
with open(path) as f:
    cfg = json.load(f)
cfg.setdefault("env", {}).update({
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "grpc",
    "OTEL_EXPORTER_OTLP_ENDPOINT": endpoint,
    "OTEL_METRICS_INCLUDE_SESSION_ID": "false",
    "OTEL_LOG_USER_PROMPTS": "0",
})
with open(path, "w") as f:
    json.dump(cfg, f, indent=2)
print(f"telemetry enabled -> {endpoint}")
PY

echo "Done. Start a NEW 'claude' session for it to take effect."
