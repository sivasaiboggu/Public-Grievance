from datetime import UTC, datetime, timedelta

from app.ml.demand import days_late, estimate, export_text


def test_forecast_omits_today_and_sparse_windows():
    rows = [{"reports": 3}] * 28 + [{"reports": 100000}]
    assert estimate(rows) == {"next_seven_days": 21, "recent_weeks": [21] * 4}
    assert estimate(rows[1:]) is None
    assert estimate([{"reports": 0}] * 7 + rows[7:]) is None


def test_deadline_uses_catalog_hours():
    now = datetime.now(UTC)
    assert days_late(now - timedelta(hours=24), 24, now) == 0
    assert days_late(now - timedelta(hours=25), 24, now) == 1
    assert days_late(now - timedelta(days=9), 240, now) == 0
    assert days_late(now, None, now) == 0


def test_csv_cells():
    assert export_text("  =123") == "'  =123"
    assert export_text("Park") == "Park"
