# Installation and credentials

Install from GitHub into your OpenBB environment with pip:

```bash
pip install 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
```

Or add it to a uv project:

```bash
uv add 'openbb-fmp @ git+https://github.com/piiq/openbb-fmp.git'
```

To include the REST API, CLI, MCP server, and standard OpenBB routers:

```bash
pip install 'openbb-fmp[api,cli,mcp,routers] @ git+https://github.com/piiq/openbb-fmp.git'
```

Or with uv:

```bash
uv add 'openbb-fmp[api,cli,mcp,routers] @ git+https://github.com/piiq/openbb-fmp.git'
```

For uv without a project, use `uv pip install` in place of `pip install`. Choose the extras you need from the table below. Append `@<commit-or-tag>` to the Git URL to pin a version. Git is required.

The base package provides `obb.fmp` commands and fetchers. The `api`, `cli`, and `mcp` extras expose those commands through their respective interfaces. The `routers` extra adds standard OpenBB domain commands such as `obb.equity.price.quote`; it is optional for FMP commands, widgets, and the bundled app.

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
