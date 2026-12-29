# MySQL & MariaDB

The DMA MySQL and MariaDB collector provides standalone offline scripts (`collect-data.sh` on Linux, AIX, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+). It supports MySQL 5.6–9.x, MariaDB 10.3–11.x, Percona Server, Cloud SQL, Amazon RDS and Aurora, Azure Database for MySQL, and OCI MySQL HeatWave.

## Download

- **Linux / AIX / macOS**: [dma-collector-mysql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-linux.zip)
- **Windows**: [dma-collector-mysql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

## Overview

The MySQL collector writes pipe-delimited (`|`) `dma__mysql_*.csv` files and `dma_manifest.json`. It gathers global variables, status counters, storage engines (`InnoDB`, `MyRocks`, `Aria`), schemas, tables, columns, indexes, constraints, partitions, and routines. It also collects `performance_schema` wait and statement summaries and OS or cloud telemetry. MariaDB is detected automatically.

| Feature | Specification |
| :--- | :--- |
| **Supported Engines** | MySQL Community & Enterprise (5.6–9.x), MariaDB (10.3–11.x), Percona Server, Cloud SQL for MySQL, Amazon RDS & Aurora MySQL, Azure Database for MySQL Flexible Server, and OCI MySQL HeatWave |
| **Script Platforms** | Linux / AIX / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client Tool** | `mysql` CLI (`mariadb` installations without a `mysql` binary must put a `mysql` symlink on `PATH`) |
| **Workload Telemetry** | Single-shot delta sampling (`--min-delta-seconds 5`), optional multi-sample `--sample-duration` over `GLOBAL_STATUS`, and `performance_schema` wait, memory, and statement digest summaries |
| **Host, Cloud & Prometheus Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), optional `--prometheus-url` / `-PrometheusUrl` (`mysqld_exporter` & `node_exporter` / Percona PMM), local or `--vm-user` SSH OS ring-buffer history (`host_history`, Bash only), live host counters (`-VmUser` and `-HostSpecCim` for remote specs in PowerShell), and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Read-only user setup

Run `./create-user.sh` or `.\create-user.ps1`, or source `grants/create_collection_user.sql` directly. Validate access with `--precheck` or `grants/precheck.sql`, and remove the user later with `./drop-user.sh`, `.\drop-user.ps1`, or `grants/drop_collection_user.sql`. See `REQUIRED_PRIVILEGES.md` inside the archive for details.

```sql
CREATE USER 'dma_collector'@'%' IDENTIFIED BY '<strong_password>';
GRANT PROCESS, REPLICATION CLIENT ON *.* TO 'dma_collector'@'%';
GRANT SELECT ON performance_schema.* TO 'dma_collector'@'%';
```

The `grants/create_collection_user.sql` script optionally grants `SELECT ON sys.*` and read-only `SELECT` on specific `mysql.*` catalog tables (`mysql.user`, `mysql.rds_configuration`, `mysql.slave_master_info`, `mysql.innodb_index_stats`) when the host allows it. On MariaDB 10.5+, it grants replication monitoring privileges (`BINLOG MONITOR`, `REPLICA MONITOR`, `SLAVE MONITOR`). Global `SELECT ON *.*` and `SHOW VIEW` are not required.

## Run the collector

::::{tab-set}

:::{tab-item} Linux / macOS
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

:::

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-mysql-windows.zip -DestinationPath .\dma-mysql
cd .\dma-mysql
Unblock-File .\*.ps1, .\*.psm1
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

To collect Prometheus or Percona PMM metrics (`mysqld_exporter` and `node_exporter`), pass `--prometheus-url https://pmm.example.com:9090` (`-PrometheusUrl` in PowerShell). You can also set `PROMETHEUS_TOKEN` and `--prometheus-instance` when needed.

For **OCI MySQL HeatWave**, pass `--oci-compartment-id <ocid>` (`-OciCompartmentId` in PowerShell) or `--cloud-resource-id <ocid>` because MySQL catalogs do not expose an OCI resource OCID (see {doc}`../telemetry/cloud_metrics`).

For remote Linux or AIX hosts, pass `--vm-user <os_user>` (`-VmUser <os_user>` in PowerShell) to gather hardware specs over SSH. Bash (`collect-data.sh`) also gathers OS ring-buffer history (`host_history`) over SSH. On Windows, pass `-HostSpecCim` to collect hardware specs from remote Windows hosts over CIM.

## De-identification

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize identifiers before packaging. This masks database, table, column, index, routine, user, path, IP, MAC, `server_uuid`, and host identifiers. Built-in system schemas (`mysql`, `information_schema`, `performance_schema`, `sys`) and built-in accounts stay readable.
