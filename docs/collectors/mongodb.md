# MongoDB Collector

The DMA MongoDB collector provides standalone offline collection scripts (`collect-data.sh` on Linux and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for MongoDB 4.2–8.0, MongoDB Atlas, Amazon DocumentDB, and Azure Cosmos DB for MongoDB.

## Download

- **Linux / macOS**: [dma-collector-mongodb-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-linux.zip)
- **Windows**: [dma-collector-mongodb-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The MongoDB collector inspects cluster topology, WiredTiger storage and cache statistics, collection and index catalogs, and sampled BSON document structures (`$sample` with automatic `.find().limit(N)` fallback) without exporting any customer document values.

| Feature | Specification |
| :--- | :--- |
| **Supported Engines** | MongoDB Community / Enterprise (4.2–8.0), MongoDB Atlas (M10+), Amazon DocumentDB, Azure Cosmos DB for MongoDB |
| **Script Platforms** | Linux / macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client Tool** | `mongosh` |
| **Sampling Strategy** | Reservoir `$sample` (default 1,000 documents per collection, shared across `collection_details` and `data_types`) with `.find().limit(N)` fallback, plus single-shot delta sampling (`--min-delta-seconds 5`) |
| **Workload & OS History** | Local FTDC `diagnostic.data` 30-day history, opt-in `--oplog-history` (30-day window), OS ring-buffer history (30-day default via Linux `sadf` and AIX `topasout -R detailed`), and optional `--prometheus-url` |
| **Cloud Telemetry** | Enabled by default (`--cloud-metrics auto` / `atlas`, 30-day lookback; disable with `--cloud-metrics off`): MongoDB Atlas API v2, AWS CloudWatch (`AWS/DocDB`, `AWS/EC2`), Azure Monitor, Google Cloud, and OCI ({doc}`../telemetry/cloud_metrics`) |
| **Custom Host Telemetry** | Optional `host_perf_metrics.csv` ({doc}`../telemetry/host_perf_metrics_csv`) |

## Least-Privilege Read-Only User Setup

Before running the collector, create a dedicated read-only user on the `admin` database using the bundled `grants/create_collection_user.js` script (and review `REQUIRED_PRIVILEGES.md` inside the archive):

```javascript
db = db.getSiblingDB("admin");
const collectorRoles = [
  { role: "clusterMonitor", db: "admin" },
  { role: "readAnyDatabase", db: "admin" },
  { role: "read", db: "local" },
  { role: "read", db: "config" }
];
try {
  const metadataPrivileges = [
    { resource: { db: "", collection: "" }, actions: ["viewUser", "viewRole"] }
  ];
  if (db.getRole("dmaCollectorMetadata")) {
    db.updateRole("dmaCollectorMetadata", { privileges: metadataPrivileges, roles: [] });
  } else {
    db.createRole({
      role: "dmaCollectorMetadata",
      privileges: metadataPrivileges,
      roles: []
    });
  }
  collectorRoles.push({ role: "dmaCollectorMetadata", db: "admin" });
} catch (roleErr) {
  print("Note: Could not create custom role dmaCollectorMetadata: " + (roleErr && roleErr.message ? roleErr.message : String(roleErr)));
}

db.createUser({
  user: "dma_collector",
  pwd: passwordPrompt(),
  roles: collectorRoles
});
```

- `clusterMonitor` grants read access to `serverStatus`, `replSetGetStatus`, `hostInfo`, `buildInfo`, `getCmdLineOpts`, and `listDatabases`.
- `readAnyDatabase` grants read access to per-database `$collStats`, `$indexStats`, `listCollections`, and BSON structural sampling across user databases.
- `read@local` and `read@config` grant read access to `local.oplog.rs` (oplog retention window and `--oplog-history`) and `config.*` (sharding topology), which `readAnyDatabase` excludes by default.
- `dmaCollectorMetadata` grants least-privilege `viewUser` and `viewRole` actions without requiring `userAdminAnyDatabase` (falling back on managed services that restrict custom roles).

## Running the Collection

::::{tab-set}

:::{tab-item} Linux / macOS (Bash)
:sync: linux

```bash
unzip dma-collector-mongodb-linux.zip -d dma-mongodb
cd dma-mongodb
./collect-data.sh \
  --uri "mongodb://dma_collector@mongo-prod.example.com:27017/admin?readPreference=secondaryPreferred" \
  --prompt-password \
  --sample-docs 1000 \
  --min-delta-seconds 5 \
  --cloud-metrics auto \
  --cloud-days 30 \
  --oplog-history \
  --mask
```

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
Expand-Archive .\dma-collector-mongodb-windows.zip -DestinationPath .\dma-mongodb
cd .\dma-mongodb
.\collect-data.ps1 `
  -Connection "mongodb://dma_collector@mongo-prod.example.com:27017/admin?readPreference=secondaryPreferred" `
  -PromptPassword `
  -SampleDocs 1000 `
  -MinDeltaSeconds 5 `
  -CloudMetrics auto `
  -CloudDays 30 `
  -OplogHistory `
  -Mask
```

:::

::::

## TLS, X.509, and LDAP (`$external`) Authentication

The packaged scripts never accept a password on the command line: `--password` / `-W` and `user:password@host` inside `--connection` are rejected with exit code `2`. Pass SCRAM or LDAP passwords via `DMA_MONGO_PASSWORD` or `--prompt-password` (`-PromptPassword`); X.509 uses a client certificate with no password.

Explicit flags override URI query options, and any extra URI options (such as `readPreference`, `replicaSet`, or `retryWrites`) pass through to `mongosh` unchanged on every per-database connection.

| URI option | Effect | Equivalent flag |
| :--- | :--- | :--- |
| `tls=true` / `ssl=true` | Enable TLS | `--tls` (`-Tls`) |
| `tlsCAFile=<percent-encoded path>` | CA bundle for server verification (implies TLS) | `--tls-ca-file` (`-TlsCaFile`) |
| `tlsCertificateKeyFile=<percent-encoded path>` | Client certificate + key PEM (implies TLS) | `--tls-cert-key-file` (`-TlsCertKeyFile`) |
| `authSource=<db>` | Authentication database (`%24external` for `$external`) | `--auth-database` (`-AuthDatabase`) |
| `authMechanism=<mech>` | `SCRAM-SHA-256`, `SCRAM-SHA-1`, `MONGODB-X509`, `PLAIN` (LDAP), `GSSAPI` | `--auth-mechanism` (`-AuthMechanism`) |
| `tlsCertificateKeyFilePassword=...` | Rejected: decrypt the key into a `0600` PEM file instead | — |

`MONGODB-X509` sets `authSource=$external`, requires a client certificate, never sends a password, and only passes `--username` when specified explicitly (otherwise the certificate subject is the identity). Always single-quote the URI so the shell does not split on `&`.

### X.509 client certificate

::::{tab-set}

:::{tab-item} Linux / macOS (Bash)
:sync: linux

```bash
./collect-data.sh \
  -c 'mongodb://mongo-prod.example.com:27017/appdb?tls=true&authMechanism=MONGODB-X509&authSource=%24external&tlsCAFile=%2Fetc%2Fssl%2Fmongo-ca.crt&tlsCertificateKeyFile=%2Fetc%2Fssl%2Fdma-client.pem' \
  --no-prompt
```

:::

:::{tab-item} Windows (PowerShell 5.1+)
:sync: windows

```powershell
.\collect-data.ps1 `
  -Connection 'mongodb://mongo-prod.example.com:27017/appdb' `
  -AuthMechanism MONGODB-X509 -Tls `
  -TlsCaFile 'C:\certs\mongo-ca.crt' -TlsCertKeyFile 'C:\certs\dma-client.pem' `
  -NoPrompt
```

:::

::::

### LDAP (`PLAIN`) over TLS

```bash
export DMA_MONGO_PASSWORD='...'
./collect-data.sh \
  -c 'mongodb://dma_collector@mongo-prod.example.com:27017/appdb?tls=true&authMechanism=PLAIN&authSource=%24external&tlsCAFile=%2Fetc%2Fssl%2Fmongo-ca.crt'
```

## Exported CSV Files (`dma__mongodb_*.csv`)

Every MongoDB collection archive includes `dma_manifest.json` (with SHA-256 checksums) and pipe-delimited (`|`) UTF-8 CSV files:

| Query ID | Output File | Requirement | Description |
| :--- | :--- | :--- | :--- |
| `instance_details` | `dma__mongodb_instance_details.csv` | Required | Cluster topology, server version, edition, storage engine, and BSON limits |
| `database_details` | `dma__mongodb_database_details.csv` | Required | Per-database collection, view, and index counts with logical data, storage, and index sizes |
| `collection_details` | `dma__mongodb_collection_details.csv` | Required | Document counts, average/max BSON size, storage/index bytes, validator metadata, and sampled structural schema metrics |
| `index_details` | `dma__mongodb_index_details.csv` | Required | Index types (`BTREE`, `TEXT`, `2DSPHERE`, `WILDCARD`, `TTL`, `ATLAS_SEARCH`, `ATLAS_VECTOR_SEARCH`), size bytes, and `$indexStats` ops |
| `data_types` | `dma__mongodb_data_types.csv` | Optional | Sampled BSON field-type inventory with zero customer document values |
| `perf_counters_live` | `dma__mongodb_perf_counters_live.csv` | Optional (Sampled) | `serverStatus` opcounters, connections, WiredTiger cache/eviction metrics, and aggregation operator counters |
| `perf_statements_profiler` | `dma__mongodb_perf_statements_profiler.csv` | Optional | Sanitized command shapes from `system.profile` (no literal values) with latency and collection-scan flags |
| `settings` | `dma__mongodb_settings.csv` | Optional | Redacted server parameters, command-line options, feature compatibility version, and TLS config |
| `users` | `dma__mongodb_users.csv` | Optional | Database users, custom roles, authentication mechanisms, and privilege counts (no password hashes) |
| `connections` | `dma__mongodb_connections.csv` | Optional (Sampled) | Active and available connections grouped by client driver and application name (no client IPs) |
| `replication` | `dma__mongodb_replication.csv` | Optional | Replica set member states, lag, and `local.oplog.rs` capacity and retention window |
| `perf_oplog_hist` | `dma__mongodb_perf_oplog_hist.csv` | Optional | Opt-in (`--oplog-history` / `-OplogHistory`) hourly write-rate breakdown over 30 days within the oplog window |
| `sharding_topology` | `dma__mongodb_sharding_topology.csv` | Optional | Shards, sharded collections, chunk counts, balancer status, and zone-sharding metadata |
| `db_machine_specs` | `dma__mongodb_db_machine_specs.csv` | Optional (Host) | Host CPU cores, physical memory, NUMA nodes, and OS kernel version |
| `host_counters` | `dma__mongodb_host_counters.csv` | Optional (Sampled) | Sampled OS CPU, memory, swap, disk I/O, and network counters |
| `host_history` | `dma__mongodb_host_history.csv` | Optional (Host) | 30-day OS ring-buffer history from Linux `sysstat`/`sadf` or IBM AIX `topasout -R detailed` (local or `--vm-user` SSH) |
| `perf_ftdc_hist` | `dma__mongodb_perf_ftdc_hist.csv` | Optional (Host) | 30-day 5-minute CPU, memory, disk, network, connection, and opcounter metrics decoded from local MongoDB FTDC (`diagnostic.data`) |
| `cloud_metrics` | `dma__mongodb_cloud_metrics.csv` | Optional (Cloud) | Default 30-day 5-minute telemetry from MongoDB Atlas API v2, AWS CloudWatch, Azure Monitor, Google Cloud, OCI, or Prometheus |

## De-Identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize database, collection, index, user, and hostname identifiers before packaging while keeping system databases (`admin`, `local`, `config`) readable.
