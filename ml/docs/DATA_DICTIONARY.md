# Data dictionary

## data/processed/rainfall_eastern_visayas.csv (notebook 02)

| column | type | meaning |
|---|---|---|
| province_id | str | ISO 3166-2:PH code (PH-BIL, PH-EAS, PH-LEY, PH-NSA, PH-WSA, PH-SLE); same ids as the web app and database |
| province | str | province name |
| year, month | int | calendar month |
| date | date | first day of the month |
| rainfall_mm | float | area-weighted mean rainfall, mm/month; missing if coverage is below the threshold |
| valid_grid_cells | int | cells overlapping the province with a valid value that month |
| total_grid_cells | int | cells overlapping the province |
| invalid_negative_cells | int | cells with a negative (invalid) value that month |
| coverage_fraction | float | share of province area covered by valid cells (0–1) |
| data_source | str | provenance label |

## data/processed/enso_monthly.csv (notebook 03)

| column | type | meaning |
|---|---|---|
| date, year, month | | centre month of the 3-month season |
| season | str | CPC season code (DJF … NDJ) |
| oni | float | ONI anomaly, °C |
| available_at | date | earliest date the value is treated as published (centre month + 2) |
| oni_anomaly_state | str | warm (≥ +0.5) / neutral / cool (≤ −0.5) for that month only; **not** an official ENSO episode |
| data_source | str | provenance label |

## data/processed/merged_climate_dataset.csv (notebook 03)

Complete province × month calendar with the rainfall columns, same-month `oni`, and `rainfall_flag`
(ok / missing / invalid).

## data/processed/climate_with_spi3.csv (notebook 04)

Merged columns plus `rainfall_3month` (mm, months t−2..t), `spi3`, `drought_class` (0–3 or empty) and
`drought_severity`.

## data/processed/tigaman_ml_dataset.csv (notebook 05)

Features and targets: see `FEATURE_ENGINEERING.md` and the generated `reports/feature_dictionary.md`.
Extra columns: `issue_date`, `data_cutoff`, `oni_month` (centre month of the ONI value used), `split`
(train / validation / test / empty), `usable` (row enters training or evaluation), `inference_row`
(features complete, target not yet observed).

## Drought classes (packages/contracts/drought-classes.json, shared with the app)

| id | label | SPI-3 |
|---|---|---|
| 0 | No drought | > −1.0 |
| 1 | Moderate drought | −1.5 < SPI ≤ −1.0 |
| 2 | Severe drought | −2.0 < SPI ≤ −1.5 |
| 3 | Extreme drought | ≤ −2.0 |
| empty | No data | missing SPI-3 (never counted as class 0) |
