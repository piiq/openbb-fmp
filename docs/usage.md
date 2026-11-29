# Usage

## Python

The `obb.fmp` namespace is available without additional routers:

```python
from openbb import obb

quote = obb.fmp.equity_quote(symbol="AAPL")
prices = obb.fmp.equity_historical(
    symbol="AAPL",
    start_date="2026-01-01",
    end_date="2026-01-31",
)
df = prices.to_dataframe()
```

Equity and ETF price intervals: `1m`, `5m`, `15m`, `30m`, `1h`, `4h`, `1d`. Crypto, currency, and index intervals: `1m`, `5m`, `1h`, `1d`. Daily equity and ETF adjustments: `splits_only` (default), `splits_and_dividends`, `unadjusted`.

`calendar_events` returns earnings dates, actual and estimated EPS and revenue, and `last_updated` from FMP's stable earnings calendar. Earnings dates may be estimates.

With the standard routers installed, select `fmp` as the provider:

```python
quote = obb.equity.price.quote(symbol="AAPL", provider="fmp")
prices = obb.equity.price.historical(symbol="AAPL", provider="fmp")
```

## API and CLI

Install the `api` extra and start the API:

```bash
openbb-api
```

For example, request `/api/v1/fmp/equity_quote?symbol=AAPL`. API documentation is at `/docs`, and OpenBB Workspace widgets are at `/widgets.json`. The API also discovers the bundled Equity Research dashboard at `/api/v1/fmp/apps.json` and includes it in `/apps.json`.

With the `cli` extra:

```bash
openbb fmp.equity_quote --symbol AAPL
```

Use `openbb -i` for the interactive CLI. In a uv project, prefix these commands with `uv run`.

## MCP

Install the `mcp` extra to expose FMP commands through OpenBB's MCP server:

```bash
openbb-mcp
```

The default endpoint is `http://127.0.0.1:8001/mcp`. Use `openbb-mcp --transport stdio` for clients that launch a local process.
