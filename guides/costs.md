# TRON Energy cost per USDT transfer

For a standard TRC-20 transfer the sender pays for contract execution in Energy.
Any Energy shortfall on the caller's side can consume TRX, subject to the available
balance and execution limit. Bandwidth is a separate byte-based resource.

## Inputs and formula

Use the estimated Energy payable by the caller, accounting for any applicable
contract-side sharing. Subtract spendable Energy already in the wallet, including
existing delegations. Do not include the pending package twice.

```text
deficit = max(needed - available, 0)
burn_only_sun = deficit * burn_sun
residual_sun = max(deficit - package, 0) * burn_sun
rental_total_sun = package * rate_sun + residual_sun
savings_sun = burn_only_sun - rental_total_sun
```

One TRX equals 1,000,000 SUN. Supply integer SUN **per unit** for the full rental
term and the current burn rate. Use the actual final quote for bundles with extra fees.
The [offline calculator](../tools/energy_cost.py) assumes delivery of the full package
and values unused units at zero. If you reuse Energy for several calls, model the whole
batch before comparing a package with one transfer.

## What if the package is too small?

```sh
python3 tools/energy_cost.py --needed 130285 --available 10000 --package 65000 --rate-sun 30 --burn-sun 100 --json
```

Here 120,285 units are missing initially. A 65,000-unit package leaves 55,285 uncovered.
The package costs 1.95 TRX and the possible remaining burn is 5.5285 TRX.
With no TRX to burn the call may fail. An estimate does not guarantee execution.

## What else can cost TRX?

- For a normal USDT transfer, check whether staked and delegated Bandwidth together
  cover all bytes. If they do not, the eligible free allowance must independently
  cover all bytes. Otherwise the network can charge for the entire transaction size.
- Check activation, memo and multi-signature charges where relevant. Account activation
  and current token balance answer different questions.
- A custodian may set its own withdrawal fee. Its end-user fee can differ from the network cost.

## Before retrying a transfer

[Reconcile the receipt](receipt.md) using the network fee and its component amounts.
Check the original transaction ID and execution result. A pending or unknown status
is not evidence of failure. If successful, verify the transfer event before considering
a second payment. For a confirmed OUT_OF_ENERGY, check resource availability and
the execution limit before making a new estimate. Failed calls can still consume resources.

[TRON charging rules](https://developers.tron.network/docs/paying-for-resources) ·
[Contract errors](https://developers.tron.network/docs/smart-contract-errors) ·
[Netts rental terms](https://netts.io/products/energy.php) · [Back to the guide](../README.md)
