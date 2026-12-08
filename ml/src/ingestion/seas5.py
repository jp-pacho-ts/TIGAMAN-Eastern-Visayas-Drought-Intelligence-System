"""ECMWF SEAS5 next-month rainfall forecast anomaly per province, from the Copernicus CDS (free account).

Feature for target month T: the ensemble mean (of member monthly means) forecast initialised on the 1st of T-1 (released on the 5th of
T-1, before our issue date, the 1st of T), lead month 2 = T. Anomaly in mm/day against the 1981-2016
hindcast mean for that start month, interpolated at the province point. System 51 covers the 1981-2016
hindcasts and forecasts from Nov 2022; system 5 fills Jan 2017 - Oct 2022 (same model family).

The CDS key is read from a file path (the `.cdsapirc` text or the bare token), never from the repo.

    python -m src.ingestion.seas5 --key-file <path> --out data/external/seas5_anom.csv
"""

import argparse
import tempfile
from pathlib import Path

import cdsapi
import pandas as pd
import xarray as xr

from src.ingestion.nmme import centroids

AREA = [14, 122, 8, 128]  # N, W, S, E around Eastern Visayas
TO_MM_DAY = 86400 * 1000  # tprate is in m/s


def client(key_file: Path) -> cdsapi.Client:
    raw = key_file.read_text(encoding="utf-8")
    key = raw.split("key:", 1)[1].split()[0] if "key:" in raw else raw.strip()
    return cdsapi.Client(url="https://cds.climate.copernicus.eu/api", key=key, quiet=True)


def fetch(c: cdsapi.Client, system: str, years: list[int], months: list[int]) -> xr.DataArray:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "s.nc"
        c.retrieve("seasonal-monthly-single-levels", {
            "originating_centre": "ecmwf", "system": system, "variable": ["total_precipitation"],
            "product_type": ["monthly_mean"]  # ensemble_mean has no hindcast years; members are averaged below, "year": [str(y) for y in years],
            "month": [f"{m:02d}" for m in months], "leadtime_month": ["2"],
            "data_format": "netcdf", "area": AREA,
        }, str(p))
        with xr.open_dataset(p) as ds:
            v = ds[next(iter(ds.data_vars))].load()
    # Normalise dimension names across CDS netCDF variants.
    v = v.rename({k: n for k, n in {"latitude": "lat", "longitude": "lon", "forecast_reference_time": "init"}.items() if k in v.dims})
    if "number" in v.dims:
        v = v.mean("number")
    return v.squeeze(drop=True) * TO_MM_DAY


def per_province(v: xr.DataArray, pts: pd.DataFrame) -> pd.DataFrame:
    vals = v.interp(lat=xr.DataArray(pts.lat), lon=xr.DataArray(pts.lon))
    df = vals.to_pandas()
    df.columns = list(pts.province_id)
    df.index = pd.to_datetime(df.index)
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("data/external/seas5_anom.csv"))
    ap.add_argument("--last-year", type=int, default=pd.Timestamp.today().year)
    a = ap.parse_args()
    c, pts, months = client(a.key_file), centroids(), list(range(1, 13))
    now = pd.Timestamp.today()
    requests_ = [
        ("51", list(range(1981, 2017)), months),          # hindcasts
        ("5", list(range(2017, 2022)), months),           # operational system 5
        ("5", [2022], list(range(1, 11))),
        ("51", [2022], [11, 12]),                          # system 51 operational from Nov 2022
        ("51", list(range(2023, a.last_year)), months),
        ("51", [a.last_year], list(range(1, (now.month if a.last_year == now.year else 12) + 1))),
    ]
    raw = pd.concat([per_province(fetch(c, sys_, ys, ms), pts) for sys_, ys, ms in requests_ if ys]).sort_index()
    clim = raw[raw.index.year <= 2016].groupby(raw[raw.index.year <= 2016].index.month).mean()
    anom = raw - clim.loc[raw.index.month].to_numpy()
    long = anom.stack().rename("seas5_anom").reset_index()
    long.columns = ["init", "province_id", "seas5_anom"]
    long["target_date"] = (long.init + pd.offsets.MonthBegin(1)).dt.strftime("%Y-%m-%d")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    long[["province_id", "target_date", "seas5_anom"]].sort_values(["province_id", "target_date"]).to_csv(a.out, index=False)
    print(f"wrote {len(long)} rows to {a.out}: {long.target_date.min()} .. {long.target_date.max()}")


if __name__ == "__main__":
    main()
