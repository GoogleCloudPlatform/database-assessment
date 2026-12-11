# PostgreSQL (Classic)

DMA Classic `4.3.49` is the final DMA Classic release for PostgreSQL. It gathers catalog metadata, extensions, configuration settings, and host specifications for Migration Center assessments.

For new assessments, use the [PostgreSQL Collector](../collectors/postgres.md).

## Download

- **Collection archive**: [db-migration-assessment-collection-scripts-postgres.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-postgres.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS)

Verify the downloaded archive:

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

## Prerequisites

- **Database versions**: PostgreSQL 12 and newer.
- **Environment**: Linux or UNIX with Bash (or Windows under WSL or Cygwin).
- **Required tools on `PATH`**: `psql`, `grep`, `sed`, `cut`, `tr`, `date`, `iconv`, `wc`, `tar`, `gzip`, and `md5sum` (or `md5`/`csum`).

## Read-only user setup

You can run collection with the default `postgres` role or create a least-privilege role:

```sql
CREATE USER dmacollector WITH PASSWORD '<strong_password>';
GRANT CONNECT ON DATABASE postgres TO dmacollector;
GRANT pg_read_all_stats TO dmacollector;
GRANT pg_read_all_settings TO dmacollector;
```

## Run the collector

Extract the archive and run `collect-data.sh` from a host that can reach PostgreSQL via `psql`:

```bash
mkdir -p ./dma-classic-postgres && cd ./dma-classic-postgres
unzip ../db-migration-assessment-collection-scripts-postgres.zip
./collect-data.sh \
  --collectionUserName dmacollector \
  --collectionUserPass '<password>' \
  --hostName pg-prod.example.com \
  --port 5432
```

### Common parameters

| Flag | Description |
| :--- | :--- |
| `--hostName`, `--port` | Target PostgreSQL host and listener port. |
| `--databaseService` | Entry database name (optional, defaults to `postgres`). |
| `--allDbs` | Collect all databases (`Y`, default) or only `--databaseService` (`N`). |
| `--collectionUserName`, `--collectionUserPass` | Database credentials. |
| `--connectionStr` | Alternative single-string format: `{user}/{password}@//{host}:{port}/{database}`. |
| `--vmUserName` | SSH username on `--hostName` to collect remote host hardware specifications. |
| `--extraSSHArg` | Additional arguments forwarded to `ssh` (repeatable, such as `--extraSSHArg -p --extraSSHArg 2222`). |
| `--manualUniqueId` | Optional short identifier attached to the collection. |

The script writes the output archive into `output/`. Do not rename or modify files inside the archive before uploading to Migration Center.

## Source

The source for DMA Classic `4.3.49` is at the [`classic-v4.3.49`](https://github.com/GoogleCloudPlatform/database-assessment/tree/classic-v4.3.49) tag.
