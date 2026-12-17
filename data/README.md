# Netts one-hour Energy rental rates, 19 Nov – 16 Dec 2026

[Daily CSV](netts-1h-2026-12-16.csv) · [Analysis code](../tools/price_window.py) · [Source](https://netts.io/market/)

For these 28 complete UTC days, a one-hour Netts Energy rental had an average
published rate of 25.492 SUN per unit on weekdays and 21.61625 on weekends.
That is a **15.20% lower rate** on weekends in this sample.

| Days (UTC) | Days counted | Mean SUN per unit | 65,000 units in TRX | 131,000 units in TRX |
| --- | ---: | ---: | ---: | ---: |
| Monday to Friday | 20 | 25.492 | 1.6570 | 3.3395 |
| Saturday and Sunday | 8 | 21.61625 | 1.4051 | 2.8317 |
| All | 28 | 24.38464 | 1.5850 | 3.1944 |

## Rolling four-week report

The [rolling report](weekly.md) and [CSV](weekly.csv) are separate from the dated
study above. On Mondays at 06:23 UTC the [workflow](../.github/workflows/weekly.yml)
requests 30 days of public quotes from [Netts MCP](https://doc.netts.io/api/mcp).
It also runs on a change to the fetcher or schedule, and can be triggered manually.
The observation must be from the same UTC date and at most two hours old. The current
UTC day is excluded even at 23:59. The preceding 28 days must each contain 24
hourly buckets with valid rates. If validation fails, the previous report remains
in place. Always read its date range. Rates do not represent the whole market.

To check the latest committed CSV offline, run `python3 tools/price_window.py data/weekly.csv`.
To replace both local rolling files, run `python3 tools/weekly.py --live` from the root
of a working copy. This sends only a public history request and protocol metadata.

## Scope and provenance

Netts publishes this tariff and sells rentals. This is one provider's public
one-hour rate. It does not measure market-wide rates, customer payments, fill
rates, fees outside Energy, large-order adjustments or future prices.

On 17 December 2026, Netts MCP returned a 30-day daily series with
`observed_at_utc = 2026-12-17T22:06:00Z`. The [source methodology](https://netts.io/market/)
samples quotes every five minutes and aggregates by hour. We used the latest
28 consecutive complete UTC days, excluding partial days and the earliest extra
complete day. The CSV contains the resulting daily aggregates, without raw hourly data.

- `day_utc` is the UTC calendar date. `hours` counts hourly buckets.
- `avg_sun`, `min_sun` and `max_sun` summarize hourly averages in SUN per Energy.
- Each day has equal weight. Weekend change is 100 × (weekend mean / weekday mean − 1).
- Package cost is the unrounded group mean × units / 1,000,000. Source daily averages
  are already rounded. Package amounts are examples at these rates.

## Reproduce or refresh

From the repository root run the following command to reproduce the result offline.

```sh
python3 tools/price_window.py data/netts-1h-2026-12-16.csv
```

To study a different period, use [Netts MCP](../guides/mcp.md) to call
`get_energy_price_history` with `{"days":30}`. Save the tool's JSON result object
containing `observed_at_utc`, `days`, `bucket` and `points` as `history.json`, outside the repository.
Do not save chat logs, credentials or the surrounding JSON-RPC envelope.

```sh
python3 tools/price_window.py ../history.json --export ../new-window.csv
```

The script rejects missing or duplicated days and refuses to overwrite a file.
Keep the original CSV and the timestamp of the new observation with each new study.
The dated snapshot above remains reproducible even as the live window moves.

[Back to the guide](../README.md)
