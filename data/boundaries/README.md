# Province boundaries

`eastern-visayas.geojson` holds the 6 provinces of Eastern Visayas (Region VIII) as MultiPolygons in WGS84. Coordinates are rounded to 5 decimals (about 1 m). Each province is the union of its towns below, so province and town borders match exactly.

| code (= `provinces.code`) | name |
|---|---|
| PH-BIL | Biliran |
| PH-EAS | Eastern Samar |
| PH-LEY | Leyte (includes Tacloban City and Ormoc City) |
| PH-NSA | Northern Samar |
| PH-WSA | Samar |
| PH-SLE | Southern Leyte |

The codes are ISO 3166-2:PH.

**Source:** geoBoundaries gbOpen PHL ADM3 (full detail), 2020 boundaries. Original data from NAMRIA, PSA and OCHA Philippines. https://www.geoboundaries.org
**Licence:** CC BY 3.0 IGO. Attribution is required wherever the map is shown: "Boundaries: geoBoundaries / NAMRIA, PSA, OCHA Philippines (CC BY 3.0 IGO)".

To rebuild both files: see Towns and cities below. (`scripts/build_boundaries.py` built the earlier ADM2 version.)

## Towns and cities

`eastern-visayas-municipalities.geojson` holds the 143 towns and cities (properties `name`, `province`), from the full-detail file, simplified together to about 30 m so neighbouring towns share one border. Each is assigned to the province it overlaps most. Same source and licence: geoBoundaries gbOpen PHL ADM3.

The app has drought values per province only. The map shows these outlines for orientation, and a town's hover text gives its province's value.

To rebuild: `uv run --no-project -p 3.12 --with geopandas --with requests python scripts/build_map_boundaries.py`. It writes both files and fails unless the town count per province matches the PSA list (Leyte 43, Samar 26, Northern Samar 24, Eastern Samar 23, Southern Leyte 19, Biliran 8).
