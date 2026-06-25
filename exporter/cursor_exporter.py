"""Cursor Admin API -> Prometheus exporter.

The genuine gap in the OSS landscape (June 2026): existing Cursor usage tools
ship their own UI; none expose Prometheus metrics normalized to the cross-tool
schema this project uses (`ai_cost_usd_total`, plus `cursor_*` productivity).

Reads the Cursor Admin API (Business/Enterprise) on an interval and exposes a
scrape endpoint, so Cursor sits on the same Grafana pane as Claude Code and
OpenAI/Codex.

Auth: API key as the basic-auth username, empty password.
Endpoints:
  POST https://api.cursor.com/teams/spend             -> teamMemberSpend[] (spendCents)
  POST https://api.cursor.com/teams/daily-usage-data  -> data[] (per user/day)
Rate limit: poll at most once/hour (data is aggregated hourly).
"""
import logging
import os
import threading
import time

import requests
from prometheus_client import start_http_server
from prometheus_client.core import REGISTRY, CounterMetricFamily, GaugeMetricFamily

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("cursor-exporter")

API_BASE = "https://api.cursor.com"
API_KEY = os.environ.get("CURSOR_ADMIN_API_KEY", "")
TEAM = os.environ.get("CURSOR_TEAM_LABEL", "default")
INTERVAL = int(os.environ.get("SCRAPE_INTERVAL_SECONDS", "3600"))
PORT = int(os.environ.get("EXPORTER_PORT", "9187"))


class _Snapshot:
    """Thread-safe holder for the latest data fetched from the Cursor API."""

    def __init__(self):
        self._lock = threading.Lock()
        self.spend = []        # list of teamMemberSpend dicts
        self.usage = []        # list of daily-usage rows (latest complete day)
        self.last_ok = 0.0

    def update(self, spend, usage):
        with self._lock:
            self.spend, self.usage, self.last_ok = spend, usage, time.time()

    def read(self):
        with self._lock:
            return list(self.spend), list(self.usage), self.last_ok


SNAP = _Snapshot()


def _post(path, body):
    resp = requests.post(
        f"{API_BASE}{path}", json=body, auth=(API_KEY, ""), timeout=30
    )
    resp.raise_for_status()
    return resp.json()


def fetch():
    """Pull spend + the most recent day of usage from the Cursor Admin API."""
    now_ms = int(time.time() * 1000)
    start_ms = now_ms - 2 * 24 * 60 * 60 * 1000  # last 2 days

    spend = _post("/teams/spend", {}).get("teamMemberSpend", [])

    rows = _post(
        "/teams/daily-usage-data", {"startDate": start_ms, "endDate": now_ms}
    ).get("data", [])
    # Keep only the latest day present per user, so gauges reflect "today".
    latest = {}
    for r in rows:
        email = r.get("email") or r.get("userId") or "unknown"
        if email not in latest or r.get("date", 0) > latest[email].get("date", 0):
            latest[email] = r
    return spend, list(latest.values())


def poll_loop():
    while True:
        try:
            spend, usage = fetch()
            SNAP.update(spend, usage)
            log.info("fetched cursor data: %d spend rows, %d usage rows", len(spend), len(usage))
        except Exception as exc:  # noqa: BLE001 - keep the exporter alive
            log.error("cursor fetch failed: %s", exc)
        time.sleep(INTERVAL)


class CursorCollector:
    """Builds Prometheus families from the latest snapshot on each scrape."""

    def collect(self):
        spend, usage, last_ok = SNAP.read()

        # Cross-tool normalized cost (cumulative cycle spend, USD).
        cost = CounterMetricFamily(
            "ai_cost_usd", "AI tool spend in USD", labels=["tool", "team", "user"]
        )
        for m in spend:
            email = m.get("email", "unknown")
            cost.add_metric(["cursor", TEAM, email], (m.get("spendCents", 0) or 0) / 100.0)
        yield cost

        # Cursor-specific productivity (latest day), as gauges.
        accepted = GaugeMetricFamily(
            "cursor_accepted_lines_added", "Accepted lines added (latest day)",
            labels=["team", "user"],
        )
        requests_total = GaugeMetricFamily(
            "cursor_requests", "Requests by type (latest day)",
            labels=["team", "user", "kind"],
        )
        active = GaugeMetricFamily(
            "cursor_user_active", "1 if the user was active on the latest day",
            labels=["team", "user", "model"],
        )
        for r in usage:
            email = r.get("email") or r.get("userId") or "unknown"
            accepted.add_metric([TEAM, email], r.get("acceptedLinesAdded", 0) or 0)
            for kind in ("composerRequests", "chatRequests", "agentRequests"):
                requests_total.add_metric([TEAM, email, kind], r.get(kind, 0) or 0)
            active.add_metric(
                [TEAM, email, r.get("mostUsedModel", "unknown")],
                1 if r.get("isActive") else 0,
            )
        yield accepted
        yield requests_total
        yield active

        up = GaugeMetricFamily("cursor_exporter_last_success_timestamp",
                               "Unix time of last successful Cursor API fetch")
        up.add_metric([], last_ok)
        yield up


if __name__ == "__main__":
    if not API_KEY:
        log.warning("CURSOR_ADMIN_API_KEY is empty — exporter will serve no data")
    REGISTRY.register(CursorCollector())
    threading.Thread(target=poll_loop, daemon=True).start()
    start_http_server(PORT)
    log.info("cursor-exporter listening on :%d (interval=%ds)", PORT, INTERVAL)
    while True:
        time.sleep(3600)
