"""Monthly update: new CHIRPS months and ONI, with SPI-3 from the frozen calibration of a trained bundle.

Run from ml/ (see docs/MONTHLY_UPDATE.md):
    python -m src.update --bundle ../services/api/models/tigaman-v1 --out data/updates/latest.csv
    python -m src.update --bundle ... --out check.csv --check 2026-01   # recompute known months and compare

Nothing is re-fitted. Rainfall uses the same area-weighted method as notebook 02; SPI-3 uses the bundle's
spi3_parameters.json, so a new month is computed exactly as the training data was.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from src.config import CONFIG, PROVINCES
from src.drought import spi
from src.geospatial.zonal import cell_weights, load_provinces, provincial_series
from src.ingestion.chirps import clip, open_clipped
from src.ingestion.download import HEADERS, download
from src.preprocessing.enso import parse_oni, validate_oni

SRC = CONFIG["sources"]
# Tolerances for --check: CSV round-trip only; any real method difference is far larger.
RAIN_TOL_MM, SPI_TOL = 0.01, 0.001


def fetch(cache: Path, years: list[int]) -> tuple[list[Path], Path, Path]:  # noqa: C901
    """Download (or refresh) the CHIRPS year files, the ONI table and the boundary file into cache."""
    cache.mkdir(parents=True, exist_ok=True)
    clipped = []
    for year in years:
        name = SRC["chirps_file_pattern"].format(year=year)
        raw = cache / name
        download(SRC["chirps_base_url"] + name, raw)  # current-year files grow monthly, so always refresh
        out = cache / name.replace(".nc", ".ev.nc")
        clip(raw, out, CONFIG["region_bbox"])
        raw.unlink()  # the global file is large; only the regional subset is kept
        clipped.append(out)
    oni = cache / "oni.ascii.txt"
    download(SRC["oni_url"], oni)
    bounds = cache / "geoBoundaries-PHL-ADM2.geojson"
    if not bounds.exists():  # boundaries never change between runs
        meta = requests.get(SRC["boundaries_api"], headers=HEADERS, timeout=60).json()
        download(meta["gjDownloadURL"], bounds)
    return clipped, oni, bounds


def rainfall(ds, bounds: Path) -> pd.DataFrame:
    weights = cell_weights(ds.lat.values, ds.lon.values, load_provinces(bounds, PROVINCES))
    return provincial_series(ds["precip"].values, ds.time.values, weights, CONFIG["min_coverage_fraction"])


PRELIM_URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/prelim/monthly/global/tifs/chirps-v3.0.{y}.{m:02d}.tif"


def prelim(months: list[pd.Timestamp], cache: Path):
    """CHIRPS v3.0 preliminary monthly GeoTIFFs clipped to the region, as one (time, lat, lon) dataset.

    Months not published yet are skipped. Preliminary values use fewer stations and are replaced by the
    final values once those appear (about the third week of the following month).
    """
    import rasterio
    import xarray as xr
    from rasterio.windows import from_bounds

    b, m = CONFIG["region_bbox"], CONFIG["region_bbox"]["margin_deg"]
    parts = []
    for month in months:
        url = PRELIM_URL.format(y=month.year, m=month.month)
        tif = cache / url.rsplit("/", 1)[1]
        try:
            download(url, tif)  # preliminary files can be re-issued, so always refresh
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                continue  # not published yet
            raise
        with rasterio.open(tif) as src:
            win = from_bounds(b["min_lon"] - m, b["min_lat"] - m, b["max_lon"] + m, b["max_lat"] + m,
                              src.transform).round_offsets().round_lengths()
            data = src.read(1, window=win, masked=True).astype("float64").filled(np.nan)
            t = src.window_transform(win)
        tif.unlink()
        lon = t.c + t.a * (np.arange(data.shape[1]) + 0.5)
        lat = t.f + t.e * (np.arange(data.shape[0]) + 0.5)
        da = xr.DataArray(data[None], dims=("time", "lat", "lon"),
                          coords={"time": [month], "lat": lat, "lon": lon}, name="precip")
        parts.append(da.sortby("lat"))
    return xr.concat(parts, dim="time").to_dataset() if parts else None


def build(history: pd.DataFrame, new: pd.DataFrame, params: dict, oni: pd.DataFrame) -> pd.DataFrame:
    """SPI-3 for the new months, accumulating over the bundle history before them."""
    hist = history[["province_id", "date", "rainfall_mm"]]
    rows = pd.concat([hist[hist.date < new.date.min()], new[hist.columns]], ignore_index=True)
    rows = rows.sort_values(["province_id", "date"]).reset_index(drop=True)
    rows["rainfall_3month"] = spi.accumulate(rows, CONFIG["spi"]["scale_months"])
    rows["spi3"] = spi.transform(
        rows.rainfall_3month.to_numpy(), rows.date.dt.month, rows.province_id, params, CONFIG["spi"]["clip"]
    )
    out = rows[rows.date >= new.date.min()].merge(new.drop(columns="rainfall_mm"), on=["province_id", "date"])
    return out.merge(oni[["date", "oni"]], on="date", how="left")


def check(out: pd.DataFrame, history: pd.DataFrame) -> list[str]:
    """Differences between recomputed months and the bundle's own values."""
    both = out.merge(history, on=["province_id", "date"], suffixes=("", "_bundle"))
    if both.empty:
        return ["no overlapping months to compare"]
    errors = []
    for col, tol in (("rainfall_mm", RAIN_TOL_MM), ("spi3", SPI_TOL)):
        diff = (both[col] - both[f"{col}_bundle"]).abs()
        if (diff > tol).any() or both[col].isna().ne(both[f"{col}_bundle"].isna()).any():
            errors.append(f"{col}: max difference {diff.max():.6f} (tolerance {tol})")
    print(f"compared {len(both)} province-months; max rain diff "
          f"{(both.rainfall_mm - both.rainfall_mm_bundle).abs().max():.6f} mm, max SPI-3 diff "
          f"{(both.spi3 - both.spi3_bundle).abs().max():.6f}")
    return errors


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bundle", type=Path, required=True, help="trained bundle directory")
    ap.add_argument("--out", type=Path, required=True, help="CSV of new months for the API loader")
    ap.add_argument("--cache", type=Path, default=Path("data/updates/cache"))
    ap.add_argument("--check", metavar="YYYY-MM", help="recompute from this month and compare with the bundle")
    ap.add_argument("--check-prelim", metavar="YYYY-MM",
                    help="compare preliminary months from this month with the bundle's final values")
    args = ap.parse_args()

    history = pd.read_csv(args.bundle / "climate_with_spi3.csv", parse_dates=["date"])
    history = history[history.rainfall_mm.notna()]
    params = json.loads((args.bundle / "spi3_parameters.json").read_text(encoding="utf-8"))["parameters"]
    last = history.date.max()
    start = pd.Timestamp(args.check + "-01") if args.check else last + pd.DateOffset(months=1)
    years = list(range(start.year, max(start.year, pd.Timestamp.now().year) + 1))

    if args.check_prelim:
        first = pd.Timestamp(args.check_prelim + "-01")
        _, _, bounds = fetch(args.cache, [])
        months = list(pd.date_range(first, last, freq="MS"))
        got = rainfall(prelim(months, args.cache), bounds)
        both = got.merge(history, on=["province_id", "date"], suffixes=("_prelim", ""))
        both["diff"] = both.rainfall_mm_prelim - both.rainfall_mm
        both["pct"] = 100 * both["diff"] / both.rainfall_mm
        print(both.groupby(both.date.dt.strftime("%Y-%m"))[["diff", "pct"]].agg(["mean", lambda x: x.abs().max()])
              .round(1).to_string())
        print(f"all: mean abs diff {both['diff'].abs().mean():.1f} mm, mean abs {both.pct.abs().mean():.1f}%")
        # SPI-3 of each preliminary month with the two months before it final, as the update would use it.
        from src.drought import classes

        rows = []
        for month, g in got.groupby("date"):
            o = build(history, g[["province_id", "date", "rainfall_mm"]], params, pd.DataFrame(columns=["date", "oni"]))
            rows.append(o[o.date == month])
        spi_p = pd.concat(rows).merge(history[["province_id", "date", "spi3"]], on=["province_id", "date"],
                                      suffixes=("_prelim", ""))
        same = (classes.classify(spi_p.spi3_prelim) == classes.classify(spi_p.spi3)).mean()
        print(f"SPI-3: mean abs diff {(spi_p.spi3_prelim - spi_p.spi3).abs().mean():.3f}, "
              f"max {(spi_p.spi3_prelim - spi_p.spi3).abs().max():.3f}; same drought class {same:.0%} of {len(spi_p)}")
        return

    clipped, oni_file, bounds = fetch(args.cache, years)
    oni = parse_oni(oni_file.read_text(encoding="utf-8"), SRC["oni_url"])
    validate_oni(oni)
    new = rainfall(open_clipped(clipped), bounds).assign(status="final")
    new = new[(new.date >= start) & new.rainfall_mm.notna()]
    if not args.check:
        # Months after the last final month: preliminary values, marked provisional.
        after = (new.date.max() if not new.empty else last) + pd.DateOffset(months=1)
        wanted = list(pd.date_range(after, pd.Timestamp.now().to_period("M").to_timestamp(), freq="MS"))
        pre = prelim(wanted, args.cache) if wanted else None
        if pre is not None:
            new = pd.concat([new, rainfall(pre, bounds).assign(status="provisional")], ignore_index=True)
    if new.empty:
        print(f"no CHIRPS months after {last:%Y-%m} yet")
        return
    months = new.groupby("date").province_id.nunique()
    if (months != len(PROVINCES)).any():
        sys.exit(f"incomplete provinces in {months[months != len(PROVINCES)].index.strftime('%Y-%m').tolist()}")
    out = build(history, new, params, oni)
    if out.spi3.isna().any():
        sys.exit("SPI-3 missing for some months; the rainfall calendar has a gap")

    if args.check:
        errors = check(out, history)
        if errors:
            sys.exit("check failed: " + "; ".join(errors))
        print("check passed: recomputed months match the bundle")
        return
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["province_id", "date", "rainfall_mm", "rainfall_3month", "spi3", "oni", "status",
            "valid_grid_cells", "total_grid_cells", "coverage_fraction"]
    out[cols].assign(date=out.date.dt.strftime("%Y-%m-%d")).to_csv(args.out, index=False)
    print(f"wrote {len(out)} rows for {out.date.min():%Y-%m} to {out.date.max():%Y-%m} to {args.out}")


if __name__ == "__main__":
    main()
