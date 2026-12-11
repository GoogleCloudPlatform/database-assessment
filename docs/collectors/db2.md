# IBM Db2 Collector

The DMA IBM Db2 collector supports **IBM Db2 LUW** 10.5–12.1+, Db2 Warehouse, Db2 pureScale, Db2 DPF, Amazon RDS for Db2, and IBM Cloud Db2. Run `collect-data.sh` on Linux, AIX, Solaris, or macOS, or `collect-data.ps1` on Windows PowerShell 5.1+. Db2 for z/OS and Db2 for i are not supported.

## Download

- **Linux / UNIX / macOS**: [dma-collector-db2-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-db2-linux.zip)
- **Windows**: [dma-collector-db2-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-db2-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The Db2 collector writes pipe-delimited (`|`) `dma__db2_*.csv` files and `dma_manifest.json`. It captures catalog metadata, `DBMCFG` and `DBCFG` settings, `REG_VARIABLES`, buffer pools, tablespaces, tables, columns, and indexes. It also collects enterprise feature flags, procedural construct counts (`source_details`), and `MON_GET_*` telemetry without exporting table rows or raw SQL text.

| Feature | Specification |
| :--- | :--- |
| **Supported engines** | IBM Db2 for LUW (10.5, 11.1, 11.5, 12.1+), Db2 pureScale, Db2 DPF, Db2 Warehouse, Amazon RDS for Db2, IBM Cloud Db2 |
| **Script platforms** | Linux, AIX, Solaris, and macOS (`collect-data.sh`); Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client tool** | `db2` Command Line Processor |
| **Workload and host telemetry** | `MON_GET_*` delta sampling (`--min-delta-seconds 5`), local `host_counters`, `host_history` (Bash only via local or `--vm-user` SSH on Linux `sadf` and AIX `topasout -R detailed`), and `--prometheus-url` |
| **Cloud telemetry** | Enabled by default (`--cloud-metrics auto`, 30-day lookback; disable with `--cloud-metrics off`): AWS CloudWatch, Google Cloud Monitoring, Azure Monitor ({doc}`../telemetry/cloud_metrics`) |
| **Custom host telemetry** | Optional `host_perf_metrics.csv` ({doc}`../telemetry/host_perf_metrics_csv`) |

On Windows, `collect-data.ps1` always skips `host_history` and runs `host_counters` locally only. The `--prometheus-url` flag works on both Linux/UNIX and Windows.

## Read-only user setup

Create an OS or LDAP user named `dma_collector` and add it to the group configured in `SYSMON_GROUP` (for example, `dma_mon`). Set that instance parameter with `db2 "UPDATE DBM CFG USING SYSMON_GROUP dma_mon"`.

Run `./create-user.sh` on Linux/UNIX or `.\create-user.ps1` on Windows to apply database grants (use `./drop-user.sh` or `.\drop-user.ps1` to remove them). You can also run `grants/create_collection_user.sql` manually and validate privileges with `--precheck` or `grants/precheck.sql` (see `REQUIRED_PRIVILEGES.md` inside the archive).

```{note}
`grants/create_collection_user.sql` enables `GRANT DATAACCESS ON DATABASE` by default. To keep only explicit read grants without `DATAACCESS`, run `./create-user.sh --least-privilege`, run `.\create-user.ps1 -LeastPrivilege`, or comment out `GRANT DATAACCESS` in the SQL file.
```

```sql
-- Connect as SECADM / DBADM on the target Db2 LUW database
CONNECT TO PRODDB;

GRANT CONNECT ON DATABASE TO USER dma_collector;

-- Enabled by default in grants/create_collection_user.sql; omit with --least-privilege or -LeastPrivilege:
GRANT DATAACCESS ON DATABASE TO USER dma_collector;

-- Explicit least-privilege catalog, admin view, and monitor grants
GRANT SELECT ON SYSCAT.TABLES TO USER dma_collector;
GRANT SELECT ON SYSCAT.COLUMNS TO USER dma_collector;
GRANT SELECT ON SYSCAT.INDEXES TO USER dma_collector;
GRANT SELECT ON SYSCAT.TABCONST TO USER dma_collector;
GRANT SELECT ON SYSCAT.REFERENCES TO USER dma_collector;
GRANT SELECT ON SYSCAT.CHECKS TO USER dma_collector;
GRANT SELECT ON SYSCAT.DATAPARTITIONS TO USER dma_collector;
GRANT SELECT ON SYSCAT.DATAPARTITIONEXPRESSION TO USER dma_collector;
GRANT SELECT ON SYSCAT.BUFFERPOOLS TO USER dma_collector;
GRANT SELECT ON SYSCAT.TABLESPACES TO USER dma_collector;
GRANT SELECT ON SYSCAT.ROUTINES TO USER dma_collector;
GRANT SELECT ON SYSCAT.TRIGGERS TO USER dma_collector;
GRANT SELECT ON SYSCAT.VIEWS TO USER dma_collector;
GRANT SELECT ON SYSCAT.SEQUENCES TO USER dma_collector;
GRANT SELECT ON SYSCAT.XSROBJECTS TO USER dma_collector;
GRANT SELECT ON SYSCAT.WRAPPERS TO USER dma_collector;
GRANT SELECT ON SYSCAT.SERVERS TO USER dma_collector;
GRANT SELECT ON SYSCAT.NICKNAMES TO USER dma_collector;
GRANT SELECT ON SYSCAT.CONTROLS TO USER dma_collector;
GRANT SELECT ON SYSCAT.SECURITYPOLICIES TO USER dma_collector;
GRANT SELECT ON SYSCAT.AUDITPOLICIES TO USER dma_collector;
GRANT SELECT ON SYSCAT.DBAUTH TO USER dma_collector;
GRANT SELECT ON SYSCAT.ROLES TO USER dma_collector;

GRANT SELECT ON SYSIBMADM.ENV_INST_INFO TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.ENV_SYS_INFO TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.ENV_FEATURE_INFO TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.DBMCFG TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.DBCFG TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.REG_VARIABLES TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.TBSP_UTILIZATION TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.ADMINTABINFO TO USER dma_collector;
GRANT SELECT ON SYSIBMADM.DB_HISTORY TO USER dma_collector;

GRANT EXECUTE ON FUNCTION SYSPROC.MON_GET_DATABASE TO USER dma_collector;
GRANT EXECUTE ON FUNCTION SYSPROC.MON_GET_BUFFERPOOL TO USER dma_collector;
GRANT EXECUTE ON FUNCTION SYSPROC.MON_GET_PKG_CACHE_STMT TO USER dma_collector;
GRANT EXECUTE ON FUNCTION SYSPROC.MON_GET_HADR TO USER dma_collector;
GRANT EXECUTE ON FUNCTION SYSPROC.MON_GET_TRANSACTION_LOG TO USER dma_collector;
GRANT EXECUTE ON FUNCTION SYSPROC.MON_GET_TABLE TO USER dma_collector;

CONNECT RESET;
```

## Run the collector

::::{tab-set}

:::{tab-item} Linux / UNIX
:sync: linux

```bash
unzip dma-collector-db2-linux.zip -d dma-db2
cd dma-db2
./collect-data.sh \
  --database PRODDB \
  --user dma_collector \
  --collection-tag prod-batch-1 \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

Pass `--vm-user <os_user>` to collect OS ring-buffer history from a remote Linux or AIX host over SSH.

:::

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-db2-windows.zip -DestinationPath .\dma-db2
cd .\dma-db2
Unblock-File .\*.ps1, .\*.psm1
.\collect-data.ps1 `
  -Database "PRODDB" `
  -User "dma_collector" `
  -CollectionTag "prod-batch-1" `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

- **Remote targets**: Both scripts automatically run `db2 CATALOG TCPIP NODE` and `CATALOG DATABASE`, then uncatalog them on exit. The local OS user needs authority to update the local Db2 client directory (`CATALOG_NOAUTH=YES` or local instance authority).
- **Passwords and defaults**: Bash has no `--password` flag. It reads `DMA_DB2_PASSWORD`, `DB2_PASSWORD`, or prompts in a terminal. Bash requires `--database` and defaults `--instance-name` to `$DB2INSTANCE` or `db2inst1`.
- **Windows behavior**: PowerShell accepts `-Password` or those same environment variables. It defaults `-Database` to `SAMPLE` and `-InstanceName` to `DB2`, and relaunches under `db2cmd.exe` if `$env:DB2CLP` is unset.

## Collected datasets

Every Db2 collection archive includes `dma_manifest.json` with SHA-256 checksums and pipe-delimited (`|`) UTF-8 `dma__db2_*.csv` files:

| Query ID | Output file | Scope | Description |
| :--- | :--- | :--- | :--- |
| `database_details` | `dma__db2_database_details.csv` | Core | Instance, OS, CPU/RAM hardware, DPF partitions, pureScale members, codeset/collation, Oracle compatibility flags, storage summary, and active log summary |
| `settings` | `dma__db2_settings.csv` | Core | Instance (`DBMCFG`), database (`DBCFG`), and registry (`REG_VARIABLES`) configuration parameters |
| `bufferpool_details` | `dma__db2_bufferpool_details.csv` | Core (Sampled) | Buffer pool configurations, page sizes, and hit-ratio telemetry |
| `tablespace_details` | `dma__db2_tablespace_details.csv` | Core | Tablespace definitions (`SMS`/`DMS`, automatic storage, page size) and allocated, used, and free pages |
| `table_details` | `dma__db2_table_details.csv` | Core | User tables, MQT attributes, partitioning, DPF hash keys, MDC/ITC dimensions, BLU columnar organization, compression, temporal periods, RCAC flags, and sizes |
| `data_types` | `dma__db2_data_types.csv` | Core | Column data types (`DECFLOAT`, `GRAPHIC`, `XML`, `VECTOR`, `FOR BIT DATA`), identity/generated flags, and temporal markers |
| `index_details` | `dma__db2_index_details.csv` | Core | Relational, MDC block/dimension, and XML path/region index definitions, `INCLUDE` columns, compression, and expression keys |
| `table_constraints` | `dma__db2_table_constraints.csv` | Core | Primary, unique, foreign key, check, and informational constraints |
| `schema_objects` | `dma__db2_schema_objects.csv` | Core | Routines, triggers, views, sequences, MQTs, federation wrappers/servers/nicknames, and XML Schema Repository (`XSR`) objects |
| `users` | `dma__db2_users.csv` | Core | `SYSCAT.DBAUTH` database authorities (`DBADM`, `SECADM`, `DATAACCESS`, `LOAD`), RCAC row permissions and column masks, LBAC policies, audit policies, and roles |
| `database_features` | `dma__db2_database_features.csv` | Core | Feature usage (`PURESCALE`, `DPF`, `HADR`, `BLU_COLUMNAR`, `ADVANCED_COMPRESSION`, `ORACLE_COMPATIBILITY`, `RCAC_LBAC`, `FEDERATION`, `PUREXML_TEMPORAL`, and `ENV_FEATURE_INFO`) |
| `replication` | `dma__db2_replication.csv` | Core | HADR role, state, sync mode, and log gap bytes from `MON_GET_HADR` and `DB2_HADR_ROS` |
| `log_archive_history` | `dma__db2_log_archive_history.csv` | Core | 30-day transaction log archive and recovery history (`SYSIBMADM.DB_HISTORY`) for hourly log rates |
| `perf_counters_live` | `dma__db2_perf_counters_live.csv` | Core (Sampled) | Commits, rollbacks, `SELECT`/DML rates, buffer pool reads/writes, sort overflows, deadlocks, and CPU/wait times |
| `perf_statements_live` | `dma__db2_perf_statements_live.csv` | Core | Top 200 package cache statements by CPU time with SQL dialect feature flags (no raw SQL text) |
| `perf_waits_live` | `dma__db2_perf_waits_live.csv` | Core (Sampled) | Wait-time breakdown across lock, log disk, buffer pool, direct I/O, DPF FCM, and pureScale CF subsystems |
| `perf_object_activity_live` | `dma__db2_perf_object_activity_live.csv` | Core (Sampled) | Per-table read/write/lock activity, table scans, and lock escalation hotspots |
| `source_details` | `dma__db2_source_details.csv` | Core | Per-object procedural construct counts across routines, triggers, and views |
| `db_machine_specs` | `dma__db2_db_machine_specs.csv` | Host | Host CPU sockets, cores, threads, OS memory, and local disk capacity |
| `host_counters` | `dma__db2_host_counters.csv` | Host (Sampled) | Sampled OS CPU, memory, swap, disk I/O, and network counters |
| `host_history` | `dma__db2_host_history.csv` | Host (Bash only) | 30-day OS ring-buffer history from Linux `sysstat`/`sadf` or IBM AIX `topasout -R detailed` (local or `--vm-user` SSH; skipped on Windows) |
| `cloud_metrics` | `dma__db2_cloud_metrics.csv` | Cloud | Default 30-day cloud control-plane telemetry from AWS CloudWatch, Google Cloud Monitoring, or Azure Monitor |

## De-identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize schemas, tables, columns, indexes, routines, and hostnames before packaging. Built-in Db2 schemas stay readable: `SYSCAT`, `SYSIBM`, `SYSIBMADM`, `SYSPROC`, `SYSFUN`, `SYSSTAT`, `SYSTOOLS`, `SQLJ`, `NULLID`, and `PUBLIC`.
