# Oracle

The DMA Oracle collector provides standalone offline scripts (`collect-data.sh` on Linux, AIX, Solaris, and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for Oracle Database 11gR2 through 26ai.

## Download

- **Linux / AIX / Solaris / macOS**: [dma-collector-oracle-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-linux.zip)
- **Windows**: [dma-collector-oracle-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

## Overview

The Oracle collector writes pipe-delimited (`|`) `dma__oracle_*.csv` files and `dma_manifest.json`. It captures `CDB$ROOT` and PDB topology, schema objects, PL/SQL construct counts (`source_details`), and tablespace and segment storage. It also gathers Exadata HCC, Database In-Memory, Exadata cell offload metrics, workload history, and OS or cloud telemetry.

| Feature | Specification |
| :--- | :--- |
| **Supported Versions** | Oracle Database 11gR2 (11.2) through 26ai, SE/EE, Single-Instance, RAC, CDB/PDB, and Exadata |
| **Managed & Multicloud Platforms** | OCI Base Database, OCI Autonomous Database, OCI Exadata & Exascale, Oracle Database@AWS, Oracle Database@Azure, Oracle AI Database@Google Cloud, Amazon RDS for Oracle, and self-managed VMs |
| **Script Platforms** | Linux / AIX / Solaris / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client & Auth Modes** | `sqlplus` with password, OS auth (`--sysdba` in Bash; `-User / -Sysdba` in PowerShell), TNS / Oracle Wallet (`--tns-admin` with `--tns-alias` or `--wallet` in Bash; `-WalletPath` or `-TnsAdmin` with `-ConnectString`, `-TnsAlias`, or `-Wallet` in PowerShell), or OEM (`--connect-mode emcli`) |
| **Host & Cloud Telemetry** | Cloud metrics enabled by default (`--cloud-metrics auto`, 30-day lookback; `--cloud-metrics off` disables — {doc}`../telemetry/cloud_metrics`), OS ring-buffer history (`host_history`, Bash only via local, Linux/AIX `--vm-user` SSH, or `emcli`), live host counters (`-VmUser` and `-HostSpecCim` for remote specs in PowerShell), and optional {doc}`../telemetry/host_perf_metrics_csv` |

## Connection scope

Choose the connection target that matches your Oracle architecture and DBA access policy:

- **Multitenant CDB (`CDB$ROOT`, recommended)**: Connect to the CDB root service (for example, `--database ORCL`) as a common user (`C##DMA_COLLECTOR`) granted `CONTAINER=ALL` and `CONTAINER_DATA=ALL`. A single pass captures `CDB$ROOT`, all open PDBs, host and CDB `OSSTAT`, and CDB plus per-PDB AWR (`DBA_HIST_CON_*` and `DBA_HIST_RSRC_PDB_METRIC`). Oracle Estate Explorer (`oee/`) is opt-in and Linux-only via `collect-data.sh` (`--collect-oee Y --stats-src awr --accept-diagnostics-license`) after passing `--oee Y` during user setup.
- **Direct single-PDB**: Use this when DBAs restrict `CDB$ROOT` access or on managed PDB-only platforms such as OCI Autonomous Database and Amazon RDS for Oracle. Connect directly to the PDB service (for example, `--database ORCLPDB1`) with a local user (`DMA_COLLECTOR`).
- **Non-CDB (11gR2–19c)**: Connect directly to the database service with a local user (`DMA_COLLECTOR`). Non-CDB instances from 11gR2 through 19c can use `--stats-src awr --accept-diagnostics-license`, `--stats-src statspack`, or `--stats-src none`.

:::{warning}
PDBs default to `AWR_PDB_AUTOFLUSH_ENABLED = FALSE`, while Non-CDB instances are unaffected. Running `--stats-src awr` against a single PDB returns zero AWR snapshots unless PDB AWR is enabled. When snapshots are missing, the collector falls back to live `GV$` views. Pair single-PDB runs with `--cloud-metrics auto` or {doc}`../telemetry/host_perf_metrics_csv` for historical utilization.
:::

## Read-only user setup

Run the packaged `./create-user.sh` or `.\create-user.ps1` wrapper, or execute `grants/create_collection_user.sql` directly. Both provision a read-only account with `CREATE SESSION`, `SELECT_CATALOG_ROLE`, and explicit `GRANT SELECT` statements without requiring `SELECT ANY DICTIONARY`. Validate privileges with `--precheck` or `grants/precheck.sql` (`--precheck` runs environment-filtered probes). Remove the account later with `./drop-user.sh`, `.\drop-user.ps1`, or `grants/drop_collection_user.sql`. See `REQUIRED_PRIVILEGES.md` inside the archive for details.

::::{tab-set}

:::{tab-item} Linux / UNIX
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

:::{tab-item} Windows
:sync: windows

```powershell
.\create-user.ps1 `
  -HostName "ora-prod.example.com" `
  -Port 1521 `
  -Database "ORCL" `
  -CollectionUser "C##DMA_COLLECTOR" `
  -StatsSrc awr `
  -Verify
```

:::

::::

For **OCI Autonomous Database**, `create-user.sh` and `create-user.ps1` default to `AS SYSDBA` (`sys`) and common user `C##DMA_COLLECTOR`, both of which are disallowed on Autonomous Database. Connect as `ADMIN` without `SYSDBA` using the wallet directory (`--tns-admin` / `-TnsAdmin`) and TNS alias (`--tns-alias` / `-TnsAlias`) with a local collection user instead:

::::{tab-set}

:::{tab-item} Linux / UNIX
:sync: linux

```bash
./create-user.sh \
  -u ADMIN \
  --no-sysdba \
  --tns-admin /path/to/wallet \
  --tns-alias mydb_high \
  --collection-user DMAREADER \
  --stats-src awr
```

:::

:::{tab-item} Windows
:sync: windows

```powershell
.\create-user.ps1 `
  -AdminUser "ADMIN" `
  -NoSysdba `
  -TnsAdmin "C:\oracle\wallet" `
  -TnsAlias "mydb_high" `
  -CollectionUser "DMAREADER" `
  -StatsSrc awr
```

:::

::::

If your DBA team provisions accounts manually, apply the base grants below and add the explicit `GRANT SELECT` statements from `grants/create_collection_user.sql`:

::::{tab-set}

:::{tab-item} Multitenant CDB (CDB$ROOT)

```sql
CREATE USER C##DMA_COLLECTOR IDENTIFIED BY "<strong_password>" CONTAINER=ALL;
GRANT CREATE SESSION, SELECT_CATALOG_ROLE TO C##DMA_COLLECTOR CONTAINER=ALL;
ALTER USER C##DMA_COLLECTOR SET CONTAINER_DATA=ALL CONTAINER=CURRENT;
-- Apply the explicit SYS / PERFSTAT GRANT SELECT statements from grants/create_collection_user.sql
```

:::

:::{tab-item} Single-PDB or Non-CDB

```sql
CREATE USER DMA_COLLECTOR IDENTIFIED BY "<strong_password>";
GRANT CREATE SESSION, SELECT_CATALOG_ROLE TO DMA_COLLECTOR;
-- Apply the explicit SYS / PERFSTAT GRANT SELECT statements from grants/create_collection_user.sql
```

:::

::::

## Run the collector

### Multitenant CDB (`CDB$ROOT`, recommended)

::::{tab-set}

:::{tab-item} Linux / UNIX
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

:::

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-oracle-windows.zip -DestinationPath .\dma-oracle
cd .\dma-oracle
Unblock-File .\*.ps1, .\*.psm1
.\collect-data.ps1 `
  -HostName "ora-prod.example.com" `
  -Port 1521 `
  -Database "ORCL" `
  -User "C##DMA_COLLECTOR" `
  -StatsSrc awr `
  -AcceptDiagnosticsLicense `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

For remote Linux or AIX hosts, pass `--vm-user <os_user>` (`-VmUser <os_user>` in PowerShell) to gather hardware specs over SSH. Bash (`collect-data.sh`) also collects OS ring-buffer history (`host_history`) over SSH. On Windows, pass `-HostSpecCim` to gather hardware specs from remote Windows hosts over CIM.

When running through Oracle Enterprise Manager (`emcli` mode via `--connect-mode emcli`), pass `--em-target-name <target_name>`, `--em-target-type <oracle_database|rac_database|oracle_pdb>`, and `--em-host-cred <named_credential>` (or the PowerShell `-PascalCase` equivalents). Bash uses `emcli execute_hostcmd` to collect OS host history (`host_history`).

### Direct single-PDB or Non-CDB

When connecting to a single PDB or a Non-CDB instance, target that service with a local user. On a single PDB, use `--stats-src none` unless PDB AWR autoflush is enabled. On Non-CDB instances (11gR2–19c), you can pass `--stats-src awr --accept-diagnostics-license` or `--stats-src statspack` instead.

::::{tab-set}

:::{tab-item} Linux / UNIX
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

:::{tab-item} Windows
:sync: windows

```powershell
.\collect-data.ps1 `
  -HostName "ora-prod.example.com" `
  -Port 1521 `
  -Database "ORCLPDB1" `
  -User "dma_collector" `
  -StatsSrc none `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

### OCI Autonomous Database (mTLS wallet)

Use `--tns-admin` with `--tns-alias` (or `--wallet <alias>` for auto-login wallet credentials) in Bash, or `-TnsAdmin` with `-TnsAlias` (`-WalletPath` / `-ConnectString` and `-Wallet <alias>` are also supported) in PowerShell:

::::{tab-set}

:::{tab-item} Linux / UNIX
:sync: linux

```bash
export ORACLE_PASSWORD='<collection-user-password>'
./collect-data.sh \
  --tns-admin /path/to/wallet \
  --tns-alias mydb_high \
  --user DMAREADER \
  --stats-src awr \
  --accept-diagnostics-license \
  --cloud-metrics auto \
  --cloud-days 30 \
  --mask
```

:::

:::{tab-item} Windows
:sync: windows

```powershell
$env:ORACLE_PASSWORD = '<collection-user-password>'
.\collect-data.ps1 `
  -TnsAdmin "C:\oracle\wallet" `
  -TnsAlias "mydb_high" `
  -User "DMAREADER" `
  -StatsSrc awr `
  -AcceptDiagnosticsLicense `
  -CloudMetrics auto `
  -CloudDays 30 `
  -Mask
```

:::

::::

### OCI 19c Base Database, Exadata, and Exascale

On Oracle 19c Base Database systems where `V$PDBS.CLOUD_IDENTITY` is absent or `NULL`, pass `--oci-compartment-id` (or `--cloud-resource-id <ocid>` to target a specific DB System, Database, or Exadata/Exascale VM cluster OCID directly). Export `OCI_CLI_AUTH=instance_principal` when running from an OCI Compute instance with Instance Principal auth:

::::{tab-set}

:::{tab-item} Linux / UNIX
:sync: linux

```bash
export ORACLE_PASSWORD='<collection-user-password>'
export OCI_CLI_AUTH=instance_principal
./collect-data.sh \
  --host db19c-scan.sub.vcn.oraclevcn.com \
  --port 1521 \
  --database ORCL \
  --user C##DMA_COLLECTOR \
  --stats-src awr \
  --accept-diagnostics-license \
  --cloud-metrics oci \
  --oci-compartment-id ocid1.compartment.oc1..example \
  --cloud-days 30 \
  --mask
```

:::

:::{tab-item} Windows
:sync: windows

```powershell
$env:ORACLE_PASSWORD = '<collection-user-password>'
$env:OCI_CLI_AUTH = 'instance_principal'
.\collect-data.ps1 `
  -HostName "db19c-scan.sub.vcn.oraclevcn.com" `
  -Port 1521 `
  -Database "ORCL" `
  -User "C##DMA_COLLECTOR" `
  -StatsSrc awr `
  -AcceptDiagnosticsLicense `
  -CloudMetrics oci `
  -OciCompartmentId "ocid1.compartment.oc1..example" `
  -CloudDays 30 `
  -Mask
```

:::

::::

### Self-managed Oracle on an OCI Compute VM

When connecting over a private IP to a self-managed Oracle database on an OCI Compute VM, pass `--cloud-resource-id ocid1.instance.*` because remote OCI Compute lookup matches `display-name` rather than private IP:

::::{tab-set}

:::{tab-item} Linux / UNIX
:sync: linux

```bash
export ORACLE_PASSWORD='<collection-user-password>'
./collect-data.sh \
  --host 10.0.1.25 \
  --port 1521 \
  --database ORCL \
  --user C##DMA_COLLECTOR \
  --stats-src awr \
  --accept-diagnostics-license \
  --cloud-provider oci \
  --cloud-resource-id ocid1.instance.oc1.iad.example \
  --cloud-days 30 \
  --mask
```

:::

:::{tab-item} Windows
:sync: windows

```powershell
$env:ORACLE_PASSWORD = '<collection-user-password>'
.\collect-data.ps1 `
  -HostName "10.0.1.25" `
  -Port 1521 `
  -Database "ORCL" `
  -User "C##DMA_COLLECTOR" `
  -StatsSrc awr `
  -AcceptDiagnosticsLicense `
  -CloudProvider oci `
  -CloudResourceId "ocid1.instance.oc1.iad.example" `
  -CloudDays 30 `
  -Mask
```

:::

::::

## Performance sources and standby behavior

- **Performance source (`--stats-src`, `-StatsSrc`)**: Select `awr`, `statspack`, or `none`. Bash requires `--stats-src` and prompts on an interactive terminal if omitted. Non-interactive Bash runs default `--precheck` to `none` and `emcli` to `awr`. PowerShell defaults to `none` (`awr` in `emcli` mode).
- **AWR, Statspack, and live `GV$` views**: Pass `--stats-src awr --accept-diagnostics-license` when Oracle Diagnostics Pack is licensed, with `--stats-window` accepting 1–365 days (default 30). If license confirmation or snapshots are missing, `--stats-src awr` falls back to Statspack and then live counters. Pass `--stats-src statspack` for `PERFSTAT.STATS$*`, or `--stats-src none` for live `GV$SYSSTAT`, `GV$SYSTEM_EVENT`, `GV$OSSTAT`, and `GV$SQL` views.
- **`MOUNTED` instances and physical standbys**: When an instance is `MOUNTED`, the collector restricts queries to standby-safe views (`V$DATABASE`, `V$INSTANCE`, parameters, archive destinations, Exadata cells, live counters, connections, and host or cloud telemetry). On physical standbys, AWR queries scope to the local node and Statspack collection is skipped.

## De-identification

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize identifiers before packaging. This masks database, schema, object, table, column, index, routine, tablespace, user/role, path, host, IP, MAC, and DB-link identifiers. Built-in Oracle system schemas such as `SYS`, `SYSTEM`, `XDB`, and `MDSYS` stay readable.
