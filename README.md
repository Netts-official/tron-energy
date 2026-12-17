# TRON Energy for USDT transfers

[Русская версия](README.ru.md) · [Energy calculator](https://netts.io/tools/converter/) · [MCP guide](guides/mcp.md) · [Price data](data/README.md)

How much Energy does a TRC-20 USDT transfer need, and when is renting it worthwhile?
Use these examples to compare a network burn with a one-hour rental, verify the numbers
and estimate the resources for a pair of public TRON addresses.

[Netts](https://netts.io/) provides TRON infrastructure and sells Energy rentals.
This toolkit includes cases where renting costs more. Its examples never sign a transfer or place an order.

## 65,000 or 131,000 Energy?

For a standard USDT transfer, check the **recipient's current USDT balance**.
A recipient who previously received USDT but has spent it all belongs in the zero-balance case.
Whether the TRON account is activated is a separate question.

| Recipient at estimation time | Estimated Energy | Illustrative package | Burn without Energy at 100 SUN/unit | Rent at 30 SUN/unit |
| --- | ---: | ---: | ---: | ---: |
| Positive USDT balance | 64,285 | 65,000 | 6.4285 TRX | 1.95 TRX |
| Zero USDT balance | 130,285 | 131,000 | 13.0285 TRX | 3.93 TRX |

Consumption estimates and the network rate come from Netts `get_network_parameters`, 2026-12-17 22:09 UTC.
The rental rate is an example. Contract state and network parameters can change.
The table assumes no available Energy, full package delivery and sufficient fee limits.
It excludes Bandwidth, activation and other fees. Check the
[TRON resource model](https://developers.tron.network/docs/resource-model),
[Energy estimation guide](https://doc.netts.io/tron/how-to-find-out-how-much-energy-is-needed-for-a-transaction)
and [current quotes](https://netts.io/pricing.php) before using a number.

## Compare costs offline

Run from the repository root with Python 3.10 or later. No dependencies or accounts are required.

```sh
python3 tools/energy_cost.py --needed 64285 --available 0 --package 65000 --rate-sun 30 --burn-sun 100
```

This example saves 4.4785 TRX on Energy. Change `--available` to `60000` and the same
rental costs **1.5215 TRX more** than paying only for the missing 4,285 units.
Add `--json` for integer SUN fields. A negative `savings_sun` means the rental costs more.
See the [calculation and limits](guides/costs.md).

## Estimate USDT transfer resources with Node.js

[The Node.js 20+ example](examples/usdt-estimate.mjs) shows estimated Energy and Bandwidth
alongside the suggested buffers. The default run uses sample numbers, with no network access.

```sh
node examples/usdt-estimate.mjs
```

For an optional live estimate, set `TRON_SENDER` and `TRON_RECEIVER` to two distinct
public TRON addresses and run `node examples/usdt-estimate.mjs --live`. This sends
the pair to Netts in a URL that may be logged. Only use addresses you may disclose.
Never supply keys or recovery phrases. The [public API](https://doc.netts.io/api/v2/endpoints/usdt-public)
has shared limits. Respect HTTP 429 and Retry-After.

## Check a quote with an AI assistant

Connect an MCP client to `https://doc.netts.io/mcp/core` using Streamable HTTP.
For a comparison that needs no wallet address, follow the [read-only walkthrough](guides/mcp.md).
It covers prices, observation times, package sizes and incomplete data.

## Reproduce a four-week price comparison

For 19 November through 16 December 2026 UTC, Netts' average one-hour quote was
15.20% lower on weekends than on weekdays. This comparison covers one provider and one period.
[Download the daily observations](data/netts-1h-2026-12-16.csv) or read the [method](data/README.md).

```sh
python3 tools/price_window.py data/netts-1h-2026-12-16.csv
```

## Verify the examples

```sh
python3 -B -m unittest discover -s tools -v
node --test examples/usdt-estimate.test.mjs
```

The tests run offline. If reporting a discrepancy, include the UTC time, units and
a synthetic example. Remove addresses, keys, transaction IDs and customer data.
