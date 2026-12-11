# Oracle Collector

The DMA Oracle collector provides standalone offline collection scripts (`collect-data.sh` on Linux, AIX, Solaris, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for Oracle Database `9i` through `23ai`.

## Download

- **Linux / AIX / Solaris / macOS**: [dma-collector-oracle-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-linux.zip)
- **Windows**: [dma-collector-oracle-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../collectors.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The Oracle collector writes pipe-delimited (`|`) `dma__oracle_*.csv` files and `dma_manifest.json`. It captures `CDB$ROOT` and PDB topology, schema objects, PL/SQL construct counts (`source_details`), tablespace and segment storage (including Exadata HCC and Database In-Memory), Exadata cell offload metrics, workload history (AWR, Statspack, ASH, or live `GV$` views), and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | Oracle Database 9i (9.2) through 23ai (23.0), SE/EE, Single-Instance, RAC, CDB/PDB, and Exadata |
| **Managed & Multicloud Platforms** | OCI Base Database, OCI Autonomous Database, OCI Exadata & Exascale, Oracle Database@AWS, Oracle Database@Azure, Oracle AI Database@Google Cloud, Amazon RDS for Oracle, and self-managed VMs |
| **Script Platforms** | Linux / AIX / Solaris / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client & Auth Modes** | `sqlplus` (direct, OS-authenticated `--sysdba`, or Oracle Wallet `--wallet <ALIAS>` / `--tns-admin <DIR>`) or Oracle Enterprise Manager (`--connect-mode emcli`) |
| **Host & Cloud Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`cloud_metrics`), local/SSH/OEM OS ring-buffer history (`host_history`), live host counters, and optional {doc}`host_perf_metrics_csv` |

## Least-Privilege Read-Only User Setup

Run the packaged `grants/create_collection_user.sql` script (and validate privileges with `grants/precheck.sql` or `--precheck`; see `REQUIRED_PRIVILEGES.md` inside the archive) to provision a read-only collection user:

```sql
CREATE USER dma_collector IDENTIFIED BY "<strong_password>";
GRANT CREATE SESSION, SELECT_CATALOG_ROLE TO dma_collector;
GRANT SELECT ANY DICTIONARY TO dma_collector;
```

In Multitenant (`CDB`) environments, create a common user (`c##dma_collector`) with `CONTAINER_DATA=ALL` so a single connection inspects `CDB$ROOT` and all open PDBs:

```sql
CREATE USER c##dma_collector IDENTIFIED BY "<strong_password>" CONTAINER=ALL;
GRANT CREATE SESSION, SELECT_CATALOG_ROLE, SELECT ANY DICTIONARY TO c##dma_collector CONTAINER=ALL;
ALTER USER c##dma_collector SET CONTAINER_DATA=ALL CONTAINER=CURRENT;
```

## Running the Collection

::::{tab-set}

:::{tab-item} Linux / AIX / Solaris / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-oracle-linux.zip -d dma-oracle
cd dma-oracle
./collect-data.sh \
  --host ora-prod.example.com \
  --port 1521 \
  --service ORCLPDB1 \
  --user dma_collector \
  --stats-src awr \
  --accept-diagnostics-license \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

To collect OS ring-buffer history and machine specs from a remote Linux or AIX database host over SSH, pass `--vm-user <os_user>`. When running via Oracle Enterprise Manager (`--connect-mode emcli`), pass `--em-target-name <target_name>`, `--em-target-type <oracle_database|rac_database>`, and `--em-host-cred <named_credential>` to harvest host specs and history via `emcli execute_hostcmd`.

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-oracle-windows.zip -DestinationPath .\dma-oracle
cd .\dma-oracle
.\collect-data.ps1 `
  -HostName "ora-prod.example.com" `
  -Port 1521 `
  -Service "ORCLPDB1" `
  -User "dma_collector" `
  -StatsSrc awr `
  -AcceptDiagnosticsLicense `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

## Diagnostic Pack, `MOUNTED` Standbys & Live `GV$` Fallback

- **Performance source & window (`--stats-src`, `--stats-window`)**: `--stats-src` (`-StatsSrc` in PowerShell) selects `awr`, `statspack`, or `none` (interactive terminals prompt if omitted). Pass `--stats-src awr --accept-diagnostics-license` when Oracle Diagnostics Pack is licensed, with `--stats-window` accepting 1–365 days (default 30). Pass `--stats-src statspack` for `PERFSTAT.STATS$*`, or `--stats-src none` to query live `GV$SYSMETRIC_HISTORY` and `GV$SYSSTAT` without touching Diagnostics Pack views.
- **`MOUNTED` instance & physical standby support**: When the database is `MOUNTED` (such as a physical standby before open), the collector limits queries to standby-safe views (`V$DATABASE`, `V$INSTANCE`, parameters, archive destinations, Exadata cells, live counters, connections, and host/cloud telemetry). On physical standbys, AWR queries scope to the local node and Statspack collection is skipped.
- **De-identification (`--mask` / `-Mask`)**: Pseudonymizes object, schema, database, and host identifiers before packaging while keeping system schemas (`SYS`, `SYSTEM`) readable.
