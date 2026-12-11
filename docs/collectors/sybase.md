# SAP ASE (Sybase) Collector

The DMA SAP Adaptive Server Enterprise (SAP ASE) collector targets **SAP ASE 15.0 through 16.0** (Enterprise, Cluster, Express, and Developer Editions). `collect-data.sh` runs on Linux, AIX, Solaris, and HP-UX, while `collect-data.ps1` runs on Windows PowerShell 5.1+, using SAP Open Client `isql`.

## Download

- **Linux / UNIX (AIX, Solaris, HP-UX)**: [dma-collector-sybase-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-linux.zip)
- **Windows**: [dma-collector-sybase-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The SAP ASE collector writes pipe-delimited (`|`) CSV files and `dma_manifest.json`. It captures server configuration, devices and segments, data caches, tables, columns, indexes, procedural construct counts (`source_details`), and MDA (`mon*`) telemetry without exporting table rows or raw SQL text.

| Deployment | Editions and versions | Notes |
| :--- | :--- | :--- |
| **SAP ASE on Linux / UNIX (AIX, Solaris, HP-UX) / Windows** | 15.0, 15.5, 15.7, 16.0 (Enterprise, Cluster, Express, and Developer Editions) | Full catalog, MDA (`mon*`) monitoring, and local or remote OS telemetry |
| **SAP ASE on Cloud IaaS VMs** | Compute Engine, AWS EC2, Azure VMs, OCI Compute | Supports `--cloud-metrics auto` (30-day default via `--cloud-days 30`; see {doc}`../telemetry/cloud_metrics`) |

## Read-only user setup

Run `./create-user.sh` on Linux/UNIX or `.\create-user.ps1` on Windows to create a read-only login with `mon_role` (use `./drop-user.sh` or `.\drop-user.ps1` to remove it). Both scripts add `dma_collector` to `master`, grant `master..sys*` `SELECT` permissions, and grant `dbo.syscomments` and `dbo.sysencryptionkeys` across every accessible user database.

You can also run `grants/create_collection_user.sql` manually and validate privileges with `--precheck` or `grants/precheck.sql` (see `REQUIRED_PRIVILEGES.md` inside the archive). When running `grants/create_collection_user.sql` manually, uncomment and run the per-database block in each user database.

```sql
USE master
go
sp_addlogin dma_collector, '<StrongPasswordHere>', master
go
sp_role 'grant', mon_role, dma_collector
go
```

Enable MDA monitoring on the SAP ASE server:

```sql
sp_configure 'enable monitoring', 1
go
sp_configure 'wait event timing', 1
go
sp_configure 'per object statistics active', 1
go
sp_configure 'statement statistics active', 1
go
sp_configure 'SQL batch capture', 1
go
EXEC sp_configure 'max SQL text monitored', 4096
go
```

Wait-event and object-activity counters in MDA tables accumulate since server start or the last counter reset. If MDA monitoring is disabled (`enable monitoring = 0`), the collector logs a warning and uses catalog metadata for capacity and configuration sizing.

## Run the collector

Transfer the ZIP to a host where `$SYBASE` and SAP Open Client `isql` are installed. Extract the archive, validate access with `--precheck` (or `-Precheck`), and run the collector:

::::{tab-set}

:::{tab-item} Linux / UNIX
:sync: linux

```bash
unzip dma-collector-sybase-linux.zip -d dma-sybase
cd dma-sybase
export DMA_SYBASE_PASSWORD="<strong_password>"
./collect-data.sh \
  --host ase-prod.example.com \
  --port 5000 \
  --user dma_collector \
  --database master \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

:::

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-sybase-windows.zip -DestinationPath .\dma-sybase
cd .\dma-sybase
Unblock-File .\*.ps1, .\*.psm1
$env:DMA_SYBASE_PASSWORD = "<strong_password>"
.\collect-data.ps1 `
  -HostName "ase-prod.example.com" `
  -Port 5000 `
  -User "dma_collector" `
  -Database "master" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

Pass `--host` and `--port` for direct connections, or pass `--server-name ASE_PROD` (with optional `--interfaces`) to connect through an existing `$SYBASE/interfaces` or `sql.ini` entry instead, which ignores `--host` and `--port`.

### Standalone script flags

| Linux / UNIX flag | Windows parameter | Description |
| :--- | :--- | :--- |
| `-h`, `--host` | `-HostName`, `-h`, `--host` | SAP ASE hostname or IP address (default `localhost`) |
| `-p`, `-P`, `--port` | `-Port`, `-p`, `--port` | SAP ASE TDS listener port (default `5000`) |
| `-S`, `--server-name` | `-ServerName`, `-S`, `--server-name` | Logical server entry in `$SYBASE/interfaces` or `sql.ini` |
| `-I`, `--interfaces` | `-Interfaces`, `-I`, `--interfaces` | Explicit path to `interfaces` or `sql.ini` file |
| `-d`, `--database` | `-Database`, `-d`, `--database` | Initial connection database (default `master`) |
| `-u`, `--user` | `-User`, `-u`, `--user` | Database login (default `sa`; password read from `DMA_SYBASE_PASSWORD`, `SYBASE_PASSWORD`, or prompt) |
| `-J`, `--charset` | `-Charset`, `-J`, `--charset` | Client character set passed to `isql -J` (default `utf8`) |
| `--database-filter` | `-DatabaseFilter`, `--database-filter` | Comma-separated exact user database names to collect |
| `--vm-user` | `-VmUser`, `--vm-user` | SSH username for remote host hardware and ring-buffer collection |
| `--sample-interval` | `-SampleInterval`, `--sample-interval` | Sampling interval from `1m` to `1h` (default `10m`) |
| `--sample-duration` | `-SampleDuration`, `--sample-duration` | Total sampling duration from interval to `31d` (default `0`, single-shot) |
| `--min-delta-seconds` | `-MinDeltaSeconds`, `--min-delta-seconds` | Minimum single-shot workload delta window in seconds (default `5`; `0` disables) |
| `--cloud-metrics` | `-CloudMetrics`, `--cloud-metrics` | Cloud telemetry mode: `auto` (default), `aws`, `azure`, `gcp`, `oci`, `prometheus`, `off`, or `none` |
| `--cloud-days` | `-CloudDays`, `--cloud-days` | Cloud and OS ring-buffer lookback window in days (default `30`) |
| `--prometheus-url` | `-PrometheusUrl`, `--prometheus-url` | Prometheus or exporter base URL for time-series host metrics |
| `--precheck` | `-Precheck`, `--precheck` | Run non-destructive connectivity and privilege prechecks |
| `--mask` | `-Mask`, `--mask` | De-identify sensitive identifiers in the output archive via HMAC-SHA256 |

## Collected datasets

Every SAP ASE collection archive contains `dma_manifest.json` and pipe-delimited CSV datasets:

| Dataset ID | Scope | Source catalogs / MDA views | Purpose |
| :--- | :--- | :--- | :--- |
| `instance_details` | Server | `master..syslisteners`, `master..monState`, `@@version`, `@@maxpagesize`, `@@servername` | Instance banner, version, edition, logical page size, character set, sort order, platform, and startup time |
| `settings` | Server | `master..sysconfigures`, `master..syscurconfigs` | Configured vs. active runtime parameters and memory allocations |
| `database_details` | Server | `master..sysdatabases`, `master..sysusages`, `master..syslogins`, `master..monOpenDatabases` | Per-database allocated and used data/log bytes, durability, IMDB, compression, encryption, and log dump state |
| `device_and_segment_details` | Server | `master..sysdevices`, `master..sysusages`, `master..sysdatabases` | Database devices (2 KiB virtual pages), `sysusages` segment fragments, `dsync`, `directio`, and mirroring |
| `data_cache_details` | Server | `master..monDataCache`, `master..monCachePool`, `master..monProcedureCache`, `master..monStatementCache` | Named data caches, buffer pools, procedure cache, and statement cache allocations and hit counters |
| `table_details` | Per-DB | `<db>..sysobjects`, `sysusers`, `syscolumns`, `syspartitions`, `syssegments` | User tables, lock schemes (`allpages`, `datapages`, `datarows`), space usage, CIS proxy flags, compression, encryption, partitioning, and custom segments |
| `data_types` | Per-DB | `<db>..sysobjects`, `sysusers`, `syscolumns`, `systypes` | Table columns, physical/UDT data types, identity, computed, encrypted columns, and bound rules/defaults |
| `index_details` | Per-DB | `<db>..sysobjects`, `sysusers`, `sysindexes`, `syssegments`, `syspartitions` | Clustered/nonclustered indexes, function-based indexes, local partitioning, and APL-adjusted index space |
| `table_constraints` | Per-DB | `<db>..sysobjects`, `sysusers`, `sysindexes`, `sysreferences`, `sysconstraints`, `syscomments` | Primary key, unique, foreign key (including cross-database `frgndbname`), and check constraints |
| `schema_objects` | Per-DB | `<db>..sysobjects`, `sysusers`, `systypes`, `syscomments`, `master..sysservers` | Views, procedures, SQLJ/extended routines, functions, triggers, standalone rules/defaults/UDTs, and CIS remote servers |
| `users` | Server | `master..syslogins`, `master..syssrvroles`, `master..sysloginroles`, `master..sysobjects` | Server logins (including lock status), server roles, role memberships, and column encryption keys |
| `connections` | Server | `master..sysprocesses`, `master..sysdatabases` | Aggregated client session, program, and blocking counts |
| `perf_counters_mda_live` | Sampling | `master..monState`, `monEngine`, `monThread`, `monNetworkIO`, `monDataCache`, `monProcedureCache` | Sampled instance, engine, thread, cache, memory, ULC redo, and network counters |
| `perf_waits_mda_live` | Sampling | `master..monSysWaits`, `monWaitEventInfo`, `monWaitClassInfo` | Sampled server wait events and cumulative wait time |
| `perf_device_io_mda_live` | Sampling | `master..monDeviceIO`, `monIOQueue`, `master..sysdevices`, `master..sysusages` | Sampled device and I/O queue read/write counters |
| `perf_object_activity_mda_live` | Server | `master..monOpenObjectActivity`, `master..sysdatabases` | Per-database and per-object logical/physical reads, writes, DML row operations, and lock waits |
| `perf_statements_mda_live` | Server | `master..monCachedStatement` | Cached statement execution counts, CPU/elapsed time, and logical/physical reads (no raw SQL text) |
| `source_details` | Per-DB | `<db>..sysobjects`, `sysusers`, `syscomments` | Per-object Sybase T-SQL procedural and SQL feature counts |
| `backups` | Host (Bash local only) | `$SYBASE/$SYBASE_ASE/dumphist` | Database and transaction log dump intervals; runs only when `collect-data.sh` executes locally on the ASE host (skipped on Windows and SSH runs) |
| `db_machine_specs` | Host | Local or SSH OS probe | Physical cores, sockets, logical CPUs, total RAM, OS distribution, and CPU architecture |
| `cloud_metrics` | Cloud API | Cloud Monitoring / CloudWatch / Azure Monitor / OCI Monitoring | Default 30-day 5-minute cloud control-plane telemetry ({doc}`../telemetry/cloud_metrics`) |
| `host_counters` | Sampling (Host) | Local OS counters | Sampled OS CPU, memory, disk IOPS/throughput, and network counters |
| `host_history` | Host (Bash only) | `sadf -d -U` / `topasout -R detailed` | Historical OS CPU, memory, and disk I/O ring-buffer time series on Linux and AIX only (skipped on Solaris, HP-UX, and Windows); upload {doc}`../telemetry/host_perf_metrics_csv` separately or bundle it for DMA ingestion |

## De-identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize database, schema, table, column, index, routine, device, user, path, IP, MAC, and host identifiers before packaging. Built-in ASE system databases and roles (`master`, `model`, `tempdb`, `sybsystemdb`, `sybsystemprocs`, `sybmgmtdb`, `sybsecurity`, `dbccdb`, `saptools`, `dbo`, `sa`, and `mon_role`) stay readable.
