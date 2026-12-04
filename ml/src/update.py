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


def fetch(cache: Path, years: list[int]) -> tuple[list[Path], Path, Path]:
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
    if not bounds.exists():
        meta = requests.get(SRC["boundaries_api"], headers=HEADERS, timeout=60).json()
        download(meta["gjDownloadURL"], bounds)
    return clipped, oni, bounds


def rainfall(clipped: list[Path], bounds: Path) -> pd.DataFrame:
    ds = open_clipped(clipped)
    weights = cell_weights(ds.lat.values, ds.lon.values, load_provinces(bounds, PROVINCES))
    return provincial_series(ds["precip"].values, ds.time.values, weights, CONFIG["min_coverage_fraction"])


def build(history: pd.DataFrame, new: pd.DataFrame, params: dict, oni: pd.DataFrame) -> pd.DataFrame:
    """SPI-3 for the new months, accumulating over the bundle history before them."""
    hist = history[["province_id", "date", "rainfall_mm"]]
    rows = pd.concat([hist[hist.date < new.date.min()], new], ignore_index=True)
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
    args = ap.parse_args()

    history = pd.read_csv(args.bundle / "climate_with_spi3.csv", parse_dates=["date"])
    history = history[history.rainfall_mm.notna()]
    params = json.loads((args.bundle / "spi3_parameters.json").read_text(encoding="utf-8"))["parameters"]
    last = history.date.max()
    start = pd.Timestamp(args.check + "-01") if args.check else last + pd.DateOffset(months=1)
    years = list(range(start.year, max(start.year, pd.Timestamp.now().year) + 1))

    clipped, oni_file, bounds = fetch(args.cache, years)
    oni = parse_oni(oni_file.read_text(encoding="utf-8"), SRC["oni_url"])
    validate_oni(oni)
    new = rainfall(clipped, bounds)
    new = new[(new.date >= start) & new.rainfall_mm.notna()]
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
    cols = ["province_id", "date", "rainfall_mm", "rainfall_3month", "spi3", "oni",
            "valid_grid_cells", "total_grid_cells", "coverage_fraction"]
    out[cols].assign(date=out.date.dt.strftime("%Y-%m-%d")).to_csv(args.out, index=False)
    print(f"wrote {len(out)} rows for {out.date.min():%Y-%m} to {out.date.max():%Y-%m} to {args.out}")


if __name__ == "__main__":
    main()
