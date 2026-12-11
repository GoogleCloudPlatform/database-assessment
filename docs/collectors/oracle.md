# Oracle Collector

The DMA Oracle collector provides standalone offline collection scripts (`collect-data.sh` on Linux, AIX, Solaris, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for Oracle Database `9i` through `23ai`.

## Download

- **Linux / AIX / Solaris / macOS**: [dma-collector-oracle-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-linux.zip)
- **Windows**: [dma-collector-oracle-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The Oracle collector writes pipe-delimited (`|`) `dma__oracle_*.csv` files and `dma_manifest.json`. It captures `CDB$ROOT` and PDB topology, schema objects, PL/SQL construct counts (`source_details`), tablespace and segment storage (including Exadata HCC and Database In-Memory), Exadata cell offload metrics, workload history (AWR, Statspack, ASH, or live `GV$` views), and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | Oracle Database 9i (9.2) through 23ai (23.0), SE/EE, Single-Instance, RAC, CDB/PDB, and Exadata |
| **Managed & Multicloud Platforms** | OCI Base Database, OCI Autonomous Database, OCI Exadata & Exascale, Oracle Database@AWS, Oracle Database@Azure, Oracle AI Database@Google Cloud, Amazon RDS for Oracle, and self-managed VMs |
| **Script Platforms** | Linux / AIX / Solaris / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client & Auth Modes** | `sqlplus` (direct, OS-authenticated `--sysdba`, or Oracle Wallet `--wallet-path <DIR>` / `--tns-admin <DIR>`) or Oracle Enterprise Manager (`--connect-mode emcli`) |
| **Host & Cloud Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), local/SSH/OEM OS ring-buffer history (`host_history`), live host counters, and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Connection Scope: CDB Root vs. Single PDB vs. Non-CDB

Choose the connection target that matches your Oracle architecture and DBA access policy:

- **Multitenant CDB (`CDB$ROOT`, recommended default)**: Connect to the CDB root service (for example, `--database ORCL`) as a common user (`C##DMA_COLLECTOR`) granted `CONTAINER=ALL` and `CONTAINER_DATA=ALL`. A single pass captures `CDB$ROOT`, all open PDBs, host and CDB `OSSTAT`, full CDB and per-PDB AWR (`DBA_HIST_CON_*` and `DBA_HIST_RSRC_PDB_METRIC`), and optional Oracle Estate Explorer (OEE) data.
- **Direct Single-PDB Connection**: Supported when DBAs restrict `CDB$ROOT` access or on managed PDB-only platforms such as OCI Autonomous Database and Amazon RDS for Oracle. Connect directly to the PDB service (for example, `--database ORCLPDB1`) with a local user (`DMA_COLLECTOR`).
- **Non-CDB (9i–19c)**: Connect directly to the database service with a standard local user (`DMA_COLLECTOR`).

:::{warning}
Oracle disables PDB-level AWR autoflush by default (`AWR_PDB_AUTOFLUSH_ENABLED = FALSE`). Running `--stats-src awr` against a direct single-PDB connection returns zero AWR snapshots unless PDB AWR is explicitly enabled. When AWR snapshots are absent, the collector falls back to live `GV$SYSSTAT` counters; pair direct PDB collections with `--cloud-metrics auto` or {doc}`../telemetry/host_perf_metrics_csv` for historical utilization.
:::

## Least-Privilege Read-Only User Setup

Use the packaged provisioning wrapper (`./create-user.sh` on Linux/UNIX/macOS or `.\create-user.ps1` on Windows) or run `grants/create_collection_user.sql` directly. Both provision a read-only account with `CREATE SESSION`, `SELECT_CATALOG_ROLE`, and explicit `GRANT SELECT` statements on required dictionary views without requiring `SELECT ANY DICTIONARY`. Validate privileges before collection with `grants/precheck.sql` or `--precheck` (see `REQUIRED_PRIVILEGES.md` inside the archive).

::::{tab-set}

:::{tab-item} Linux / UNIX / macOS (Bash)
:sync: linux

```bash
./create-user.sh \
  --host ora-prod.example.com \
  --port 1521 \
  --database ORCL \
  --collection-user C##DMA_COLLECTOR \
  --stats-src awr \
  --verify
```

:::

:::{tab-item} Windows (PowerShell)
:sync: windows

```powershell
.\create-user.ps1 `
  --host ora-prod.example.com `
  --port 1521 `
  --database ORCL `
  --collection-user C##DMA_COLLECTOR `
  --stats-src awr `
  --verify
```

:::

::::

If your DBA team provisions accounts manually rather than running `./create-user.sh` or `grants/create_collection_user.sql`, start from the base role grants below and apply the explicit `GRANT SELECT` statements listed in `grants/create_collection_user.sql` (`SELECT ANY DICTIONARY` is not required):

::::{tab-set}

:::{tab-item} Multitenant CDB (CDB$ROOT)

```sql
CREATE USER C##DMA_COLLECTOR IDENTIFIED BY "<strong_password>" CONTAINER=ALL;
GRANT CREATE SESSION, SELECT_CATALOG_ROLE TO C##DMA_COLLECTOR CONTAINER=ALL;
ALTER USER C##DMA_COLLECTOR SET CONTAINER_DATA=ALL CONTAINER=CURRENT;
-- Apply the explicit SYS / PERFSTAT GRANT SELECT statements from grants/create_collection_user.sql
```

:::

:::{tab-item} Single-PDB / Non-CDB

```sql
CREATE USER DMA_COLLECTOR IDENTIFIED BY "<strong_password>";
GRANT CREATE SESSION, SELECT_CATALOG_ROLE TO DMA_COLLECTOR;
-- Apply the explicit SYS / PERFSTAT GRANT SELECT statements from grants/create_collection_user.sql
```

:::

::::

## Running the Collection

### Multitenant CDB (`CDB$ROOT`, recommended)

::::{tab-set}

:::{tab-item} Linux / UNIX / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-oracle-linux.zip -d dma-oracle
cd dma-oracle
./collect-data.sh \
  --host ora-prod.example.com \
  --port 1521 \
  --database ORCL \
  --user C##DMA_COLLECTOR \
  --stats-src awr \
  --accept-diagnostics-license \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

To collect OS ring-buffer history and machine specs from a remote Linux or AIX database host over SSH, pass `--vm-user <os_user>`. When running via Oracle Enterprise Manager (`--connect-mode emcli`), pass `--em-target-name <target_name>`, `--em-target-type <oracle_database|rac_database>`, and `--em-host-cred <named_credential>` to harvest host specs and history via `emcli execute_hostcmd`.

:::

:::{tab-item} Windows (PowerShell)
:sync: windows

```powershell
Expand-Archive .\dma-collector-oracle-windows.zip -DestinationPath .\dma-oracle
cd .\dma-oracle
.\collect-data.ps1 `
  --host ora-prod.example.com `
  --port 1521 `
  --database ORCL `
  --user C##DMA_COLLECTOR `
  --stats-src awr `
  --accept-diagnostics-license `
  --cloud-metrics auto `
  --cloud-days 30 `
  --mask
```

:::

::::

### Direct Single-PDB or Non-CDB

When connecting directly to a single PDB (or a non-CDB instance), target that service with a local user. Use `--stats-src none` unless PDB-level AWR autoflush is explicitly enabled on the PDB:

::::{tab-set}

:::{tab-item} Linux / UNIX / macOS (Bash)
:sync: linux

```bash
./collect-data.sh \
  --host ora-prod.example.com \
  --port 1521 \
  --database ORCLPDB1 \
  --user dma_collector \
  --stats-src none \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

:::

:::{tab-item} Windows (PowerShell)
:sync: windows

```powershell
.\collect-data.ps1 `
  --host ora-prod.example.com `
  --port 1521 `
  --database ORCLPDB1 `
  --user dma_collector `
  --stats-src none `
  --cloud-metrics auto `
  --cloud-days 30 `
  --mask
```

:::

::::

## Diagnostic Pack, `MOUNTED` Standbys & Live `GV$` Fallback

- **Performance source & window (`--stats-src`, `--stats-window`)**: `--stats-src` selects `awr`, `statspack`, or `none` (interactive terminals prompt if omitted). Pass `--stats-src awr --accept-diagnostics-license` when Oracle Diagnostics Pack is licensed, with `--stats-window` accepting 1–365 days (default 30). Pass `--stats-src statspack` for `PERFSTAT.STATS$*`, or `--stats-src none` to query live `GV$SYSMETRIC_HISTORY` and `GV$SYSSTAT` without touching Diagnostics Pack views.
- **`MOUNTED` instance & physical standby support**: When the database is `MOUNTED` (such as a physical standby before open), the collector limits queries to standby-safe views (`V$DATABASE`, `V$INSTANCE`, parameters, archive destinations, Exadata cells, live counters, connections, and host/cloud telemetry). On physical standbys, AWR queries scope to the local node and Statspack collection is skipped.
- **De-identification (`--mask` / `-Mask`)**: Pseudonymizes object, schema, database, and host identifiers before packaging while keeping system schemas (`SYS`, `SYSTEM`) readable.
