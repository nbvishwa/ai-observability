"""Offline tests for the collector — no network, feeds a fake snapshot."""
import cursor_exporter as ce


def _collect():
    return {m.name: m for m in ce.CursorCollector().collect()}


def test_cost_and_productivity_metrics():
    ce.SNAP.update(
        spend=[{"email": "a@x.com", "spendCents": 1234}],
        usage=[{
            "email": "a@x.com", "isActive": True, "acceptedLinesAdded": 42,
            "composerRequests": 5, "chatRequests": 3, "agentRequests": 2,
            "mostUsedModel": "claude-opus-4-8", "date": 1,
        }],
    )
    fams = _collect()

    cost = fams["ai_cost_usd"]            # exposed as ai_cost_usd_total
    assert cost.samples[0].value == 12.34
    assert cost.samples[0].labels == {"tool": "cursor", "team": ce.TEAM, "user": "a@x.com"}

    accepted = fams["cursor_accepted_lines_added"]
    assert accepted.samples[0].value == 42

    reqs = {s.labels["kind"]: s.value for s in fams["cursor_requests"].samples}
    assert reqs == {"composerRequests": 5, "chatRequests": 3, "agentRequests": 2}


def test_handles_empty_snapshot():
    ce.SNAP.update(spend=[], usage=[])
    fams = _collect()
    assert fams["ai_cost_usd"].samples == []
    assert "cursor_exporter_last_success_timestamp" in fams


def test_latest_day_wins_per_user():
    # fetch() dedupes to the most recent day per user; emulate that contract.
    ce.SNAP.update(
        spend=[],
        usage=[{"email": "b@x.com", "acceptedLinesAdded": 99, "date": 2}],
    )
    fams = _collect()
    assert fams["cursor_accepted_lines_added"].samples[0].value == 99
