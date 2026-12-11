# Developer setup

Clone [GoogleCloudPlatform/database-assessment](https://github.com/GoogleCloudPlatform/database-assessment) and run all commands from the repository root.

## Prerequisites

- **Python 3.14+** (`uv` downloads and manages Python `3.14` for you)
- **Git**
- **`uv`** package manager (installed via `make install-uv`)

## Quick start

### 1. Install `uv`

```bash
make install-uv
```

This installs [uv](https://github.com/astral-sh/uv) to manage Python versions and virtual environments.

### 2. Create the local environment

```bash
make install
```

This command deletes any existing `.venv/`, pins Python `3.14`, creates a fresh `.venv/`, and installs the `lint`, `test`, and `docs` dependency groups with `uv sync --dev`.

To install Git pre-commit hooks for local commits as well, run:

```bash
uv run pre-commit install
```

### 3. Activate the virtual environment (optional)

All `make` targets use `uv run` automatically. To activate `.venv/` in your shell directly:

```bash
source .venv/bin/activate
```

## Verify setup

```bash
# Run unit tests
make test-unit

# Run linting
make lint

# Build HTML docs
make docs-build

# Stage a release locally (requires network access)
make stage-collectors version=2.0.0
```

## Update dependencies

```bash
make upgrade
```

This refreshes `uv.lock` and updates pre-commit hook versions.

## Editor setup

The repository includes `.vscode/settings.json` configured for `ruff` and `pytest` with `.venv/`. In PyCharm, point the project interpreter to `.venv/bin/python` and select `pytest` as the test runner.

## Troubleshooting

### `uv` not found

If `uv` is not on your `PATH` after `make install-uv`, add `~/.local/bin` and reload your shell:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

### Pre-commit failures

Fix reported lint issues and re-run:

```bash
uv run pre-commit run --all-files
```

### Dependency conflicts

Reset the virtual environment and reinstall:

```bash
make destroy
make install
```

## Next steps

- [Development commands](commands.md)
- [GitHub Actions workflows](workflows.md)
- [Releases](releases.md)
- [How to contribute](../contributing.md)
