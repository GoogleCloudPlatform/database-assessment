# PostgreSQL

The DMA PostgreSQL collector provides standalone offline scripts (`collect-data.sh` on Linux, AIX, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+). It supports PostgreSQL 9.6–18+, AlloyDB, Cloud SQL for PostgreSQL, Amazon RDS and Aurora PostgreSQL, Azure Database for PostgreSQL, and OCI Database with PostgreSQL.

## Download

- **Linux / AIX / macOS**: [dma-collector-postgres-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-linux.zip)
- **Windows**: [dma-collector-postgres-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

## Overview

The PostgreSQL collector writes pipe-delimited (`|`) `dma__postgres_*.csv` files and `dma_manifest.json`. It captures instance settings, databases, schemas, tables, columns, indexes, constraints, partitions, sequences, extensions, and PL/pgSQL construct counts (`source_details`). It also collects replication status, WAL configuration, `pg_stat_statements`, optional workload extension history, and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | PostgreSQL 9.6–18+, AlloyDB & AlloyDB Omni, Cloud SQL for PostgreSQL, Amazon RDS & Aurora PostgreSQL, Azure Database for PostgreSQL Flexible Server, OCI Database with PostgreSQL, and self-managed VMs |
| **Script Platforms** | Linux / AIX / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client Tool** | `psql` (supporting `PGPASSWORD`, `DMA_POSTGRES_PASSWORD` in PowerShell, `.pgpass` / `pgpass.conf`, and `PGPASSFILE`) |
| **Workload & Extension History** | Single-shot delta sampling (`--min-delta-seconds 5`), optional multi-sample `--sample-duration`, and historical extension snapshots (`--lookback-days 30` across `pg_profile`, `PoWA`, and `pg_stat_monitor`) |
| **Host, Cloud & Prometheus Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), optional `--prometheus-url` / `-PrometheusUrl` (`postgres_exporter` & `node_exporter`), local or `--vm-user` SSH OS ring-buffer history (`host_history`, Bash only), live host counters (`-VmUser` and `-HostSpecCim` for remote specs in PowerShell), and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Read-only user setup

Run `./create-user.sh` or `.\create-user.ps1` (pass uppercase `-U` or `--admin-user` for the admin role, defaulting to `postgres`), or execute `grants/create_collection_user.sql` directly. Validate access with `--precheck` or `grants/precheck.sql`, and remove the role later with `./drop-user.sh`, `.\drop-user.ps1`, or `grants/drop_collection_user.sql`. See `REQUIRED_PRIVILEGES.md` inside the archive for details.

```sql
CREATE ROLE dma_collector WITH LOGIN PASSWORD '<strong_password>';
GRANT pg_monitor TO dma_collector; -- falls back to pg_read_all_stats & pg_read_all_settings if restricted
GRANT CONNECT ON DATABASE <database_name> TO dma_collector;
```

The `grants/create_collection_user.sql` script grants `pg_monitor` on PostgreSQL 10+ (or `pg_read_all_stats` and `pg_read_all_settings` on restricted managed services). It also grants explicit catalog `SELECT`, `USAGE` and `SELECT` on `pg_stat_statements` and `pg_stat_statements_info`, and `CONNECT` on connectable non-template databases without superuser access.

## Run the collector

::::{tab-set}

:::{tab-item} Linux / macOS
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

:::

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-postgres-windows.zip -DestinationPath .\dma-postgres
cd .\dma-postgres
Unblock-File .\*.ps1, .\*.psm1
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

To collect Prometheus or Percona PMM metrics (`postgres_exporter` and `node_exporter`), pass `--prometheus-url https://prom.example.com:9090` (`-PrometheusUrl` in PowerShell) and export `PROMETHEUS_TOKEN` if Bearer auth is required.

For **OCI Database with PostgreSQL**, pass `--oci-compartment-id <ocid>` (`-OciCompartmentId` in PowerShell) or `--cloud-resource-id <ocid>` because PostgreSQL catalogs do not expose an OCI resource OCID (see {doc}`../telemetry/cloud_metrics`).

For remote Linux or AIX hosts, pass `--vm-user <os_user>` (`-VmUser <os_user>` in PowerShell) to gather hardware specs over SSH. Bash (`collect-data.sh`) also gathers OS ring-buffer history (`host_history`) over SSH. On Windows, pass `-HostSpecCim` to collect hardware specs from remote Windows hosts over CIM.

## Historical extension telemetry

The `perf_workload_ext_hist` step checks `pg_profile`, `PoWA`, and then `pg_stat_monitor` in the entry database over `--lookback-days` (default 30). For `pg_profile`, it queries modern `samples` and `sample_stat_database` tables first and falls back to older `snapshots` and `snap_stat_database` schemas. If none of these extensions are installed, it writes zero rows.

## De-identification

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize identifiers before packaging. This masks database, schema, table, column, index, routine, role, foreign-server, path, IP, MAC, and host identifiers. Built-in schemas (`pg_catalog`, `information_schema`, `pg_toast`, `public`, `pg_*`), `postgres`, `template0`, `template1`, and managed admin roles stay readable.
