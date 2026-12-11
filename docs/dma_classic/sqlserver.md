# Microsoft SQL Server (Classic)

DMA Classic `4.3.49` is the final DMA Classic release for Microsoft SQL Server. It collects catalog metadata, configuration settings, and Perfmon workload metrics for Migration Center assessments.

For new assessments, use the [Microsoft SQL Server Collector](../collectors/mssql.md).

## Download

- **Collection archive**: [db-migration-assessment-collection-scripts-sqlserver.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-sqlserver.zip)
- **Optional masker**: [dma-collection-masker](https://dl.google.com/database-migration-accelerator/classic/releases/latest/dma-collection-masker)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS)

Verify the download in PowerShell and compare the hash with `SHA256SUMS`:

```powershell
Get-FileHash -Algorithm SHA256 .\db-migration-assessment-collection-scripts-sqlserver.zip
```

## Prerequisites

- **SQL Server versions**: SQL Server 2008 (SP4-GDR) through SQL Server 2022, or Azure SQL Database.
- **Operating system**: Windows Server 2012 through Windows Server 2022 with PowerShell 5.0 or newer, run as Administrator.
- **Client tool**: Microsoft ODBC `sqlcmd` (11.0.7512.11 or newer) available on `PATH`.

## Read-only user setup

You can run collection with an existing `sysadmin` account or create a least-privilege login with the bundled scripts.

- **SQL authentication**:

```bat
.\createUserForAssessmentWithSQLAuth.bat -serverName MS-SERVER1 -port 1433 -serverUserName sa -serverUserPass <admin_pass> -collectionUserName dmacollector -collectionUserPass <user_pass>
```

- **Windows authentication**:

```bat
.\createUserForAssessmentWithWindowsAuth.bat -serverName MS-SERVER1 -port 1433 -collectionUserName dmacollector -collectionUserPass <user_pass>
```

For manual provisioning on self-managed SQL Server, run these grants in `master`:

```sql
GRANT VIEW SERVER STATE TO [dmacollector];
GRANT VIEW ANY DATABASE TO [dmacollector];
GRANT VIEW ANY DEFINITION TO [dmacollector];
-- SQL Server 2012 and newer:
GRANT SELECT ALL USER SECURABLES TO [dmacollector];
-- SQL Server 2022 and newer:
GRANT VIEW SERVER PERFORMANCE STATE TO [dmacollector];
GRANT VIEW SERVER SECURITY STATE TO [dmacollector];
GRANT VIEW ANY PERFORMANCE DEFINITION TO [dmacollector];
GRANT VIEW ANY SECURITY DEFINITION TO [dmacollector];
```

Map the login to each online user database and grant `VIEW DATABASE STATE`:

```sql
USE [<user_database>];
CREATE USER [dmacollector] FOR LOGIN [dmacollector];
GRANT VIEW DATABASE STATE TO [dmacollector];
```

On Azure SQL Database, add the login to `##MS_DefinitionReader##`, `##MS_SecurityDefinitionReader##`, and `##MS_ServerStateReader##` in `master`, then create the user in each target database.

## Perfmon collection

Start a Perfmon data collector set before running the assessment script (defaults: `1152` samples at `600`-second intervals):

```bat
.\manageSQLServerPerfmonDataset.bat -operation create -instanceType default
.\manageSQLServerPerfmonDataset.bat -operation start -instanceType default
```

For a named instance, pass `-instanceType named -namedInstanceName <instance>`. Pass `-operation stop` or `-operation delete` to manage the set later.

## Run the collector

Extract the ZIP archive into a local folder and run `runAssessment.bat` from an Administrator command prompt:

```bat
.\runAssessment.bat ^
  -serverName MS-SERVER1 ^
  -port 1433 ^
  -collectionUserName dmacollector ^
  -collectionUserPass <password> ^
  -ignorePerfmon false ^
  -collectVMSpecs
```

- Pass `-serverName MS-SERVER1\SQL2019` for a named instance and `-database <db>` to scope a single database.
- Pass `-useWindowsAuthentication` for Windows authentication, or `-useEntraIDAuthentication -entraIDUserName user@domain.com` for Microsoft Entra ID.
- Pass `-ignorePerfmon true` if no Perfmon dataset was collected.
- Pass `-outputDirectory <path>` to write the archive outside the default `output` directory.

Do not rename or modify files inside the generated archive before uploading to Migration Center.

## Optional masking

Run `dma-collection-masker` on a folder containing one or more SQL Server archives (requires Python with the `packaging` package):

```bash
./dma-collection-masker --collection-path ./collections --output-path ./masked
```

Keep the generated mapping key file offline and never upload it with the masked archive.

## Source

The source for DMA Classic `4.3.49` is at the [`classic-v4.3.49`](https://github.com/GoogleCloudPlatform/database-assessment/tree/classic-v4.3.49) tag.
