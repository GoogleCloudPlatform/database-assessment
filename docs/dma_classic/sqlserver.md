# SQL Server

DMA Classic `4.3.49` collects catalog metadata, configuration settings, and Perfmon workload metrics for Microsoft SQL Server.

For new assessments, use the DMA [SQL Server](../collectors/mssql.md) collector.

## Download

- **Collection archive**: [db-migration-assessment-collection-scripts-sqlserver.zip](https://dl.google.com/database-migration-accelerator/classic/releases/latest/db-migration-assessment-collection-scripts-sqlserver.zip)
- **Optional masker**: [dma-collection-masker](https://dl.google.com/database-migration-accelerator/classic/releases/latest/dma-collection-masker)
- **Checksums**: [SHA256SUMS](https://dl.google.com/database-migration-accelerator/classic/releases/latest/SHA256SUMS)

Verify downloaded files in PowerShell and compare each hash with `SHA256SUMS`:

```powershell
Get-FileHash -Algorithm SHA256 .\db-migration-assessment-collection-scripts-sqlserver.zip
# If using the optional masker:
Get-FileHash -Algorithm SHA256 .\dma-collection-masker
```

## Prerequisites

- **SQL Server versions**: SQL Server 2008 R2 through SQL Server 2022, Azure SQL Database, or Azure SQL Managed Instance.
- **Operating system**: Windows Server 2012 through Windows Server 2022 with PowerShell 5.0 or newer, run as Administrator.
- **Client tool**: Microsoft ODBC `sqlcmd` (11.0.7512.0 or newer) available on `PATH`.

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

For manual provisioning on self-managed SQL Server, run these server-level grants:

```sql
USE [master];
GRANT VIEW SERVER STATE TO [dmacollector];
GRANT VIEW ANY DATABASE TO [dmacollector];
GRANT VIEW ANY DEFINITION TO [dmacollector];
-- SQL Server 2014 and newer:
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

SQL Server 2008 R2 and 2012 do not support `SELECT ALL USER SECURABLES`. On those versions, grant read access to the `msdb` objects the collector reads. Without these grants the collector returns no SQL Agent jobs and reports maintenance plans, log shipping, and Database Mail as not in use:

```sql
USE [msdb];
CREATE USER [dmacollector] FOR LOGIN [dmacollector];
GRANT SELECT ON OBJECT::dbo.backupset TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.backupmediafamily TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysjobs TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysjobsteps TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.syscategories TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysmaintplan_plans TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysmaintplan_subplans TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.log_shipping_primary_databases TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.log_shipping_secondary_databases TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysmail_account TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysmail_profile TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysmail_profileaccount TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.sysmail_server TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.syscollector_collection_sets TO [dmacollector];
GRANT SELECT ON OBJECT::dbo.syspolicy_policies TO [dmacollector];
```

To include the instance error log, add a `master` database user and grant `EXECUTE` on `xp_readerrorlog`:

```sql
USE [master];
CREATE USER [dmacollector] FOR LOGIN [dmacollector];
GRANT EXECUTE ON OBJECT::dbo.xp_readerrorlog TO [dmacollector];
```

On Azure SQL Database, add the login to `##MS_DefinitionReader##`, `##MS_SecurityDefinitionReader##`, and `##MS_ServerStateReader##` in `master`, then create the user in each target database.

## Perfmon collection

Create and start a Perfmon data collector set before running the assessment script (defaults: `1152` samples at `600`-second intervals):

```bat
.\manageSQLServerPerfmonDataset.bat -operation create -instanceType default
```

`-operation create` imports and immediately starts the collector set. For a named instance, pass `-instanceType named -namedInstanceName <instance>`. Pass `-operation stop`, `-operation start` (to resume a stopped set), or `-operation delete` to manage it later.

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
- Pass `-useWindowsAuthentication` for Windows authentication, or `-useEntraIDAuthentication -entraIDUserName user@domain.com` (omitting `-collectionUserName` and `-collectionUserPass`) for Microsoft Entra ID.
- Pass `-ignorePerfmon true` if no Perfmon dataset was collected.
- Pass `-outputDirectory <path>` to write the archive outside the default script directory.

Do not rename or modify files inside the generated archive before uploading to Migration Center.

## Optional masking

Run `dma-collection-masker` with Python 3 (requires the `packaging` package) using separate input and output directories:

```powershell
python .\dma-collection-masker --collection-path .\collections --output-path .\masked
```

On Linux or WSL, run `chmod +x dma-collection-masker` first if invoking `./dma-collection-masker` directly. Keep the generated `.key` mapping file (written to `--collection-path`) offline and never upload it with the masked archive.
