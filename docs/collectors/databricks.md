# Databricks Collector

The DMA Databricks collector gathers workspace metadata, Unity Catalog object inventory, query workload telemetry, node utilization, and DBU usage across **Databricks on AWS**, **Azure Databricks**, and **Databricks on Google Cloud**. It queries Databricks SQL system tables over the Statement Execution REST API 2.0 without PySpark notebooks or interactive clusters.

## Download

- **Linux / macOS**: [dma-collector-databricks-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-linux.zip)
- **Windows**: [dma-collector-databricks-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

Both standalone scripts query Unity Catalog `system.*` tables with a default **30-day** lookback window:

- **Linux / macOS (`collect-data.sh`)**: Queries the Databricks SQL Statement Execution REST API 2.0 using `curl` and `python3`.
- **Windows (`collect-data.ps1`)**: Runs the same REST API 2.0 queries using native `Invoke-RestMethod` on Windows PowerShell 5.1+ or PowerShell 7+.

Databricks assessments read cluster utilization from `system.compute.node_timeline` and `system.query.history` instead of OS `host_perf_metrics.csv` files. `db_machine_specs` and `cloud_metrics` are skipped by default on Databricks; cloud control-plane metrics require explicit `--cloud-provider` and `--cloud-resource-id` overrides (see {doc}`../telemetry/cloud_metrics`).

## Read-only user setup

Run `./create-user.sh` on Linux/macOS or `.\create-user.ps1` on Windows to grant Unity Catalog `system.*` permissions (use `./drop-user.sh` or `.\drop-user.ps1` to revoke them). You can also run `grants/create_collection_user.sql` manually and validate access with `--precheck` or `grants/precheck.sql` (see `REQUIRED_PRIVILEGES.md` inside the archive).

Grant a read-only service principal or assessment user `USE CATALOG`, `USE SCHEMA`, and `SELECT` on the `system` catalog (substitute your principal name for `dma_collector` if needed):

```sql
GRANT USE CATALOG ON CATALOG system TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.information_schema TO `dma_collector`;
GRANT SELECT ON SCHEMA system.information_schema TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.access TO `dma_collector`;
GRANT SELECT ON SCHEMA system.access TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.compute TO `dma_collector`;
GRANT SELECT ON SCHEMA system.compute TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.query TO `dma_collector`;
GRANT SELECT ON SCHEMA system.query TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.billing TO `dma_collector`;
GRANT SELECT ON SCHEMA system.billing TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.lakeflow TO `dma_collector`;
GRANT SELECT ON SCHEMA system.lakeflow TO `dma_collector`;
GRANT USE SCHEMA ON SCHEMA system.storage TO `dma_collector`;
GRANT SELECT ON SCHEMA system.storage TO `dma_collector`;
```

The `system.access` grants allow reading workspace metadata from `system.access.workspaces_latest`. The principal also needs `CAN USE` permission on a Serverless or Pro/Classic SQL Warehouse.

## Authentication order

Both scripts reject passwords or access tokens passed on the command line. They check credentials in order and validate the token against `GET /api/2.0/sql/warehouses`:

1. **Databricks CLI OAuth profile**: `databricks auth token --host https://<workspace-host>` (from `databricks auth login`).
2. **Cloud CLI identity**:
   - **Azure Databricks (`*.azuredatabricks.net`)**: `az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d`
   - **Databricks on Google Cloud (`*.gcp.databricks.com`)**: `gcloud auth print-identity-token --audiences=https://<workspace-host>`
3. **OAuth M2M service principal**: Exchanges `DATABRICKS_CLIENT_ID` and `DATABRICKS_CLIENT_SECRET` at `POST https://<workspace-host>/oidc/v1/token`.
4. **Personal Access Token (PAT) or profile file**: Reads `DATABRICKS_TOKEN` or `~/.databrickscfg` (`%USERPROFILE%\.databrickscfg` on Windows). On Linux and macOS, `collect-data.sh` offers `databricks auth login` or a silent token prompt in a terminal when no token is found; `collect-data.ps1` has no interactive prompt fallback.

## Run the collector

::::{tab-set}

:::{tab-item} Linux / macOS
:sync: linux

```bash
unzip dma-collector-databricks-linux.zip -d dma-databricks
cd dma-databricks
./collect-data.sh \
  --host adb-1234567890123456.7.azuredatabricks.net \
  --warehouse-id 0123456789abcdef
```

If `--warehouse-id` is omitted in an interactive terminal, `collect-data.sh` lists available SQL Warehouses so you can choose one.

:::

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-databricks-windows.zip -DestinationPath .\dma-databricks
cd .\dma-databricks
Unblock-File .\*.ps1, .\*.psm1
.\collect-data.ps1 `
  -HostName adb-1234567890123456.7.azuredatabricks.net `
  -WarehouseId 0123456789abcdef
```

`collect-data.ps1` does not prompt for SQL Warehouses; pass `-WarehouseId`, `-HttpPath`, or `-Database`.

:::

::::

## Collected datasets

Every Databricks collection archive includes `dma_manifest.json` and pipe-delimited (`|`) CSV datasets:

| Query ID | Source | Description |
| :--- | :--- | :--- |
| `instance_details` | SQL | Workspace, metastore, cloud, region, DBR version, and Unity Catalog adoption |
| `database_details` | SQL | Unity Catalog catalog inventory (including `hive_metastore`) |
| `schema_details` | SQL | Unity Catalog and `hive_metastore` schema and volume inventory |
| `table_details` | SQL | Table and view inventory with storage format, size, partitioning, Liquid Clustering, and Delta features |
| `data_types` | SQL | Column data types, partitioning, generated columns, and row/column access-control bindings |
| `table_constraints` | SQL | Informational PK/FK constraints, Delta `CHECK` constraints, row filters, and column masks |
| `source_details` | SQL | Routine and view inventory with per-object SQL construct counts |
| `compute_clusters` | SQL | All-purpose and job cluster specs, Photon, ML runtime, and autoscaling config |
| `compute_warehouses` | SQL | SQL Warehouse specs, tier, t-shirt size, and autoscaling bounds |
| `compute_node_types` | SQL | Hardware catalog mapping VM node types to cores, memory, and GPUs |
| `perf_node_timeline_hist` | SQL | Hourly cluster utilization rollup from `system.compute.node_timeline` |
| `perf_workload_hist` | SQL | Hourly SQL workload, concurrency, scan throughput, and disk-spill rollup from `system.query.history` |
| `perf_statements_hist` | SQL | Aggregated query construct and statement-type counts over `system.query.history` |
| `perf_billing_hist` | SQL | Hourly DBU and list-cost rollup from `system.billing.usage` and `system.billing.list_prices` |
| `perf_warehouse_events_hist` | SQL | Hourly SQL warehouse lifecycle events from `system.compute.warehouse_events` |
| `lakeflow_jobs_summary` | SQL | Lakeflow job and task execution summary from `system.lakeflow` |
| `predictive_optimization_storage` | SQL | Storage maintenance (`OPTIMIZE`), clustering, and `VACUUM` telemetry from `system.storage` |
| `db_machine_specs` | Helper | Host hardware specs (skipped by default on Databricks) |
| `cloud_metrics` | Helper | Optional 30-day cloud control-plane metrics; skipped by default unless `--cloud-provider` and `--cloud-resource-id` are set (see {doc}`../telemetry/cloud_metrics`) |

## De-identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize customer identifiers before the archive leaves your network:

- **Preserved system identifiers**: `system`, `information_schema`, `hive_metastore`, `samples`, `default`, `access`, `billing`, `compute`, `query`, `lakeflow`, `storage`, `mlflow`, `serving`, `ai_gateway`, `marketplace`, and `__databricks_internal`.
- **Tokenized identifiers**: User catalog names including `main` (`DB_*`), schemas (`SCHEMA_*`), tables and views (`TBL_*`), columns (`COL_*`), and routines (`RTN_*`) are tokenized. Constraints and connections (`OBJ_*`), owners (`USR_*`), storage paths (`PATH_*`), cluster IDs and cluster, warehouse, and workspace names (`INST_*`), and workspace URLs (`HOST_*`) are also tokenized. Numeric ID columns ending in `*_id` (`workspace_id`, `warehouse_id`, `job_id`, `metastore_id`) stay unmasked.
- **No query text exported**: Raw SQL statements in `system.query.history.statement_text` are never exported. SQL constructs (`MERGE_INTO`, `QUALIFY_CLAUSE`, `LATERAL_VIEW_EXPLODE`, `DELTA_TIME_TRAVEL`, and related patterns) are counted inside Databricks SQL.
