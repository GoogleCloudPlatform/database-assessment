# MongoDB Collector

The DMA MongoDB collector provides offline scripts (`collect-data.sh` on Linux and macOS, and `collect-data.ps1` on Windows PowerShell 5.1+) for MongoDB 4.2 through 8.0, MongoDB Atlas, Amazon DocumentDB, and Azure Cosmos DB for MongoDB.

## Download

- **Linux / macOS**: [dma-collector-mongodb-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-linux.zip)
- **Windows**: [dma-collector-mongodb-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-windows.zip)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) (see [Verify a download](../index.md#verify-a-download))

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Overview

The MongoDB collector inspects cluster topology, WiredTiger storage and cache statistics, collection and index catalogs, and sampled BSON document structures (`$sample` with `.find().limit(N)` fallback). It never exports customer document values.

| Feature | Specification |
| :--- | :--- |
| **Supported engines** | MongoDB Community and Enterprise (4.2–8.0), MongoDB Atlas (M10+), Amazon DocumentDB, Azure Cosmos DB for MongoDB |
| **Script platforms** | Linux and macOS (`collect-data.sh`), Windows PowerShell 5.1+ (`collect-data.ps1`) |
| **Client tool** | `mongosh` |
| **Sampling strategy** | Reservoir `$sample` (default 1,000 docs per collection across `collection_details` and `data_types`) with `.find().limit(N)` fallback and delta sampling (`--min-delta-seconds 5`) |
| **Workload and OS history** | Local or `--ftdc-dir` (`-FtdcDir`) FTDC `diagnostic.data` 30-day history, opt-in `--oplog-history`, OS ring-buffer history (Linux `sadf`, or AIX `topasout -R detailed` via `--vm-user` SSH), and `--prometheus-url` |
| **Cloud telemetry** | Enabled by default (`--cloud-metrics auto` / `atlas`, 30-day lookback; disable with `--cloud-metrics off`): MongoDB Atlas API v2, AWS CloudWatch, Azure Monitor, Google Cloud, OCI, and Prometheus (`--cloud-metrics prometheus`) ({doc}`../telemetry/cloud_metrics`) |
| **Custom host telemetry** | Optional `host_perf_metrics.csv` ({doc}`../telemetry/host_perf_metrics_csv`) |

## Read-only user setup

Run `./create-user.sh` on Linux/macOS or `.\create-user.ps1` on Windows to create a read-only user on `admin` (use `./drop-user.sh` or `.\drop-user.ps1` to remove it). You can also run `grants/create_collection_user.js` directly and verify access with `--precheck` or `grants/precheck.js` (see `REQUIRED_PRIVILEGES.md` inside the archive).

The bundled `grants/create_collection_user.js` script reads `DMA_COLLECTOR_USER` (default `dma_collector`) and `DMA_COLLECTOR_PASSWORD` from environment variables:

```bash
DMA_COLLECTOR_USER=dma_collector DMA_COLLECTOR_PASSWORD='<strong_password>' \
  mongosh "<admin-uri>" --file grants/create_collection_user.js
```

For manual setup in an interactive `mongosh` session, use this equivalent:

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
- `read@local` and `read@config` grant read access to `local.oplog.rs` and `config.*` sharding metadata, which `readAnyDatabase` excludes by default.
- `dmaCollectorMetadata` grants `viewUser` and `viewRole` without requiring `userAdminAnyDatabase` (managed services that block custom roles fall back cleanly).

## Run the collector

::::{tab-set}

:::{tab-item} Linux / macOS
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

:::{tab-item} Windows
:sync: windows

```powershell
Expand-Archive .\dma-collector-mongodb-windows.zip -DestinationPath .\dma-mongodb
cd .\dma-mongodb
Unblock-File .\*.ps1, .\*.psm1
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

## TLS, X.509, and LDAP (`$external`) authentication

Both scripts reject command-line passwords (`--password` / `-W` and `user:password@host` inside `--connection`) with exit code `2`. Pass SCRAM or LDAP passwords with `DMA_MONGO_PASSWORD` or `--prompt-password` (`-PromptPassword`). X.509 uses a client certificate without a password.

Explicit flags override URI query options. Extra URI options such as `readPreference`, `replicaSet`, and `retryWrites` pass through to `mongosh` on every connection.

| URI option | Effect | Equivalent flag |
| :--- | :--- | :--- |
| `tls=true` / `ssl=true` | Enable TLS | `--tls` (`-Tls`) |
| `tlsCAFile=<percent-encoded path>` | CA bundle for server verification (implies TLS) | `--tls-ca-file` (`-TlsCaFile`) |
| `tlsCertificateKeyFile=<percent-encoded path>` | Client certificate and key PEM (implies TLS) | `--tls-cert-key-file` (`-TlsCertKeyFile`) |
| `authSource=<db>` | Authentication database (`%24external` for `$external`) | `--auth-database` (`-AuthDatabase`) |
| `authMechanism=<mech>` | `SCRAM-SHA-256`, `SCRAM-SHA-1`, `MONGODB-X509`, `PLAIN` (LDAP), `GSSAPI` | `--auth-mechanism` (`-AuthMechanism`) |
| `tlsCertificateKeyFilePassword=...` | Rejected: decrypt the key into a `0600` PEM file instead | — |

`MONGODB-X509` sets `authSource=$external`, requires a client certificate, and never sends a password. It passes `--username` only when specified explicitly; otherwise, the certificate subject is the identity. Single-quote URIs so the shell does not split on `&`.

### X.509 client certificate

::::{tab-set}

:::{tab-item} Linux / macOS
:sync: linux

```bash
./collect-data.sh \
  -c 'mongodb://mongo-prod.example.com:27017/appdb?tls=true&authMechanism=MONGODB-X509&authSource=%24external&tlsCAFile=%2Fetc%2Fssl%2Fmongo-ca.crt&tlsCertificateKeyFile=%2Fetc%2Fssl%2Fdma-client.pem' \
  --no-prompt
```

:::

:::{tab-item} Windows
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

## Collected datasets

Every MongoDB collection archive includes `dma_manifest.json` (with SHA-256 checksums) and pipe-delimited (`|`) UTF-8 CSV files:

| Query ID | Output file | Requirement | Description |
| :--- | :--- | :--- | :--- |
| `instance_details` | `dma__mongodb_instance_details.csv` | Required | Cluster topology, server version, edition, storage engine, and BSON limits |
| `database_details` | `dma__mongodb_database_details.csv` | Required | Per-database collection, view, and index counts with logical data, storage, and index sizes |
| `collection_details` | `dma__mongodb_collection_details.csv` | Required | Document counts, average/max BSON size, storage/index bytes, validator metadata, and sampled structural schema metrics |
| `index_details` | `dma__mongodb_index_details.csv` | Required | Index types (`btree`, `wildcard`, `text`, `geospatial_2d`, `geospatial_2dsphere`, `hashed`, `clustered`, `vectorSearch`, `atlasSearch`), `is_ttl` flag, size bytes, and `$indexStats` ops |
| `data_types` | `dma__mongodb_data_types.csv` | Optional | Sampled BSON field-type inventory with zero customer document values |
| `perf_counters_live` | `dma__mongodb_perf_counters_live.csv` | Optional (Sampled) | `serverStatus` opcounters, connections, WiredTiger cache/eviction metrics, and aggregation operator counters |
| `perf_statements_profiler` | `dma__mongodb_perf_statements_profiler.csv` | Optional | Sanitized command shapes from `system.profile` (no literal values) with latency and collection-scan flags; requires profiling (`db.setProfilingLevel(1)` or `2`) |
| `settings` | `dma__mongodb_settings.csv` | Optional | Redacted server parameters, command-line options, feature compatibility version, and TLS config |
| `users` | `dma__mongodb_users.csv` | Optional | Database users, custom roles, authentication mechanisms, and privilege counts (no password hashes) |
| `connections` | `dma__mongodb_connections.csv` | Optional (Sampled) | Active, idle, and session connection counts grouped by client driver and application name (no client IPs; `conn_available` is in `perf_counters_live`) |
| `replication` | `dma__mongodb_replication.csv` | Optional | Replica set member states, lag, and `local.oplog.rs` capacity and retention window |
| `perf_oplog_hist` | `dma__mongodb_perf_oplog_hist.csv` | Optional | Opt-in (`--oplog-history` / `-OplogHistory`) hourly write-rate breakdown over 30 days within the oplog window |
| `sharding_topology` | `dma__mongodb_sharding_topology.csv` | Optional | Shards, sharded collections, chunk counts, balancer status, and zone-sharding metadata |
| `db_machine_specs` | `dma__mongodb_db_machine_specs.csv` | Optional (Host) | Host CPU cores, physical memory, NUMA nodes, and OS kernel version |
| `host_counters` | `dma__mongodb_host_counters.csv` | Optional (Sampled) | Sampled OS CPU, memory, swap, disk I/O, and network counters |
| `host_history` | `dma__mongodb_host_history.csv` | Optional (Host) | 30-day OS ring-buffer history from Linux `sysstat`/`sadf` (local or `--vm-user` SSH) or AIX `topasout -R detailed` via `--vm-user` SSH |
| `perf_ftdc_hist` | `dma__mongodb_perf_ftdc_hist.csv` | Optional (Host) | 30-day 5-minute CPU, memory, disk, network, connection, and opcounter metrics decoded from local or `--ftdc-dir` / `-FtdcDir` FTDC (`diagnostic.data`) |
| `cloud_metrics` | `dma__mongodb_cloud_metrics.csv` | Optional (Cloud) | Default 30-day 5-minute telemetry from MongoDB Atlas API v2, AWS CloudWatch, Azure Monitor, Google Cloud, OCI, or Prometheus |

## De-identification (`--mask` / `-Mask`)

Pass `--mask` (or `-Mask` in PowerShell) to pseudonymize database, collection, index, user, and hostname identifiers before packaging. Built-in databases (`admin`, `local`, `config`), `system.*` collections, and built-in MongoDB roles stay readable.
