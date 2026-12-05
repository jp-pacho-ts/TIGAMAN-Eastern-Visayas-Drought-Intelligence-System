"""Build the web map's boundary files from geoBoundaries ADM3 (full detail):

    data/boundaries/eastern-visayas-municipalities.geojson   143 towns and cities (name, province)
    data/boundaries/eastern-visayas.geojson                  6 provinces (code, name, source_id)

Run from the repository root:
    uv run --no-project -p 3.12 --with geopandas --with requests python scripts/build_map_boundaries.py

Towns are simplified together (shapely coverage_simplify), so neighbouring towns keep one shared border
with no gaps or overlaps. Provinces are the union of their towns, so province and town borders match
exactly. Each town goes to the province it overlaps most in the current province file. Only the web map
uses these files; the ML pipeline downloads its own ADM2 boundaries.
"""

import json
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import requests
import shapely

API = "https://www.geoboundaries.org/api/current/gbOpen/PHL/ADM3/"
TOWNS = Path("data/boundaries/eastern-visayas-municipalities.geojson")
PROVINCES = Path("data/boundaries/eastern-visayas.geojson")
TOLERANCE = 0.0003  # degrees, about 30 m: close to the base map's coastline at street zoom
EXPECTED = {"PH-LEY": 43, "PH-WSA": 26, "PH-NSA": 24, "PH-EAS": 23, "PH-SLE": 19, "PH-BIL": 8}

prov = gpd.read_file(PROVINCES)
names = dict(zip(prov.code, prov.name))
source_ids = dict(zip(prov.code, prov.source_id))
prov["geometry"] = prov.geometry.make_valid()

meta = requests.get(API, timeout=60).json()
with tempfile.TemporaryDirectory() as d:
    raw = Path(d) / "adm3.geojson"
    with requests.get(meta["gjDownloadURL"], timeout=600, stream=True) as r:
        r.raise_for_status()
        with open(raw, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    towns = gpd.read_file(raw, bbox=tuple(prov.total_bounds))[["shapeName", "geometry"]]
towns["geometry"] = towns.geometry.make_valid()

# Province by largest overlap (equal-area CRS), so coastal slivers do not flip a town.
pieces = gpd.overlay(towns.reset_index().to_crs(3123), prov[["code", "geometry"]].to_crs(3123), how="intersection")
pieces["area"] = pieces.area
best = pieces.sort_values("area").groupby("index").last()
best = best[best.area > 1e6]  # drop neighbouring towns that only touch the region edge
towns = towns.loc[best.index].assign(province=best.code).rename(columns={"shapeName": "name"})

counts = towns.province.value_counts().to_dict()
print(f"{len(towns)} towns and cities: {counts}")
if counts != EXPECTED:
    sys.exit(f"town counts differ from the PSA list {EXPECTED}; check the source file")

towns["geometry"] = shapely.coverage_simplify(towns.geometry.values, TOLERANCE)
towns = towns[["name", "province", "geometry"]].reset_index(drop=True)
provinces = towns.dissolve("province").reset_index()
provinces = gpd.GeoDataFrame(
    {"code": provinces.province, "name": provinces.province.map(names), "source_id": provinces.province.map(source_ids)},
    geometry=provinces.geometry.apply(lambda g: shapely.MultiPolygon([g]) if g.geom_type == "Polygon" else g),
    crs=towns.crs,
).sort_values("code")

for out, gdf in ((TOWNS, towns), (PROVINCES, provinces)):
    gdf.to_file(out, driver="GeoJSON", COORDINATE_PRECISION=5)
    assert json.loads(out.read_text(encoding="utf-8"))["features"], out
    print(f"wrote {out} ({out.stat().st_size // 1024} KB)")
