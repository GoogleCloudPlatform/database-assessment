# Microsoft SQL Server Collector

The DMA Microsoft SQL Server collector provides standalone offline scripts (`collect-data.ps1` on Windows PowerShell 5.1+ and `collect-data.sh` on Linux and macOS). It supports SQL Server 2008 R2 (best-effort) and 2012–2025, Cloud SQL, Amazon RDS, Azure SQL Database, Azure SQL Managed Instance, and Azure Arc-enabled SQL Server.

## Download

- **Windows**: [dma-collector-mssql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-windows.zip)
- **Linux / macOS**: [dma-collector-mssql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-linux.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The SQL Server collector writes pipe-delimited (`|`) `dma__mssql_*.csv` files and `dma_manifest.json`. It captures:

- **Instance and topology**: Server properties, `sp_configure` settings, Always On Availability Group roles and commit modes, linked servers, replication peers, and Extended Events sessions. It also discovers co-hosted services (`SSRS`, `SSAS`, `SSIS`, and `SQLAgent` on Windows; Engine, Agent, Launchpad, FTS, and PolyBase on Linux).
- **Databases, schema, and code**: Database files and filegroups, tables, columns, indexes (including Columnstore and In-Memory OLTP), constraints, partitions, persisted edition features, SQL Agent jobs, and T-SQL construct counts (`source_details`).
- **Workload and host history**: Query Store hourly history (2016+), `system_health` ring-buffer CPU and error counts, Azure SQL resource stats, `msdb` log backup sizes, live DMV delta counters, and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | SQL Server 2008 R2 (best-effort) and 2012–2025, Cloud SQL for SQL Server, Amazon RDS for SQL Server, Azure SQL Database, Azure SQL Managed Instance, Azure Arc-enabled SQL Server, and self-managed Windows / Linux VMs |
| **Script Platforms** | Windows PowerShell 5.1+ (`collect-data.ps1`), Linux / macOS (`collect-data.sh`) |
| **Client Tool** | Microsoft ODBC `sqlcmd` (`go-sqlcmd` and `Invoke-Sqlcmd` are unsupported); Windows Integrated Auth uses `-IntegratedAuth` / `-E` on PowerShell, and Linux/macOS Kerberos (`kinit`) uses `--integrated-auth` / `--trusted-connection` on Bash (`collect-data.sh` does not accept `-E`) |
| **Built-In Database History** | `system_health` ring buffers and XEL error counts, Azure SQL DB / Managed Instance 14-day resource stats, per-database Query Store 30-day hourly rollups (2016+), `msdb` log backup rates, and single-shot DMV delta counters (`--min-delta-seconds 5`) |
| **Host & Cloud Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), Windows PerfMon / Linux `/proc` host counters, `-HostSpecCim` (PowerShell), co-hosted service discovery, Linux `sadf` ring-buffer history (`host_history`, Bash only via local or `--vm-user` SSH), and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Read-only user setup

Run `./create-user.sh` or `.\create-user.ps1`, or execute `grants/create_collection_user.sql` directly. Validate access with `--precheck` or `grants/precheck.sql`, and remove the account later with `./drop-user.sh`, `.\drop-user.ps1`, or `grants/drop_collection_user.sql`. See `REQUIRED_PRIVILEGES.md` inside the archive for details.

```sql
USE [master];
CREATE LOGIN [dma_collector] WITH PASSWORD = N'<strong_password>';
GRANT VIEW SERVER STATE TO [dma_collector];
GRANT VIEW ANY DEFINITION TO [dma_collector];
```

On SQL Server 2014+, the setup scripts also grant `CONNECT ANY DATABASE` and `VIEW ANY DATABASE`. On SQL Server 2022+, they apply granular `VIEW SERVER PERFORMANCE STATE` and `VIEW SERVER SECURITY STATE` grants. The scripts also create a read-only user with explicit `SELECT` grants in `msdb` and online user databases (including `distribution`). For Azure SQL Database, `./create-user.sh` and `.\create-user.ps1` create contained users across online user databases with `VIEW DATABASE STATE` and `VIEW DEFINITION`. `VIEW SERVER STATE` covers Always On HADR DMVs, index usage stats, and persisted edition features.

## Run the collector

::::{tab-set}

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-mssql-windows.zip -DestinationPath .\dma-mssql
cd .\dma-mssql
Unblock-File .\*.ps1, .\*.psm1
.\collect-data.ps1 `
  -HostName "sql-prod.example.com" `
  -Port 1433 `
  -User "dma_collector" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

For named instances, pass `-Instance "INST1"`. For Windows Integrated Authentication (`SSPI`), pass `-IntegratedAuth`, omit `-User`, and make sure `SQLSERVER_USER` and `SQLCMDUSER` are unset.

:::

:::{tab-item} Linux / macOS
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

For Linux or macOS Kerberos authentication, run `kinit` first and pass `--integrated-auth` (not `-E`).

:::

::::

## Built-in workload history

- **Query Store and log backup history**: On SQL Server 2016+ databases with Query Store enabled, the collector reads 30 days of hourly CPU, execution, I/O, and duration rollups. Consecutive transaction log backups in `msdb.dbo.backupset` estimate hourly log generation rates.
- **Availability Group roles**: On SQL Server 2012+ (self-managed, RDS, Cloud SQL), the collector records each database's local replica role (`PRIMARY` or `SECONDARY`), commit and failover modes, and replica counts without exporting AG or listener names.
- **Dormancy and table activity**: The collector captures time since last read or write per database. It also records read and write activity for the top 50 tables by reads and top 50 tables by writes per database (plus `DATABASE_TOTAL`) since restart or metadata cache eviction.

## De-identification

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize identifiers before packaging. This masks database, filegroup, schema, table, column, index, routine, Extended Events session, linked server, Availability Group, path, IP, MAC, and host identifiers. Built-in databases (`master`, `model`, `msdb`, `tempdb`), `PRIMARY`, `dbo`, `sys`, `INFORMATION_SCHEMA`, `sa`, and built-in roles stay readable.
