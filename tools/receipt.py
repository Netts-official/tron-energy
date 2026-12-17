"""Reconcile three fee fields from one TRON smart contract receipt, offline."""

import argparse
import re


def split_fees(fee=None, energy_fee=None, net_fee=None):
    """Accept integer SUN. A missing field stays unknown, even for zero totals."""
    amounts = (fee, energy_fee, net_fee)
    if all(value is None for value in amounts):
        raise ValueError("supply at least one fee field in SUN")
    for value in amounts:
        if value is not None and (type(value) is not int or not 0 <= value < 2**63):
            raise ValueError("use nonnegative int64 values in SUN")
    accounted = sum(v for v in (energy_fee, net_fee) if v is not None)
    if fee is not None and accounted > fee:
        raise ValueError("components exceed total fee, check the receipt and units")
    return {
        "Total fee": fee,
        "Energy": energy_fee,
        "Bandwidth": net_fee,
        "Unattributed": fee - accounted if None not in amounts else None,
    }


def format_amount(value):
    if value is None:
        return "unknown"
    whole, fraction = divmod(value, 1_000_000)
    return f"{value} SUN ({whole}.{fraction:06d} TRX)"


def sun(text):
    if not re.fullmatch(r"[0-9]{1,19}", text):
        raise argparse.ArgumentTypeError("enter whole SUN using decimal digits")
    return int(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--fee", type=sun, help="TransactionInfo.fee in SUN")
    parser.add_argument("--energy-fee", type=sun, help="receipt.energy_fee in SUN")
    parser.add_argument("--net-fee", type=sun, help="receipt.net_fee in SUN")
    try:
        amounts = split_fees(**vars(parser.parse_args()))
    except ValueError as error:
        parser.error(str(error))
    for label, amount in amounts.items():
        print(f"{label}: {format_amount(amount)}")


if __name__ == "__main__":
    main()
