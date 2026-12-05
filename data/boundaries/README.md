# Province boundaries

`eastern-visayas.geojson` holds the 6 provinces of Eastern Visayas (Region VIII) as MultiPolygons in WGS84. Coordinates are rounded to 4 decimals (about 11 m).

| code (= `provinces.code`) | name |
|---|---|
| PH-BIL | Biliran |
| PH-EAS | Eastern Samar |
| PH-LEY | Leyte (includes Tacloban City and Ormoc City) |
| PH-NSA | Northern Samar |
| PH-WSA | Samar |
| PH-SLE | Southern Leyte |

The codes are ISO 3166-2:PH.

**Source:** geoBoundaries gbOpen PHL ADM2, simplified, 2020 boundaries. Original data from NAMRIA, PSA and OCHA Philippines. https://www.geoboundaries.org
**Licence:** CC BY 3.0 IGO. Attribution is required wherever the map is shown: "Boundaries: geoBoundaries / NAMRIA, PSA, OCHA Philippines (CC BY 3.0 IGO)".

To rebuild: download `geoBoundaries-PHL-ADM2_simplified.geojson`, then run `python -I scripts/build_boundaries.py <file>`. The script checks that each ring is closed, that all points fall inside the region's bounding box, and that all 6 provinces are present.

## Towns and cities

`eastern-visayas-municipalities.geojson` holds the 143 towns and cities (properties `name`, `province`), simplified to about 100 m for the web map. Each is assigned to the province it overlaps most. Same source and licence: geoBoundaries gbOpen PHL ADM3.

The app has drought values per province only. The map shows these outlines for orientation, and a town's hover text gives its province's value.

To rebuild: `uv run --no-project -p 3.12 --with geopandas --with requests python scripts/build_municipalities.py`. It fails if fewer than 130 towns are found.
