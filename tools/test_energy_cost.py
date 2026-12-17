import json
from pathlib import Path
import subprocess
import sys
import unittest

if __package__:
    from .energy_cost import compare, trx
else:
    from energy_cost import compare, trx


class EnergyCostTests(unittest.TestCase):
    def test_full_package_is_charged_even_if_some_energy_goes_unused(self):
        result = compare(64_285, 0, 65_000, 30, 100)
        self.assertEqual(result["without_rental_sun"], 6_428_500)
        self.assertEqual(result["with_rental_sun"], 1_950_000)
        self.assertEqual(result["savings_sun"], 4_478_500)

    def test_package_and_wallet_cover_only_part_of_transfer(self):
        result = compare(130_285, 10_000, 65_000, 30, 100)
        self.assertEqual(result["deficit_energy"], 120_285)
        self.assertEqual(result["remaining_deficit_energy"], 55_285)
        self.assertEqual(result["residual_burn_sun"], 5_528_500)
        self.assertEqual(result["with_rental_sun"], 7_478_500)

    def test_sufficient_wallet_energy_makes_rental_an_extra_cost(self):
        result = compare(64_285, 70_000, 65_000, 30, 100)
        self.assertEqual(result["without_rental_sun"], 0)
        self.assertEqual(result["residual_burn_sun"], 0)
        self.assertEqual(result["savings_sun"], -1_950_000)

    def test_break_even_on_exact_shortfall(self):
        result = compare(65_000, 5_000, 60_000, 100, 100)
        self.assertEqual(result["savings_sun"], 0)

    def test_invalid_inputs(self):
        for index, value in [(0, 0), (1, -1), (2, 0), (3, 0), (4, -1), (3, 2.5), (1, True)]:
            args = [65_000, 0, 65_000, 30, 100]
            args[index] = value
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                compare(*args)

    def test_integer_precision(self):
        self.assertEqual(trx(10**18 + 1), "1000000000000.000001 TRX")
        self.assertEqual(trx(-1), "-0.000001 TRX")

    def test_json_cli(self):
        output = subprocess.check_output([
            sys.executable, str(Path(__file__).with_name("energy_cost.py")),
            "--needed", "64285", "--available", "0", "--package", "65000",
            "--rate-sun", "30", "--burn-sun", "100", "--json",
        ], text=True)
        result = json.loads(output)
        self.assertEqual(result["inputs"]["needed"], 64_285)
        self.assertEqual(result["savings_sun"], 4_478_500)
        self.assertIn("Bandwidth", result["scope"])


if __name__ == "__main__":
    unittest.main()
