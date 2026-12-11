# MySQL (Classic)

DMA Classic `4.3.49` is the final DMA Classic release for MySQL. It gathers catalog metadata, configuration settings, and host specifications for Migration Center assessments.

For new assessments and MariaDB support, use the [MySQL and MariaDB Collector](../collectors/mysql.md).

## Download

- **Collection archive**: [db-migration-assessment-collection-scripts-mysql.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-mysql.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS)

Verify the downloaded archive:

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

## Prerequisites

- **Database versions**: MySQL 5.6 and newer. MariaDB is not supported in DMA Classic.
- **Environment**: Linux or UNIX with Bash (or Windows under WSL or Cygwin).
- **Required tools on `PATH`**: `mysql`, `grep`, `sed`, `cut`, `tr`, `date`, `iconv`, `wc`, `tar`, `gzip`, `md5sum` (or `md5`/`csum`), and `getent` (or `dscacheutil`).

## Read-only user setup

You can run collection with an administrative account or create a dedicated user with minimum privileges:

```sql
CREATE USER 'dmacollector'@'%' IDENTIFIED BY '<strong_password>';
GRANT SELECT, PROCESS, EVENT, TRIGGER, SHOW VIEW, RESOURCE_GROUP_ADMIN
  ON *.* TO 'dmacollector'@'%';
```

`RESOURCE_GROUP_ADMIN` applies to MySQL 8.0 and newer.

## Run the collector

Extract the archive and run `collect-data.sh` from a host that can reach MySQL via `mysql`:

```bash
mkdir -p ./dma-classic-mysql && cd ./dma-classic-mysql
unzip ../db-migration-assessment-collection-scripts-mysql.zip
./collect-data.sh \
  --collectionUserName dmacollector \
  --collectionUserPass '<password>' \
  --hostName mysql-prod.example.com \
  --port 3306
```

### Common parameters

| Flag | Description |
| :--- | :--- |
| `--hostName`, `--port` | Target MySQL host and listener port. |
| `--databaseService` | Collect a single database. Omit to collect all databases in the instance. |
| `--collectionUserName`, `--collectionUserPass` | Database credentials. |
| `--connectionStr` | Alternative single-string format: `{user}/{password}@//{host}:{port}[/{database}]`. |
| `--vmUserName` | SSH username on `--hostName` to collect remote host hardware specifications. |
| `--extraSSHArg` | Additional arguments forwarded to `ssh` (repeatable, such as `--extraSSHArg -p --extraSSHArg 2222`). |
| `--manualUniqueId` | Optional short identifier attached to the collection. |

The script writes the output archive into `output/`. Do not rename or modify files inside the archive before uploading to Migration Center.

## Source

The source for DMA Classic `4.3.49` is at the [`classic-v4.3.49`](https://github.com/GoogleCloudPlatform/database-assessment/tree/classic-v4.3.49) tag.
