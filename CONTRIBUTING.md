# Contributing

Report bugs and request features through [GitHub issues](https://github.com/piiq/openbb-fmp/issues). See [SECURITY.md](SECURITY.md) for vulnerabilities.

## Development

Fork the repository and create a branch from `main`. The development interpreter is Python 3.13.

```bash
uv sync --locked --extra api --extra cli --extra routers
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
uv build
```

Include tests and documentation for behavior changes. Use `uv add` or `uv lock --upgrade-package <name>` for dependency changes and commit the resulting `pyproject.toml` and `uv.lock` changes.

Tests replay recorded responses with a mock key and do not make live HTTP requests. Keep tests deterministic and remove credentials from recordings.

## Pull requests

Target `main` and describe the change and checks you ran. CI tests Python 3.12, 3.13, and 3.14. Pull requests are squash merged.

Contributions are licensed under [AGPL-3.0-only](LICENSE). Preserve upstream copyright and attribution.
