# OpenBB FMP

Financial Modeling Prep provider for OpenBB 5, maintained as a standalone extension. Python 3.12 or newer is required.

The package keeps the `openbb-fmp` distribution name, `openbb_fmp` import, `fmp` provider, and `FMP_API_KEY` credential. Version 2 targets `openbb-core>=2.0.1,<3` and works with `openbb-platform-api` and `openbb-cli` 2.x.

## Install from GitHub

In a uv project:

```bash
uv add 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
uv run openbb-build
```

For the REST API, CLI, and standard OpenBB command namespaces:

```bash
uv add 'openbb-fmp[api,cli,routers] @ git+https://github.com/piiq/openbb-fmp.git'
uv run openbb-build
```

In an existing virtual environment:

```bash
uv pip install 'openbb-fmp[api,cli,routers] @ git+https://github.com/piiq/openbb-fmp.git'
openbb-build
```

Append `@<commit-or-tag>` to the Git URL to pin an installation. Install this extension into the same environment as OpenBB. The `openbb` 5.x bundle can coexist with it; installing the bundle is optional.

| Extra | Installs |
| --- | --- |
| `api` | `openbb-platform-api` and the `openbb-api` launcher |
| `cli` | `openbb-cli` and the `openbb` command |
| `routers` | Equity, ETF, index, crypto, currency, economy, fixed income, and news routers |

## Credentials

Get an API key from [Financial Modeling Prep](https://site.financialmodelingprep.com/developer/docs). Endpoint access depends on your FMP subscription.

```bash
export FMP_API_KEY='your-key'
```

Alternatively, set `obb.user.credentials.fmp_api_key` for the Python session or add `fmp_api_key` under `credentials` in `~/.openbb_platform/user_settings.json`.

## Python

All 69 restored model registrations are available under `obb.fmp` without the `routers` extra. Command names are the snake case model names, including `equity_quote`, `equity_historical`, `balance_sheet`, `etf_holdings`, and `yield_curve`.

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

The original provider registrations also work with standard routers when those packages are installed:

```python
quote = obb.equity.price.quote(symbol="AAPL", provider="fmp")
prices = obb.equity.price.historical(symbol="AAPL", provider="fmp")
```

## API and CLI

With the corresponding extras installed:

```bash
uv run openbb-api
```

The API exposes `/api/v1/fmp/equity_quote?symbol=AAPL` and the other FMP commands. Interactive documentation is at `/docs`; OpenBB Workspace metadata is at `/widgets.json`.

```bash
uv run openbb fmp.equity_quote --symbol AAPL
```

Use `uv run openbb -i` to start the interactive CLI.

## Development

```bash
git clone https://github.com/piiq/openbb-fmp.git
cd openbb-fmp
uv sync --locked --extra api --extra cli --extra routers
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
uv build
```

The development interpreter is Python 3.13. CI covers Python 3.12, 3.13, and 3.14. Runtime dependencies are separate from API, CLI, and router extras. The committed `uv.lock` pins the development environment; run `uv lock --upgrade` to update it.

Tests replay the upstream HTTP recordings with recording disabled and a mock API key. They also exercise installed entry points, every standalone command registration, the generated Python client, and the REST API. They do not require a personal API key or make live FMP requests. The inherited `calendar_events` endpoint emits a deprecation warning and recommends the earnings calendar.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development and pull request workflow. Report vulnerabilities through [private security reporting](SECURITY.md).

Dependabot checks uv dependencies and GitHub Actions weekly and opens security update pull requests. CodeQL scans Python and workflow files on pushes, pull requests, and a weekly schedule. Dependency review checks dependency changes in pull requests.

## Origin and license

Extracted from `openbb_platform/providers/fmp` in the OpenBB repository at commit [`90d427c5a520e134cf2549ea9783e3cfd2a8c9e6`](https://github.com/openbq-org/OpenBB/tree/90d427c5a520e134cf2549ea9783e3cfd2a8c9e6/openbb_platform/providers/fmp), immediately before removal in [`59c7c7eff4491c3430a318ef56dd3b76093c375f`](https://github.com/openbq-org/OpenBB/commit/59c7c7eff4491c3430a318ef56dd3b76093c375f). The extracted package version was 1.6.1.

This continuation adds OpenBB 5 packaging, a standalone command namespace, explicit runtime dependencies, current Python tooling, and compatibility fixes for types and date handling. The upstream provider models and recorded tests are retained.

The extracted code remains [AGPL-3.0-only](LICENSE). Distribution through GitHub does not require PyPI ownership. Publishing under `openbb-fmp` on PyPI requires ownership of that project; this repository has no PyPI publishing workflow.
