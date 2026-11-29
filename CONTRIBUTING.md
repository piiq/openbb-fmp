# Contributing

Report bugs and request features through [GitHub issues](https://github.com/piiq/openbb-fmp/issues). See [SECURITY.md](SECURITY.md) for vulnerabilities.

## Development

Create a branch from `main`. Use Python 3.13 for development.

```bash
uv sync --locked --all-extras
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
uv build
```

Include tests and documentation for behavior changes. Manage dependencies with `uv add` or `uv lock --upgrade-package <name>` and commit `pyproject.toml` and `uv.lock`.

After editing provider query models in an editable install, rebuild the generated Python client with `uv run python -c "import openbb; openbb.build()"`. OpenBB builds the client automatically on the first import after installation; editing source files does not trigger that rebuild.

Increment the package version when changing provider query models so OpenBB rebuilds existing clients after an upgrade.

Tests replay cassettes with a mock key. Live requests require `--record-http`.

Record live FMP responses:

```bash
uv run pytest -m record_http --record-http
```

Recording reads `FMP_API_KEY` or `credentials.fmp_api_key` in `~/.openbb_platform/user_settings.json`. Successful tests replace their cassettes; failed tests keep the previous recordings. The recorder decompresses bodies and replaces keys in request URLs and response content with `MOCK_API_KEY`. Run `uv run pytest` to check replay.

Error cassettes cover invalid keys, invalid queries, missing endpoints, and subscription access. Recording the subscription case requires a key without the TipRanks add-on. Rate and bandwidth tests use synthetic responses based on FMP documentation. Do not exhaust an account to record limit errors.

## Pull requests

Target `main` and describe the change and checks you ran. CI tests Python 3.12, 3.13, and 3.14. Pull requests are squash merged.

Contributions are licensed under [AGPL-3.0-only](LICENSE). Preserve upstream copyright and attribution.
