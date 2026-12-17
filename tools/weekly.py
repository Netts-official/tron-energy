"""Fetch only the public Netts one-hour Energy tariff and refresh a 28-day report."""

import argparse
import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

if __package__:
    from .price_window import COLUMNS, from_mcp, summarize
else:
    from price_window import COLUMNS, from_mcp, summarize

ENDPOINT = "https://doc.netts.io/mcp"
DATA = Path(__file__).resolve().parents[1] / "data"
MAX_BYTES = 256 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("unexpected redirect")


def result(response, request_id):
    """Accept one JSON-RPC result via JSON or a finite server-sent event stream."""
    raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversized response")
    lines = raw.decode("utf-8")
    if response.headers.get_content_type() == "text/event-stream":
        events = lines.replace("\r\n", "\n").split("\n\n")
        frames = ["\n".join(s[5:].lstrip() for s in e.splitlines() if s.startswith("data:"))
                  for e in events]
    else:
        frames = [lines]
    for frame in frames:
        if not frame.strip():
            continue
        message = json.loads(frame, parse_float=Decimal)
        if message.get("jsonrpc") == "2.0" and message.get("id") == request_id:
            if "error" in message or message.get("result", {}).get("isError"):
                raise ValueError("MCP error")
            return message["result"]
    raise ValueError("missing response")


def history():
    opener = build_opener(NoRedirect)
    headers = {"User-Agent": "Netts-price-report/1.0 (+https://github.com/Netts-official/tron-energy)",
               "Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

    def send(method, params, request_id=None):
        data = {"jsonrpc": "2.0", "method": method, "params": params}
        if request_id is not None:
            data["id"] = request_id
        request = Request(ENDPOINT, data=json.dumps(data).encode(), headers=headers)
        with opener.open(request, timeout=25) as response:
            if request_id == 1 and response.headers.get("Mcp-Session-Id"):
                headers["Mcp-Session-Id"] = response.headers["Mcp-Session-Id"]
            if request_id is not None:
                return result(response, request_id)

    init = send("initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {},
        "clientInfo": {"name": "netts-public-price-report", "version": "1.0"},
    }, 1)
    headers["MCP-Protocol-Version"] = init["protocolVersion"]
    send("notifications/initialized", {})
    output = send("tools/call", {"name": "get_energy_price_history", "arguments": {"days": 30}}, 2)
    for block in output.get("content", []):
        if block.get("type") == "text":
            return json.loads(block["text"], parse_float=Decimal)
    raise ValueError("missing public price data")


def report(payload, now):
    observed = datetime.fromisoformat(payload["observed_at_utc"].replace("Z", "+00:00"))
    if not timedelta(0) <= now - observed <= timedelta(hours=2) or observed.date() != now.date():
        raise ValueError("need fresh observations from today in UTC")
    if (payload["days"] != 30 or not payload["unit"].lower().startswith("sun per energy")
            or len(payload["points"]) > 32):
        raise ValueError("unexpected source")
    rows = from_mcp(payload)
    for row in rows:
        for key in COLUMNS[1:4]:
            value = Decimal(row[key])
            if not value.is_finite() or not 0 < value <= 1_000_000 or value.as_tuple().exponent < -2:
                raise ValueError("invalid rate or precision")
            row[key] = format(value, "f")
        row["day_utc"] = datetime.strptime(row["day_utc"], "%Y-%m-%d").date().isoformat()
    stats = summarize(rows)
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    lines = [
        "# TRON Energy rental prices at Netts",
        "",
        f"**{stats['start']} to {stats['end']} UTC** · 28 complete days · one-hour rentals",
        "",
        f"Netts quoted an average of **{stats['average']:.4f} SUN per Energy** over these dates.",
        "This is one provider's published tariff. It excludes Bandwidth, other fees and",
        "any order-specific adjustments. Check [current prices](https://netts.io/pricing.php) before ordering.",
        "",
        "| Period | Days | Mean SUN per Energy | 65,000 Energy in TRX | 131,000 Energy in TRX |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, label, count in (("weekday", "Weekdays", 20), ("weekend", "Weekends", 8),
                              ("average", "All days", 28)):
        rate = stats[key]
        lines.append(f"| {label} | {count} | {rate:.4f} | {rate*65000/1000000:.4f} | "
                     f"{rate*131000/1000000:.4f} |")
    lines.extend([
        "", f"Weekend change relative to weekdays was {stats['weekend_change_pct']:+.2f}%.",
        "Each date has equal weight. Historical averages do not predict a future quote.",
        "", f"Source observation at {observed:%Y-%m-%d %H:%M:%S} UTC from the public",
        "[Netts MCP](https://doc.netts.io/api/mcp) tool `get_energy_price_history` with `days=30`.",
        "", "[Daily CSV](weekly.csv) · [Method](README.md) · [Calculator](../README.md)", "",
    ])
    return stream.getvalue(), "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True,
                        help="Contact Netts MCP and refresh data/weekly.csv and data/weekly.md")
    parser.parse_args()
    phase = "public MCP request"
    try:
        payload = history()
        phase = "price validation"
        table, markdown = report(payload, datetime.now(timezone.utc))
    except Exception as exc:
        # Never log response bodies, exception messages, headers or identifiers.
        kind = f"HTTP {exc.code}" if isinstance(exc, HTTPError) else type(exc).__name__
        raise SystemExit(f"Failed during {phase} ({kind}). No update.") from None
    (DATA / "weekly.csv").write_text(table, encoding="utf-8")
    (DATA / "weekly.md").write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()
