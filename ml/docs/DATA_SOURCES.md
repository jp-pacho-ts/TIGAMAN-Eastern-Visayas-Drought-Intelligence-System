# Data sources

All three sources are downloaded by `notebooks/01_Data_Acquisition.ipynb`. URL, byte count, SHA-256,
`Last-Modified` and download time of every file are written to `reports/provenance.json`.

| Dataset | Provider | Access | Use |
|---|---|---|---|
| CHIRPS v3.0 monthly, global, 0.05°, NetCDF by year | Climate Hazards Center, UC Santa Barbara | https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/netcdf/by_year/ | Monthly rainfall, 1981 onward |
| Oceanic Niño Index (ONI) | NOAA Climate Prediction Center | https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt | ENSO predictor |
| geoBoundaries gbOpen PHL ADM2 (2020) | geoBoundaries; source NAMRIA, PSA, OCHA Philippines | https://www.geoboundaries.org/api/current/gbOpen/PHL/ADM2/ | Province polygons for zonal statistics |

## Verified on 2026-11-30 (planning check)

- The CHIRPS v3.0 directory lists 46 yearly files, `chirps-v3.0.1981.monthly.nc` to `chirps-v3.0.2026.monthly.nc`,
  about 160–190 MiB each. The 2026 file is partial (updated 2026-11-13).
- The ONI file runs from DJF 1950 to ASO 2026.
- geoBoundaries API: boundary `PHL-ADM2-2640588`, canonical type "Provinces", 87 units, year 2020,
  licence CC BY 3.0 IGO.

## CHIRPS v3.0 file structure (read from `chirps-v3.0.1981.monthly.nc` by notebook 01, 2026-11-30)

| item | value |
|---|---|
| variable | `precip`, units `mm/month` |
| coordinates | `latitude` (ascending), `longitude`, `time` (first day of each month) |
| grid | 0.05° × 0.05°, 2400 × 7200, 59.975 °S – 59.975 °N, 180 °W – 180 °E |
| fill / missing value | −9999.0 (decoded to NaN by xarray) |
| attributes | title "CHIRPS Version 3.0", version "Version 3.0", created 2025-02-25, Conventions CF-1.6 |
| institution | Climate Hazards Center, University of California at Santa Barbara |

**Citation named in the file:** Funk, C.C., Peterson, P.J., Landsfeld, M.F., Pedreros, D.H., Verdin, J.P.,
Rowland, J.D., Romero, B.E., Husak, G.J., Michaelsen, J.C., and Verdin, A.P. (2014). *A quasi-global
precipitation time series for drought monitoring.* U.S. Geological Survey Data Series 832, 4 p.
https://doi.org/10.3133/ds832

**Licence:** the file has no licence attribute. Confirm the terms on the CHC CHIRPS page
(https://www.chc.ucsb.edu/data/chirps3) before publishing derived data.

## Attribution and references

- Boundaries: "geoBoundaries / NAMRIA, PSA, OCHA Philippines (CC BY 3.0 IGO)".
- Runfola, D. et al. (2020). geoBoundaries: A global database of political administrative boundaries.
  *PLoS ONE* 15(4): e0231866.
- Funk, C. et al. (2015). The climate hazards infrared precipitation with stations — a new environmental record
  for monitoring extremes. *Scientific Data* 2: 150066. (CHIRPS v2.0 paper; also cite the v3.0 reference that
  the file metadata names.)
- Huang, B. et al. (2017). Extended Reconstructed Sea Surface Temperature, Version 5 (ERSSTv5): upgrades,
  validations, and intercomparisons. *Journal of Climate* 30: 8179–8205. (SST base of the current ONI.)
