# TIGAMAN synthetic demo observations

These CSVs contain synthetic data for January 2023 through December 2025.
The rainfall uses illustrative seasonal baselines in millimeters. The generator
draws SPI-3 directly with a bias toward lower values in El Niño months. Blank
SPI-3 and drought class fields represent intentionally missing data. The ONI
series is synthetic.

From `services/api`, run `uv run tigaman-seed` against a migrated local database
to regenerate the CSVs with seed 20261129. Use `--database-url` to override
`DATABASE_URL`. Re-seeding replaces synthetic climate and ENSO observations.
