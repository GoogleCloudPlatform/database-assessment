# Microsoft SQL Server Collector

The DMA Microsoft SQL Server collector provides standalone offline collection scripts (`collect-data.ps1` on Windows PowerShell 5.1+ and `collect-data.sh` on Linux and macOS) for Microsoft SQL Server 2012–2022, Cloud SQL for SQL Server, Amazon RDS for SQL Server, Azure SQL Database, Azure SQL Managed Instance, and Azure Arc-enabled SQL Server.

## Download

- **Windows**: [dma-collector-mssql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-windows.zip)
- **Linux / macOS**: [dma-collector-mssql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-linux.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The SQL Server collector writes pipe-delimited (`|`) `dma__mssql_*.csv` files and `dma_manifest.json`. It captures:

- **Instance & topology**: Server properties, `sp_configure` settings, Always On Availability Group roles and commit modes, linked servers, replication peers, Extended Events sessions, and co-hosted Windows/Linux SQL Server services (SSRS, SSAS, SSIS, PolyBase, Launchpad).
- **Databases, schema & code**: Database files and filegroups, tables, columns, indexes (including Columnstore and In-Memory OLTP), constraints, partitions, persisted edition features, SQL Agent job schedules and step types, and T-SQL construct counts (`source_details`).
- **Workload & host history**: Query Store hourly history (2016+), `system_health` ring-buffer CPU and error counts, Azure SQL resource stats, `msdb` log backup sizes, live DMV delta counters, and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | SQL Server 2012 through 2022, Cloud SQL for SQL Server, Amazon RDS for SQL Server, Azure SQL Database, Azure SQL Managed Instance, Azure Arc-enabled SQL Server, and self-managed Windows / Linux VMs |
| **Script Platforms** | Windows PowerShell 5.1+ (`collect-data.ps1`), Linux / macOS (`collect-data.sh`) |
| **Client Tool** | `sqlcmd` / `Invoke-Sqlcmd` (including Windows Integrated Authentication `-IntegratedAuth` / `-E`) |
| **Built-In Database History** | `system_health` ring buffers and XEL error counts, Azure SQL DB / Managed Instance 14-day resource stats, per-database Query Store 30-day hourly rollups (2016+), `msdb` log backup rates, and single-shot DMV delta counters (`--min-delta-seconds 5`) |
| **Host & Cloud Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), Windows PerfMon / Linux `/proc` host counters, co-hosted service discovery, Linux `sadf` ring-buffer history (local or `--vm-user` SSH), and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Least-Privilege Read-Only User Setup

Run the packaged `grants/create_collection_user.sql` script (and validate privileges with `grants/precheck.sql` or `--precheck`; see `REQUIRED_PRIVILEGES.md` inside the archive) to grant read-only DMV and catalog access:

```sql
USE [master];
CREATE LOGIN [dma_collector] WITH PASSWORD = N'<strong_password>';
GRANT VIEW SERVER STATE TO [dma_collector];
GRANT VIEW ANY DEFINITION TO [dma_collector];
GRANT SELECT ON sys.sql_logins TO [dma_collector];
```

The script also creates a read-only user in `msdb` (for SQL Agent jobs and backup history), `distribution` (when replication is configured), and each online user database. `VIEW SERVER STATE` covers Always On HADR DMVs, index usage/operational stats, and persisted edition features without extra grants.

## Running the Collection

::::{tab-set}

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-mssql-windows.zip -DestinationPath .\dma-mssql
cd .\dma-mssql
.\collect-data.ps1 `
  -Server "sql-prod.example.com,1433" `
  -User "dma_collector" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

For Windows Integrated Authentication (`SSPI`), omit `-User` and pass `-IntegratedAuth`.

:::

:::{tab-item} Linux / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-mssql-linux.zip -d dma-mssql
cd dma-mssql
./collect-data.sh \
  --host sql-prod.example.com \
  --port 1433 \
  --user dma_collector \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

:::

::::

## Built-In Workload History & De-Identification

- **Query Store & log backup history**: On SQL Server 2016+ databases with Query Store enabled, the collector reads 30 days of hourly CPU, execution, I/O, and duration rollups. Consecutive transaction log backups in `msdb.dbo.backupset` also estimate hourly log generation rates.
- **Availability Group roles**: On SQL Server 2012+ (self-managed, RDS, Cloud SQL), the collector records each database's local replica role (`PRIMARY` / `SECONDARY`), commit and failover modes, and replica counts without exporting AG or listener names.
- **Dormancy & table activity**: The collector captures time since last read/write per database and top read/write activity across the 50 busiest tables since the last SQL Server restart.
- **De-identification (`--mask` / `-Mask`)**: Pseudonymizes database, filegroup, schema, table, column, index, routine, Extended Events session, linked/replication server, and hostname identifiers before packaging while keeping `master`, `model`, `msdb`, `tempdb`, `PRIMARY`, `dbo`, `sys`, and `INFORMATION_SCHEMA` readable.
