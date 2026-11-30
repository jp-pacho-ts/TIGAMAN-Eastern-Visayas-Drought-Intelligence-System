"""Inspect CHIRPS NetCDF files and clip them to Eastern Visayas."""

from pathlib import Path

import numpy as np
import xarray as xr


def find_names(ds: xr.Dataset) -> dict:
    """Detect the precipitation variable and coordinate names instead of assuming them."""
    lat = next(n for n in ("latitude", "lat", "y") if n in ds.coords)
    lon = next(n for n in ("longitude", "lon", "x") if n in ds.coords)
    time = next(n for n in ("time", "t") if n in ds.coords)
    var = "precip" if "precip" in ds.data_vars else next(
        v for v in ds.data_vars if set(ds[v].dims) >= {lat, lon, time}
    )
    return {"lat": lat, "lon": lon, "time": time, "var": var}


def describe(ds: xr.Dataset) -> dict:
    """Structure report for one file: names, resolution, units, fill values, extent, time range."""
    n = find_names(ds)
    lat, lon, v = ds[n["lat"]].values, ds[n["lon"]].values, ds[n["var"]]
    return {
        **n,
        "dims": dict(ds.sizes),
        "units": v.attrs.get("units"),
        "fill_value": str(v.encoding.get("_FillValue", v.attrs.get("_FillValue"))),
        "missing_value": str(v.encoding.get("missing_value", v.attrs.get("missing_value"))),
        "lat_res": float(np.abs(np.diff(lat)).mean()),
        "lon_res": float(np.abs(np.diff(lon)).mean()),
        "lat_range": [float(lat.min()), float(lat.max())],
        "lon_range": [float(lon.min()), float(lon.max())],
        "lat_descending": bool(lat[0] > lat[-1]),
        "time_first": str(ds[n["time"]].values[0])[:10],
        "time_last": str(ds[n["time"]].values[-1])[:10],
        "n_times": int(ds.sizes[n["time"]]),
        "global_attrs": {k: str(val)[:300] for k, val in ds.attrs.items()},
    }


def clip(src: Path, dest: Path, bbox: dict) -> dict:
    """Write the regional subset as lat/lon/time/precip (lat ascending). Returns a small QA record."""
    m = bbox["margin_deg"]
    with xr.open_dataset(src) as ds:
        n = find_names(ds)
        lat = ds[n["lat"]].values
        lat_slice = (
            slice(bbox["max_lat"] + m, bbox["min_lat"] - m)
            if lat[0] > lat[-1]
            else slice(bbox["min_lat"] - m, bbox["max_lat"] + m)
        )
        sub = ds[[n["var"]]].sel({n["lat"]: lat_slice, n["lon"]: slice(bbox["min_lon"] - m, bbox["max_lon"] + m)}).load()
    sub = sub.rename({n["lat"]: "lat", n["lon"]: "lon", n["time"]: "time", n["var"]: "precip"}).sortby("lat")
    if sub.sizes["lat"] == 0 or sub.sizes["lon"] == 0:
        raise ValueError(f"{src.name}: region not inside file extent")
    p = sub["precip"].values
    sub.attrs["source_file"] = Path(src).name
    sub.to_netcdf(dest)
    return {
        "file": Path(src).name,
        "n_times": int(sub.sizes["time"]),
        "time_first": str(sub["time"].values[0])[:10],
        "time_last": str(sub["time"].values[-1])[:10],
        "grid": [int(sub.sizes["lat"]), int(sub.sizes["lon"])],
        "nan_cells": int(np.isnan(p).sum()),
        "negative_cells": int((p < 0).sum()),
    }


def open_clipped(files: list[Path]) -> xr.Dataset:
    """Concatenate clipped yearly files; asserts every file shares one grid."""
    parts = [xr.open_dataset(f).load() for f in sorted(files)]
    ref = parts[0]
    for p in parts[1:]:
        if not (np.allclose(p.lat, ref.lat) and np.allclose(p.lon, ref.lon)):
            raise ValueError(f"grid differs in {p.attrs.get('source_file')}")
    ds = xr.concat(parts, dim="time").sortby("time")
    if ds.indexes["time"].duplicated().any():
        raise ValueError("duplicate time steps across files")
    return ds
