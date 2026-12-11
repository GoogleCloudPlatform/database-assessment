---
orphan: true
---

# DMA Classic

DMA Classic `4.3.49` is the final DMA Classic release, covering Microsoft SQL Server, MySQL, and PostgreSQL. No further DMA Classic builds will be published.

## Collectors

::::{grid} 1 1 3 3
:gutter: 3

:::{grid-item-card} Microsoft SQL Server
:link: dma_classic/sqlserver
:link-type: doc

Windows PowerShell and `sqlcmd` collection scripts for SQL Server 2008–2022 and Azure SQL Database.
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

## Source

The source for DMA Classic `4.3.49` is at the [`classic-v4.3.49`](https://github.com/GoogleCloudPlatform/database-assessment/tree/classic-v4.3.49) tag in this repository.

## Moving to DMA

For new assessments and expanded engine coverage, see [DMA Collectors](index.md).
