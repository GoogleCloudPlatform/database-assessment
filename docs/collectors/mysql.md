# MySQL and MariaDB Collector

The DMA MySQL and MariaDB collector provides standalone offline collection scripts (`collect-data.sh` on Linux, AIX, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for MySQL 5.6–9.x, MariaDB 10.3–11.x, Percona Server, Cloud SQL for MySQL, Amazon RDS and Aurora MySQL, Azure Database for MySQL, and OCI MySQL HeatWave.

## Download

- **Linux / AIX / macOS**: [dma-collector-mysql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-linux.zip)
- **Windows**: [dma-collector-mysql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The MySQL collector writes pipe-delimited (`|`) `dma__mysql_*.csv` files and `dma_manifest.json`. It gathers global variables, status counters, storage engines (`InnoDB`, `MyRocks`, `Aria`), schemas, tables, columns, indexes, constraints, partitions, routines, `performance_schema` wait and statement summaries, and OS or cloud telemetry. MariaDB is detected automatically.

| Feature | Specification |
| :--- | :--- |
| **Supported Engines** | MySQL Community & Enterprise (5.6–9.x), MariaDB (10.3–11.x), Percona Server, Cloud SQL for MySQL, Amazon RDS & Aurora MySQL, Azure Database for MySQL Flexible Server, and OCI MySQL HeatWave |
| **Script Platforms** | Linux / AIX / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client Tool** | `mysql` or `mariadb` CLI |
| **Workload Telemetry** | Single-shot delta sampling (`--min-delta-seconds 5`), optional multi-sample `--sample-duration` over `GLOBAL_STATUS`, and `performance_schema` wait, memory, and statement digest summaries |
| **Host, Cloud & Prometheus Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), optional `--prometheus-url` (`mysqld_exporter` & `node_exporter` / Percona PMM), local or `--vm-user` SSH OS ring-buffer history (`host_history`, Bash only), live host counters, and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Least-Privilege Read-Only User Setup

Run the bundled `./create-user.sh` or `.\create-user.ps1` helper (or source `grants/create_collection_user.sql` directly) and validate access with `grants/precheck.sql` or `--precheck` (see `REQUIRED_PRIVILEGES.md` inside the archive):

```sql
CREATE USER 'dma_collector'@'%' IDENTIFIED BY '<strong_password>';
GRANT PROCESS, REPLICATION CLIENT ON *.* TO 'dma_collector'@'%';
GRANT SELECT ON performance_schema.* TO 'dma_collector'@'%';
GRANT SELECT ON sys.* TO 'dma_collector'@'%';
```

The packaged `grants/create_collection_user.sql` script also grants read-only `SELECT` on specific `mysql.*` catalog tables (`mysql.user`, `mysql.rds_configuration`, `mysql.slave_master_info`, `mysql.innodb_index_stats`) where allowed by the host environment, plus MariaDB 10.5+ replication monitoring privileges (`BINLOG MONITOR`, `REPLICA MONITOR`, `SLAVE MONITOR`). Global `SELECT ON *.*` and `SHOW VIEW` are not required.

## Running the Collection

::::{tab-set}

:::{tab-item} Linux / AIX / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-mysql-linux.zip -d dma-mysql
cd dma-mysql
./collect-data.sh \
  --host mysql-prod.example.com \
  --port 3306 \
  --user dma_collector \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

To collect Prometheus or Percona PMM metrics (`mysqld_exporter` + `node_exporter`), pass `--prometheus-url https://pmm.example.com:9090` (with optional `PROMETHEUS_TOKEN` and `--prometheus-instance`). To collect OS ring-buffer history from a remote Linux or AIX host over SSH, pass `--vm-user <os_user>`.

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-mysql-windows.zip -DestinationPath .\dma-mysql
cd .\dma-mysql
.\collect-data.ps1 `
  -HostName "mysql-prod.example.com" `
  -Port 3306 `
  -User "dma_collector" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

## De-Identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize schema, table, column, index, routine, and hostname identifiers before packaging while keeping `mysql`, `information_schema`, `performance_schema`, and `sys` readable.
