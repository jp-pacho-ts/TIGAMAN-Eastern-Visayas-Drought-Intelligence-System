# Model evaluation

Results are **not** written here by hand. Notebook 08 computes them on the test target months (2021–2025) and
writes `reports/evaluation_report.md` and `evaluation/model_evaluation.json`. Copy figures and tables from those
files into the thesis.

## Metrics

- **Decision Tree:** accuracy; macro and weighted precision, recall and F1; per-class precision, recall, F1 and
  support; confusion matrix; drought recall (share of observed drought months, class ≥ 1, predicted as
  drought). Macro-F1 is the primary metric because the classes are imbalanced.
- **KNN regression:** MAE, MSE, RMSE, R²; actual-vs-predicted plot; residual distribution and time series;
  per-province summaries; errors on severe and extreme target months.
- **KNN-derived classes:** accuracy, macro-F1, per-class recall and confusion matrix, which gives a like-for-like
  class comparison with the Decision Tree. Accuracy and RMSE measure different things and are not compared.

## Baselines

- **Persistence:** next month = this month (class and SPI-3). This baseline is strong because consecutive SPI-3
  windows share two of their three months.
- **Climatology:** SPI-3 = 0 and class = No drought.

A model is described as better than a baseline only where the test numbers show it. No significance test is run,
so small differences on 360 test rows should be reported as such.

## ENSO ablation

The with-ENSO and without-ENSO models are compared on Decision Tree macro-F1 and drought recall, and on KNN
RMSE and MAE. Whether ENSO helps is an outcome of the run, not an assumption.

## Model agreement

The rate at which the Decision Tree class equals the KNN-derived class is reported as a description only. It is
not a confidence score.
