import csv
from datetime import datetime, timedelta, timezone
from email.message import Message
import io
import json
import unittest
from unittest.mock import patch

if __package__:
    from . import weekly
else:
    import weekly


class Response(io.BytesIO):
    def __init__(self, data, kind="application/json"):
        super().__init__(data)
        self.headers = Message()
        self.headers["Content-Type"] = kind


class WeeklyTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 17, 23, 30, tzinfo=timezone.utc)
        self.past = (weekly.DATA / "netts-1h-2026-12-16.csv").read_text()
        self.data = {
            "days": 30, "bucket": "day (UTC)", "unit": "sun per Energy unit",
            "observed_at_utc": "2026-12-17T23:25:00Z",
            "points": [{"day_utc": row["day_utc"], "hours": 24, "avg": float(row["avg_sun"]),
                        "min": int(row["min_sun"]), "max": int(row["max_sun"])}
                       for row in csv.DictReader(io.StringIO(self.past))],
        }

    def test_only_known_fields_and_no_open_day(self):
        self.data["ignored"] = "discard this"
        self.data["points"].append(dict(day_utc="2026-12-17", hours=24))
        table, report = weekly.report(self.data, self.now)
        self.assertEqual(table, self.past)
        self.assertNotIn("discard this", report)
        self.assertIn("-15.20%", report)

    def test_missing_hours_and_repeated_dates(self):
        for position in (0, 4, 27):
            with self.subTest(position=position):
                row = self.data["points"][position]
                row["hours"] = 23
                with self.assertRaises(ValueError):
                    weekly.report(self.data, self.now)
                row["hours"] = 24
        self.data["points"].append(self.data["points"][0])
        with self.assertRaises(ValueError):
            weekly.report(self.data, self.now)

    def test_stale_future_and_wrong_units(self):
        for delta in (-1, 1, 3):
            with self.assertRaises(ValueError):
                weekly.report(self.data, self.now + timedelta(hours=delta))
        self.data["unit"] = "TRX"
        with self.assertRaises(ValueError):
            weekly.report(self.data, self.now)

    def test_invalid_quote(self):
        for v in ("NaN", "Infinity", -2, "1e+400", "=1+1", "2.0001"):
            self.data["points"][0]["avg"] = v
            with self.assertRaises(ArithmeticError if v == "=1+1" else ValueError):
                weekly.report(self.data, self.now)

    def test_mcp_transport(self):
        def encode(i, response):
            return json.dumps({"jsonrpc": "2.0", "id": i, "result": response}).encode()
        init = Response(encode(1, {"protocolVersion": "2025-06-18"}))
        init.headers["Mcp-Session-Id"] = "test"
        body = encode(2, {"content": [{"type": "text", "text": json.dumps(self.data)}]})
        event = Response(b"event: message\r\ndata: " + body + b"\r\n\r\n", "text/event-stream")
        with patch.object(weekly, "build_opener") as mock:
            send = mock.return_value.open
            send.side_effect = [init, Response(b""), event]
            data = weekly.history()
            self.assertEqual(weekly.report(data, self.now)[0], self.past)
            reqs = [call.args[0] for call in send.call_args_list]
            self.assertEqual([r.full_url for r in reqs], [weekly.ENDPOINT]*3)
            self.assertEqual(json.loads(reqs[-1].data)["params"],
                             {"name": "get_energy_price_history", "arguments": {"days": 30}})

    def test_mcp_error(self):
        for raw in (b'{"jsonrpc":"2.0","id":2,"error":{}}', b'{}', b' '*(weekly.MAX_BYTES+1)):
            with self.assertRaises(ValueError):
                weekly.result(Response(raw), 2)
