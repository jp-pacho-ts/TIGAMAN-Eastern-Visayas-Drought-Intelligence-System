"""Area-weighted provincial rainfall from a regular lat/lon grid."""

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box
from shapely.validation import make_valid

EQUAL_AREA_CRS = "EPSG:6933"  # WGS 84 / NSIDC EASE-Grid 2.0 Global (equal area)


def load_provinces(geojson, provinces: list[dict]) -> gpd.GeoDataFrame:
    """The six provinces from the full-resolution geoBoundaries ADM2 file, with shared ids."""
    import pyogrio

    # The full-resolution national file has province features above GDAL's default GeoJSON object size limit.
    pyogrio.set_gdal_config_options({"OGR_GEOJSON_MAX_OBJ_SIZE": 0})
    g = gpd.read_file(geojson, engine="pyogrio")
    if g.crs is None:
        raise ValueError("boundary file has no CRS")
    g = g.to_crs("EPSG:4326")
    lookup = {p["source_name"]: p for p in provinces}
    g = g[g["shapeName"].isin(lookup)].copy()
    found = sorted(g["shapeName"])
    if found != sorted(lookup):
        raise ValueError(f"expected one feature per province, got {found}")
    g["province_id"] = g["shapeName"].map(lambda n: lookup[n]["province_id"])
    g["province"] = g["shapeName"].map(lambda n: lookup[n]["province"])
    g["was_valid"] = g.geometry.is_valid
    g["geometry"] = g.geometry.map(lambda geom: geom if geom.is_valid else make_valid(geom))
    return g[["province_id", "province", "shapeID", "was_valid", "geometry"]].reset_index(drop=True)


def cell_weights(lat: np.ndarray, lon: np.ndarray, provinces: gpd.GeoDataFrame) -> pd.DataFrame:
    """One row per (province, grid cell) overlap; weight = overlap area in km² (covers partial and coastal cells)."""
    dlat, dlon = float(np.abs(np.diff(lat)).mean()), float(np.abs(np.diff(lon)).mean())
    iy, ix = np.meshgrid(np.arange(len(lat)), np.arange(len(lon)), indexing="ij")
    iy, ix = iy.ravel(), ix.ravel()
    cells = gpd.GeoDataFrame(
        {"iy": iy, "ix": ix},
        geometry=[box(lon[j] - dlon / 2, lat[i] - dlat / 2, lon[j] + dlon / 2, lat[i] + dlat / 2) for i, j in zip(iy, ix)],
        crs="EPSG:4326",
    ).to_crs(EQUAL_AREA_CRS)
    cells["cell_area_km2"] = cells.area / 1e6
    prov = provinces.to_crs(EQUAL_AREA_CRS)
    ov = gpd.overlay(cells, prov[["province_id", "geometry"]], how="intersection", keep_geom_type=True)
    ov["weight_km2"] = ov.area / 1e6
    ov = ov[ov["weight_km2"] > 0]
    return pd.DataFrame(ov[["province_id", "iy", "ix", "cell_area_km2", "weight_km2"]]).reset_index(drop=True)


def provincial_series(precip: np.ndarray, times, weights: pd.DataFrame, min_coverage: float) -> pd.DataFrame:
    """Weighted mean over valid cells. precip is (time, lat, lon) in mm/month.

    Invalid = NaN or negative. Below min_coverage the month is left missing rather than estimated
    from a small part of the province.
    """
    out = []
    for pid, w in weights.groupby("province_id"):
        vals = precip[:, w["iy"].to_numpy(), w["ix"].to_numpy()]
        ww = w["weight_km2"].to_numpy()
        finite = np.isfinite(vals)
        valid = finite & (vals >= 0)
        wsum = (valid * ww).sum(axis=1)
        rain = np.where(wsum > 0, (np.where(valid, vals, 0.0) * ww).sum(axis=1) / np.where(wsum > 0, wsum, 1), np.nan)
        coverage = wsum / ww.sum()
        rain = np.where(coverage >= min_coverage, rain, np.nan)
        out.append(pd.DataFrame({
            "province_id": pid,
            "date": pd.to_datetime(times).to_period("M").to_timestamp(),
            "rainfall_mm": rain,
            "valid_grid_cells": valid.sum(axis=1),
            "total_grid_cells": len(ww),
            "invalid_negative_cells": (finite & (vals < 0)).sum(axis=1),
            "coverage_fraction": coverage,
        }))
    return pd.concat(out, ignore_index=True)
