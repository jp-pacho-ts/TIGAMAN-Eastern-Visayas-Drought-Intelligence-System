"""NMME next-month rainfall forecast anomaly per province, from NOAA CPC's public archive (no account).

Feature for target month T: the multi-model NMME forecast initialised in month T-1 (released about the 8th of
T-1, before our issue date, the 1st of T), lead 1. Value = forecast anomaly in mm/day, interpolated at the
province centroid on the 1-degree grid.

- 1991-2020: CPT-format hindcasts (raw precipitation); anomaly = value - 1991-2020 mean for that start month.
- 2011-08 onward: CPC real-time ensemble-mean anomalies (relative to CPC's 1991-2020 hindcast climatology).
Real-time values are used wherever they exist; the 2011-2020 overlap is reported so the two can be compared.

    python -m src.ingestion.nmme --out data/external/nmme_anom.csv
"""

import argparse
import io
import json
import re
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import xarray as xr
from shapely.geometry import shape

from src.config import REPO_ROOT

HCST = "https://ftp.cpc.ncep.noaa.gov/International/nmme/monthly_nmme_hindcast_in_cpt_format/nmme_precip_hcst_{mon}ic_{tgt}_{year}.txt"
RT = "https://ftp.cpc.ncep.noaa.gov/NMME/realtime_anom/ENSMEAN/{ic}0800/NMME.prate.{ic}.ENSMEAN.anom.nc"
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
BOX = dict(lat=slice(14, 8), lon=slice(122, 128))  # grid rows/cols around Eastern Visayas


def centroids() -> pd.DataFrame:
    gj = json.loads((REPO_ROOT / "data/boundaries/eastern-visayas.geojson").read_text(encoding="utf-8"))
    rows = []
    for f in gj["features"]:
        c = shape(f["geometry"]).representative_point()  # inside the province even for odd shapes
        rows.append({"province_id": f["properties"]["code"], "lat": c.y, "lon": c.x})
    return pd.DataFrame(rows)


def at_points(grid: xr.DataArray, pts: pd.DataFrame) -> np.ndarray:
    return grid.interp(lat=xr.DataArray(pts.lat), lon=xr.DataArray(pts.lon)).to_numpy()


def parse_cpt(text: str) -> dict[str, xr.DataArray]:
    """CPT v10 text: per field a header line with cpt:T=YYYY-MM, a longitude row, then 'lat v v v ...' rows."""
    out, lines, i = {}, text.splitlines(), 0
    while i < len(lines):
        m = re.search(r"cpt:T=(\d{4}-\d{2}).*cpt:nrow=(\d+), cpt:ncol=(\d+)", lines[i])
        if not m:
            i += 1
            continue
        t, nrow = m.group(1), int(m.group(2))
        lons = np.array(lines[i + 1].split(), dtype=float)
        block = np.loadtxt(io.StringIO("\n".join(lines[i + 2 : i + 2 + nrow])))
        da = xr.DataArray(block[:, 1:], coords={"lat": block[:, 0], "lon": lons}, dims=("lat", "lon"))
        out[t] = da.where(da > -998).sel(**BOX)
        i += 2 + nrow
    return out


def hindcast(pts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for k, mon in enumerate(MON):
        tgt = (k + 1) % 12 + 1  # lead 1: target is the month after the start month
        year = 1992 if tgt < k + 1 else 1991  # target wraps into the next year
        r = requests.get(HCST.format(mon=mon, tgt=tgt, year=year), timeout=600)
        if r.status_code == 404:  # CPC has no February-start hindcast file; March targets then rely on real-time only
            print(f"no hindcast for {mon} start")
            continue
        r.raise_for_status()
        fields = parse_cpt(r.text)
        vals = pd.DataFrame({t: at_points(g, pts) for t, g in fields.items()}, index=pts.province_id).T
        anom = vals - vals.mean()  # 1991-2020 climatology for this start month
        for t, row in anom.iterrows():
            for pid, v in row.items():
                rows.append({"province_id": pid, "target_date": f"{t}-01", "nmme_anom": float(v), "source": "hindcast"})
    return pd.DataFrame(rows)


def realtime(pts: pd.DataFrame, first: str, last: str) -> pd.DataFrame:
    rows = []
    for ic in pd.period_range(first, last, freq="M"):
        url = RT.format(ic=ic.strftime("%Y%m"))
        r = requests.get(url, timeout=300)
        if r.status_code == 404:
            continue
        r.raise_for_status()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "f.nc"
            p.write_bytes(r.content)
            with xr.open_dataset(p, decode_times=False) as ds:
                # target 0 is the start month itself; lead 1 is index 1. Real-time units are mm/s.
                g = ds[next(iter(ds.data_vars))].isel(target=1).sel(**BOX).load()  # named fcst or anom by year
        target = (ic + 1).to_timestamp().strftime("%Y-%m-%d")
        for pid, v in zip(pts.province_id, at_points(g, pts)):
            rows.append({"province_id": pid, "target_date": target, "nmme_anom": float(v) * 86400, "source": "realtime"})
    return pd.DataFrame(rows)


def harmonise(df: pd.DataFrame) -> pd.DataFrame:
    """Hindcast and real-time anomalies differ in spread (different model sets): scale each source to unit std."""
    df = df.copy()
    df["nmme_anom"] = df.groupby("source")["nmme_anom"].transform(lambda x: x / x.std())
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("data/external/nmme_anom.csv"))
    ap.add_argument("--last-ic", default=pd.Timestamp.today().strftime("%Y-%m"))
    a = ap.parse_args()
    pts = centroids()
    h, rt = hindcast(pts), realtime(pts, "2011-08", a.last_ic)
    both = h.merge(rt, on=["province_id", "target_date"], suffixes=("_h", "_r"))
    if len(both):
        print(f"overlap rows {len(both)}: corr {both.nmme_anom_h.corr(both.nmme_anom_r):.3f}, "
              f"mean h {both.nmme_anom_h.mean():+.3f} r {both.nmme_anom_r.mean():+.3f}, "
              f"std h {both.nmme_anom_h.std():.3f} r {both.nmme_anom_r.std():.3f}")
    out = pd.concat([rt, h[~h.set_index(["province_id", "target_date"]).index.isin(rt.set_index(["province_id", "target_date"]).index)]])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    out = harmonise(out)
    out.sort_values(["province_id", "target_date"]).to_csv(a.out, index=False)
    print(f"wrote {len(out)} rows to {a.out}: {out.target_date.min()} .. {out.target_date.max()}")
    both.to_csv(a.out.with_name("nmme_overlap.csv"), index=False)


if __name__ == "__main__":
    main()
