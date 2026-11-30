# Preprocessing methodology

## Rainfall extraction

1. Each CHIRPS file is opened and its structure recorded before use (variable, coordinates, units, fill value,
   resolution). Files that differ from the 1981 reference file are flagged.
2. Each file is clipped to 124.0–126.0 °E, 9.8–12.8 °N plus a 0.1° margin; the global file is then deleted.
3. Each 0.05° cell becomes a polygon and is intersected with each province in EPSG:6933 (equal area). The
   overlap area in km² is the weight. This handles partial coastal cells and the change of cell area with
   latitude. A check confirms the overlaps sum to the province area (±1%).
4. Provincial rainfall = Σ(weight × value) / Σ(weight) over valid cells (finite, ≥ 0). If valid cells cover
   less than 50% of the province, the month is left missing.

## ONI

Each overlapping three-month season is assigned to its centre month in the year CPC lists it
(DJF 1991 → January 1991; NDJ 1991 → December 1991). A season ending in month *m* can only be computed after
*m* ends, so each value is treated as available from the first day of (centre month + 2).

## Cleaning and integration

- A complete province × month calendar is built first. Rainfall and ONI are left-joined onto it, so a missing
  month stays a visible gap and cannot shift a lag.
- Duplicate keys and unknown province ids stop the pipeline.
- Physically impossible rainfall (negative, or a provincial mean above 5,000 mm/month) is set missing and
  flagged `invalid`. High but possible values (typhoon months) are kept. Statistical outliers are not removed.
- No interpolation or imputation. Rows whose features or target depend on a missing month are excluded from
  training and evaluation and counted in the reports.
