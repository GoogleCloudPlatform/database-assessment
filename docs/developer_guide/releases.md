# Releases

Releases are DMA collector files that already exist on `dl.google.com`. The release workflow verifies those files and hands them off to OSS Exit Gate, which creates the Git tag and GitHub Release.

## What a release contains

Each published GitHub Release attaches 19 files:

- 16 DMA collector ZIP archives (eight engines across Linux and Windows)
- `LICENSE`
- `NOTICE`
- `SHA256SUMS` (18 checksum lines covering the 16 ZIPs, `LICENSE`, and `NOTICE`)

Server artifacts (wheels, onefile binaries, container images, deploy kits, third-party source bundles, SBOMs, `THIRD_PARTY_NOTICES.txt`, and `CHANGELOG.md`) are never published. The release body comes from the fixed template in `tools/publish_dma_collectors.py` and is staged as `EXIT_GATE_CHANGELOG`. OSS Exit Gate uses that file as the release description without attaching it.

## Workflow inputs

Start `.github/workflows/release.yaml` manually (`workflow_dispatch`) with these inputs:

| Input | Type | Required | Default | Meaning |
| :--- | :--- | :--- | :--- | :--- |
| `dma_version` | string | yes | none | DMA version to publish, for example `2.0.0`. |
| `release_mode` | choice | no | `latest` | `latest` marks the release as Latest; `draft` creates an unpublished draft. |
| `dry_run` | boolean | no | `true` | Stage and verify files only. Nothing leaves the runner. |

## Dry run

Start the `release` workflow with `dma_version` and leave `dry_run` checked (`true`).

The `stage` job runs these checks and skips `publish`:

1. Verifies `dma_version` is three dot-separated numbers and tag `v<dma_version>` does not exist.
2. Downloads the 18 allowlisted files from `dl.google.com` and checks their SHA-256 digests against upstream `SHA256SUMS`.
3. Verifies every ZIP archive is readable and contains `LICENSE` and `VERSION.txt` matching `version=<dma_version>`.
4. Writes `SHA256SUMS` and `EXIT_GATE_CHANGELOG`, then runs `sha256sum --check --strict SHA256SUMS`.
5. Posts the staged file list to the job summary and uploads the `staged-release` artifact with 7-day retention.

## Publish

Run the `release` workflow from `main` with `dry_run` unchecked (`false`). After `stage` uploads `staged-release` and `publishing-manifest`, `publish` downloads both artifacts, checks file counts, and hands off the release:

1. Sign in with workload identity federation (`id-token: write`).
2. Delete any existing version `${DMA_VERSION}` of package `${AR_PACKAGE}` in Artifact Registry.
3. Upload the 20 staged files to Artifact Registry with `gcloud artifacts generic upload`.
4. Copy `release-${DMA_VERSION}-${GITHUB_RUN_ID}.json` to the Cloud Storage manifest trigger path.

OSS Exit Gate then creates tag `v<dma_version>` at the workflow commit and publishes the GitHub Release. `latest` marks it as `Latest`; `draft` creates an unpublished draft.

## Resource names

| `env` name | Value |
| :--- | :--- |
| `WIF_PROVIDER` | `projects/305452601764/locations/global/workloadIdentityPools/builders/providers/github` |
| `AR_PROJECT` | `oss-exit-gate-prod` |
| `AR_LOCATION` | `us` |
| `AR_REPOSITORY` | `database-assessment--githubreleases` |
| `AR_PACKAGE` | `database-assessment` |
| `MANIFEST_TRIGGER_PATH` | `gs://oss-exit-gate-prod-projects-bucket/database-assessment/githubreleases/manifests` |

These six values are public-safe literals in `.github/workflows/release.yaml`, so any change goes through a pull request. Sign-in uses direct workload identity federation with no service account and no stored repository secret or variable.

## After a publish

1. Confirm tag `v<dma_version>` and the expected `Latest` (or draft) status on the [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases) page.
2. Confirm all 19 expected file names are attached (no `EXIT_GATE_CHANGELOG` and no server artifacts).
3. Download `SHA256SUMS` and an archive from the release and verify with `sha256sum --check --ignore-missing SHA256SUMS`.

## When a run fails

Running the workflow again after a failure is supported because the `publish` job deletes any leftover upload for `${DMA_VERSION}` before uploading.

| Failure | What to do |
| :--- | :--- |
| `dma_version` format rejected (`v2.0.0`, `2.0`, prerelease) | Re-run with a three-part version such as `2.0.0`. |
| Tag `v<dma_version>` already exists | Confirm whether that version was already published; never overwrite an existing release tag. |
| `git ls-remote` cannot reach the remote | Retry the workflow once GitHub connectivity recovers. |
| Publisher exits 1 (missing file, checksum mismatch, or archive error) | Inspect the `stage` log, verify the upstream release on `dl.google.com`, and re-run once fixed. |
| `publish` job skipped when `dry_run=false` | Confirm the run was dispatched from `main` (`refs/heads/main`). |
| Sign-in refused | Verify the workflow ran from `main` without a deployment environment and confirm the workload identity provider binding. |
| Upload succeeded, manifest copy failed | Re-run the workflow for the same version; the delete step clears the previous upload before re-uploading. |
| Two runs started at once | The `release` concurrency group queues the second run until the first finishes. |

## Tag scheme

- `v<version>` (for example `v2.0.0`): DMA collector releases, created by OSS Exit Gate (never pushed manually by a maintainer).
- `classic-v<version>` (for example `classic-v4.3.49`): DMA Classic historical tags.
