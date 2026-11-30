# %% [markdown]
# # 01 — Data acquisition
#
# **Purpose.** Download and verify the three source datasets: CHIRPS v3.0 monthly rainfall, NOAA CPC ONI, and
# geoBoundaries PHL ADM2 province boundaries. Record provenance (URL, bytes, SHA-256, Last-Modified, time).
#
# **Prerequisites.** Google Colab (or a local Python 3.10+ where numpy is allowed to load). About 1 GB free on the
# Colab VM disk at any time; ~30 MB on Drive for the clipped rainfall files.
#
# **Inputs.** None (internet only). **Outputs** (under `TIGAMAN_ML_DATA`):
# - `data/raw/enso/oni.ascii.txt`, `data/raw/boundaries/geoBoundaries-PHL-ADM2.geojson` (+ API metadata)
# - `data/interim/chirps_ev/chirps-v3.0.<year>.ev.nc` (Eastern Visayas subset per year)
# - `reports/provenance.json`, `reports/chirps_structure.json`, `reports/environment_01.txt`
#
# **How to run.** Runtime → Run all. The CHIRPS loop downloads one global file (~160–190 MB) at a time, clips it,
# then deletes it, so it can be stopped and re-run: finished years are skipped and partial downloads resume.
# Expect 30–90 minutes for 46 files depending on the connection.

# %% SETUP

# %% [markdown]
# ## 1. Unit tests and environment record
# The pipeline's pure functions are tested before any data is touched. A failure here stops the notebook.

# %%
r = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-2000:])
assert r.returncode == 0, "unit tests failed: fix before continuing"
freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
path("reports", "environment_01.txt").write_text(f"python {sys.version}\ncode {CODE_COMMIT}\n\n{freeze}")

# %% [markdown]
# ## 2. ONI (NOAA CPC)

# %%
import json
from src.ingestion.download import append_provenance, download

PROV = path("reports", "provenance.json")
oni_rec = download(CONFIG["sources"]["oni_url"], path("data", "raw", "enso", "oni.ascii.txt"))
oni_rec["dataset"] = "NOAA CPC Oceanic Nino Index (ERSSTv5)"
append_provenance(PROV, oni_rec)
print(json.dumps(oni_rec, indent=2))
print(path("data", "raw", "enso", "oni.ascii.txt").read_text().splitlines()[:3])

# %% [markdown]
# ## 3. Province boundaries (geoBoundaries gbOpen PHL ADM2)
# The full-resolution file is used for extraction (the web app uses a simplified copy for display only).

# %%
import requests

api = requests.get(CONFIG["sources"]["boundaries_api"], timeout=60, headers={"User-Agent": "tigaman-research-pipeline"})
api.raise_for_status()
meta = api.json()
path("data", "raw", "boundaries", "geoboundaries_api.json").write_text(json.dumps(meta, indent=2))
for k in ("boundaryID", "boundaryType", "boundaryCanonical", "boundaryYearRepresented", "boundaryLicense",
          "boundarySource", "buildDate", "admUnitCount"):
    print(f"{k:28} {meta.get(k)}")
b_rec = download(meta["gjDownloadURL"], path("data", "raw", "boundaries", "geoBoundaries-PHL-ADM2.geojson"))
b_rec.update(dataset="geoBoundaries gbOpen PHL ADM2", boundary_id=meta["boundaryID"], license=meta["boundaryLicense"])
append_provenance(PROV, b_rec)

# %% [markdown]
# ## 4. CHIRPS v3.0 — inspect one representative file first
# Variable names, coordinates, resolution, units and fill values are read from the file, not assumed.

# %%
import shutil
import tempfile
import xarray as xr
from src.ingestion.chirps import clip, describe

TMP = Path(tempfile.gettempdir()) / "chirps"  # VM disk, not Drive: global files never touch Drive
TMP.mkdir(exist_ok=True)
base, pattern = CONFIG["sources"]["chirps_base_url"], CONFIG["sources"]["chirps_file_pattern"]
first = CONFIG["years"]["first"]
f0 = TMP / pattern.format(year=first)
rec0 = download(base + pattern.format(year=first), f0)
with xr.open_dataset(f0) as ds:
    REF = describe(ds)
print(json.dumps(REF, indent=2, default=str))

# %% [markdown]
# **Check before continuing:** the printed units should be mm per month, resolution 0.05°, and the global
# attributes should name CHIRPS v3.0. The licence/citation text in the global attributes is recorded in
# `reports/chirps_structure.json` and must be copied into `docs/DATA_SOURCES.md`.

# %% [markdown]
# ## 5. CHIRPS — all years: download, validate, clip, delete

# %%
from tqdm.auto import tqdm

years = range(first, CONFIG["years"]["inference_through"] + 1)
old = path("reports", "chirps_structure.json")
# Keep per-file records from earlier runs: finished years are skipped below and would otherwise be lost.
structure = {"reference": REF, "files": json.loads(old.read_text()).get("files", {}) if old.exists() else {}}
for y in tqdm(years):
    name = pattern.format(year=y)
    out = path("data", "interim", "chirps_ev", name.replace(".nc", ".ev.nc"))
    if out.exists():
        try:
            xr.open_dataset(out).close()
            continue
        except Exception:
            out.unlink()  # corrupted subset: rebuild
    src = TMP / name
    rec = rec0 if (y == first and src.exists()) else download(base + name, src)
    with xr.open_dataset(src) as ds:  # opening fails on a truncated/corrupted NetCDF
        d = describe(ds)
    diffs = {k: (REF[k], d[k]) for k in ("var", "lat", "lon", "units", "lat_res", "lon_res") if REF[k] != d[k]}
    qa = clip(src, out, CONFIG["region_bbox"])
    structure["files"][name] = {"time_first": d["time_first"], "time_last": d["time_last"], "n_times": d["n_times"],
                                "differences_from_reference": diffs, "clip_qa": qa}
    if diffs:
        print(f"WARNING {name} differs from the reference file: {diffs}")
    rec.update(dataset="CHIRPS v3.0 monthly global", clipped_to=out.name)
    append_provenance(PROV, rec)
    src.unlink()
path("reports", "chirps_structure.json").write_text(json.dumps(structure, indent=2, default=str))
shutil.rmtree(TMP, ignore_errors=True)

# %% [markdown]
# ## 6. Validation summary

# %%
import pandas as pd

files = sorted(path("data", "interim", "chirps_ev", "x").parent.glob("*.ev.nc"))
rows = []
for f in files:
    with xr.open_dataset(f) as ds:
        rows.append({"file": f.name, "months": ds.sizes["time"], "first": str(ds.time.values[0])[:7],
                     "last": str(ds.time.values[-1])[:7], "grid": f"{ds.sizes['lat']}x{ds.sizes['lon']}"})
summary = pd.DataFrame(rows)
print(summary.to_string(index=False))
short = summary[(summary.months != 12) & (~summary.file.str.contains(str(CONFIG["years"]["inference_through"])))]
assert short.empty, f"incomplete study years:\n{short}"
print(f"\n{len(files)} clipped files; study years complete. Last available month: {summary['last'].max()}")

# %% [markdown]
# ## Interpretation and limitations
# - Only the regional subset is kept; the global files can be re-downloaded from the URLs in `reports/provenance.json`.
# - The current-year file is partial by design and is used for inference only.
# - CHIRPS and ONI files are the *current* versions; earlier published versions may have differed
#   (see `docs/LIMITATIONS.md`).
