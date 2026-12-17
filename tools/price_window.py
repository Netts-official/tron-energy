"""Validate a four-week UTC panel and summarize quoted one-hour Energy rates."""

import argparse
import csv
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from statistics import mean

COLUMNS = ["day_utc", "avg_sun", "min_sun", "max_sun", "hours"]


def from_mcp(payload):
    """Select the most recent 28 complete days from a daily Netts MCP result."""
    if payload["days"] not in (30, 90, 180) or not payload["bucket"].startswith("day"):
        raise ValueError("expected daily points from get_energy_price_history")
    observed = datetime.fromisoformat(payload["observed_at_utc"].replace("Z", "+00:00"))
    if observed.utcoffset() != timedelta(0):
        raise ValueError("expected a UTC observation timestamp")
    # At 23:xx a day can already have 24 buckets while the last is still open.
    today = observed.astimezone(timezone.utc).date()
    points = [p for p in payload["points"]
              if p["hours"] == 24 and date.fromisoformat(p["day_utc"]) < today]
    if not points or max(date.fromisoformat(p["day_utc"]) for p in points) != today - timedelta(days=1):
        raise ValueError("latest complete UTC day missing")
    if len(set(p["day_utc"] for p in points)) != len(points):
        raise ValueError("duplicate UTC day")
    keys = ("day_utc", "avg", "min", "max", "hours")
    return [dict(zip(COLUMNS, [str(p[k]) for k in keys]))
            for p in sorted(points, key=lambda p: p["day_utc"])[-28:]]


def summarize(rows):
    if len(rows) != 28:
        raise ValueError("expected 28 complete UTC days")
    days = {}
    previous = None
    for row in rows:
        if set(row) != set(COLUMNS) or row["hours"] != "24":
            raise ValueError("expected five columns and 24 hours per day")
        day = date.fromisoformat(row["day_utc"])
        if previous and day != previous + timedelta(days=1):
            raise ValueError("days must be consecutive, unique and in date order")
        lo, avg, hi = (Decimal(row[k]) for k in ("min_sun", "avg_sun", "max_sun"))
        if not all(v.is_finite() for v in (lo, avg, hi)) or not 0 < lo <= avg <= hi:
            raise ValueError("expected finite positive rates with min <= avg <= max")
        days[day] = avg
        previous = day
    weekdays = [v for d, v in days.items() if d.weekday() < 5]
    weekends = [v for d, v in days.items() if d.weekday() >= 5]
    return {
        "start": min(days), "end": max(days),
        "weekday": mean(weekdays), "weekend": mean(weekends),
        "average": mean(days.values()),
        "weekend_change_pct": (mean(weekends) / mean(weekdays) - 1) * 100,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV, or a Netts MCP daily result in JSON")
    parser.add_argument("--export", type=Path, help="Save validated rows as a new CSV")
    args = parser.parse_args()
    try:
        with args.input.open(encoding="utf-8", newline="") as f:
            if args.input.suffix.lower() == ".json":
                rows = from_mcp(json.load(f, parse_float=Decimal))
            else:
                reader = csv.DictReader(f)
                if reader.fieldnames != COLUMNS:
                    raise ValueError("unexpected CSV header")
                rows = list(reader)
        result = summarize(rows)
        if args.export:
            with args.export.open("x", encoding="utf-8", newline="") as out:
                writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    except (OSError, ValueError, TypeError, InvalidOperation, KeyError, csv.Error, AttributeError) as error:
        parser.error(str(error))
    print(f"Netts 1h, {result['start']} to {result['end']} UTC (28 complete days)")
    for group in ("weekday", "weekend", "average"):
        rate = result[group]
        print(f"{group:8s} {rate:.4f} SUN/Energy | 65k: {rate * 65000 / 1000000:.4f} TRX"
              f" | 131k: {rate * 131000 / 1000000:.4f} TRX")
    print(f"Weekend change vs weekdays: {result['weekend_change_pct']:+.2f}%")


if __name__ == "__main__":
    main()
