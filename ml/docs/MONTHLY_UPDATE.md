# Monthly update

The trained models stay fixed. Each month, new observations are added and the next forecast is
generated. The models are not re-fitted, and neither is the SPI-3 calibration.

## Run it

From the repository root, on the API host:

```
powershell -ExecutionPolicy Bypass -File scripts\update-month.ps1
```

You can run it on any day. It adds only months that CHIRPS has published and that the database
does not have yet. When there is nothing new, it prints `Nothing new to load.` and exits.
CHIRPS v3.0 usually publishes a month around the 20th of the following month, so a run near the
end of each month is enough.

To schedule it, create a Windows Task Scheduler task that runs the command above monthly, for
example on the 25th. Make sure PostgreSQL is running at that time.

## What it does

1. `ml/src/update.py`:
   - downloads the CHIRPS v3.0 year file for the current year and clips it to Eastern Visayas;
   - downloads the NOAA CPC ONI table and the geoBoundaries ADM2 file. The boundary file is
     downloaded only once;
   - computes the area-weighted provincial rainfall with the same functions as notebook 02;
   - computes the 3-month totals over the bundle history and SPI-3 with the bundle's frozen
     `spi3_parameters.json` (1981–2010 calibration). Nothing is re-fitted;
   - writes the new months to `ml/data/updates/latest.csv`, which is gitignored.
2. `python -m app.load_ml_data --update <csv>`:
   - inserts the new climate and ONI rows that are not stored yet;
   - generates Decision Tree and KNN forecasts for the new observation months.

   The trained bundle must pass its checksum and self-test checks first.

Downloads are cached in `ml/data/updates/cache/`. The large global CHIRPS file is deleted after
clipping.

## Verification

```
cd ml
uv run --no-project -p 3.12 --with-requirements requirements-update.txt python -m src.update --bundle ../services/api/models/tigaman-v1 --out data/updates/check.csv --check 2026-01
```

`--check` recomputes months the bundle already contains and compares them with the bundle's
values. It fails if any rainfall differs by more than 0.01 mm or any SPI-3 by more than 0.001.
On 2026-12-05 it compared 60 province-months (2026-01 to 2026-10). The maximum difference was
0.000000 for both rainfall and SPI-3.

`tests/test_pipeline.py::test_update_spi_for_new_months_equals_full_recompute` checks that
appending months gives the same SPI-3 as computing the whole series at once.

## Limits

- The CHIRPS year files are the only source. A month missing there is not filled in. A month where
  a province has under 50% valid grid coverage is left out, as in training.
- `available_at` follows the training rules: the 20th of the next month for CHIRPS, and the first
  day of centre month + 2 for ONI. It is not the actual publication time.
- New observations do not change the models. Re-training is a separate research decision. Run the
  notebooks again and install a new bundle.
- The SPI-3 calibration stays fixed at 1981–2010. Values for new months are comparable with the
  training data. They are not re-calibrated to recent climate.
