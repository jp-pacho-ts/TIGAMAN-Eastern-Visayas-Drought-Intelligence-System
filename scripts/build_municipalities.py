"""Build data/boundaries/eastern-visayas-municipalities.geojson from geoBoundaries ADM3.

Run from the repository root:
    uv run --no-project -p 3.12 --with geopandas --with requests python scripts/build_municipalities.py

Each town or city is assigned to the province whose boundary contains most of it, using the same
province file the map draws. Geometry is simplified for the web (about 100 m).
"""

import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import requests

API = "https://www.geoboundaries.org/api/current/gbOpen/PHL/ADM3/"
OUT = Path("data/boundaries/eastern-visayas-municipalities.geojson")
PROVINCES = Path("data/boundaries/eastern-visayas.geojson")

meta = requests.get(API, timeout=60).json()
with tempfile.TemporaryDirectory() as d:
    raw = Path(d) / "adm3.geojson"
    raw.write_bytes(requests.get(meta["simplifiedGeometryGeoJSON"], timeout=300).content)
    towns = gpd.read_file(raw)[["shapeName", "geometry"]]
    towns["geometry"] = towns.geometry.make_valid()

prov = gpd.read_file(PROVINCES)[["code", "geometry"]]
prov["geometry"] = prov.geometry.make_valid()
towns = towns[towns.intersects(prov.union_all())].copy()
# Province by largest overlap (equal-area CRS), so coastal slivers do not flip a town.
pieces = gpd.overlay(towns.reset_index().to_crs(3123), prov.to_crs(3123), how="intersection")
pieces["area"] = pieces.area
best = pieces.sort_values("area").groupby("index").last()
best = best[best.area > 1e6]  # drop neighbouring towns that only touch the region edge
towns = towns.loc[best.index].assign(province=best.code)
towns["geometry"] = towns.geometry.simplify(0.001, preserve_topology=True)
towns = towns.rename(columns={"shapeName": "name"})[["name", "province", "geometry"]]
counts = towns.province.value_counts().to_dict()
print(f"{len(towns)} towns and cities: {counts}")
if len(towns) < 130:
    sys.exit("fewer towns than expected; check the source file")
towns.to_file(OUT, driver="GeoJSON", COORDINATE_PRECISION=4)
print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)")
