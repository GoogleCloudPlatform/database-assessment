# Database Migration Assessment

This repository distributes the DMA collectors, which gather database metadata for a migration assessment.

## Download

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

The same archives are also published on [GitHub Releases](https://github.com/GoogleCloudPlatform/database-assessment/releases/latest).

## Verify a download

Download [SHA256SUMS](https://dl.google.com/database-migration-accelerator/releases/latest/SHA256SUMS) into the same folder as your archive and run:

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

## Run a collector

Unzip the downloaded archive and follow the bundled `README.txt`. Required database privileges are documented in `REQUIRED_PRIVILEGES.md` inside the archive.

## DMA Classic

DMA Classic `4.3.49` is the last DMA Classic build, for SQL Server, MySQL, and PostgreSQL. Its files are served from [dl.google.com](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS), and its source is kept at the [`classic-v4.3.49`](https://github.com/GoogleCloudPlatform/database-assessment/tree/classic-v4.3.49) tag.

## Documentation

For detailed download, verification, and release documentation, see the [official documentation](https://googlecloudplatform.github.io/database-assessment/).
