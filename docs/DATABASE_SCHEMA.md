# TIGAMAN database schema

SQLAlchemy models live in `services/api/app/db/models.py`. Alembic is the schema owner and reads `DATABASE_URL` and `LIBPQ_DIR` through API Settings. PostgreSQL must already have the `pgcrypto` and `citext` extensions installed. Revision `0001` creates the application tables and its downgrade leaves the extensions in place.

| Table | Columns and rules |
|---|---|
| `provinces` | Small serial primary key. `name` and `code` are independently unique. `code` stores the PSGC code as text. |
| `climate_records` | Big serial primary key, required province FK, and optional ingestion-run FK. The first-of-month date is indexed. The unique key is `(province_id, observation_month, is_synthetic)`. Nullable rainfall is nonnegative `numeric(7,2)`. Nullable SPI-3 is `numeric(5,3)` in the range −5 through 5. Drought class uses the shared contract IDs and is null exactly when SPI-3 is null. |
| `enso_records` | Big serial primary key. The first-of-month date is unique per `is_synthetic`. ONI is `numeric(4,2)` and phase is `el_nino`, `la_nina`, or `neutral`. |
| `model_versions` | Big serial primary key, unique `(model_name, version)`, algorithm, status, and JSONB metadata. Status is `unavailable`, `registered`, `active`, or `retired`. |
| `predictions` | Big serial primary key, required province FK, forecast month, issue timestamp, and data cutoff date. Stores decision-tree class, kNN SPI-3 and derived class, provider, and synthetic flag. `models_agree` records whether the two classes match. Both model-version FKs and both user audit FKs (`created_by`, `updated_by`) are nullable. `updated_at` is nullable. The history index is `(province_id, forecast_month)`. |
| `users` | UUID primary key from `gen_random_uuid()`, unique case-insensitive `citext` email, password hash, display name, role, and active flag. Roles are `viewer` and `admin`. New users default to active viewers. |
| `activity_logs` | Big serial primary key, required user FK, action, and JSONB metadata. Indexed by `created_at DESC`. |
| `ingestion_runs` | Big serial primary key, filename, status, integer `total`, `accepted`, and `rejected` counts, required `created_by` user FK, and JSONB errors. Status is `validated`, `imported`, or `failed`. |

Every table defaults `created_at` to the database transaction time. Climate and ENSO observations both require a source, an explicit synthetic flag, and an `available_at` timestamp. The migration captures the drought class IDs from the contract at revision creation. A later change to those IDs requires a new revision.

Run the database suite from `services/api` with `TEST_DATABASE_URL` pointing to local `tigaman_test` at Alembic base. The tests roll back their schema and row changes. Without that variable, pytest skips the `db` cases.
