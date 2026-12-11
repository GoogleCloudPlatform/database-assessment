# Development commands

Run all commands from the repository root.

## Quick reference

| Task | Command |
| :--- | :--- |
| Install `uv` | `make install-uv` |
| Create Python `3.14` `.venv/` and install dependencies | `make install` |
| Upgrade `uv.lock` and pre-commit hooks | `make upgrade` |
| Run unit tests | `make test-unit` |
| Run tests with coverage | `make test` |
| Run pre-commit lint hooks | `make lint` |
| Build HTML docs (`-W`) | `make docs-build` |
| Serve docs with live reload | `make docs-serve` |
| Stage a collector release locally | `make stage-collectors version=2.0.0` |
| Clean build and test caches | `make clean` |
| Remove `.venv/` and clear `uv` cache | `make deep-clean` |

## Environment management

### `make install`

Deletes any existing `.venv/`, pins Python `3.14`, creates a fresh `.venv/`, and installs the `lint`, `test`, and `docs` dependency groups with `uv sync --dev`.

```bash
make install
```

### `make upgrade`

Refreshes `uv.lock` with newer compatible versions and runs `uv run pre-commit autoupdate`.

```bash
make upgrade
```

### `make clean` and `make destroy`

`make clean` removes `build/`, `dist/`, `.coverage`, and tool caches (`.pytest_cache`, `.ruff_cache`, `.mypy_cache`). `make destroy` removes `.venv/`. `make deep-clean` runs both and clears the `uv` cache.

## Staging a release locally

### `make stage-collectors`

Downloads the 18 allowlisted DMA collector files from `dl.google.com`, verifies every SHA-256 digest and ZIP archive, writes 20 staged files to `dist/staged`, prints the manifest, and uploads nothing.

```bash
make stage-collectors version=2.0.0
```

Direct command:

```bash
uv run python tools/publish_dma_collectors.py \
  --version 2.0.0 \
  --commit $(git rev-parse HEAD) \
  --staged-dir dist/staged \
  --manifest-path dist/publishing-manifest.json \
  --dry-run
```

| Flag | Required | Default | Meaning |
| :--- | :--- | :--- | :--- |
| `--version` | yes | none | DMA version to stage, three dot-separated numbers such as `2.0.0`. |
| `--commit` | yes | none | The 40-character lowercase commit that OSS Exit Gate tags. |
| `--staged-dir` | yes | none | Directory that receives the 20 staged files. Must not exist or must be empty. |
| `--manifest-path` | yes | none | File path for the publishing manifest, outside `--staged-dir`. |
| `--release-mode` | no | `latest` | `latest` or `draft`. Sets the manifest release flags. |
| `--source-dir` | no | none | Local flat directory with upstream `SHA256SUMS` and the 18 allowlisted files (offline mode). |
| `--dry-run` | no | off | Stage and verify files, print the manifest, and skip writing the manifest file. |

## Testing

### `make test-unit`

Runs the publisher unit tests without coverage overhead:

```bash
make test-unit
```

### `make test`

Runs `uv run pytest -n 2 --dist loadgroup --cov` with coverage reporting on Python `3.14`:

```bash
make test
```

### Run specific tests

```bash
# Run the publisher unit test file
uv run pytest tests/unit/test_publish_dma_collectors.py

# Run with debugger on failure
uv run pytest -s --pdb tests/unit/test_publish_dma_collectors.py

# Filter by test name
uv run pytest -k "test_publish"
```

## Linting and formatting

### `make lint`

Runs `uv run pre-commit run --all-files`: file hygiene and syntax checks (AST, TOML, YAML, JSON, XML, merge conflicts, debug statements, line endings, trailing whitespace), `ruff`, `ruff-format`, and `codespell`.

```bash
make lint
```

Run individual checks directly:

```bash
uv run ruff check .
uv run ruff check --fix .
uv run ruff format .
uv run mypy
uv run pre-commit run codespell --all-files
```

## Documentation

### `make docs-build`

Builds the Sphinx HTML site into `docs/_build/html/` with warnings treated as errors (`-W --keep-going`):

```bash
make docs-build
```

### `make docs-serve`

Builds and serves the site at `http://127.0.0.1:8000` with live reload on file changes:

```bash
make docs-serve
```

## Dependency groups

`pyproject.toml` defines four `uv` dependency groups:

- **`dev`**: Includes `lint`, `test`, and `docs`.
- **`test`**: `coverage[toml]`, `pytest`, `pytest-cov`, `pytest-sugar`, and `pytest-xdist`.
- **`lint`**: `mypy`, `ruff`, `pre-commit`, `pyyaml`, and `types-pyyaml`.
- **`docs`**: `sphinx`, `shibuya`, `myst-parser`, `sphinx-autobuild`, `sphinx-copybutton`, `sphinx-design`, and `linkchecker`.

Install individual groups with `--group`:

```bash
uv sync --group docs
uv sync --group docs --group lint
```
