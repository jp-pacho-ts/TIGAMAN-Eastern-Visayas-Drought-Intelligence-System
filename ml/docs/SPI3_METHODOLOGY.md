# SPI-3 methodology

SPI follows McKee et al. (1993), with the gamma approach described by Guttman (1999) and WMO (2012).

1. **Accumulation.** 3-month rainfall total ending in month *t* (months t−2, t−1, t), per province.
2. **Calibration.** For each province and calendar month, a two-parameter gamma distribution (shape α, scale β,
   location fixed at 0) is fitted by maximum likelihood to the positive totals of **1981–2010**.
   Zero totals are handled as a mixture: H(x) = q + (1 − q)·G(x), with q the share of zeros. An exact zero gets
   the centre-of-mass probability (n₀ + 1) / (2(n + 1)) (Stagge et al., 2015).
3. **Transform.** SPI = Φ⁻¹(H(x)), clipped to ±3.09.
4. **Freeze.** α, β, n and n₀ for every province × month are saved in `models/spi3_parameters.json` and used
   unchanged for 2011 onward and for inference.

## Why 1981–2010

- 30 years, the reference length WMO recommends for SPI.
- It ends before the validation (2016–2020) and test (2021–2025) target periods, so their rainfall never
  shapes the reference distribution. The WMO 1991–2020 normal would overlap validation and is not used.
- CHIRPS starts in 1981, so January and February have 29 calibration values (the first 3-month total ends in
  March 1981).

## Validation (generated in reports/spi3_validation_report.md)

- Mean and standard deviation of SPI-3 in the calibration period per province (expected ≈ 0 and ≈ 1).
- Kolmogorov–Smirnov goodness of fit per province × month (approximate, since the parameters are estimated).
- Cross-check against the `climate-indices` Python package (gamma SPI, same calibration years): correlation,
  mean absolute difference and class agreement.

## References

- McKee, T. B., Doesken, N. J., & Kleist, J. (1993). The relationship of drought frequency and duration to time
  scales. *Proceedings of the 8th Conference on Applied Climatology*, American Meteorological Society, 179–184.
- Guttman, N. B. (1999). Accepting the Standardized Precipitation Index: a calculation algorithm.
  *Journal of the American Water Resources Association* 35(2), 311–322.
- Stagge, J. H., Tallaksen, L. M., Gudmundsson, L., Van Loon, A. F., & Stahl, K. (2015). Candidate distributions
  for climatological drought indices (SPI and SPEI). *International Journal of Climatology* 35, 4027–4040.
- World Meteorological Organization (2012). *Standardized Precipitation Index User Guide* (WMO-No. 1090).
