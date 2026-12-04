# Drought probability outlook

The outlook gives the probability of each drought class next month. It sits next to the
Decision Tree and the KNN regressor. It is a calculation, not a third trained model, and it does
not combine with them.

## Method

SPI-3 for target month m+1 uses the rainfall of months m-1, m and m+1. Two of the three are
measured when the outlook is issued. Only next month's rainfall R is unknown:

    SPI-3 = Φ⁻¹( H(K + R) ),  K = rain(m-1) + rain(m)

- `H` is the frozen SPI-3 distribution of the target month, from the bundle's
  `spi3_parameters.json`: gamma with a zero-rain mixture, 1981–2010.
- `R` follows the 1981–2010 rainfall of that province and calendar month: the zero-rain share
  plus a gamma fit (loc = 0).
- Each class boundary (−1, −1.5, −2) maps to a rainfall threshold. The class probabilities are
  therefore exact under that climatology. The SPI-3 range shows the 10th, 50th and 90th
  percentiles of R.

The outlook does not use a rainfall forecast or ENSO. It answers this question: given the rain so
far, how likely is drought if next month's rain is typical for the season?

Code: `services/api/app/predictions/outlook.py`. Endpoint: `GET /api/v1/predictions/outlook`.
Tests: `services/api/tests/test_outlook.py`. They check the exact probabilities against a
400,000-sample simulation.

## Evaluation

Run with `python -m app.evaluate_outlook --first YYYY-MM --last YYYY-MM --cutoff C` from
`services/api`.

- The drought event is SPI-3 ≤ −1 in the target month.
- The Brier skill score is measured against the climatological rate of 0.1587.
- Each model's class is scored as a probability of 0 or 1.

**Choosing the warning cutoff on 2011–2020 (88 drought months, 720 forecasts):**

| Cutoff | Recall | Precision |
|---|---|---|
| 0.1 | 0.920 | 0.509 |
| 0.2 | 0.784 | 0.556 |
| 0.3 | 0.682 | 0.667 |
| 0.4 | 0.500 | 0.786 |
| 0.5 | 0.284 | 0.893 |

0.3 gives the highest F1 and was fixed before looking at the test years.

**Test, 2021–2025 (14 drought months, 360 forecasts), cutoff 0.3:**

| Method | Brier | Skill vs climatology | Drought recall | Precision |
|---|---|---|---|---|
| Probability outlook | 0.0216 | 0.583 | 0.857 | 0.667 |
| KNN (derived class) | 0.0278 | 0.463 | 0.857 | 0.600 |
| Decision Tree | 0.0361 | 0.302 | 0.786 | 0.524 |
| Persistence | 0.0444 | 0.141 | 0.429 | 0.429 |

On the test years, the outlook catches as many drought months as KNN, with fewer false alarms.
Its probabilities score best. The test has only 14 drought months, so the advantage is
indicative, not conclusive.

**ENSO-conditioned variant (rejected).** This variant fits next month's rainfall only on
1981–2010 years in the same ENSO phase. It improved the 2011–2020 skill only slightly (0.443 to
0.449). On 2021–2025 it did worse: skill fell from 0.583 to 0.550 and precision from 0.667 to
0.419. It is kept in `evaluate_outlook.py` as evidence and is not served.

## Reading it next to the models

The models use ENSO, and the outlook does not. In a strong El Niño, they can disagree. In
November 2026 (ONI 2.46), both models predicted drought in every province. The outlook gave
3–33%, because November is normally wet. Show both and say why they differ. Neither is an
official forecast.
