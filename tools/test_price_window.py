import csv
from decimal import Decimal
from pathlib import Path
import unittest

if __package__:
    from .price_window import from_mcp, summarize
else:
    from price_window import from_mcp, summarize


class WindowTests(unittest.TestCase):
    def setUp(self):
        sample = Path(__file__).resolve().parents[1] / "data" / "netts-1h-2026-12-16.csv"
        with sample.open(encoding="utf-8") as stream:
            self.rows = list(csv.DictReader(stream))

    def test_published_result(self):
        stats = summarize(self.rows)
        self.assertEqual(stats["weekday"], Decimal("25.492"))
        self.assertEqual(stats["weekend"], Decimal("21.61625"))
        self.assertEqual(round(stats["weekend_change_pct"], 2), Decimal("-15.20"))

    def test_partial_day(self):
        self.rows[-1]["hours"] = "23"
        with self.assertRaises(ValueError):
            summarize(self.rows)

    def test_gap_and_duplicate(self):
        for value in ("2026-12-15", "2026-12-17"):
            self.rows[-1]["day_utc"] = value
            with self.assertRaises(ValueError):
                summarize(self.rows)

    def test_invalid_rate(self):
        for invalid in ("0", "-1", "NaN", "Infinity", "1000"):
            self.rows[0]["avg_sun"] = invalid
            with self.assertRaises(ValueError):
                summarize(self.rows)

    def test_export_selects_only_complete_days(self):
        points = [dict(day_utc=r["day_utc"], avg=r["avg_sun"], min=r["min_sun"],
                       max=r["max_sun"], hours=24) for r in self.rows]
        payload = dict(days=30, observed_at_utc="2026-12-17T23:15:00Z",
                       bucket="day (UTC)", points=points[::-1] + [
            dict(day_utc="2026-12-17", hours=24)])
        self.assertEqual(from_mcp(payload), self.rows)
        payload["days"] = 7
        with self.assertRaises(ValueError):
            from_mcp(payload)
