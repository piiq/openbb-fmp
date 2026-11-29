# Contributing

Report bugs and request features through [GitHub issues](https://github.com/piiq/openbb-fmp/issues). See [SECURITY.md](SECURITY.md) for vulnerabilities.

## Development

Fork the repository and create a branch from `main`. The development interpreter is Python 3.13.

```bash
uv sync --locked --all-extras
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
uv build
```

Include tests and documentation for behavior changes. Use `uv add` or `uv lock --upgrade-package <name>` for dependency changes and commit the resulting `pyproject.toml` and `uv.lock` changes.

Tests replay recorded responses with a mock key and do not make live HTTP requests. Keep tests deterministic and remove credentials from recordings.

To refresh the HTTP recordings with live FMP requests:

```bash
uv run pytest -m record_http --record-http
```

Recording uses `FMP_API_KEY` or `credentials.fmp_api_key` in `~/.openbb_platform/user_settings.json`. Successful tests replace their cassettes; failed tests retain the previous recordings. The recorder decompresses response bodies before replacing the API key in request URLs and echoed response content with `MOCK_API_KEY`. Run `uv run pytest` afterwards to verify replay without live requests.

Error recordings cover invalid credentials, invalid queries, missing endpoints, and subscription access. The subscription case uses a TipRanks endpoint and requires a key without that add-on. Rate and bandwidth limits use synthetic responses based on FMP's documented failure modes; recording must not exhaust an account's allowance.

## Pull requests

Target `main` and describe the change and checks you ran. CI tests Python 3.12, 3.13, and 3.14. Pull requests are squash merged.

Contributions are licensed under [AGPL-3.0-only](LICENSE). Preserve upstream copyright and attribution.
