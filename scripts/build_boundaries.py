"""Build data/boundaries/eastern-visayas.geojson from the geoBoundaries PHL ADM2 simplified file.

Usage: python -I scripts/build_boundaries.py <geoBoundaries-PHL-ADM2_simplified.geojson>
"""
import json
import sys
from pathlib import Path

# ISO 3166-2:PH codes; these are the shared province ids (provinces.code in the DB).
PROVINCES = {
    "Biliran": "PH-BIL",
    "Eastern Samar": "PH-EAS",
    "Leyte": "PH-LEY",
    "Northern Samar": "PH-NSA",
    "Samar": "PH-WSA",
    "Southern Leyte": "PH-SLE",
}
OUT = Path(__file__).resolve().parents[1] / "data/boundaries/eastern-visayas.geojson"


def rnd(c):
    return [rnd(x) for x in c] if isinstance(c[0], list) else [round(c[0], 4), round(c[1], 4)]


def check_rings(geom, name):
    assert geom["type"] == "MultiPolygon", name
    for poly in geom["coordinates"]:
        for ring in poly:
            assert len(ring) >= 4 and ring[0] == ring[-1], f"{name}: bad ring"
            for lon, lat in ring:
                assert 124.0 <= lon <= 126.0 and 9.8 <= lat <= 12.8, f"{name}: point outside Eastern Visayas"


def main(src):
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    feats = []
    for f in data["features"]:
        name = f["properties"]["shapeName"]
        if name in PROVINCES:
            geom = {"type": f["geometry"]["type"], "coordinates": rnd(f["geometry"]["coordinates"])}
            check_rings(geom, name)
            feats.append({"type": "Feature", "properties": {"code": PROVINCES[name], "name": name,
                          "source_id": f["properties"]["shapeID"]}, "geometry": geom})
    assert sorted(p["properties"]["name"] for p in feats) == sorted(PROVINCES), "missing province"
    feats.sort(key=lambda f: f["properties"]["code"])
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(feats)} provinces)")


if __name__ == "__main__":
    main(sys.argv[1])
