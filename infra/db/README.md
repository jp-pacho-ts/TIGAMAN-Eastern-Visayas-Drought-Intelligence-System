# Local PostgreSQL 18 on Windows

Install native PostgreSQL 18, start the `postgresql-x64-18` service, and keep
the server on localhost. Run these commands from the repository root in
PowerShell. Use your installation path if PostgreSQL is installed elsewhere.

```powershell
$appPassword = Read-Host "Password for the tigaman database role" -AsSecureString
$appCredential = [pscredential]::new('tigaman', $appPassword)
try {
    & "$env:ProgramFiles/PostgreSQL/18/bin/psql.exe" -X -U postgres -h 127.0.0.1 -p 5432 -d postgres -v ON_ERROR_STOP=1 -v "app_password=$($appCredential.GetNetworkCredential().Password)" -f infra/db/create_database.sql
} finally {
    Remove-Variable appPassword, appCredential
}
```

Enter the local `postgres` administrator password if prompted. The script
creates the `tigaman` login, the `tigaman` and `tigaman_test` databases, and
the `pgcrypto` and `citext` extensions in both databases. Rerunning it
preserves existing data and the existing role password.

Continue with [Local setup](../../README.md#local-setup). Use `tigaman` for
the running app. Keep `tigaman_test` at Alembic base for the automated
database tests, which run migrations in rollback-only transactions.

