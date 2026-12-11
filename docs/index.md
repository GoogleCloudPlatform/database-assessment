# DMA Collectors

Standalone DMA collectors gather structural database metadata, configuration parameters, code-feature counts, and workload metrics across eight engines on Linux and Windows into a single ZIP archive (`dma_manifest.json` plus pipe-delimited CSV files). Collectors never export table rows, customer document values, or raw SQL literals.

## Supported engines

Select an engine for setup prerequisites, least-privilege grants, CLI flags, and de-identification options:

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

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest). To pin a specific version instead of `latest`, replace `latest` with a release version such as `2.0.0`:

```text
https://dl.google.com/database-migration-accelerator/releases/2.0.0/dma-collector-postgres-linux.zip
```

## Verify a download

Download the [SHA256SUMS checksum file](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) into the same folder as your archive and verify the digest:

::::{tab-set}

:::{tab-item} Linux
:sync: linux

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

:::

:::{tab-item} macOS
:sync: macos

```bash
shasum -a 256 --check --ignore-missing SHA256SUMS
```

:::

:::{tab-item} Windows
:sync: windows

```powershell
Get-FileHash -Algorithm SHA256 .\dma-collector-mssql-windows.zip
```

Compare the output hash with the matching entry in `SHA256SUMS`.

:::

::::

## What is inside an archive

Each collector ZIP contains:

- `LICENSE` — Apache 2.0 license text
- `VERSION.txt` — collector release version
- `README.txt` — quick-start usage notes
- `REQUIRED_PRIVILEGES.md` — minimum read-only permissions for the engine
- `sql/`, `grants/`, and `precheck/` — query, user-provisioning, and validation scripts
- Operating-system entry scripts (`collect-data.sh` on Linux/UNIX/macOS or `collect-data.ps1` on Windows PowerShell 5.1+)

## Telemetry and de-identification

::::{grid} 1 1 2 2
:gutter: 3

:::{grid-item-card} Cloud Provider Metrics
:link: telemetry/cloud_metrics
:link-type: doc

Automatically resolve cloud VM and managed-instance hardware specs and pull up to 30 days of 5-minute metrics (`--cloud-metrics auto`) from AWS, Azure, Google Cloud, OCI, or MongoDB Atlas.
:::

:::{grid-item-card} Custom Host Performance CSV
:link: telemetry/host_perf_metrics_csv
:link-type: doc

Supply historical CPU, memory, disk, network, or database rate metrics from Prometheus, Datadog, Dynatrace, vCenter, or other monitoring systems via `host_perf_metrics.csv`.
:::

::::

Pass `--mask` (`-Mask` in PowerShell) to apply consistent client-side HMAC-SHA256 pseudonymization to database, schema, table, column, index, routine, and host identifiers before packaging while keeping system schemas readable.

## Next steps

1. Unzip the downloaded archive into a working folder.
2. Review `REQUIRED_PRIVILEGES.md` and the per-engine guide in the left navigation before creating the read-only collection user.
3. Run the bundled `collect-data.sh` or `collect-data.ps1` script following `README.txt`.

Looking for the final DMA Classic `4.3.49` archives (SQL Server, MySQL, and PostgreSQL)? See [DMA Classic](dma_classic.md).

```{toctree}
:hidden:
:maxdepth: 2
:caption: Collectors

collectors/databricks
collectors/db2
collectors/mongodb
collectors/mssql
collectors/mysql
collectors/oracle
collectors/postgres
collectors/sybase
```

```{toctree}
:hidden:
:maxdepth: 2
:caption: Telemetry

telemetry/cloud_metrics
telemetry/host_perf_metrics_csv
```

```{toctree}
:hidden:
:maxdepth: 1
:caption: DMA Classic

dma_classic
```

```{toctree}
:hidden:
:maxdepth: 2
:caption: Developer Guide

developer_guide/index
contributing
code_of_conduct
```
