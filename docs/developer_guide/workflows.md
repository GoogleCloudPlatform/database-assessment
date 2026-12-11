# GitHub Actions workflows

The repository defines three GitHub Actions workflows under `.github/workflows/`.

## CI (`ci.yaml`)

- Runs on pushes to `main` and on pull requests.
- Runs one `ubuntu-latest` job on Python `3.14` executing:
  - `uv run pre-commit run --all-files`
  - `uv run pytest tests/unit -n 0 --no-cov`
  - `uv run sphinx-build -b html docs/ docs/_build/html -W --keep-going`

## Release (`release.yaml`)

- Runs on `workflow_dispatch` with inputs `dma_version`, `release_mode` (`latest` or `draft`), and `dry_run` (default `true`).
- Uses Python `3.14` in `stage` to download, verify, and stage the 20 DMA collector release files.
- Runs `publish` on `main` when `dry_run` is `false` to hand off the release to OSS Exit Gate. See [Releases](releases.md) for details.

## Documentation (`docs.yaml`)

- Runs on every push to `main` and via manual `workflow_dispatch`.
- Builds the Sphinx site on Python `3.14` and deploys it to GitHub Pages.
