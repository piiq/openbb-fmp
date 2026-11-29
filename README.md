# OpenBB FMP

Financial Modeling Prep provider for OpenBB 5. Requires Python 3.12+ and `openbb-core` 2.x.

## Installation

Install from GitHub into your OpenBB environment with pip:

```bash
python -m pip install 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
```

Or add it to a uv project:

```bash
uv add 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
```

To include the REST API, CLI, and standard OpenBB routers:

```bash
pip install 'openbb-fmp[api,cli,routers] @ git+https://github.com/piiq/openbb-fmp.git'
```

Or with uv:

```bash
uv add 'openbb-fmp[api,cli,routers] @ git+https://github.com/piiq/openbb-fmp.git'
```

Choose extras from the table below. Append `@<commit-or-tag>` to the Git URL to pin a version. Git is required.

OpenBB rebuilds its Python interface on import when installed extensions change. Restart an existing Python session after installing. If `OPENBB_AUTO_BUILD=false`, run `openbb-build` in the environment after installing extensions; in a uv project, use `uv run openbb-build`.

| Extra | Packages |
| --- | --- |
| `api` | `openbb-platform-api` |
| `cli` | `openbb-cli` |
| `mcp` | `openbb-mcp-server` |
| `routers` | Equity, ETF, index, crypto, currency, economy, fixed income, and news routers |

## Credentials

Get an API key from [Financial Modeling Prep](https://site.financialmodelingprep.com/developer/docs):

```bash
export FMP_API_KEY='your-key'
```

You can also set `obb.user.credentials.fmp_api_key` for a Python session or add `fmp_api_key` under `credentials` in `~/.openbb_platform/user_settings.json`. Endpoint access depends on your FMP subscription.

Invalid keys and missing subscription access raise `UnauthorizedError`. Other FMP failures raise `OpenBBError`. Limit errors include `Retry-After` when supplied. Any failed request fails the batch. See [FMP's request and bandwidth limits](https://site.financialmodelingprep.com/insights/platform/what-happens-when-you-hit-your-fmp-api-limit).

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

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and testing instructions. Report vulnerabilities through [private security reporting](SECURITY.md).

## License and attribution

Licensed under [AGPL-3.0-only](LICENSE). The provider originates from [OpenBB's FMP extension](https://github.com/openbq-org/OpenBB/tree/90d427c5a520e134cf2549ea9783e3cfd2a8c9e6/openbb_platform/providers/fmp) at commit `90d427c5a520e134cf2549ea9783e3cfd2a8c9e6`.
