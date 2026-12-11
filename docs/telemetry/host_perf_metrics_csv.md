# Custom Host Performance CSV (`host_perf_metrics.csv`)

You can supply historical metrics from an external monitoring system to DMA as a `host_perf_metrics.csv` file. Supported sources include Prometheus, Thanos, VictoriaMetrics, Datadog, Dynatrace, New Relic, Zabbix, SolarWinds, VMware vCenter, and data warehouses.

Custom host performance CSVs apply to host- and instance-based engines (Oracle, PostgreSQL, MySQL/MariaDB, SQL Server, IBM Db2, SAP ASE, and MongoDB). Databricks workspaces read utilization directly from Unity Catalog system tables instead.

## Delivery modes

You can provide `host_perf_metrics.csv` in two ways:

1. **Bundled inside a collector archive**: Place `host_perf_metrics.csv` or `host_perf_metrics.csv.gz` at the root of a DMA `.zip`, `.tar`, `.tgz`, or `.tar.gz` collection archive before uploading it.
2. **Uploaded as a standalone file**: Upload a standalone `.csv`, `.tsv`, or `.txt` file (raw or `.gz`), or bundle one or more files inside a `.zip`, `.tar`, `.tgz`, or `.tar.gz` archive. Standalone uploads link automatically to matching databases by hostname regardless of upload order.

### Hostname matching

- **Exact hostname match first**: DMA matches `machine_name` (case-insensitive, trimmed) against hostnames discovered in your collections.
- **Short-hostname fallback**: When one side reports an FQDN (`sql-prod-01.example.com`) and the other reports a short name (`sql-prod-01`), DMA matches them when each side maps the short prefix to a single host. Standalone uploads exclude numeric and IP literals from short-name matching.
- **Single-instance fallback**: Inside a bundled archive, an unmatched `machine_name` maps to the archive's instance only when both the archive and the CSV contain exactly one host. Multi-host CSVs never collapse onto a single instance.

## CSV format and columns

Files can use **comma (`,`)**, **pipe (`|`)**, **tab (`\t`)**, or **semicolon (`;`)** delimiters and must start with a header row. Column names match case-insensitively after converting non-alphanumeric characters (such as spaces, slashes, and hyphens) to underscores (`_`) and trimming leading or trailing underscores.

Only **`machine_name`**, **`timestamp`**, and **at least one recognized metric column** are required. Include only the metrics your monitoring tool tracks; omitted columns fall back to collector-gathered telemetry.

### Identity and window columns

| Accepted Header(s) | Normalized Name | Required | Description |
| :--- | :--- | :---: | :--- |
| `machine_name`, `machine name`, `host_name`, `hostname` | `machine_name` | **Yes** | Hostname of the database server (for example, `db-prod-01` or `db-prod-01.example.com`). |
| `timestamp`, `sample_time_utc`, `time` | `timestamp` | **Yes** | Sample timestamp. ISO-8601 strings with timezone offsets (`2026-05-26T09:00:00-05:00`, `2026-05-26T14:00:00Z`) convert to UTC; naive timestamps (`YYYY-MM-DD HH:MM:SS` or `MM/DD/YYYY HH:MM:SS`) are treated as UTC. |
| `record_type`, `record type` | `record_type` | No | Reporting mode: `average` (`averages`, `gauge`), `incremental` (`delta`), or `cumulative` (`counter`). Defaults to **`average`** when omitted or blank. |
| `instance_name`, `instance name` | `instance_name` | No | Optional instance name used to separate multiple instances on the same host. |
| `database_name`, `database name` | `database_name` | No | Optional database or PDB name used to scope database-level metrics on multi-database instances. |

### Recognized metric columns (at least one required)

| Category | Accepted Header(s) | Units (`average`) | Units (`incremental` / `cumulative`) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **CPU (%)** | `cpu_utilization`, `cpu utilization` | `0.0`–`100.0` `%` | `%-seconds` (`delta / dt_sec`) | Uses the `0..100` percentage scale (`1.0` means 1%, never 100%). |
| **CPU Busy Time** | `cpu_busy_seconds`, `cpu busy seconds` | `busy_sec / sec` | `busy_seconds` | Converts to host CPU % using logical CPU count and populates active CPU cores. |
| **CPU Cores** | `cpu_cores_used`, `cpu cores used` | Active cores (`vCPU`) | Active cores (vCPU) (gauge) | Point-in-time active core gauge in all modes; also derives host CPU % when logical CPU count is known. |
| **Memory Used** | `memory_used`, `memory used` | Bytes | Bytes (gauge) | Point-in-time memory used; derives utilization % and available memory when host RAM is known. |
| **Memory (%)** | `memory_utilization`, `memory utilization` | `0.0`–`100.0` `%` | `%` (gauge) | Clamped to `0..100`. |
| **Free Memory** | `available_memory_mb`, `available memory mb` | MiB | MiB (gauge) | Available host memory in MiB. |
| **Network Total** | `network_bytes_transferred`, `network bytes transferred` | Bytes/sec | Bytes | Combined RX + TX throughput. Computed automatically if `network_rx_bytes` and/or `network_tx_bytes` are supplied instead. |
| **Network RX / TX** | `network_rx_bytes`, `network_tx_bytes` | Bytes/sec | Bytes | Directional network throughput summed into total network traffic when `network_bytes_transferred` is omitted. |
| **Disk Throughput** | `disk_bytes_transferred`, `disk bytes transferred`, `disk_bytes` | Bytes/sec | Bytes | Combined read + write disk throughput. Computed automatically if `disk_read_bytes` and/or `disk_write_bytes` are supplied instead. |
| **Disk Read / Write Bytes** | `disk_read_bytes`, `disk_write_bytes` | Bytes/sec | Bytes | Directional disk throughput; also derives average bytes per read/write when IOPS are provided. |
| **Disk Total IOPS** | `disk_read_write_operations`, `disk read/write operations`, `disk_io_ops` | Ops/sec | Operations | Combined read + write IOPS. Computed automatically if `disk_read_operations` and/or `disk_write_operations` are supplied instead. |
| **Disk Read / Write IOPS** | `disk_read_operations`, `disk_write_operations` | Ops/sec | Operations | Directional disk read and write IOPS. |
| **Connections** | `active_connections`, `active connections` | Sessions (gauge) | Sessions (gauge) | Point-in-time active database sessions or connections. |
| **Query Rate** | `queries_per_sec`, `queries per sec` | Queries/sec | Queries | Statement or read execution rate. |
| **Transaction Rate** | `transactions_per_sec`, `transactions per sec` | Commits/sec | Commits | Commit or write transaction throughput. |
| **Query Time Rate** | `query_duration_ms_per_sec`, `query duration ms per sec` | `ms / sec` | Milliseconds | Total query execution time accumulated per wall-clock second (also derives average active sessions). |
| **WAL / Redo Rate** | `wal_redo_bytes_per_sec`, `wal redo bytes per sec` | Bytes/sec | Bytes | Write-ahead log or redo generation rate. |

## `record_type` semantics

DMA computes deltas per `(machine_name, instance_name, database_name, record_type)` series in UTC timestamp order. The first row of an `incremental` or `cumulative` counter series establishes the baseline, and duplicate or non-increasing timestamps are skipped.

| `record_type` | Meaning | Rate calculation |
| :--- | :--- | :--- |
| **`average`**, **`averages`**, or **`gauge`** *(default)* | Values are already per-second rates or point-in-time gauges. | Used directly. |
| **`incremental`** or **`delta`** | Counter columns hold the delta accumulated since the previous row in the same series. | Divided by elapsed seconds (`value / dt_sec`). Gauge columns (`memory_*`, `cpu_cores_used`, `active_connections`) keep their point-in-time reading. |
| **`cumulative`** or **`counter`** | Counter columns hold monotonically increasing totals since boot or service start. | Computed as `(value - prev_value) / dt_sec`. Counter resets (`value < prev_value`) are skipped without emitting negative spikes. |

## Source precedence and masking

### Per-signal-family precedence

Metrics from `host_perf_metrics.csv` take top priority **for the specific signal families they include**:

`Custom Performance CSV` > `Native Engine History` > `Cloud Metrics` > `OS Host History` > `Live Delta Counters`

For example, suppose your CSV supplies `cpu_utilization` and `disk_io_ops` without memory or query counters. DMA uses your CSV for CPU and IOPS while keeping the collector's memory and query metrics on that host.

### Consistent masking (`--mask` / `-Mask`)

The standalone masking scripts (`mask-collection.sh` and `Invoke-DmaMaskCollection.ps1`) recognize `host_perf_metrics.csv` inside a directory or archive and pseudonymize `.csv` files (not `.tsv`, `.txt`, or `.gz`):

| Column | Pseudonym |
| :--- | :--- |
| `machine_name` | `HOST_<12hex>` |
| `instance_name` | `INST_<12hex>` |
| `database_name` | `DB_<12hex>` |

Pass the same `--mask-salt` (`-MaskSalt` in PowerShell) to `collect-data.sh` or `collect-data.ps1` across your collector archive and CSV. When calling `mask-collection.sh` or `Invoke-DmaMaskCollection.ps1` directly, pass `--salt` (`-Salt`), using at least 32 hexadecimal characters on Linux and UNIX.

## Export recipes

### 1. Linux `sysstat` / `sadf` history (`record_type = average`)

This Bash script extracts historical CPU (`-u`), block or device I/O (`-b` or `-d`), and network (`-n DEV`) averages from `/var/log/sa/sa*`, `/var/log/sysstat/sa*`, or `sar -o` datafiles. It parses `sadf -d` output with portable POSIX `awk`:

```bash
#!/usr/bin/env bash
set -euo pipefail

OUT_FILE="${OUT_FILE:-host_perf_metrics.csv}"
command -v sadf >/dev/null 2>&1 || { echo "Error: 'sadf' (sysstat) not installed." >&2; exit 1; }

AWK_BIN="awk"
for candidate in gawk nawk mawk awk; do
  if command -v "${candidate}" >/dev/null 2>&1; then
    AWK_BIN="${candidate}"
    break
  fi
done

SA_FILES=()
if [[ $# -gt 0 ]]; then
  for arg in "$@"; do
    if [[ -d "${arg}" ]]; then
      while IFS= read -r -d '' f; do SA_FILES+=("$f"); done < <(find "${arg}" -maxdepth 1 -type f -name 'sa[0-9]*' ! -name '*.gz' ! -name '*.bz2' ! -name '*.xz' -print0 | sort -z)
    elif [[ -f "${arg}" ]]; then
      SA_FILES+=("${arg}")
    fi
  done
else
  for dir in /var/log/sa /var/log/sysstat; do
    [[ -d "${dir}" ]] || continue
    while IFS= read -r -d '' f; do SA_FILES+=("$f"); done < <(find "${dir}" -maxdepth 1 -type f -regex '.*/sa[0-9]+' -print0 | sort -z)
  done
fi
[[ ${#SA_FILES[@]} -gt 0 ]] || { echo "Error: no sa[0-9]+ files found in /var/log/sa or /var/log/sysstat." >&2; exit 1; }

SADF_TS_FLAG=""
for flag in -U -T -t; do
  if TZ=UTC LC_ALL=C sadf -d "${flag}" "${SA_FILES[0]}" -- -u >/dev/null 2>&1; then
    SADF_TS_FLAG="${flag}"
    break
  fi
done

{
  for sa_file in "${SA_FILES[@]}"; do
    TZ=UTC LC_ALL=C sadf -d ${SADF_TS_FLAG:+"${SADF_TS_FLAG}"} "${sa_file}" -- -u 2>/dev/null || true
    TZ=UTC LC_ALL=C sadf -d ${SADF_TS_FLAG:+"${SADF_TS_FLAG}"} "${sa_file}" -- -b 2>/dev/null || true
    TZ=UTC LC_ALL=C sadf -d ${SADF_TS_FLAG:+"${SADF_TS_FLAG}"} "${sa_file}" -- -d 2>/dev/null || true
    TZ=UTC LC_ALL=C sadf -d ${SADF_TS_FLAG:+"${SADF_TS_FLAG}"} "${sa_file}" -- -n DEV 2>/dev/null || true
  done
} | TZ=UTC LC_ALL=C "${AWK_BIN}" -F';' '
  function format_utc_ts(raw,    days, rem, y, leap, mdays, m, d, hh, mm, ss) {
    gsub(/^[[:space:]]+|[[:space:]]+$/, "", raw)
    sub(/[[:space:]]+[A-Za-z]{2,5}$/, "", raw)
    sub(/Z$/, "", raw)
    sub(/[[:space:]]*[+-][0-9]{2}:?[0-9]{2}$/, "", raw)
    sub(/T/, " ", raw)
    if (raw !~ /^[0-9]+$/) return raw
    days = int(raw / 86400)
    rem  = raw % 86400
    hh   = int(rem / 3600)
    mm   = int((rem % 3600) / 60)
    ss   = rem % 60
    y    = 1970
    while (1) {
      leap = (y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)) ? 1 : 0
      if (days < 365 + leap) break
      days -= 365 + leap
      y++
    }
    split("31,28,31,30,31,30,31,31,30,31,30,31", mdays, ",")
    mdays[2] += leap
    for (m = 1; m <= 12; m++) {
      if (days < mdays[m]) break
      days -= mdays[m]
    }
    d = days + 1
    return sprintf("%04d-%02d-%02d %02d:%02d:%02d", y, m, d, hh, mm, ss)
  }
  /^#/ {
    delete col
    for (i = 1; i <= NF; i++) { gsub(/^#+[[:space:]]*|[[:space:]]+$/, "", $i); col[$i] = i }
    if ("%idle" in col) mode = "cpu"
    else if ("bread/s" in col && "bwrtn/s" in col) mode = "disk_b"
    else if ("rkB/s" in col && "wkB/s" in col) mode = "disk_d"
    else if ("rxkB/s" in col && "txkB/s" in col) mode = "net"
    else mode = ""
    next
  }
  NF < 4 || mode == "" { next }
  {
    host = $1
    t = format_utc_ts($3)
    key = host SUBSEP t
    hosts[key] = host
    ts[key] = t
    keys[key] = 1
  }
  mode == "cpu" {
    cpu_id = ("CPU" in col) ? $(col["CPU"]) : "all"
    if (cpu_id == "-1" || cpu_id == "all") {
      cpu[key] = 100.0 - $(col["%idle"])
      has_cpu[key] = 1
    }
  }
  mode == "disk_b" {
    d_b_ops[key] = $(col["tps"]) + 0.0
    d_b_bytes[key] = ($(col["bread/s"]) + $(col["bwrtn/s"])) * 512.0
    has_disk_b[key] = 1
  }
  mode == "disk_d" {
    dev = ("DEV" in col) ? $(col["DEV"]) : ""
    if (dev !~ /^(loop|ram|dm-|zram)/) {
      d_d_ops[key] += $(col["tps"]) + 0.0
      d_d_bytes[key] += ($(col["rkB/s"]) + $(col["wkB/s"])) * 1024.0
    }
  }
  mode == "net" {
    iface = ("IFACE" in col) ? $(col["IFACE"]) : ""
    if (iface != "lo") {
      n_bytes[key] += ($(col["rxkB/s"]) + $(col["txkB/s"])) * 1024.0
    }
  }
  END {
    for (k in keys) if (has_cpu[k]) {
      d_bytes = has_disk_b[k] ? d_b_bytes[k] : (d_d_bytes[k] + 0.0)
      d_ops = has_disk_b[k] ? d_b_ops[k] : (d_d_ops[k] + 0.0)
      printf "%s,%s,average,%.2f,%.2f,%.2f,%.2f\n", hosts[k], ts[k], cpu[k], n_bytes[k] + 0.0, d_bytes, d_ops
    }
  }
' | {
  echo "machine_name,timestamp,record_type,cpu_utilization,network_bytes_transferred,disk_bytes_transferred,disk_read_write_operations"
  LC_ALL=C sort -t',' -k1,1 -k2,2
} > "${OUT_FILE}"
```

### 2. Linux `/proc` cumulative snapshotter (`record_type = cumulative`)

When `sysstat` is unavailable, append periodic `/proc` snapshots from `cron` or `systemd` using `cpu_busy_seconds` (`USER_HZ` ticks converted to seconds via `getconf CLK_TCK`). Computing host CPU % from `cpu_busy_seconds` requires `logical_cpu_count` from a paired database collection:

```bash
#!/usr/bin/env bash
set -euo pipefail

OUT_FILE="${OUT_FILE:-host_perf_metrics.csv}"
CLK_TCK="$(getconf CLK_TCK)"
HOST_NAME="$(hostname -f 2>/dev/null || hostname)"
TS_UTC="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

if [[ ! -s "${OUT_FILE}" ]]; then
  echo "machine_name,timestamp,record_type,cpu_busy_seconds,available_memory_mb,network_rx_bytes,network_tx_bytes,disk_read_bytes,disk_write_bytes,disk_read_operations,disk_write_operations" > "${OUT_FILE}"
fi

awk -v host="${HOST_NAME}" -v ts="${TS_UTC}" -v hz="${CLK_TCK}" '
  FILENAME == "/proc/stat" && /^cpu / {
    busy_sec = ($2 + $3 + $4 + $6 + $7 + $8) / hz
  }
  FILENAME == "/proc/meminfo" && /^MemAvailable:/ {
    avail_mb = $2 / 1024.0
  }
  FILENAME == "/proc/net/dev" && FNR > 2 && $1 !~ /^lo:/ {
    sub(/^[^:]+:[[:space:]]*/, "", $0)
    rx += $1; tx += $9
  }
  FILENAME == "/proc/diskstats" && $3 ~ /^(sd[a-z]+|nvme[0-9]+n[0-9]+|vd[a-z]+|xvd[a-z]+|dm-[0-9]+)$/ {
    r_ops += $4; r_bytes += $6 * 512
    w_ops += $8; w_bytes += $10 * 512
  }
  END {
    printf "%s,%s,cumulative,%.2f,%.2f,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f\n",
      host, ts, busy_sec, avail_mb, rx, tx, r_bytes, w_bytes, r_ops, w_ops
  }
' /proc/stat /proc/meminfo /proc/net/dev /proc/diskstats >> "${OUT_FILE}"
```

### 3. Prometheus, Thanos, and VictoriaMetrics (`query_range`)

Query `node_exporter` 5-minute rates over 30 days and format as `host_perf_metrics.csv` (`record_type` omitted, defaulting to `average`):

```bash
PROM_URL="https://prometheus.example.com"
START_TS="$(date -u -d '30 days ago' '+%Y-%m-%dT%H:%M:%SZ')"
END_TS="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

curl -fsSG "${PROM_URL}/api/v1/query_range" \
  --data-urlencode 'query=100 * (1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))' \
  --data-urlencode "start=${START_TS}" \
  --data-urlencode "end=${END_TS}" \
  --data-urlencode "step=300s" \
| jq -r '
  ["machine_name","timestamp","cpu_utilization"],
  (.data.result[] as $s | ($s.metric.instance | sub(":.*$"; "")) as $h |
    $s.values[] | [$h, (.[0] | todateiso8601), .[1]])
  | @csv
' > host_perf_metrics.csv
```

### 4. Datadog, Dynatrace, VMware vCenter, and monitoring warehouses

- **Datadog (`/api/v1/query`)**: Export `system.cpu.user + system.cpu.system` (`cpu_utilization`, `0..100`) and `system.mem.used` (`memory_used`, bytes) grouped `by {host}` at 300-second rollups. Also export `system.io.r_s` / `system.io.w_s` (`disk_read_operations` / `disk_write_operations`) and `system.io.rb_s` / `system.io.wb_s` (`disk_read_bytes` / `disk_write_bytes`).
- **Dynatrace (`/api/v2/metrics/query`)**: Export `builtin:host.cpu.usage` (`cpu_utilization`) and `builtin:host.mem.usage` (`memory_utilization`) at `5m` resolution. Also export `builtin:host.disk.bytesRead` / `bytesWritten` (per-second rates) and `builtin:host.disk.readOps` / `writeOps`, mapping the resolved host entity name to `machine_name`.
- **VMware vCenter (`Get-Stat`)**: Export `cpu.usage.average` (`cpu_utilization`) and `mem.usage.average` (`memory_utilization`) using `(Get-VM ...).Guest.HostName` as `machine_name`. Multiply KB/s by `1024` for `disk.usage.average` (`disk_bytes`) and `net.usage.average` (`network_bytes_transferred`).
- **SQL / Data Warehouse Export**:
  ```sql
  SELECT
      host_fqdn AS machine_name,
      FORMAT_TIMESTAMP('%Y-%m-%dT%H:%M:%SZ', sample_ts) AS timestamp,
      cpu_pct AS cpu_utilization,
      mem_used_bytes AS memory_used,
      disk_read_iops AS disk_read_operations,
      disk_write_iops AS disk_write_operations,
      disk_read_bps AS disk_read_bytes,
      disk_write_bps AS disk_write_bytes,
      active_db_sessions AS active_connections,
      sql_qps AS queries_per_sec
  FROM observability.db_host_5m_rollup
  WHERE sample_ts >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
  ORDER BY machine_name, sample_ts;
  ```
