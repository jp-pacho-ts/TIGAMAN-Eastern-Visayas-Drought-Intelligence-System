# %% [markdown]
# # 05 — Feature engineering and exploratory analysis
#
# **Purpose.** Build predictors at data month *t* and targets at *t + 1*, assign chronological partitions,
# and describe the data before any model is trained.
#
# **Forecast timing.** The issue date is the first day of the target month. ONI is the latest value CPC had
# published by then (season centred on *t − 1*). Rainfall and SPI-3 use month *t*; CHIRPS final data for *t*
# is released around the third week of *t + 1*, so this is a **retrospective next-month prediction**, not an
# operational forecast with a full month of lead time (`docs/LIMITATIONS.md`).
#
# **Inputs.** `data/processed/climate_with_spi3.csv` (04), `data/processed/enso_monthly.csv` (03).
# **Outputs.** `data/processed/tigaman_ml_dataset.csv`, `reports/feature_dictionary.md`, `reports/eda/*.csv`,
# `reports/figures/05_*.png`.

# %% SETUP

# %%
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from src.drought import classes
from src.features.build import FEATURES, build
from src.training.splits import assign, check

climate = pd.read_csv(path("data", "processed", "climate_with_spi3.csv"), parse_dates=["date"])
climate["drought_class"] = climate["drought_class"].astype("Int64")
enso = pd.read_csv(path("data", "processed", "enso_monthly.csv"), parse_dates=["date", "available_at"])
ds = build(climate, enso)
ds["split"] = assign(ds.target_date, CONFIG["split_by_target_date"])
ds.loc[~ds.has_target, "split"] = pd.NA
ds["usable"] = ds.features_complete & ds.has_target & ds.split.notna()
ds["inference_row"] = ds.features_complete & ~ds.has_target
split_report = check(ds[ds.usable])
cols = ["province_id", "province", "date", "issue_date", "data_cutoff", "target_date", "oni_month", *FEATURES[:-1],
        "target_class", "target_spi3", "drought_class", "split", "usable", "inference_row"]
ds[cols].to_csv(path("data", "processed", "tigaman_ml_dataset.csv"), index=False)
print(json.dumps(split_report, indent=2))
print("inference rows:", ds[ds.inference_row][["province_id", "date", "target_date"]].to_string(index=False))

# %% [markdown]
# ## Partition sizes and class balance (target class)

# %%
u = ds[ds.usable]
bal = pd.crosstab(u.split, u.target_class.map(classes.LABELS)).reindex(["train", "validation", "test"])
bal["total"] = bal.sum(axis=1)
print(bal)
months_per_split = u.groupby("split").target_date.nunique()
print(months_per_split)

# %% [markdown]
# ## Feature dictionary

# %%
FD = [
    ("rainfall", "mm", "float", "CHIRPS area-weighted provincial rainfall for data month t", "after CHIRPS release (~3rd week of t+1)"),
    ("rainfall_lag1", "mm", "float", "rainfall of t−1", "available"),
    ("rainfall_lag2", "mm", "float", "rainfall of t−2", "available"),
    ("rainfall_3month", "mm", "float", "sum of rainfall t−2..t", "as rainfall"),
    ("oni", "°C", "float", "ONI of the season centred on t−1 (latest published at issue date)", "available_at ≤ issue date"),
    ("oni_lag1", "°C", "float", "ONI of the season centred on t−2", "available"),
    ("spi3", "SPI units", "float", "SPI-3 ending in month t", "as rainfall"),
    ("spi3_lag1", "SPI units", "float", "SPI-3 ending in month t−1", "available"),
    ("month_sin", "—", "float", "sin(2π·target month/12)", "known"),
    ("month_cos", "—", "float", "cos(2π·target month/12)", "known"),
    ("province_id", "—", "category", "ISO 3166-2:PH code, one of " + ", ".join(sorted(ds.province_id.unique())), "known"),
    ("target_class", "class 0–3", "int", "drought class of SPI-3 in month t+1 (contract thresholds)", "target"),
    ("target_spi3", "SPI units", "float", "SPI-3 ending in month t+1", "target"),
]
fd = pd.DataFrame(FD, columns=["name", "unit", "dtype", "definition", "availability"])
path("reports", "feature_dictionary.md").write_text("# Feature dictionary\n\n" + fd.to_markdown(index=False))
fd

# %% [markdown]
# ## Exploratory analysis (correlation is not causation)

# %%
E = path("reports", "eda", "x").parent
FIG = path("reports", "figures", "x").parent
study = climate[climate.date.dt.year <= CONFIG["years"]["last"]]
study.groupby("province").rainfall_mm.describe().round(1).to_csv(E / "rainfall_summary.csv")
study.isna().sum().to_csv(E / "missing_values.csv")
pd.crosstab(study.province, study.drought_severity).to_csv(E / "drought_frequency_by_province.csv")

fig, ax = plt.subplots(figsize=(9, 4))
study.boxplot(column="rainfall_mm", by="province", ax=ax, grid=False, rot=20)
ax.set(title="Monthly rainfall by province, 1981–2025", ylabel="mm/month", xlabel="")
fig.suptitle("")
fig.savefig(FIG / "05_rainfall_by_province.png", dpi=200, bbox_inches="tight")

fig, ax = plt.subplots(figsize=(9, 4))
clim = study.groupby(["province", study.date.dt.month]).rainfall_mm.mean().unstack(0)
clim.plot(ax=ax, marker="o", ms=3)
ax.set(title="Mean monthly rainfall (seasonal cycle)", xlabel="Month", ylabel="mm/month", xticks=range(1, 13))
fig.savefig(FIG / "05_seasonal_cycle.png", dpi=200, bbox_inches="tight")

fig, ax = plt.subplots(figsize=(10, 3))
e = enso[enso.date.dt.year.between(CONFIG["years"]["first"], CONFIG["years"]["last"])]
ax.fill_between(e.date, e.oni, 0, where=e.oni >= 0, color="#C2611F", lw=0)
ax.fill_between(e.date, e.oni, 0, where=e.oni < 0, color="#3D6E9E", lw=0)
ax.axhline(0.5, color="grey", ls="--", lw=0.5); ax.axhline(-0.5, color="grey", ls="--", lw=0.5)
ax.set(title="Oceanic Niño Index (NOAA CPC)", ylabel="°C")
fig.savefig(FIG / "05_oni.png", dpi=200, bbox_inches="tight")

# %%
num = ["rainfall", "rainfall_lag1", "rainfall_3month", "oni", "oni_lag1", "spi3", "spi3_lag1", "target_spi3"]
corr = u[u.split == "train"][num].corr(method="spearman").round(2)
corr.to_csv(E / "spearman_correlation_train.csv")
fig, ax = plt.subplots(figsize=(7, 6))
im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(num)), num, rotation=60, ha="right"); ax.set_yticks(range(len(num)), num)
for i in range(len(num)):
    for j in range(len(num)):
        ax.text(j, i, corr.iloc[i, j], ha="center", va="center", fontsize=7)
fig.colorbar(im, label="Spearman ρ"); ax.set_title("Feature correlations, training rows")
fig.savefig(FIG / "05_correlation.png", dpi=200, bbox_inches="tight")

# ONI–SPI lag relationship (training rows only)
lagcorr = {}
for lag in range(0, 7):
    # climate already carries same-month oni; drop it so the shifted series is the only oni column
    s = climate.drop(columns="oni", errors="ignore").sort_values("date").merge(enso[["date", "oni"]].assign(date=lambda x: x.date + pd.DateOffset(months=lag)), on="date")
    s = s[s.date.dt.year <= 2015]
    lagcorr[lag] = s.groupby("province").apply(lambda g: g.spi3.corr(g.oni, method="spearman")).round(3)
lagcorr = pd.DataFrame(lagcorr)
lagcorr.columns.name = "ONI lead (months)"
lagcorr.to_csv(E / "oni_spi3_lagged_correlation_train.csv")
lagcorr

# %% [markdown]
# **Interpretation.** Fill in after the run from the tables above: the seasonal cycle, which provinces have more
# drought months, the sign and size of ONI–SPI-3 correlation at each lead, and the class imbalance in each
# partition (severe/extreme counts in the test period set how much the per-class metrics can say).
