# Cloud Provider Metrics & Machine Specs

When assessing cloud-hosted databases, local OS commands cannot inspect the underlying hypervisor or managed instance hardware. This applies to Amazon RDS, Amazon Aurora, Amazon EC2, Azure SQL Database, Azure SQL Managed Instance, Azure Database for PostgreSQL/MySQL Flexible Server, Google Cloud SQL, AlloyDB, Compute Engine, Oracle Cloud Infrastructure (Base DB, Autonomous DB, OCI PostgreSQL, MySQL HeatWave), MongoDB Atlas, and SAP ASE on cloud VMs.

The standalone DMA collector scripts (`collect-data.sh` and `collect-data.ps1`) include a **non-failing** cloud provider integration enabled by default (`--cloud-metrics auto`). Pass `--cloud-metrics off` or `--no-cloud-metrics` (`-CloudMetrics off` / `-NoCloudMetrics` in PowerShell) to skip cloud API queries.

The integration:

1. **Detects the cloud provider and service tier** automatically.
2. **Populates `dma__<engine>_db_machine_specs.csv`** by resolving the instance shape (such as `db.r6g.2xlarge`, `Standard_E8ds_v5`, `db-custom-8-32768`, or `VM.Standard.E4.Flex`) via the cloud control plane when local OS specs are unavailable.
3. **Populates `dma__<engine>_cloud_metrics.csv`** with 5-minute (`Period=300s`) CPU, memory, read/write IOPS, throughput, storage, and latency time-series data. Use `--cloud-days` (`-CloudDays`) to choose a 1–30 day lookback window (default: **30 days**). AWS Performance Insights `db.load.avg` is capped at 7 days, matching the Performance Insights free-tier retention.

If no cloud CLI is installed, credentials are missing, or IAM permissions are denied, cloud collection never fails the database collection. It logs a warning to `dma_collection_error.log`, records a `skipped_*` status in `dma_manifest.json`, and continues normally.

## Telemetry Precedence

During assessment builds, DMA selects the highest-priority metric source available for each signal family and hour:

1. **Custom performance CSV (`host_perf_metrics.csv`)** — Overrides all other sources for the metric columns you supply (see {doc}`host_perf_metrics_csv`).
2. **Native engine history** — Built-in database history (Oracle AWR/Statspack, SQL Server Query Store/DMVs, PostgreSQL `pg_stat_*`, MySQL `performance_schema`, Databricks `system.*`) takes precedence over cloud metrics on covered hours.
3. **Cloud control-plane metrics (`cloud_metrics`)** — Fills uncovered hours and outranks OS ring-buffer logs.
4. **OS host history (`host_history`)** — Linux `sysstat`/`sar` and AIX `topasrec` logs fill remaining gaps ahead of single-shot live delta snapshots.

## Cloud Environment Auto-Detection

When `--cloud-metrics auto` is active, the collector checks detection signals in order:

1. **Explicit CLI flags**: `--cloud-provider aws|azure|gcp|oci|atlas` and `--cloud-resource-id <id>`.
2. **Endpoint hostname & CNAME resolution**: Matches managed cloud domains (`*.rds.amazonaws.com`, `*.database.windows.net`, `*.postgres.database.azure.com`, `*.mysql.database.azure.com`, `*.sql.goog`, `*.alloydb.goog`, `*.oraclevcn.com`, `*.adb.*.oraclecloud.com`, `*.mongodb.net`) and cloud VM-internal hostnames (`*.ec2.internal`, `*.compute.internal`, `*.c.<project>.internal`, `*.internal.cloudapp.net`), including CNAME chains. The hostname reported by the database itself is checked the same way, so private-IP connections still resolve the cloud.
3. **SQL catalog signatures**: Checks managed-service markers inside collected catalog files (such as `rdsadmin`, `aurora_version`, `cloudsql.iam_authentication`, `alloydb`, Azure SQL editions, Db2 on Cloud `DB2_WORKLOAD`, OCI PostgreSQL `oci_admin`, and MySQL HeatWave `rapid_*`). On Oracle 19c+, `V$PDBS.CLOUD_IDENTITY` supplies the OCI database OCID, compartment, and region automatically.
4. **Local instance metadata probe (IMDSv2)**: Probes `169.254.169.254` (1-second timeout) only when connecting locally (`localhost`, `127.0.0.1`, `::1`, or Unix socket) and not targeting a remote managed service (Databricks, MongoDB Atlas, IBM Db2 on Cloud, Amazon DocumentDB, or Azure Cosmos DB). An SSH tunnel from a jump host never reports the jump host's own VM specs.
5. **Remote private-IP lookup**: When targeting a remote private IP or internal DNS name, the collector host's cloud provider is used only as a hint to look up the database VM by private IP, private DNS name, or tag via `aws ec2 describe-instances`, `az vm list -d`, or `gcloud compute instances list`. If no matching VM is found, the step is skipped.
6. **Cloud CLI endpoint discovery**: Queries `aws`, `az`, `gcloud`, or `oci` on `PATH` to match the target. MongoDB Atlas needs no CLI—the collector calls the Atlas Administration API directly.

### Oracle Database@AWS, @Google Cloud, @Azure, and OCI Exascale

Oracle collections match multicloud clusters by SCAN DNS name, cluster or database name, or node hostname, resolving specs through the host cloud's CLI:

- **Oracle Database@AWS**: Uses `aws odb list-cloud-vm-clusters` and `aws odb list-cloud-autonomous-vm-clusters`. Without OCI access, Exadata VM cluster CPU and memory come from CloudWatch `AWS/ODB`. RDS Custom for Oracle instances use the standard RDS and EC2 paths.
- **Oracle AI Database@Google Cloud**: Uses `gcloud oracle-database cloud-vm-clusters list` and `gcloud oracle-database autonomous-databases list` with `--location=-`. Machine specs come from Google Cloud; metrics come from OCI.
- **Oracle Database@Azure**: Uses `az rest` against `Oracle.Database/cloudVmClusters` and `Oracle.Database/autonomousDatabases`. Without OCI access, Azure Monitor supplies cluster and Autonomous Database metrics.

When the `oci` CLI is installed and can read the resource OCID, the collector reads metrics from OCI Monitoring and falls back to the host cloud if OCI returns no rows. OCI Exadata on Exascale (`ocid1.exadbvmcluster.*`) reads per-node ECPU and memory multiplied by node count. For all OCI OCID types, the compartment is discovered from the resource itself, so `--cloud-resource-id <ocid>` works without `--oci-compartment-id`.

For Google Cloud double-valued utilization gauges (`cpu/utilization`, `memory/utilization`, `cpu/average_utilization`), the collector calculates `stat_p95` from the 60-second samples inside each 5-minute window because Cloud Monitoring's `ALIGN_PERCENTILE_95` aligner applies only to distribution metrics.

### Amazon DocumentDB and Azure Cosmos DB for MongoDB

- **Amazon DocumentDB**: Uses `aws docdb describe-db-clusters` and `describe-db-instances`, resolving machine specs through `ec2 describe-instance-types` (storage grows on demand, so `disk_size_bytes` stays blank). CloudWatch `AWS/DocDB` supplies CPU, freeable memory, throughput, network, connections, operation counters, volume IOPS, and volume bytes used.
- **Azure Cosmos DB for MongoDB vCore**: Matches `Microsoft.DocumentDB/mongoClusters` by name, multiplies the compute tier (`M10`..`M200`) and storage by shard count, and reads CPU, memory, IOPS, storage, and network ingress/egress from Azure Monitor.
- **Azure Cosmos DB for MongoDB RU**: Request-unit accounts have no fixed VM shape, so machine specs are left empty. Azure Monitor supplies `NormalizedRUConsumption`, `TotalRequestUnits`, `TotalRequests`, `DataUsage`, and server-side latency. Optional metrics are requested individually so an unsupported metric does not fail the batch.

### MongoDB Atlas

`*.mongodb.net` targets (and `--cloud-metrics atlas`) use the Atlas Administration API v2. Pass credentials via environment variables rather than command-line flags:

- **Service account (recommended)**: `MONGODB_ATLAS_CLIENT_ID` and `MONGODB_ATLAS_CLIENT_SECRET`, exchanged for a one-hour OAuth Bearer token.
- **API key**: `MONGODB_ATLAS_PUBLIC_KEY` and `MONGODB_ATLAS_PRIVATE_KEY` using HTTP Digest authentication. Bash passes credentials to `curl` via a private `-K` config file so secrets never appear in process listings.

Specify the project with `--atlas-project-id`, `--cloud-project`, or `MONGODB_ATLAS_PROJECT_ID`; if omitted, the collector searches accessible projects via `GET /groups`. Machine specs resolve from the electable `instanceSize` (`M10`..`M300`, `R40`..`R60`) and `diskSizeGB`. Process and data-partition measurements are fetched at 5-minute granularity (`PT5M`, or `PT1M` for 1–2 day windows) using normalized CPU percentages, memory utilization, network bytes, connections, opcounters, disk IOPS, disk throughput, and disk space used.

Grant the service account or API key **Project Read Only** on the project (or **Organization Read Only** when auto-discovering the project).

## Output File Schemas

- **`dma__<engine>_db_machine_specs.csv`**:
  ```text
  machine_name|physical_cpu_count|logical_cpu_count|os_memory_mb|disk_size_bytes|disk_used_size_bytes|primary_mac|ip_addresses|cpu_socket_count|os_version|cpu_architecture
  ```
- **`dma__<engine>_cloud_metrics.csv`**:
  ```text
  cloud_provider|service_type|resource_id|metric_name|native_metric_name|unit|sample_time_utc|period_seconds|stat_avg|stat_max|stat_p95|stat_p99
  ```

## Minimum-Privilege Read-Only IAM Policies

### AWS (RDS, Aurora, DocumentDB, EC2 Self-Managed)

Amazon DocumentDB uses `rds:DescribeDBInstances` and `rds:DescribeDBClusters` for `aws docdb describe-*` calls, so it needs no extra permission.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DmaCloudMetricsAndMachineSpecsReadOnly",
      "Effect": "Allow",
      "Action": [
        "cloudwatch:GetMetricData",
        "cloudwatch:GetMetricStatistics",
        "cloudwatch:ListMetrics",
        "pi:GetResourceMetrics",
        "rds:DescribeDBInstances",
        "rds:DescribeDBClusters",
        "ec2:DescribeInstances",
        "ec2:DescribeInstanceTypes",
        "ec2:DescribeVolumes",
        "odb:ListCloudVmClusters",
        "odb:ListCloudAutonomousVmClusters"
      ],
      "Resource": "*"
    }
  ]
}
```

### Azure (Azure SQL, Flexible Server, Cosmos DB for MongoDB, Azure VM)

Assign built-in `Monitoring Reader` + `Reader` on the target Resource Group, or use a custom role with:

```json
{
  "Name": "DMA Cloud Metrics and Machine Specs Reader",
  "IsCustom": true,
  "Description": "Read-only access to Azure Monitor metrics and database/VM hardware SKUs for DMA assessment.",
  "Actions": [
    "Microsoft.Insights/metrics/read",
    "Microsoft.Insights/metricDefinitions/read",
    "Microsoft.Sql/servers/read",
    "Microsoft.Sql/servers/databases/read",
    "Microsoft.Sql/managedInstances/read",
    "Microsoft.DBforPostgreSQL/flexibleServers/read",
    "Microsoft.DBforMySQL/flexibleServers/read",
    "Microsoft.Compute/virtualMachines/read",
    "Oracle.Database/cloudVmClusters/read",
    "Oracle.Database/autonomousDatabases/read",
    "Microsoft.DocumentDB/mongoClusters/read",
    "Microsoft.DocumentDB/databaseAccounts/read",
    "Microsoft.Compute/disks/read",
    "Microsoft.Compute/skus/read",
    "Microsoft.Network/networkInterfaces/read",
    "Microsoft.Network/publicIPAddresses/read"
  ],
  "NotActions": [],
  "DataActions": [],
  "NotDataActions": []
}
```

### Google Cloud (Cloud SQL, AlloyDB, Compute Engine)

Assign `roles/monitoring.viewer` + `roles/cloudsql.viewer` + `roles/alloydb.viewer` + `roles/compute.viewer`, or a custom role with:

```yaml
title: "DMA Cloud Metrics and Machine Specs Reader"
description: "Minimum permissions for DMA to resolve instance hardware specs and query 30-day Cloud Monitoring time series."
stage: "GA"
includedPermissions:
  - monitoring.timeSeries.list
  - monitoring.metricDescriptors.list
  - cloudsql.instances.get
  - cloudsql.instances.list
  - alloydb.clusters.get
  - alloydb.clusters.list
  - alloydb.instances.get
  - alloydb.instances.list
  - compute.instances.get
  - compute.instances.list
  - compute.disks.get
  - compute.machineTypes.get
  - oracledatabase.cloudVmClusters.list
  - oracledatabase.autonomousDatabases.list
```

### Oracle Cloud Infrastructure (OCI)

```text
Allow group DmaAssessmentReaders to inspect db-systems in compartment <compartment-name>
Allow group DmaAssessmentReaders to inspect db-nodes in compartment <compartment-name>
Allow group DmaAssessmentReaders to read autonomous-databases in compartment <compartment-name>
Allow group DmaAssessmentReaders to read psql-db-systems in compartment <compartment-name>
Allow group DmaAssessmentReaders to read mysql-db-systems in compartment <compartment-name>
Allow group DmaAssessmentReaders to inspect instances in compartment <compartment-name>
Allow group DmaAssessmentReaders to inspect volumes in compartment <compartment-name>
Allow group DmaAssessmentReaders to read cloud-vmclusters in compartment <compartment-name>
Allow group DmaAssessmentReaders to read metrics in compartment <compartment-name>
```
