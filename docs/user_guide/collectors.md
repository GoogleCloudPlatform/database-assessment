# DMA Collectors

Standalone DMA collectors gather structural database metadata, configuration parameters, code-feature counts, and workload metrics across eight engines on Linux and Windows into a single ZIP archive (`dma_manifest.json` plus pipe-delimited CSV files). Collectors never export table rows, customer document values, or raw SQL literals.

## Supported engines

Select an engine name for setup prerequisites, least-privilege grants, flags, and de-identification options:

| Engine | Linux | Windows |
| :--- | :--- | :--- |
| [Databricks](collectors/databricks.md) | [dma-collector-databricks-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-linux.zip) | [dma-collector-databricks-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-windows.zip) |
| [IBM Db2](collectors/db2.md) | [dma-collector-db2-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-db2-linux.zip) | [dma-collector-db2-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-db2-windows.zip) |
| [MongoDB](collectors/mongodb.md) | [dma-collector-mongodb-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-linux.zip) | [dma-collector-mongodb-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-windows.zip) |
| [Microsoft SQL Server](collectors/mssql.md) | [dma-collector-mssql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-linux.zip) | [dma-collector-mssql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-windows.zip) |
| [MySQL and MariaDB](collectors/mysql.md) | [dma-collector-mysql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-linux.zip) | [dma-collector-mysql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-windows.zip) |
| [Oracle](collectors/oracle.md) | [dma-collector-oracle-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-linux.zip) | [dma-collector-oracle-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-windows.zip) |
| [PostgreSQL](collectors/postgres.md) | [dma-collector-postgres-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-linux.zip) | [dma-collector-postgres-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-windows.zip) |
| [SAP ASE](collectors/sybase.md) | [dma-collector-sybase-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-linux.zip) | [dma-collector-sybase-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-windows.zip) |

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Download a specific version

Replace `latest` with a release version such as `2.0.0`:

```text
https://dl.google.com/database-migration-accelerator/releases/2.0.0/dma-collector-postgres-linux.zip
```

## Verify a download

Download [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) into the same folder as your archive.

Linux:

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

macOS:

```bash
shasum -a 256 --check --ignore-missing SHA256SUMS
```

Windows PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 .\dma-collector-mssql-windows.zip
```

Compare the output hash with the matching entry in `SHA256SUMS`.

## What is inside an archive

Each collector ZIP contains:

- `LICENSE`
- `VERSION.txt`
- `README.txt`
- `REQUIRED_PRIVILEGES.md`
- `sql/`
- `grants/`
- `precheck/`
- Operating-system entry scripts (`collect-data.sh` on Linux/UNIX/macOS or `collect-data.ps1` on Windows PowerShell 5.1+)

## Telemetry and de-identification

- **Cloud control-plane metrics (`--cloud-metrics auto`)**: Automatically resolves cloud VM/managed-instance hardware specs and pulls up to 30 days of 5-minute metrics from AWS, Azure, Google Cloud, OCI, or MongoDB Atlas without failing offline collections (see {doc}`collectors/cloud_metrics`).
- **Custom host performance CSV (`host_perf_metrics.csv`)**: Supply historical CPU, memory, disk, network, or database rate metrics from external monitoring tools (see {doc}`collectors/host_perf_metrics_csv`).
- **Client-side de-identification (`--mask` / `-Mask`)**: Applies consistent HMAC-SHA256 pseudonymization to customer database, schema, table, column, index, routine, and host identifiers before packaging while keeping system schemas readable.

## Run a collector

Unzip the archive into a working folder, review `REQUIRED_PRIVILEGES.md` and the engine guide below before creating the read-only collection user, and follow the bundled `README.txt`.

```{toctree}
:maxdepth: 2
:caption: Collector Guides

collectors/databricks
collectors/db2
collectors/mongodb
collectors/mssql
collectors/mysql
collectors/oracle
collectors/postgres
collectors/sybase
collectors/cloud_metrics
collectors/host_perf_metrics_csv
```
