# Use TRON data with a read-only MCP client

Use Netts' hosted server over Streamable HTTP. No API key, wallet connection or
local server process is needed. Only use an MCP client you trust.

| Endpoint | Use it for |
| --- | --- |
| `https://doc.netts.io/mcp/core` | Price quotes, transfer estimates and account resources |
| `https://doc.netts.io/mcp/knowledge` | Documentation, API definitions and protocol source |
| `https://doc.netts.io/mcp` | Full catalogue, including blockchain data |
| `https://doc.netts.io/mcp/compact` | Full catalogue with shorter tool descriptions |

## Connect

Use the **core** URL in your client's remote MCP settings. For Claude Code you can
register it from the terminal.

```sh
claude mcp add --transport http netts-energy https://doc.netts.io/mcp/core
```

For clients that accept an `mcpServers` object with HTTP transport, merge this
entry into your existing configuration. Keep any other configured servers.

```json
{
  "mcpServers": {
    "netts-energy": {
      "type": "http",
      "url": "https://doc.netts.io/mcp/core"
    }
  }
}
```

Check that the client lists `get_network_parameters` and `get_prices`.
The knowledge-only endpoint cannot answer live pricing questions.

## Try an address-free comparison

> Use get_network_parameters and get_prices. Assume no available Energy. Compare
> a TRON USDT transfer to a recipient who holds USDT with one whose token balance
> is zero. Show the estimated consumption, one-hour package price and burn cost.
> Include timestamps in UTC. Flag any missing or stale values. Exclude Bandwidth
> and activation explicitly. Do not place an order.

| Check | Field or operation |
| --- | --- |
| Network data time and price | `as_of`, `fees_sun.energy_unit_burn` |
| Consumption estimate | `usdt_transfer.energy_to_address_with_usdt` or `usdt_transfer.energy_to_address_without_usdt` |
| Netts quote | `energy_1h.received_at`, `energy_1h.state`, `energy_1h.current.rate_sun` |
| Illustrative packages at the quoted rate | `energy_1h.current.cost_trx_65000` and `energy_1h.current.cost_trx_131000` |

Recompute the totals using the [cost formula](costs.md). If the quote is missing
or stale, disclose that and check the [price page](https://netts.io/pricing.php).
For historical analysis see the [daily data walkthrough](../data/README.md).

Use `analyze_usdt_transfer` only if both public addresses may be shared with the
service and client. Never put secrets in a prompt. These instructions do not
configure the separate feedback service, which can send messages to people.

[Netts MCP reference](https://doc.netts.io/api/mcp) · [Back to the guide](../README.md)
