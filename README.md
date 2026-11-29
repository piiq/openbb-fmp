# OpenBB FMP

Financial Modeling Prep data for OpenBB 5: prices, financial statements, company data, news, ETFs, and economic calendars. Requires Python 3.12+ and an [FMP API key](https://site.financialmodelingprep.com/developer/docs). Data access depends on your FMP subscription.

## Install

Install into your OpenBB environment:

```bash
pip install 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
```

With the REST API, CLI, and standard OpenBB routers:

```bash
pip install 'openbb-fmp[api,cli,routers] @ git+https://github.com/piiq/openbb-fmp.git'
```

For a uv project, replace `pip install` with `uv add`. The `mcp` extra adds the MCP server. See [installation and credentials](docs/installation.md) for all extras, version pinning, and build settings.

## Use

Set your key:

```bash
export FMP_API_KEY='your-key'
```

Fetch a quote:

```python
from openbb import obb

quote = obb.fmp.equity_quote(symbol="AAPL")
print(quote.to_dataframe())
```

With standard routers installed, use `obb.equity.price.quote(symbol="AAPL", provider="fmp")`. Workspace shows one FMP widget per model and includes an Equity Research dashboard.

## Documentation

- [Python, API, CLI, Workspace, and MCP usage](docs/usage.md)
- [Error messages and recovery](docs/errors.md)
- [FMP API documentation](https://site.financialmodelingprep.com/developer/docs)
- [Contributing](CONTRIBUTING.md) and [security reporting](SECURITY.md)

## License

[AGPL-3.0-only](LICENSE). Derived from [OpenBB's FMP provider](https://github.com/openbq-org/OpenBB/tree/90d427c5a520e134cf2549ea9783e3cfd2a8c9e6/openbb_platform/providers/fmp).
