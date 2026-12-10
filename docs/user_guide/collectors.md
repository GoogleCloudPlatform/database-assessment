# DMA Collectors

Standalone DMA collectors gather database metadata for migration assessments across eight engines on Linux and Windows.

## Supported engines

| Engine | Linux | Windows |
| :--- | :--- | :--- |
| Databricks | [dma-collector-databricks-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-linux.zip) | [dma-collector-databricks-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-databricks-windows.zip) |
| IBM Db2 | [dma-collector-db2-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-db2-linux.zip) | [dma-collector-db2-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-db2-windows.zip) |
| MongoDB | [dma-collector-mongodb-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-linux.zip) | [dma-collector-mongodb-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mongodb-windows.zip) |
| Microsoft SQL Server | [dma-collector-mssql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-linux.zip) | [dma-collector-mssql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mssql-windows.zip) |
| MySQL and MariaDB | [dma-collector-mysql-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-linux.zip) | [dma-collector-mysql-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-mysql-windows.zip) |
| Oracle | [dma-collector-oracle-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-linux.zip) | [dma-collector-oracle-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-oracle-windows.zip) |
| PostgreSQL | [dma-collector-postgres-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-linux.zip) | [dma-collector-postgres-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-postgres-windows.zip) |
| SAP ASE | [dma-collector-sybase-linux.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-linux.zip) | [dma-collector-sybase-windows.zip](https://dl.google.com/database-migration-accelerator/releases/latest/dma-collector-sybase-windows.zip) |

The same archives are mirrored on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Download a specific version

Replace `latest` with a release version such as `2.0.0`:

```text
https://dl.google.com/database-migration-accelerator/releases/2.0.0/dma-collector-postgres-linux.zip
```

## Verify a download

Download [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) into the same folder as your archive.

Linux:

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

macOS:

```bash
shasum -a 256 --check --ignore-missing SHA256SUMS
```

Windows PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 .\dma-collector-mssql-windows.zip
```

Compare the output hash with the matching entry in `SHA256SUMS`.

## What is inside an archive

Each collector ZIP contains:

- `LICENSE`
- `VERSION.txt`
- `README.txt`
- `REQUIRED_PRIVILEGES.md`
- `sql/`
- `grants/`
- `precheck/`
- Operating-system entry scripts for Linux or Windows

## Run a collector

Unzip the archive into a working folder and follow the bundled `README.txt`. Review `REQUIRED_PRIVILEGES.md` before creating the collection user.
