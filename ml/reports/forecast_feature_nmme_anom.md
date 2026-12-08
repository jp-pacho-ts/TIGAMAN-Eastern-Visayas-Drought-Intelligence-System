# Forecast-rainfall feature test: `nmme_anom`

Rows with the feature: 2346 province-months. Hyperparameters fixed to the bundle's; only the feature list changes.
Drought = SPI-3 ≤ −1.0, severe = SPI-3 ≤ −1.5. Bias > 0 means KNN predicted wetter than observed.

| Test | Config | Drought rows | DT drought recall | KNN drought recall | Persist. drought recall | DT severe recall | KNN severe recall | Persist. severe recall | DT false alarms | KNN false alarms | DT macro-F1 | KNN RMSE | Persist. RMSE | KNN bias (drought) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2021-2025 | baseline | 14 | 50% | 71% | 43% | 0% | 0% | 0% | 2% | 1% | 0.336 | 0.475 | 0.581 | +0.19 |
| 2021-2025 | +nmme_anom | 14 | 50% | 64% | 43% | 0% | 0% | 0% | 3% | 1% | 0.340 | 0.476 | 0.581 | +0.25 |
| El Niño 1991-92 | baseline | 37 | 68% | 49% | 76% | 44% | 17% | 61% | 17% | 14% | 0.376 | 0.519 | 0.479 | +0.52 |
| El Niño 1991-92 | +nmme_anom | 37 | 70% | 43% | 76% | 44% | 28% | 61% | 21% | 17% | 0.420 | 0.550 | 0.479 | +0.55 |
| El Niño 1997-98 | baseline | 47 | 77% | 53% | 87% | 23% | 3% | 71% | 32% | 0% | 0.301 | 0.679 | 0.438 | +0.66 |
| El Niño 1997-98 | +nmme_anom | 47 | 60% | 62% | 87% | 9% | 6% | 71% | 32% | 0% | 0.233 | 0.656 | 0.438 | +0.63 |
| El Niño 2009-10 | baseline | 6 | 33% | 17% | 0% | 0% | 0% | 0% | 13% | 5% | 0.260 | 0.414 | 0.500 | +0.52 |
| El Niño 2009-10 | +nmme_anom | 6 | 33% | 17% | 0% | 0% | 0% | 0% | 7% | 5% | 0.289 | 0.402 | 0.500 | +0.50 |
| El Niño 2015-16 | baseline | 35 | 60% | 66% | 77% | 36% | 14% | 64% | 13% | 55% | 0.331 | 0.715 | 0.596 | +0.33 |
| El Niño 2015-16 | +nmme_anom | 35 | 63% | 69% | 77% | 29% | 14% | 64% | 13% | 58% | 0.344 | 0.731 | 0.596 | +0.31 |

Few drought rows per test: treat differences of a few points as noise. No significance test was run.
