# Machine & Cloud Provider Metrics

Local OS commands cannot inspect the underlying hypervisor or managed hardware on cloud-hosted databases. Cloud metric collection covers AWS (RDS, Aurora, DocumentDB, EC2) and Azure (SQL Database, Managed Instance, Flexible Server, Cosmos DB, VMs). It also supports Google Cloud (Cloud SQL, AlloyDB, Compute Engine), OCI (Base DB, Autonomous DB, Exascale, PostgreSQL, MySQL HeatWave), MongoDB Atlas, and Prometheus.

The standalone DMA collector scripts (`collect-data.sh` and `collect-data.ps1`) enable cloud collection by default (`--cloud-metrics auto`). Pass `--cloud-metrics off` or `--no-cloud-metrics` (`-CloudMetrics off` or `-NoCloudMetrics` in PowerShell) to skip cloud API queries.

Cloud collection performs three tasks:

1. **Detects the cloud provider and service tier** automatically.
2. **Populates `dma__<engine>_db_machine_specs.csv`**: Resolves the instance shape (such as `db.r6g.2xlarge`, `Standard_E8ds_v5`, `db-custom-8-32768`, or `VM.Standard.E4.Flex`) from the cloud control plane when local OS specs are missing.
3. **Populates `dma__<engine>_cloud_metrics.csv`**: Fetches CPU, memory, read/write IOPS, throughput, storage, network, connections, and latency time series where published by the provider (see [OCI Monitoring coverage](#oci-monitoring-coverage) for Oracle Cloud Infrastructure specifics). Set the sample interval with `--cloud-period` or `--cloud-period-seconds` (`-CloudPeriod` or `-CloudPeriodSeconds` in PowerShell) to `60`, `300` (default), or `3600` seconds. Set the lookback window with `--cloud-days` or `--cloud-window-days` (`-CloudDays` or `-CloudWindowDays`) between `1` and `30` days (default `30`). MongoDB Atlas uses `PT1M` granularity for 1–2 day windows and `PT5M` for longer windows. AWS Performance Insights `db.load.avg` is capped at 7 days to match free-tier retention.

Missing cloud CLIs, missing credentials, or denied IAM permissions never fail a database collection. Instead, the collector logs a warning to `dma_collection_error.log`, records a `skipped_*` status in `dma_manifest.json`, and continues.

## Telemetry precedence

During assessment builds, DMA selects the highest-priority metric source available for each signal family and hour:

1. **Custom performance CSV (`host_perf_metrics.csv`)**: Overrides all other sources for the metric columns you supply (see {doc}`host_perf_metrics_csv`).
2. **Native engine history**: Built-in engine history (Oracle AWR/Statspack, SQL Server Query Store and ring buffers, PostgreSQL `pg_profile`/PoWA/`pg_stat_monitor`, MongoDB FTDC) takes precedence on covered hours.
3. **Cloud provider metrics (`--cloud-metrics`)**: Fills uncovered hours from cloud control-plane APIs or Prometheus.
4. **OS host history (`sadf` / `topasrec`)**: Linux `sysstat`/`sar` and AIX `topasrec` logs fill remaining historical gaps.
5. **Live delta counters**: Short-window live database snapshots provide fallback metrics when no history is available.

## How auto-detection works

When `--cloud-metrics auto` is active, the collector checks detection signals in order:

1. **Explicit CLI flags**: Pass `--cloud-metrics` or `--cloud-provider` (`aws`, `azure`, `gcp`, `oci`, `atlas`, or `prometheus`) with `--cloud-resource-id <id>` (`-CloudMetrics`, `-CloudProvider`, and `-CloudResourceId` in PowerShell). For OCI, you can also pass `--oci-compartment-id <ocid>` (alias `--cloud-compartment`), `--oci-region <region>`, `--oci-profile <profile>`, and `--cloud-region <region>` (fallback region; overridden by `--oci-region`, OCID, `V$PDBS.CLOUD_IDENTITY`, or `.adb.<region>` endpoints; PowerShell equivalents are `-OciCompartmentId` / `-CloudCompartment`, `-OciRegion`, `-OciProfile`, and `-CloudRegion`). Setting `--prometheus-url` or `PROMETHEUS_URL` also selects Prometheus.
2. **Endpoint hostname and CNAME resolution**: Matches managed cloud domains such as `*.rds.amazonaws.com`, `*.docdb.amazonaws.com`, `*.database.windows.net`, `*.postgres.database.azure.com`, `*.mysql.database.azure.com`, `*.mariadb.database.azure.com`, `*.cosmos.azure.com` (`*.mongo.cosmos.azure.com`, `*.mongocluster.cosmos.azure.com`), `*.sql.goog`, `*.alloydb.goog`, `*.alloydb-psc.goog`, `*.oraclevcn.com`, `*.oraclecloud.com` (`*.adb.*.oraclecloud.com`), and `*.mongodb.net`. It also checks CNAME chains and VM-internal hostnames such as `*.ec2.internal`, `*.compute.internal`, `*.c.<project>.internal`, `*.google.internal`, and `*.internal.cloudapp.net`. The collector checks the database's own reported hostname the same way, so private-IP connections still resolve the cloud.
3. **Database platform probes and catalog signatures**: Checks managed-service markers from database platform probes and collected catalog files. Examples include `rdsadmin`, `aurora_version`, `cloudsql*` (`cloudsqladmin`, `cloudsqlsuperuser`), `alloydb`, Azure SQL editions, Db2 on Cloud `DB2_WORKLOAD`, OCI PostgreSQL `oci_admin`, and MySQL HeatWave `rapid_*`. On Oracle 21c+, `V$PDBS.CLOUD_IDENTITY` supplies the OCI database OCID, compartment, and region automatically; on Oracle 19c, the collector probes `V$PDBS.CLOUD_IDENTITY` at runtime (it is populated on Autonomous Database but is often absent or `NULL` on 19c Base Database systems, which then need `--oci-compartment-id` / `--cloud-compartment` or `--cloud-resource-id <ocid>`).
4. **Local instance metadata probe (IMDS)**: Probes `169.254.169.254` (1-second timeout; Google Cloud, Azure, OCI `/opc/v2/instance/`, or AWS IMDSv2) when connecting to a local address. Local addresses include loopback (`localhost`, `127.0.0.1`, `::1`), Unix sockets, and the collector host's own hostname or IP. This probe is skipped for remote managed services such as Databricks, MongoDB Atlas, IBM Db2 on Cloud, Amazon DocumentDB, and Azure Cosmos DB. Connecting from a jump host to a remote host or private IP never assigns the jump host's VM specs. If you connect through a local `localhost` SSH port forward, pass `--cloud-metrics off` unless the database reports its own cloud hostname.
5. **Remote private-IP lookup**: When targeting a remote private IP or internal DNS name, the collector uses its host cloud only as a lookup hint. It searches for the database VM by private IP, DNS name, or tag using `aws ec2 describe-instances`, `az vm list -d`, or `gcloud compute instances list`. Remote OCI Compute VM lookup matches by `display-name` rather than private IP, so private-IP self-managed OCI Compute VMs require `--cloud-resource-id ocid1.instance.*`. If no matching VM is found, the collector skips this step.
6. **Cloud CLI endpoint discovery**: Queries `aws`, `az`, `gcloud`, or `oci` on `PATH` to match the target. MongoDB Atlas and Prometheus need no cloud CLI because the collector calls their HTTP APIs directly.

## Provider details

### Oracle Database@AWS, @Google Cloud, @Azure, and OCI Exascale

Oracle collections match multicloud clusters by SCAN DNS name, cluster or database name, or node hostname, resolving specs through the host cloud's CLI:

- **Oracle Database@AWS**: Uses `aws odb list-cloud-vm-clusters` and `aws odb list-cloud-autonomous-vm-clusters`. Without OCI access, Exadata VM cluster CPU and memory come from CloudWatch `AWS/ODB`. RDS Custom for Oracle instances use the standard RDS and EC2 paths.
- **Oracle AI Database@Google Cloud**: Uses `gcloud oracle-database cloud-vm-clusters list`, `autonomous-databases list`, `db-systems list`, and `exadb-vm-clusters list` with `--location=-`. Autonomous Databases match `privateEndpoint` and `privateEndpointIp`, and Exascale clusters read OCIDs from `ociUri` when `ocid` is absent. Machine specs come from Google Cloud; metrics come from OCI.
- **Oracle Database@Azure**: Uses `az rest` against `Oracle.Database/cloudVmClusters` and `Oracle.Database/autonomousDatabases`. Without OCI access, Azure Monitor supplies cluster and Autonomous Database metrics.

When the `oci` CLI can read the resource OCID, the collector queries OCI Monitoring first and falls back to the host cloud if OCI returns no rows. OCI Exadata on Exascale (`ocid1.exadbvmcluster.*`) reads cluster-total ECPU and memory directly from the top-level `ExadbVmCluster` fields (`enabled-e-cpu-count` and `memory-size-in-gbs`). The collector discovers the compartment from any OCI OCID, so `--cloud-resource-id <ocid>` works without `--oci-compartment-id` (or `--cloud-compartment`).

### OCI Monitoring coverage

OCI's default Monitoring namespaces publish different metric sets per Oracle target type:

- **OCI Base Database & Exadata / Exascale** (`oci_database_cluster` and `oci_database`): Collects `cpu_utilization_pct`, `memory_utilization_pct` (inverted from OCI's available-memory percentage), and `storage_used_bytes` (Base DB / `ocid1.database.*`). Default namespaces do not publish IOPS, throughput, latency, or active session counts; use AWR or Statspack (`--stats-src awr|statspack`) for full I/O and session history.
- **OCI Autonomous Database** (`oci_autonomous_database`): Collects `cpu_utilization_pct`, `memory_utilization_pct`, **`read_iops` only** (1-minute 8 KB physical block reads scaled by `1/60`), **`read_throughput_bytes_per_sec` only** (`IOThroughput` scaled by `1/60`), `storage_used_bytes`, and `active_connections`. OCI does not publish write IOPS, write throughput, or disk latency in `oci_autonomous_database`; run with `--stats-src awr` (included on Autonomous Database) for write I/O and wait latency.
- **OCI Compute VM** (`oci_computeagent`): Collects `cpu_utilization_pct`, `memory_utilization_pct`, read/write IOPS, read/write throughput, and network RX/TX using MQL `.rate()` (sub-interval `stat_max` and `stat_p95` are left blank on cumulative `.rate()` counters). OCI Monitoring does not publish guest filesystem utilization or disk latency for Compute VMs; rely on AWR/Statspack or `host_history` (`sysstat`/`sar`) where available.

### When `--oci-compartment-id` is required

Pass `--oci-compartment-id <ocid>` (alias `--cloud-compartment`; `-OciCompartmentId` in PowerShell) only when the collector does not already know the target's OCI OCID and must list OCI resources by hostname or name. Without it in those cases, cloud metrics are skipped with `skipped_missing_scope`.

- **Required (unless you pass `--cloud-resource-id <ocid>` instead)**:
  - **Oracle 19c Base Database, Exadata, or Exascale** when `V$PDBS.CLOUD_IDENTITY` is absent or `NULL`, and **Oracle 11gR2–18c** on OCI (where `V$PDBS.CLOUD_IDENTITY` does not exist).
  - **OCI Database with PostgreSQL** and **OCI MySQL HeatWave** (neither exposes a resource OCID in SQL catalogs).
  - **OCI Autonomous Database** only when `V$PDBS.CLOUD_IDENTITY` cannot be read (for example, restricted privileges or a `MOUNTED` standby).
  - **Remote OCI Compute VMs** matched by `display-name` (private-IP VMs require `--cloud-resource-id ocid1.instance.*` instead).
- **Not required**:
  - **Oracle Autonomous Database (19c/26ai) and Oracle 21c+ on OCI**, where `V$PDBS.CLOUD_IDENTITY` supplies the database OCID, compartment, and region automatically.
  - **Any run passing `--cloud-resource-id <ocid>`**, since the collector reads `compartment-id` directly from the resource OCID.
  - **Local runs on the database's own OCI Compute VM**, where IMDS (`169.254.169.254/opc/v2/instance/`) provides both the instance OCID and `compartmentId`.
  - **Multicloud Oracle (`Oracle AI Database@Google Cloud`, `@AWS`, `@Azure`)**, where the host cloud CLI supplies the OCI OCID.

Google Cloud's `ALIGN_PERCENTILE_95` aligner applies only to distribution metrics. For double-valued gauges (`cpu/utilization`, `memory/utilization`, `cpu/average_utilization`), the collector computes `stat_p95` from 60-second samples inside each 5-minute window.

### Amazon DocumentDB and Azure Cosmos DB for MongoDB

- **Amazon DocumentDB**: Uses `aws docdb describe-db-clusters` and `describe-db-instances`, resolving machine specs through `ec2 describe-instance-types`. Storage grows on demand, so `disk_size_bytes` stays blank. CloudWatch `AWS/DocDB` supplies CPU, freeable memory, throughput, network, connections, operation counters, volume IOPS, and volume bytes used.
- **Azure Cosmos DB for MongoDB vCore**: Matches `Microsoft.DocumentDB/mongoClusters` by name and multiplies the compute tier (`M10`..`M200`) and storage by shard count. Azure Monitor supplies CPU, memory, IOPS, storage, and network ingress/egress.
- **Azure Cosmos DB for MongoDB RU**: Request-unit accounts have no fixed VM shape, so machine specs are left empty. Azure Monitor supplies `NormalizedRUConsumption`, `TotalRequestUnits`, `TotalRequests`, `DataUsage`, and server-side latency. The collector requests optional metrics individually so an unsupported metric does not fail the batch.

### MongoDB Atlas

`*.mongodb.net` targets (and `--cloud-metrics atlas`) use the Atlas Administration API v2. Pass credentials via environment variables rather than command-line flags:

- **Service account (recommended)**: `MONGODB_ATLAS_CLIENT_ID` and `MONGODB_ATLAS_CLIENT_SECRET`, exchanged for a one-hour OAuth Bearer token.
- **API key**: `MONGODB_ATLAS_PUBLIC_KEY` and `MONGODB_ATLAS_PRIVATE_KEY` using HTTP Digest authentication. Bash passes credentials to `curl` via a private `-K` config file so secrets never appear in process listings.

Specify the project with `--atlas-project-id`, `--cloud-project`, or `MONGODB_ATLAS_PROJECT_ID`; if omitted, the collector searches accessible projects via `GET /groups`. Machine specs resolve from the electable `instanceSize` (`M10`..`M300`, `R40`..`R60`) and `diskSizeGB`. The collector fetches process and data-partition measurements at 5-minute granularity (`PT5M`, or `PT1M` for 1–2 day windows). Metrics cover normalized CPU percentages, memory utilization, network bytes, connections, opcounters, disk IOPS, disk throughput, and disk space used.

Grant the service account or API key **Project Read Only** on the project (or **Organization Read Only** when auto-discovering the project).

### Prometheus and Percona PMM

Select Prometheus or Percona PMM by passing `--cloud-metrics prometheus` (or `--prometheus-url` / `PROMETHEUS_URL`). You can also set `--prometheus-token` (`PROMETHEUS_TOKEN` for Bearer authentication) and `--prometheus-instance` (`PROMETHEUS_INSTANCE`).

The collector queries `GET /api/v1/query_range` for `node_exporter` host metrics on all engines, `postgres_exporter` on PostgreSQL, and `mysqld_exporter` on MySQL. It writes `dma__<engine>_cloud_metrics.csv` and does not populate `dma__<engine>_db_machine_specs.csv`.

## Output file schemas

- **`dma__<engine>_db_machine_specs.csv`**:
  ```text
  machine_name|physical_cpu_count|logical_cpu_count|os_memory_mb|disk_size_bytes|disk_used_size_bytes|primary_mac|ip_addresses|cpu_socket_count|os_version|cpu_architecture
  ```
- **`dma__<engine>_cloud_metrics.csv`**:
  ```text
  cloud_provider|service_type|resource_id|metric_name|native_metric_name|unit|sample_time_utc|period_seconds|stat_avg|stat_max|stat_p95|stat_p99|stat_min
  ```

## Required permissions

### AWS (RDS, Aurora, DocumentDB, EC2 self-managed)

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
  - cloudsql.tiers.list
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
  - oracledatabase.dbSystems.list
  - oracledatabase.exadbVmClusters.list
```

### Oracle Cloud Infrastructure (OCI)

For user or API-key authentication (`~/.oci/config`):

```text
Allow group DmaAssessmentReaders to read db-systems in compartment <compartment-name>
Allow group DmaAssessmentReaders to read databases in compartment <compartment-name>
Allow group DmaAssessmentReaders to read autonomous-databases in compartment <compartment-name>
Allow group DmaAssessmentReaders to read cloud-vmclusters in compartment <compartment-name>
Allow group DmaAssessmentReaders to read vmclusters in compartment <compartment-name>
Allow group DmaAssessmentReaders to read exadb-vm-clusters in compartment <compartment-name>
Allow group DmaAssessmentReaders to read postgres-db-systems in compartment <compartment-name>
Allow group DmaAssessmentReaders to read mysql-instances in compartment <compartment-name>
Allow group DmaAssessmentReaders to read instances in compartment <compartment-name>
Allow group DmaAssessmentReaders to read metrics in compartment <compartment-name>
```

When running the collector from an OCI Compute instance using **Instance Principal** authentication, grant the same statements to a dynamic group matching the collector VM (replace `group DmaAssessmentReaders` with `dynamic-group <dynamic-group-name>`) and export `OCI_CLI_AUTH=instance_principal` before running the collector:

```bash
export OCI_CLI_AUTH=instance_principal
./collect-data.sh \
  --host db19c-scan.sub.vcn.oraclevcn.com --port 1521 --database ORCL --user C##DMA_COLLECTOR \
  --stats-src awr --accept-diagnostics-license \
  --cloud-metrics oci --oci-compartment-id ocid1.compartment.oc1..example --oci-region us-ashburn-1
```

For private-IP self-managed databases on OCI Compute VMs, pass `--cloud-provider oci --cloud-resource-id ocid1.instance.<region>..example` (PowerShell: `-CloudProvider oci -CloudResourceId "ocid1.instance.<region>..example"`).
