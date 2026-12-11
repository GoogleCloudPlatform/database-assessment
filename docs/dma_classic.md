---
orphan: true
---

# DMA Classic

DMA Classic `4.3.49` collection archives for SQL Server, MySQL, and PostgreSQL.

## Collectors

::::{grid} 1 1 3 3
:gutter: 3

:::{grid-item-card} SQL Server
:link: dma_classic/sqlserver
:link-type: doc

Windows PowerShell and `sqlcmd` collection scripts for SQL Server 2008 R2–2022, Azure SQL Database, and Azure SQL Managed Instance.
:::

:::{grid-item-card} MySQL
:link: dma_classic/mysql
:link-type: doc

Bash and `mysql` collection scripts for MySQL 5.6 and newer.
:::

:::{grid-item-card} PostgreSQL
:link: dma_classic/postgres
:link-type: doc

Bash and `psql` collection scripts for PostgreSQL 12 and newer.
:::
::::

## Download

| File | Content |
| :--- | :--- |
| [db-migration-assessment-collection-scripts-sqlserver.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-sqlserver.zip) | SQL Server collection scripts |
| [db-migration-assessment-collection-scripts-mysql.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-mysql.zip) | MySQL collection scripts |
| [db-migration-assessment-collection-scripts-postgres.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-postgres.zip) | PostgreSQL collection scripts |
| [dma-collection-masker](https://dl.google.com/database-migration-accelerator/classic/releases/latest/dma-collection-masker) | De-identification script (SQL Server) |
| [LICENSE](https://dl.google.com/database-migration-accelerator/classic/releases/latest/LICENSE) | License text |
| [VERSION.txt](https://dl.google.com/database-migration-accelerator/classic/releases/latest/VERSION.txt) | One line containing `4.3.49` |
| [SHA256SUMS](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS) | Checksums of the other six files |

Verify downloaded files against `SHA256SUMS`:

```bash
sha256sum --check --ignore-missing SHA256SUMS
```

## Moving to DMA

For new assessments and expanded engine coverage, see [DMA Collectors](index.md).
