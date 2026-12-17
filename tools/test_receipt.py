import argparse
import unittest

if __package__:
    from .receipt import format_amount, split_fees, sun
else:
    from receipt import format_amount, split_fees, sun


class ReceiptTests(unittest.TestCase):
    def test_bandwidth_only(self):
        self.assertEqual(split_fees(345000, 0, 345000), {
            "Total fee": 345000, "Energy": 0,
            "Bandwidth": 345000, "Unattributed": 0,
        })

    def test_residual_is_unattributed(self):
        self.assertEqual(split_fees(1773500, 428500, 345000)["Unattributed"], 1000000)

    def test_unknown_is_distinct_from_zero(self):
        for fields in [(0, 0, None), (None, 10, 20), (50, None, 50)]:
            self.assertIsNone(split_fees(*fields)["Unattributed"])
        self.assertIsNone(split_fees(0)["Energy"])
        self.assertEqual(format_amount(None), "unknown")
        self.assertEqual(format_amount(0), "0 SUN (0.000000 TRX)")
        self.assertEqual(split_fees(0, 0, 0)["Unattributed"], 0)

    def test_inconsistent_components(self):
        for fields in [(50, 20, 31), (50, 51, None), (50, None, 51)]:
            with self.assertRaises(ValueError):
                split_fees(*fields)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            split_fees()
        for value in (-1, 1.5, True, "12", 2**63):
            with self.assertRaises(ValueError):
                split_fees(123, value, 0)
        for text in ("1.5", "-1", "1e6", "1_000", "0" * 20):
            with self.assertRaises(argparse.ArgumentTypeError):
                sun(text)

    def test_exact_conversion(self):
        self.assertEqual(format_amount(sun("1000001")), "1000001 SUN (1.000001 TRX)")
        self.assertEqual(format_amount(2**63 - 1),
                         "9223372036854775807 SUN (9223372036854.775807 TRX)")
