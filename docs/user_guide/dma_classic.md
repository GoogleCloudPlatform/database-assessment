# DMA Classic

## Status

DMA Classic `4.3.49` is the final DMA Classic release. No further DMA Classic builds will be published, and Oracle is not part of `4.3.49`.

## Download

| File | Content |
| :--- | :--- |
| [db-migration-assessment-collection-scripts-postgres.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-postgres.zip) | PostgreSQL collection scripts |
| [db-migration-assessment-collection-scripts-mysql.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-mysql.zip) | MySQL collection scripts |
| [db-migration-assessment-collection-scripts-sqlserver.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-sqlserver.zip) | SQL Server collection scripts |
| [dma-collection-masker](https://dl.google.com/database-migration-accelerator/classic/releases/latest/dma-collection-masker) | De-identification script |
| [LICENSE](https://dl.google.com/database-migration-accelerator/classic/releases/latest/LICENSE) | License text |
| [VERSION.txt](https://dl.google.com/database-migration-accelerator/classic/releases/latest/VERSION.txt) | One line containing `4.3.49` |
| [SHA256SUMS](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS) | Checksums of the other six files |

Verify the downloaded files against `SHA256SUMS`:

```bash
sha256sum --check SHA256SUMS
```

## Source

The source for DMA Classic `4.3.49` is preserved at tag [`classic-v4.3.49`](https://github.com/GoogleCloudPlatform/database-assessment/tree/classic-v4.3.49) in this repository.

## Moving to DMA

For new assessments and expanded engine coverage (including Oracle, IBM Db2, MongoDB, Databricks, and SAP ASE), see [DMA Collectors](collectors.md).
