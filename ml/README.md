# TIGAMAN ML — data engineering and model training

Reproducible pipeline for the study *Development of an ENSO-Based Meteorological Drought Prediction and
Monitoring System for Selected Areas of Eastern Visayas*. It turns CHIRPS v3.0 rainfall and NOAA ONI into
provincial SPI-3, trains a Decision Tree classifier (next-month drought class) and a KNN regressor (next-month
SPI-3), evaluates them against baselines on 2021–2025, and exports a verified bundle for the TIGAMAN API.

**Start here:** `docs/REPRODUCIBILITY.md` (run notebooks 01 → 09 in Google Colab).

```
config/pipeline.json     periods, sources, provinces, seed
src/                     reusable, tested logic
  ingestion/             downloads (resumable, checksummed), CHIRPS inspection and clipping
  geospatial/            area-weighted zonal statistics
  preprocessing/         ONI parsing and availability, calendar merge
  drought/               SPI-3 and the shared drought classes
  features/              predictors and next-month targets
  training/              chronological splits, pipelines, grids, tuning
  evaluation/            metrics
  inference/             standalone loader/predictor shipped to the API
notebooks/               01–09 (.ipynb generated from notebooks/src/*.py)
tests/                   pytest on hand-made inputs
docs/                    methodology, limitations, integration, handover
```

Data, models and exports are written under `TIGAMAN_ML_DATA` (Drive on Colab) and are not committed: this
repository is public. `reports/` holds small text outputs of real runs.
