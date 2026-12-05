# Usage

## Python

The base package provides FMP commands under `obb.fmp`:

```python
from openbb import obb

quote = obb.fmp.equity_quote(symbol="AAPL")
prices = obb.fmp.equity_historical(
    symbol="AAPL",
    start_date="2025-01-01",
    end_date="2025-01-31",
)
df = prices.to_dataframe()

valuation = obb.fmp.discounted_cash_flow(symbol="AAPL", method="unlevered")
rsi = obb.fmp.technical_indicator(symbol="AAPL", indicator="rsi", period_length=14)
```

Install the `routers` extra, or individual OpenBB domain packages, to use standard OpenBB commands. Select `fmp` as the provider:

```python
quote = obb.equity.price.quote(symbol="AAPL", provider="fmp")
```

Both commands use the same FMP fetcher. Commands under `obb.fmp` accept FMP as their provider.

Equity and ETF price intervals: `1m`, `5m`, `15m`, `30m`, `1h`, `4h`, `1d`. Crypto, currency, and index intervals: `1m`, `5m`, `1h`, `1d`. Daily equity and ETF adjustments: `splits_only` (default), `splits_and_dividends`, `unadjusted`.

`obb.fmp.calendar_events` returns earnings dates, actual and estimated EPS and revenue, and `last_updated` from FMP's stable earnings calendar. Earnings dates may be estimates.

Fetchers can also be used directly. Inside async code:

```python
import os

from openbb_fmp.models.research import FMPDiscountedCashFlowFetcher

results = await FMPDiscountedCashFlowFetcher.fetch_data(
    {"symbol": "AAPL", "method": "unlevered"},
    {"fmp_api_key": os.environ["FMP_API_KEY"]},
)
```

## REST API and Workspace

Install the `api` extra and start the API:

```bash
openbb-api
```

Request `/api/v1/fmp/equity_quote?symbol=AAPL`. With the corresponding domain package installed, `/api/v1/equity/price/quote?symbol=AAPL&provider=fmp` uses the same fetcher. API documentation is at `/docs`, and Workspace widgets are at `/widgets.json`.

Workspace uses standard domain widgets where their installed routes support FMP. FMP widgets cover the remaining commands, avoiding duplicate widgets for the same data.

Equity search accepts a company name or ticker in `query`. Set `is_symbol=true` to search tickers, `identifier_type` to match a CIK, CUSIP, or ISIN, or `cross_listings=true` to find listings for one ticker. Identifier and cross-listing lookups ignore `is_symbol`. Other installed search providers, including Finance Database (`fd`), retain their standard search inputs.

The Equity Research app has Overview, Financials, Technical, Comparison, Ownership, Calendar, and Estimates tabs with a shared symbol selector. Prices and indicators use native charts. The app uses FMP responses directly, without derived metrics or TradingView.

The API discovers the app at `/api/v1/fmp/apps.json` and includes it in `/apps.json`. The app endpoint resolves widget IDs against the installed routers. Use the app served by the API; the bundled JSON file contains IDs that require this resolution.

FMP widgets use `/api/v1/fmp/options/` lookups for exchange, sector, industry, country, and transcript-period choices. Transcript year choices depend on the symbol; quarter choices depend on the symbol and year. Reference responses are cached for one hour per API key. These lookups are also available as MCP tools.

Ticker selectors search FMP by symbol or company name after two characters and return up to 20 suggestions. Existing selections remain visible while results load. Widgets supporting multiple symbols accept comma-separated tickers; the shared dashboard symbol stays single when linked widgets require one ticker. Searchable controls require Workspace support for remote endpoint searches.

## CLI

Install the `cli` extra:

```bash
openbb fmp.equity_quote --symbol AAPL
```

With the corresponding domain package installed:

```bash
openbb equity.price.quote --symbol AAPL --provider fmp
```

Use `openbb -i` for the interactive CLI. In a uv project, prefix these commands with `uv run`.

## MCP

Install the `mcp` extra and start the server:

```bash
openbb-mcp
```

The default endpoint is `http://127.0.0.1:8001/mcp`. Use `openbb-mcp --transport stdio` for clients that launch a local process. FMP data commands and parameter lookups are exposed as tools. Standard OpenBB commands are available with their domain packages installed; select `fmp` in their provider parameter.
