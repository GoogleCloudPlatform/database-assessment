# Databricks Collector

The DMA Databricks collector gathers workspace metadata, Unity Catalog object inventory, query workload telemetry, node-level hardware utilization, and DBU consumption across **Databricks on AWS**, **Azure Databricks**, and **Databricks on Google Cloud**. It runs directly against Databricks SQL system tables over the Statement Execution REST API 2.0 without PySpark notebooks or interactive clusters.

## Download

- **Linux / macOS**: [dma-collector-databricks-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-linux.zip)
- **Windows**: [dma-collector-databricks-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

Both standalone scripts query Unity Catalog `system.*` tables with a default **30-day** lookback window:

- **Linux / macOS (`collect-data.sh`)**: Runs SQL queries over the Databricks SQL Statement Execution REST API 2.0 using `curl`, with optional cloud control-plane telemetry (`--cloud-metrics auto --cloud-days 30`, disable with `--cloud-metrics off`).
- **Windows (`collect-data.ps1`)**: Runs the same queries over REST API 2.0 using `Invoke-RestMethod` on Windows PowerShell 5.1+ or PowerShell 7+.

Databricks assessments read cluster utilization from `system.compute.node_timeline` and `system.query.history` rather than OS `host_perf_metrics.csv` files.

## Unity Catalog `system.*` Permissions

Grant a read-only service principal or assessment user `USE CATALOG`, `USE SCHEMA`, and `SELECT` privileges on the Unity Catalog `system` catalog using the bundled `grants/create_collection_user.sql` script (and review `REQUIRED_PRIVILEGES.md` inside the archive):

```sql
GRANT USE CATALOG ON CATALOG system TO `dma-collector-principal`;
GRANT USE SCHEMA ON SCHEMA system.information_schema TO `dma-collector-principal`;
GRANT SELECT ON SCHEMA system.information_schema TO `dma-collector-principal`;
GRANT USE SCHEMA ON SCHEMA system.compute TO `dma-collector-principal`;
GRANT SELECT ON SCHEMA system.compute TO `dma-collector-principal`;
GRANT USE SCHEMA ON SCHEMA system.query TO `dma-collector-principal`;
GRANT SELECT ON SCHEMA system.query TO `dma-collector-principal`;
GRANT USE SCHEMA ON SCHEMA system.billing TO `dma-collector-principal`;
GRANT SELECT ON SCHEMA system.billing TO `dma-collector-principal`;
GRANT USE SCHEMA ON SCHEMA system.lakeflow TO `dma-collector-principal`;
GRANT SELECT ON SCHEMA system.lakeflow TO `dma-collector-principal`;
GRANT USE SCHEMA ON SCHEMA system.storage TO `dma-collector-principal`;
GRANT SELECT ON SCHEMA system.storage TO `dma-collector-principal`;
```

The principal also needs `CAN USE` permission on a Serverless or Pro/Classic SQL Warehouse.

## Authentication Order

Both standalone scripts check credentials in order and validate the token against `GET /api/2.0/sql/warehouses`:

1. **Databricks CLI OAuth profile**: `databricks auth token --host https://<workspace-host>` (from `databricks auth login`).
2. **Cloud CLI identity**:
   - **Azure Databricks (`*.azuredatabricks.net`)**: `az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d`
   - **Databricks on Google Cloud (`*.gcp.databricks.com`)**: `gcloud auth print-identity-token --audiences=https://<workspace-host>`
3. **OAuth M2M service principal**: Exchanges `DATABRICKS_CLIENT_ID` and `DATABRICKS_CLIENT_SECRET` at `POST https://<workspace-host>/oidc/v1/token`.
4. **Personal Access Token (PAT) or `~/.databrickscfg` / interactive prompt**: Reads `DATABRICKS_TOKEN` or `~/.databrickscfg`, or prompts interactively in a terminal (`-W`).

## Running the Collection

::::{tab-set}

:::{tab-item} Linux / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-databricks-linux.zip -d dma-databricks
cd dma-databricks
./collect-data.sh \
  --host adb-1234567890123456.7.azuredatabricks.net \
  --warehouse-id 0123456789abcdef \
  --cloud-metrics auto \
  --cloud-days 30
```

If `--warehouse-id` is omitted in an interactive terminal, the script lists available SQL Warehouses so you can choose one.

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-databricks-windows.zip -DestinationPath .\dma-databricks
cd .\dma-databricks
.\collect-data.ps1 `
  -HostName adb-1234567890123456.7.azuredatabricks.net `
  -WarehouseId 0123456789abcdef `
  -CloudMetrics auto `
  -CloudDays 30
```

:::

::::

## Collected Datasets

Every Databricks collection archive includes `dma_manifest.json` and pipe-delimited (`|`) CSV datasets (each query runs once against Unity Catalog system tables):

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
| `db_machine_specs` | Helper | Optional host hardware specs |
| `cloud_metrics` | Helper | Optional 30-day cloud control-plane performance metrics (see {doc}`../telemetry/cloud_metrics`) |

## De-Identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize customer identifiers before the archive leaves your network:

- **Preserved system identifiers**: `system`, `information_schema`, `hive_metastore`, `main`, `default`, `samples`.
- **Tokenized identifiers**: User catalog names (`DB_*`), schemas (`SCHEMA_*`), tables and views (`TBL_*`), columns (`COL_*`), routines (`RTN_*`), constraints and connections (`OBJ_*`), owners (`USR_*`), storage paths (`PATH_*`), workspaces/clusters/warehouses (`INST_*`), and hostnames/URLs (`HOST_*`).
- **No query text exported**: Raw SQL statements in `system.query.history.statement_text` are never exported; SQL constructs (`MERGE_INTO`, `QUALIFY_CLAUSE`, `LATERAL_VIEW_EXPLODE`, `DELTA_TIME_TRAVEL`, and related patterns) are counted inside Databricks SQL.
