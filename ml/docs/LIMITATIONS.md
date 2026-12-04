# Limitations

1. **Retrospective, not operational.** CHIRPS final monthly data for month *t* is released about three weeks
   into *t + 1*. The models use month-*t* rainfall to predict *t + 1*, so in real time the useful lead time is
   about one week. Results describe retrospective next-month prediction skill.
2. **ONI revisions.** The current ONI series (ERSSTv5) is used for all years. Values as first published may
   have differed, and no archive of past ONI versions was used, so historical feature values are not exactly
   what a forecaster would have seen at the time.
3. **Publication date approximation.** ONI availability is set to the first day of (centre month + 2). The real
   CPC release day varies by a few days.
4. **CHIRPS revisions and product.** CHIRPS is a satellite–gauge blend at 0.05°; it is not a station record and
   may differ from PAGASA station data. Later CHIRPS releases may revise past values.
5. **Small islands.** Biliran and parts of Southern Leyte are covered by few grid cells; coastal cells without
   data are excluded and reported as coverage below 1.
6. **Class imbalance.** Severe and extreme drought are rare. With six provinces and 60 test months, per-class
   metrics for those classes rest on few cases and are unstable.
7. **KNN range.** KNN regression cannot predict SPI-3 beyond its training target range and tends to pull
   extremes toward the mean.
8. **Provinces are correlated.** The six provinces share weather; 360 test rows are not 360 independent cases.
9. **Boundaries.** 2020 geoBoundaries ADM2 provinces are used for the whole period. Leyte includes Tacloban City
   and Ormoc City.
10. **No significance testing.** Differences between models, baselines and the ENSO ablation are reported as
    measured, without confidence intervals.
11. **Execution environment.** The pipeline runs on Google Colab because Windows Application Control on the
    development PC blocks numpy's compiled libraries. Results depend on the library versions recorded in
    `requirements-ml.txt` and `reports/environment_01.txt`.
