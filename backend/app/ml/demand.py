"""Exploratory weekly volume estimate. No individual case or severity predictions."""

from datetime import UTC, timedelta
from math import ceil

# Non-negative regression on complete Sahaaya weeks, oldest first. See ml/demand.json.
WEIGHTS = (0.150230, 0.082011, 0.0, 0.767759)


def estimate(daily):
    # Last bucket is today (incomplete). Only use the last 28 complete days.
    history = [r["reports"] for r in daily[:-1]][-28:]
    if len(history) < 28:
        return None
    weeks = [sum(history[i : i + 7]) for i in range(0, 28, 7)]
    if min(weeks) < 1 or sum(weeks) < 28:
        return None
    return {
        "next_seven_days": round(sum(w * n for w, n in zip(WEIGHTS, weeks, strict=True))),
        "recent_weeks": weeks,
    }


def days_late(received, hours, now):
    if not hours:
        return 0
    if received.tzinfo is None:
        received = received.replace(tzinfo=UTC)
    return max(0, ceil((now - received - timedelta(hours=hours)).total_seconds() / 86400))


def export_text(value):
    if value and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value
