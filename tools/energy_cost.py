"""Compare Energy costs for one TRON contract call using a supplied quote."""

import argparse
import json

SCOPE = (
    "Energy only. Excludes Bandwidth, account activation and other fees. "
    "Assumes the package is available before the call and charges its full price."
)


def compare(
    needed: int, available: int, package: int, rate_sun: int, burn_sun: int
) -> dict[str, int]:
    """Return the two costs and their difference in integer SUN."""
    for name, value in (
        ("needed", needed),
        ("available", available),
        ("package", package),
        ("rate-sun", rate_sun),
        ("burn-sun", burn_sun),
    ):
        minimum = 0 if name == "available" else 1
        if type(value) is not int or value < minimum:
            raise ValueError(f"--{name} must be an integer >= {minimum}")

    deficit = max(needed - available, 0)
    remaining = max(deficit - package, 0)
    without_rental = deficit * burn_sun
    package_cost = package * rate_sun
    residual_burn = remaining * burn_sun
    with_rental = package_cost + residual_burn
    return {
        "deficit_energy": deficit,
        "remaining_deficit_energy": remaining,
        "without_rental_sun": without_rental,
        "package_cost_sun": package_cost,
        "residual_burn_sun": residual_burn,
        "with_rental_sun": with_rental,
        "savings_sun": without_rental - with_rental,
    }


def trx(sun: int) -> str:
    whole, fraction = divmod(abs(sun), 1_000_000)
    sign = "-" if sun < 0 else ""
    return f"{sign}{whole}.{fraction:06d} TRX"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare burning TRX with renting a TRON Energy package. "
        "All inputs are integers. No network requests or live prices.",
        epilog=SCOPE,
    )
    parser.add_argument(
        "--needed", type=int, required=True,
        help="Estimated Energy charged to the caller",
    )
    parser.add_argument(
        "--available", type=int, required=True,
        help="Spendable Energy before rental, including existing delegations (can be 0)",
    )
    parser.add_argument(
        "--package", type=int, required=True,
        help="Energy units in the entire rental package",
    )
    parser.add_argument(
        "--rate-sun", type=int, required=True,
        help="Rental quote in SUN per Energy for the full term",
    )
    parser.add_argument(
        "--burn-sun", type=int, required=True,
        help="Network burn price in SUN per missing Energy unit",
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Print inputs and results as JSON. Negative savings mean renting costs more.",
    )
    args = parser.parse_args()
    inputs = {k: v for k, v in vars(args).items() if k != "json"}
    try:
        result = compare(**inputs)
    except ValueError as error:
        parser.error(str(error))

    if args.json:
        print(json.dumps({"inputs": inputs, **result, "scope": SCOPE}, indent=2))
        return

    print("Without rental:  ", trx(result["without_rental_sun"]))
    print("Rental package:  ", trx(result["package_cost_sun"]))
    print("Remaining burn:  ", trx(result["residual_burn_sun"]))
    print("With rental:     ", trx(result["with_rental_sun"]))
    savings = result["savings_sun"]
    print("Savings:         " if savings >= 0 else "Extra cost:      ", trx(abs(savings)))
    print(SCOPE)


if __name__ == "__main__":
    main()
