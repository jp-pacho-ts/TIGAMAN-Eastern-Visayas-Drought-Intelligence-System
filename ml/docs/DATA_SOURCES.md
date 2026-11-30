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

## Still to confirm from the downloaded files

The CHIRPS v3.0 variable and coordinate names, units, fill value and licence/citation text are read from the
file by notebook 01 and saved in `reports/chirps_structure.json`. Copy the licence and the requested citation
here after the first run. Do not assume they match CHIRPS v2.

## Attribution and references

- Boundaries: "geoBoundaries / NAMRIA, PSA, OCHA Philippines (CC BY 3.0 IGO)".
- Runfola, D. et al. (2020). geoBoundaries: A global database of political administrative boundaries.
  *PLoS ONE* 15(4): e0231866.
- Funk, C. et al. (2015). The climate hazards infrared precipitation with stations — a new environmental record
  for monitoring extremes. *Scientific Data* 2: 150066. (CHIRPS v2.0 paper; also cite the v3.0 reference that
  the file metadata names.)
- Huang, B. et al. (2017). Extended Reconstructed Sea Surface Temperature, Version 5 (ERSSTv5): upgrades,
  validations, and intercomparisons. *Journal of Climate* 30: 8179–8205. (SST base of the current ONI.)
