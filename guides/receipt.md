# Why did a TRON USDT transfer cost TRX even with Energy?

[По-русски](receipt.ru.md) · [Netts offline fee checker](../tools/receipt.py)

Energy covers execution of the TRC-20 contract. Bandwidth covers the transaction
bytes. Both can cost TRX. If a receipt shows zero Energy fees and the Bandwidth
fee equals the total, more Energy would have saved **zero TRX** on this transaction.

## Read one confirmed receipt

Use the original transaction ID in your own wallet or trusted node. For a
confirmed TRON transaction, check `/walletsolidity/gettransactioninfobyid`.
A missing record leaves the outcome unresolved. Do not send again on that basis.

| Field in TransactionInfo | Unit | What it tells you |
| --- | --- | --- |
| `fee` | SUN | Total network fee for this transaction, excluding the amount transferred |
| `receipt.energy_fee` | SUN | TRX burned to pay for Energy |
| `receipt.net_fee` | SUN | TRX burned to pay for Bandwidth |
| `receipt.energy_usage_total` | Energy | Execution consumption. Keep it out of the fee sum |
| `receipt.result` | Status | Contract execution outcome, such as `SUCCESS` or `OUT_OF_ENERGY` |

The total already includes both fees. A separate payment to a rental service
belongs to a separate cost calculation. For historical costs use the amounts
recorded in the receipt, even if current network rates differ.

See TRON's [receipt structure](https://developers.tron.network/docs/tron-protocol-transaction),
[field definitions](https://developers.tron.network/reference/get-transaction-info-by-account-address)
and [execution status checks](https://developers.tron.network/docs/errors).

## Reconcile the charge offline

Run with Python 3.10+ from the repository root. All numbers below are synthetic.
Enter only amounts in whole SUN. Keep addresses, transaction IDs, keys, recovery
phrases and full receipts out of commands and issues.

```sh
python3 tools/receipt.py --fee 345000 --energy-fee 0 --net-fee 345000
```

```text
Total fee: 345000 SUN (0.345000 TRX)
Energy: 0 SUN (0.000000 TRX)
Bandwidth: 345000 SUN (0.345000 TRX)
Unattributed: 0 SUN (0.000000 TRX)
```

For a second example, change the inputs.

```sh
python3 tools/receipt.py --fee 1773500 --energy-fee 428500 --net-fee 345000
```

Here, 1,773,500 − 428,500 − 345,000 leaves 1,000,000 SUN (1 TRX).
These three fields cannot establish what caused the remainder. Check the
transaction type and applicable surcharges before assigning it.

If a field is missing, omit the corresponding argument. The tool reports
`unknown` for missing amounts and the remainder. Enter zero only when verified.
If components exceed the total, recheck the units and the transaction ID.

## What to check after OUT_OF_ENERGY

`OUT_OF_ENERGY` means execution exhausted its Energy budget. The amount consumed
by the failed call may be too low to complete a new one.

1. Confirm the original outcome. For `SUCCESS`, verify the expected USDT
   [Transfer event](https://developers.tron.network/docs/track-1-exchange-and-custodial-wallet-integration),
   including the emitting token contract, sender, recipient and amount. If the
   transfer is missing or unexpected, investigate before considering a new call.
2. For confirmed `OUT_OF_ENERGY`, check the sender's available Energy, active
   delegation, spendable TRX and the original `raw_data.fee_limit`. This limit
   caps the caller's Energy budget in SUN, including when Energy is available.
   More delegated Energy alone cannot lift that cap.
3. [Simulate the intended call](https://developers.tron.network/reference/estimateenergy)
   again with the exact sender, contract, recipient and amount. Multiply the
   estimated caller share in Energy by the current `getEnergyFee` in SUN per
   unit to compare with the [fee limit](https://developers.tron.network/docs/set-feelimit).
   For example, 65,000 caller units at an illustrative 100 SUN each require a
   budget of 6,500,000 SUN. Actual TRX burn can be lower because available Energy
   covers some or all of that share. Check Bandwidth separately.

Do not replay the signed transaction or automatically raise a spending cap.
A `REVERT` calls for a separate contract-level investigation. The calculator
only reconciles fees and cannot verify payment or sign a transaction.
