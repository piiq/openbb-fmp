# Contributing

Report bugs and propose features through [GitHub issues](https://github.com/piiq/openbb-fmp/issues). Report vulnerabilities through the channel in [SECURITY.md](SECURITY.md).

## Development

Fork the repository and create a branch from `main`. Python 3.13 is the development interpreter; supported versions start at Python 3.12.

```bash
uv sync --locked --extra api --extra cli --extra routers
uv run ruff check .
uv run ruff format --check .
uv run ty check
uv run pytest
uv build
```

Keep changes focused. Include tests for behavior changes and update the affected documentation. Use `uv add` or `uv lock --upgrade-package <name>` for dependency changes and include both `pyproject.toml` and `uv.lock` changes when needed.

Tests replay recorded responses with a mock key. Add deterministic tests; keep personal credentials and live HTTP requests out of the test suite. Sanitize API keys from recorded request URLs, headers, and response bodies before adding recordings.

## Pull requests

Target `main` and describe the problem, the resulting behavior, and the checks you ran. CI tests Python 3.12, 3.13, and 3.14. Maintainers squash pull requests when merging and GitHub deletes the merged branches.

Contributions are distributed under the repository's [AGPL-3.0-only license](LICENSE). Preserve the upstream copyright and attribution when changing extracted OpenBB code.
