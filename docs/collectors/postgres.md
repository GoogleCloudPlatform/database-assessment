# PostgreSQL Collector

The DMA PostgreSQL collector provides standalone offline collection scripts (`collect-data.sh` on Linux, AIX, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for PostgreSQL 10–18, AlloyDB, Cloud SQL for PostgreSQL, Amazon RDS and Aurora PostgreSQL, Azure Database for PostgreSQL, and OCI Database with PostgreSQL.

## Download

- **Linux / AIX / macOS**: [dma-collector-postgres-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-linux.zip)
- **Windows**: [dma-collector-postgres-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The PostgreSQL collector writes pipe-delimited (`|`) `dma__postgres_*.csv` files and `dma_manifest.json`. It captures instance settings, databases, schemas, tables, columns, indexes, constraints, partitions, sequences, extensions, and PL/pgSQL construct counts (`source_details`). It also collects replication status, WAL configuration, `pg_stat_statements`, optional workload extension history (`pg_profile`, `PoWA`, or `pg_stat_monitor`), and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | PostgreSQL 10–18, AlloyDB & AlloyDB Omni, Cloud SQL for PostgreSQL, Amazon RDS & Aurora PostgreSQL, Azure Database for PostgreSQL Flexible Server, OCI Database with PostgreSQL, and self-managed VMs |
| **Script Platforms** | Linux / AIX / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client Tool** | `psql` (supporting `.pgpass` and `PGPASSFILE`) |
| **Workload & Extension History** | Single-shot delta sampling (`--min-delta-seconds 5`), optional multi-sample `--sample-duration`, and historical extension snapshots (`--lookback-days 30` across `pg_profile`, `PoWA`, and `pg_stat_monitor`) |
| **Host, Cloud & Prometheus Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), optional `--prometheus-url` (`postgres_exporter` & `node_exporter`), local or `--vm-user` SSH OS ring-buffer history (`host_history`), live host counters, and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Least-Privilege Read-Only User Setup

Run the bundled `./create-user.sh` or `.\create-user.ps1` helper (or execute `grants/create_collection_user.sql` directly with `psql`) and verify access with `grants/precheck.sql` or `--precheck` (see `REQUIRED_PRIVILEGES.md` inside the archive):

```sql
CREATE ROLE dma_collector WITH LOGIN PASSWORD '<strong_password>';
GRANT pg_monitor TO dma_collector; -- falls back to pg_read_all_stats & pg_read_all_settings if restricted
GRANT CONNECT ON DATABASE <database_name> TO dma_collector;
```

The packaged `grants/create_collection_user.sql` script grants `pg_monitor` on PostgreSQL 10+ (falling back to `pg_read_all_stats` and `pg_read_all_settings` on restricted managed services), explicit catalog `SELECT` privileges, `USAGE` and `SELECT` on `pg_stat_statements` (and `pg_stat_statements_info`) when installed, and `CONNECT` on every connectable non-template database without requiring superuser access.

## Running the Collection

::::{tab-set}

:::{tab-item} Linux / AIX / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-postgres-linux.zip -d dma-postgres
cd dma-postgres
./collect-data.sh \
  --host pg-prod.example.com \
  --port 5432 \
  --user dma_collector \
  --database postgres \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

To collect Prometheus or Percona PMM metrics (`postgres_exporter` + `node_exporter`), pass `--prometheus-url https://prom.example.com:9090` (and export `PROMETHEUS_TOKEN` if Bearer auth is required). To collect OS ring-buffer history from a remote Linux or AIX VM over SSH, pass `--vm-user <os_user>`.

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-postgres-windows.zip -DestinationPath .\dma-postgres
cd .\dma-postgres
.\collect-data.ps1 `
  -HostName "pg-prod.example.com" `
  -Port 5432 `
  -User "dma_collector" `
  -Database "postgres" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

## Historical Extension Telemetry & De-Identification

- **Historical workload extensions (`perf_workload_ext_hist`)**: If `pg_profile`, `PoWA`, or `pg_stat_monitor` is installed, the collector reads statement execution time, call rates, commits, physical reads, and WAL volume over `--lookback-days` (default 30). For `pg_profile`, the collector probes modern (`samples` / `sample_stat_database`) tables first and falls back to older (`snapshots` / `snap_stat_database`) schemas automatically. If none are installed, the step is skipped.
- **De-identification (`--mask` / `-Mask`)**: Tokenizes database, schema, table, column, index, routine, and host names before packaging while keeping `pg_catalog`, `information_schema`, `pg_toast`, and `public` readable.
