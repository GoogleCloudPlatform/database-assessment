# Development Commands

All commands should be run from the project root directory.

## Environment Management

### `make install-uv`

Installs the latest version of UV package manager.

**Usage:**

```bash
make install-uv
```

### `make install`

Creates a fresh virtual environment and installs all development dependencies (`lint`, `test`, and `docs`).

**Usage:**

```bash
make install
```

**What it does:**

- Destroys any existing virtual environment
- Pins Python to version 3.12
- Creates `.venv/` virtual environment
- Installs development dependencies with `uv sync --dev`
- Installs pre-commit hooks

### `make upgrade`

Upgrades all dependencies to their latest stable versions and updates pre-commit hooks.

**Usage:**

```bash
make upgrade
```

**What it does:**

- Updates `uv.lock` with latest dependency versions
- Updates pre-commit hook versions

### `make destroy`

Removes the virtual environment completely.

**Usage:**

```bash
make destroy
```

## Staging a release locally

### `make stage-collectors`

Downloads the allowlisted DMA collector release files from `dl.google.com`, verifies every SHA-256 digest and ZIP archive, writes 20 staged files into `dist/staged`, prints the publishing manifest, and uploads nothing.

**Usage:**

```bash
make stage-collectors version=2.0.0
```

**Direct command:**

```bash
uv run python tools/publish_dma_collectors.py --version 2.0.0 --commit $(git rev-parse HEAD) --staged-dir dist/staged --manifest-path dist/publishing-manifest.json --dry-run
```

**Publisher flags:**

| Flag | Required | Default | Meaning |
| :--- | :--- | :--- | :--- |
| `--version` | yes | none | DMA version to stage, three dot-separated numbers such as `2.0.0`. |
| `--commit` | yes | none | The 40-character lowercase commit that OSS Exit Gate tags. |
| `--staged-dir` | yes | none | Directory that receives the 20 staged files. Must not exist or must be empty. |
| `--manifest-path` | yes | none | File path for the publishing manifest, outside `--staged-dir`. |
| `--release-mode` | no | `latest` | `latest` or `draft`. Sets the manifest release flags. |
| `--source-dir` | no | none | Local flat directory with upstream `SHA256SUMS` and the 18 allowlisted files (offline mode). |
| `--dry-run` | no | off | Stage and verify files, print the manifest, and skip writing the manifest file. |

### `make clean`

Removes all build artifacts, test files, and temporary files.

**Usage:**

```bash
make clean
```

**What it removes:**

- `dist/`, `build/`, `.eggs/`
- `*.egg-info`, `*.pyc`, `__pycache__/`
- `.pytest_cache`, `.ruff_cache`, `.mypy_cache`
- `.coverage`, `coverage.xml`, `htmlcov/`

### `make deep-clean`

Performs a deep clean including virtual environment and UV cache.

**Usage:**

```bash
make deep-clean
```

## Testing

### `make test`

Runs the full test suite with coverage reporting (Python 3.12).

**Usage:**

```bash
make test
```

**Equivalent to:**

```bash
uv run pytest -n 2 --dist loadgroup --cov
```

### `make test-unit`

Runs unit tests without coverage overhead.

**Usage:**

```bash
make test-unit
```

### `make test-all-pythons`

Runs tests against all supported Python versions (3.10, 3.11, 3.12, 3.13).

**Usage:**

```bash
make test-all-pythons
```

**Note:** This requires multiple Python versions to be installed on your system.

### Run Specific Tests

```bash
# Run publisher unit test file
uv run pytest tests/unit/test_publish_dma_collectors.py

# Run with debugging
uv run pytest -s --pdb tests/unit/test_publish_dma_collectors.py

# Run tests matching a pattern
uv run pytest -k "test_publish"

# Run tests without coverage
uv run pytest --no-cov
```

## Linting and Code Quality

### `make lint`

Runs all pre-commit hooks including ruff linting, formatting, and codespell.

**Usage:**

```bash
make lint
```

**What it runs:**

- Python AST validation
- TOML/YAML/JSON validation
- Ruff linting and formatting
- Codespell spell checking
- Trailing whitespace fixes
- End-of-file fixes

### Manual Linting Commands

```bash
# Run only ruff linting
uv run ruff check .

# Auto-fix ruff issues
uv run ruff check --fix .

# Format code
uv run ruff format .

# Run mypy type checking
uv run mypy

# Run codespell
uv run codespell
```

## Documentation

### `make docs-build`

Generates HTML documentation using Sphinx.

**Usage:**

```bash
make docs-build
```

**Output:** Creates documentation in `docs/_build/html/`

### `make docs-serve`

Builds and serves documentation locally with auto-reload.

**Usage:**

```bash
make docs-serve
```

**Access:** Opens at `http://localhost:8000`

## Dependency Groups

The project uses UV dependency groups defined in `pyproject.toml`:

- **dev**: All development dependencies (`lint`, `test`, and `docs`)
- **test**: Test dependencies (`pytest`, `pytest-cov`, and `pytest-xdist`)
- **lint**: Linting tools (`ruff`, `mypy`, `pre-commit`, `pyyaml`, `types-pyyaml`)
- **docs**: Documentation tools (`sphinx`, `shibuya`, `myst-parser`, `sphinx-design`, `sphinx-copybutton`)

### Install Specific Groups

```bash
# Install only docs dependencies
uv sync --group docs

# Install only lint dependencies
uv sync --group lint

# Install multiple groups
uv sync --group docs --group lint
```

## Quick Reference

| Task | Command |
| :--- | :--- |
| Set up environment | `make install` |
| Run all tests | `make test` |
| Run unit tests | `make test-unit` |
| Run linting | `make lint` |
| Stage a release locally | `make stage-collectors version=2.0.0` |
| Clean artifacts | `make clean` |
| Build docs | `make docs-build` |
| Serve docs | `make docs-serve` |
