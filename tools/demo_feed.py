"""Continuous demo feed — simulates Claude Code OTLP usage so the Grafana
dashboard populates without a real session or API keys.

Pushes ever-increasing cumulative counters (so increase()/rate() work) plus
occasional audit log events, for a handful of fake users/models.

Usage:  python3 tools/demo_feed.py            # loops until Ctrl-C
        OTLP=http://localhost:4318 python3 tools/demo_feed.py

This is a DEMO generator only. Delete it (and the data) for real deployments.
"""
import json
import os
import random
import time
import urllib.request

OTLP = os.environ.get("OTLP", "http://localhost:4318")
USERS = ["alice@org.com", "bob@org.com", "carol@org.com", "dave@org.com"]
MODELS = ["claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5"]
PERIOD = int(os.environ.get("PERIOD_SECONDS", "15"))

# Cumulative state per (user, model).
cost = {}
tokens = {}
sessions = {}


def _post(path, payload):
    req = urllib.request.Request(
        f"{OTLP}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(req, timeout=10).read()


def _attr(k, v):
    if isinstance(v, int):
        return {"key": k, "value": {"intValue": str(v)}}
    return {"key": k, "value": {"stringValue": v}}


def _sum(name, unit, value, ts, attrs=None):
    dp = {"asDouble": value, "timeUnixNano": str(ts)}
    if attrs:
        dp["attributes"] = attrs
    m = {"name": name, "sum": {"aggregationTemporality": 2, "isMonotonic": True, "dataPoints": [dp]}}
    if unit:
        m["unit"] = unit
    return m


def push_metrics():
    ts = int(time.time() * 1e9)
    groups = {}
    for user in USERS:
        model = random.choice(MODELS)
        key = (user, model)
        # Grow cumulative counters by a random increment.
        cost[key] = cost.get(key, 0.0) + round(random.uniform(0.01, 0.25), 4)
        tokens[key] = tokens.get(key, 0) + random.randint(200, 3000)
        sessions[key] = sessions.get(key, 0) + (1 if random.random() < 0.3 else 0)
        groups.setdefault(user, []).append((model, key))

    resource_metrics = []
    for user, items in groups.items():
        metrics = []
        for model, key in items:
            res_attrs = [_attr("user", user), _attr("model", model)]
            # cost + session are per (user,model); tokens carry a type attr.
            metrics.append(_sum("claude_code.cost.usage", "USD", cost[key], ts))
            metrics.append(_sum("claude_code.session.count", None, sessions[key], ts))
            metrics.append(_sum("claude_code.token.usage", "tokens", tokens[key], ts,
                                [_attr("type", "input")]))
        resource_metrics.append({
            "resource": {"attributes": [_attr("user", user)]},
            "scopeMetrics": [{"metrics": metrics}],
        })
    _post("/v1/metrics", {"resourceMetrics": resource_metrics})


def push_log():
    ts = int(time.time() * 1e9)
    user = random.choice(USERS)
    event = random.choice(["user_prompt", "tool_result", "api_request"])
    _post("/v1/logs", {"resourceLogs": [{
        "resource": {"attributes": [_attr("tool", "claude_code"), _attr("user", user)]},
        "scopeLogs": [{"logRecords": [{
            "timeUnixNano": str(ts),
            "body": {"stringValue": f"{event} from {user}"},
            "attributes": [_attr("event.name", f"claude_code.{event}")],
        }]}],
    }]})


if __name__ == "__main__":
    print(f"demo feed -> {OTLP} every {PERIOD}s (Ctrl-C to stop)")
    while True:
        try:
            push_metrics()
            push_log()
            print(f"pushed @ {time.strftime('%H:%M:%S')} "
                  f"total_cost=${sum(cost.values()):.2f} total_tokens={sum(tokens.values())}")
        except Exception as exc:  # noqa: BLE001
            print("push failed:", exc)
        time.sleep(PERIOD)
