# %% [markdown]
# # 04 — SPI-3 computation and drought classes
#
# **Purpose.** Compute SPI-3 (McKee et al., 1993) per province and classify drought severity.
#
# **Method.**
# 1. 3-month rainfall totals per province (ending in the labelled month); any missing month → missing total.
# 2. For each province × calendar month, fit a two-parameter gamma distribution (MLE, location 0) to the positive
#    totals in the **1981–2010 calibration period** (30 years, before the validation and test periods, so no
#    future information enters the reference distribution). Zero totals are handled as a mixture with
#    probability q = zeros/n; a zero itself is placed at the centre-of-mass probability (Stagge et al., 2015).
# 3. Cumulative probability → standard normal quantile; clipped to ±3.09.
# 4. Parameters are frozen in `models/spi3_parameters.json` and reused for every later month and for inference.
#
# **Inputs.** `data/processed/merged_climate_dataset.csv` (03).
# **Outputs.** `data/processed/climate_with_spi3.csv`, `models/spi3_parameters.json`,
# `reports/spi3_validation_report.md`, `reports/figures/04_*.png`.

# %% SETUP

# %%
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from src.drought import classes, spi

S = CONFIG["spi"]
df = pd.read_csv(path("data", "processed", "merged_climate_dataset.csv"), parse_dates=["date"])
df["rainfall_3month"] = spi.accumulate(df, S["scale_months"])
params = spi.fit(df, "rainfall_3month", S["calibration_start_year"], S["calibration_end_year"])
df["spi3"] = spi.transform(df.rainfall_3month.to_numpy(), df.date.dt.month, df.province_id, params, S["clip"])
df["drought_class"] = classes.classify(df.spi3)
df["drought_severity"] = classes.label(df.drought_class)
df.to_csv(path("data", "processed", "climate_with_spi3.csv"), index=False)

spi_doc = {
    "index": "SPI-3", "scale_months": S["scale_months"], "distribution": "gamma (MLE, loc=0) with zero mixture",
    "calibration_period": [S["calibration_start_year"], S["calibration_end_year"]],
    "zero_handling": "Stagge et al. (2015) centre of mass (n0+1)/(2(n+1))", "clip": S["clip"],
    "fitted_at_commit": CODE_COMMIT, "parameters": params,
}
path("models", "spi3_parameters.json").write_text(json.dumps(spi_doc, indent=2))
print(df[["province_id", "date", "rainfall_3month", "spi3", "drought_severity"]].dropna().tail(6))

# %% [markdown]
# ## Validation
# - In the calibration period SPI should be close to N(0, 1) for each province.
# - Goodness of fit: Kolmogorov–Smirnov per province × month (p-values are approximate because parameters are
#   estimated from the same data; a low share of p < 0.05 indicates the gamma fit is adequate).
# - Independent cross-check against the `climate-indices` package (https://github.com/monocongo/climate_indices) when it installs.

# %%
cal = df[df.date.dt.year.between(S["calibration_start_year"], S["calibration_end_year"])]
calib = cal.groupby("province")["spi3"].agg(["count", "mean", "std", "min", "max"]).round(3)
ks = pd.DataFrame([{"province_id": p, "month": int(m), **v} for p, ms in params.items() for m, v in ms.items()])
ks_fail = float((ks.ks_pvalue < 0.05).mean())
shapiro = {p: float(stats.shapiro(g.dropna()).pvalue) for p, g in cal.groupby("province")["spi3"]}
print(calib, f"\nshare of province-months with KS p<0.05: {ks_fail:.3f}")

# %%
cross = "not run"
try:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "climate-indices"], check=True)
    from climate_indices import compute, indices
    diffs = []
    for pid, g in df.groupby("province_id"):
        g = g.sort_values("date")
        ref = indices.spi(g.rainfall_mm.to_numpy(), S["scale_months"], indices.Distribution.gamma,
                          int(g.date.dt.year.min()), S["calibration_start_year"], S["calibration_end_year"],
                          compute.Periodicity.monthly)
        ok = np.isfinite(ref) & np.isfinite(g.spi3.to_numpy())
        diffs.append({"province_id": pid, "n": int(ok.sum()),
                      "pearson_r": float(np.corrcoef(ref[ok], g.spi3.to_numpy()[ok])[0, 1]),
                      "mean_abs_diff": float(np.abs(ref[ok] - g.spi3.to_numpy()[ok]).mean()),
                      "class_agreement": float((classes.classify(ref[ok]).to_numpy() == g.drought_class.to_numpy()[ok]).mean())})
    cross = pd.DataFrame(diffs).round(4).to_markdown(index=False)
except Exception as e:  # recorded, not hidden
    cross = f"cross-check could not run: {type(e).__name__}: {e}"
print(cross)

# %%
fig, axes = plt.subplots(3, 2, figsize=(12, 9), sharex=True, sharey=True)
for ax, (name, g) in zip(axes.flat, df.groupby("province")):
    ax.fill_between(g.date, g.spi3, 0, where=g.spi3 < 0, color="#C2611F", lw=0)
    ax.fill_between(g.date, g.spi3, 0, where=g.spi3 >= 0, color="#6E8F5E", lw=0)
    for t in (-1, -1.5, -2):
        ax.axhline(t, color="grey", lw=0.5, ls="--")
    ax.set_title(name, fontsize=10)
fig.supylabel("SPI-3")
fig.suptitle(f"SPI-3 by province (gamma, calibration {S['calibration_start_year']}–{S['calibration_end_year']})")
fig.tight_layout()
fig.savefig(path("reports", "figures", "04_spi3_timeseries.png"), dpi=200)

# %%
dist = pd.crosstab(df.province, df.drought_severity).reindex(columns=[*classes.LABELS.values(), classes.MISSING_LABEL], fill_value=0)
rep = f"""# SPI-3 validation report

Generated by `04_SPI3_Computation.ipynb` at code commit `{CODE_COMMIT}`.

- Calibration period: {S['calibration_start_year']}–{S['calibration_end_year']} (fixed; validation/test years excluded)
- Distribution: two-parameter gamma (MLE, location 0) per province × calendar month, zero-rain mixture
- January and February have one fewer calibration value (the first 3-month total ends in March {S['calibration_start_year']}).
- Province-months where KS p < 0.05: {ks_fail:.1%} of {len(ks)}

## SPI-3 in the calibration period (expected ≈ mean 0, sd 1)

{calib.to_markdown()}

Shapiro–Wilk p-values (calibration SPI-3): {json.dumps({k: round(v, 4) for k, v in shapiro.items()})}

## Cross-check against climate-indices

{cross}

## Drought class counts, all months

{dist.to_markdown()}

Missing SPI-3 values stay "No data" and are never counted as "No drought".
"""
path("reports", "spi3_validation_report.md").write_text(rep)
print(rep)
