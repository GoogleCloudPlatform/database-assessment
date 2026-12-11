# SAP ASE (Sybase) Collector

The DMA SAP Adaptive Server Enterprise (SAP ASE) collector provides standalone offline collection scripts (`collect-data.sh` on Linux, AIX, Solaris, and HP-UX, and `collect-data.ps1` on Windows PowerShell 5.1+) using SAP Open Client `isql` for **SAP ASE 15.0 through 16.0 SP04**.

## Download

- **Linux / AIX / Solaris**: [dma-collector-sybase-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-linux.zip)
- **Windows**: [dma-collector-sybase-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Supported Platforms & Prerequisites

| Deployment | Editions & Versions | Notes |
| :--- | :--- | :--- |
| **SAP ASE on Linux / UNIX (AIX, Solaris, HP-UX) / Windows** | 15.0, 15.5, 15.7, 16.0 (SP02–SP04), Express & Developer Editions | Full catalog, MDA (`mon*`) monitoring, and local/remote OS telemetry |
| **SAP ASE on Cloud IaaS VMs** | Compute Engine, AWS EC2, Azure VMs, OCI Compute | Supports `--cloud-metrics auto` (30-day default via `--cloud-days 30` — {doc}`../telemetry/cloud_metrics`) |

### Required Database Roles & Permissions

Connect with a dedicated read-only login granted **`mon_role`** so the collector can read system catalogs and Monitoring and Diagnostic (`mon*`) tables:

```sql
USE master
go
sp_addlogin dma_collector, '<StrongPasswordHere>', master
go
sp_role 'grant', mon_role, dma_collector
go
```

Ensure MDA monitoring is enabled on the SAP ASE server:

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
```

Wait-event and object-activity counters in MDA tables accumulate since server start or counter reset. If MDA monitoring is disabled (`enable monitoring = 0`), the collector logs a warning and falls back to catalog-based capacity and configuration sizing.

Every packaged archive includes `grants/create_collection_user.sql` (including `master..syscharsets` and user-database catalog grants), `grants/precheck.sql` (connectivity, `mon_role`, and `sp_configure` verification), and `REQUIRED_PRIVILEGES.md`.

## Running the Collection

Transfer the ZIP to a host where `$SYBASE` and SAP Open Client `isql` are available, extract it, validate connectivity with `--precheck`, and run the collector:

::::{tab-set}

:::{tab-item} Linux / AIX / Solaris (Bash / ksh93)
:sync: linux

```bash
unzip dma-collector-sybase-linux.zip -d dma-sybase
cd dma-sybase
export DMA_SYBASE_PASSWORD="<strong_password>"
./collect-data.sh \
  --host ase-prod.example.com \
  --port 5000 \
  --server-name ASE_PROD \
  --user dma_collector \
  --database master \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-sybase-windows.zip -DestinationPath .\dma-sybase
cd .\dma-sybase
$env:DMA_SYBASE_PASSWORD = "<strong_password>"
.\collect-data.ps1 `
  -HostName "ase-prod.example.com" `
  -Port 5000 `
  -ServerName "ASE_PROD" `
  -User "dma_collector" `
  -Database "master" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

### Standalone Script Flags

| Linux Flag | Windows Parameter | Description |
| :--- | :--- | :--- |
| `-h`, `--host` | `-h`, `--host`, `-HostName` | SAP ASE hostname or IP address (default `localhost`) |
| `-p`, `-P`, `--port` | `-p`, `--port`, `-Port` | SAP ASE TDS listener port (default `5000`) |
| `-S`, `--server-name` | `-S`, `--server-name`, `-ServerName` | Logical server entry in `$SYBASE/interfaces` or `sql.ini` |
| `-I`, `--interfaces` | `-I`, `--interfaces`, `-Interfaces` | Explicit path to `interfaces` or `sql.ini` file |
| `-d`, `--database` | `-d`, `--database`, `-Database` | Initial connection database (default `master`) |
| `-u`, `--user` | `-u`, `--user`, `-User` | Database login (`DMA_SYBASE_PASSWORD` read from env or prompt) |
| `--database-filter` | `--database-filter`, `-DatabaseFilter` | Comma-separated exact user database names to collect |
| `--sample-interval` | `--sample-interval` | Sampling interval from `1m` to `1h` (default `10m`) |
| `--sample-duration` | `--sample-duration` | Total sampling duration from interval to `31d` (default `0`, single-shot) |
| `--min-delta-seconds` | `--min-delta-seconds` | Minimum single-shot workload delta window in seconds (default `5`; `0` disables) |
| `--cloud-metrics` | `--cloud-metrics` | Cloud telemetry mode: `auto` (default), `aws`, `gcp`, `azure`, `oci`, `atlas`, `off` |
| `--cloud-days` | `--cloud-days` | Cloud and OS ring-buffer lookback window in days (default `30`) |
| `--precheck` | `--precheck` | Run non-destructive connectivity and privilege prechecks |
| `--mask` | `--mask`, `-Mask` | De-identify sensitive identifiers in the output archive via HMAC-SHA256 |

## Collected Datasets

Every SAP ASE collection archive contains `dma_manifest.json` and pipe-delimited CSV datasets:

| Dataset ID | Scope | Source Catalogs / MDA Views | Purpose |
| :--- | :--- | :--- | :--- |
| `instance_details` | Server | `master..syslisteners`, `master..monState`, `@@version`, `@@maxpagesize`, `@@servername` | Instance banner, version, edition, logical page size, character set, sort order, platform, and startup time |
| `settings` | Server | `master..sysconfigures`, `master..syscurconfigs` | Configured vs. active runtime parameters and memory allocations |
| `database_details` | Server | `master..sysdatabases`, `master..sysusages`, `master..syslogins`, `master..monOpenDatabases` | Per-database allocated/used data and log bytes, durability, IMDB, compression, encryption, and log dump state |
| `device_and_segment_details` | Server | `master..sysdevices`, `master..sysusages`, `master..sysdatabases` | Database devices (2 KiB virtual pages), `sysusages` segment fragments, `dsync`, `directio`, and mirroring |
| `data_cache_details` | Server | `master..monDataCache`, `master..monCachePool`, `master..monProcedureCache`, `master..monStatementCache` | Named data caches, buffer pools, procedure cache, and statement cache allocations and hit counters |
| `table_details` | Per-DB | `<db>..sysobjects`, `sysusers`, `syscolumns`, `syspartitions`, `syssegments` | User tables, lock schemes (`allpages`/`datapages`/`datarows`), space usage, CIS proxy flags, compression, encryption, partitioning, and custom segments |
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
| `backups` | Host | `$SYBASE/$SYBASE_ASE/dumphist` | Optional on-host database and transaction log dump intervals |
| `db_machine_specs` | Host | Local or SSH OS probe | Physical cores, sockets, logical CPUs, total RAM, OS distribution, and CPU architecture |
| `cloud_metrics` | Cloud API | Cloud Monitoring / CloudWatch / Azure Monitor / OCI Monitoring | Default 30-day 5-minute cloud control-plane telemetry ({doc}`../telemetry/cloud_metrics`) |
| `host_counters` | Sampling (Host) | Local OS counters | Sampled OS CPU, memory, disk IOPS/throughput, and network counters |
| `host_history` | Host | `sadf -d -U` / `topasout -R detailed` | Historical OS CPU, memory, and disk I/O ring-buffer time series (or optional {doc}`../telemetry/host_perf_metrics_csv`) |
