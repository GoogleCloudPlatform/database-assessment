# GitHub Actions Workflows

The repository uses three GitHub Actions workflows under `.github/workflows/`.

## CI (`ci.yaml`)

- Runs on pushes to `main` and on pull requests.
- Executes the reusable `test.yaml` workflow across Linux, macOS, and Windows for Python 3.10 through 3.13 (including pre-commit lint checks and coverage upload on Linux Python 3.12).

## Release (`release.yaml`)

- Runs on `workflow_dispatch` only with inputs `dma_version`, `release_mode` (`latest` or `draft`), and `dry_run` (default `true`).
- Runs `stage` to download, verify, and stage the 20 DMA collector release files, and runs `publish` on `main` when `dry_run` is `false` to hand them off to OSS Exit Gate. See [Releases](releases.md) for full details.

## Build and Publish Docs (`docs.yaml`)

- Runs on pushes to `main` when `docs/` changes and via manual `workflow_dispatch`.
- Builds the Sphinx site and publishes it to GitHub Pages.
