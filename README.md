# OpenBB FMP

Financial Modeling Prep provider for OpenBB 5. Requires Python 3.12+ and `openbb-core` 2.x.

## Installation

Install from GitHub into your OpenBB environment:

```bash
uv add 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
uv run openbb-build
```

For the REST API, CLI, and standard OpenBB routers:

```bash
uv add 'openbb-fmp[api,cli,routers] @ git+https://github.com/piiq/openbb-fmp.git'
uv run openbb-build
```

For an existing virtual environment, use `uv pip install` in place of `uv add`, then run `openbb-build` directly. Append `@<commit-or-tag>` to the Git URL to pin a version.

| Extra | Packages |
| --- | --- |
| `api` | `openbb-platform-api` |
| `cli` | `openbb-cli` |
| `routers` | Equity, ETF, index, crypto, currency, economy, fixed income, and news routers |

## Credentials

Get an API key from [Financial Modeling Prep](https://site.financialmodelingprep.com/developer/docs):

```bash
export FMP_API_KEY='your-key'
```

You can also set `obb.user.credentials.fmp_api_key` for a Python session or add `fmp_api_key` under `credentials` in `~/.openbb_platform/user_settings.json`. Endpoint access depends on your FMP subscription.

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

With the standard routers installed, select `fmp` as the provider:

```python
quote = obb.equity.price.quote(symbol="AAPL", provider="fmp")
prices = obb.equity.price.historical(symbol="AAPL", provider="fmp")
```

## API and CLI

Install the `api` extra and start the API:

```bash
uv run openbb-api
```

For example, request `/api/v1/fmp/equity_quote?symbol=AAPL`. API documentation is at `/docs`, and OpenBB Workspace metadata is at `/widgets.json`.

With the `cli` extra:

```bash
uv run openbb fmp.equity_quote --symbol AAPL
```

Use `uv run openbb -i` for the interactive CLI.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and testing instructions. Report vulnerabilities through [private security reporting](SECURITY.md).

## License and attribution

Licensed under [AGPL-3.0-only](LICENSE). The provider originates from [OpenBB's FMP extension](https://github.com/openbq-org/OpenBB/tree/90d427c5a520e134cf2549ea9783e3cfd2a8c9e6/openbb_platform/providers/fmp) at commit `90d427c5a520e134cf2549ea9783e3cfd2a8c9e6`.
