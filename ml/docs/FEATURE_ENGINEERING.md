# Feature engineering

Row = province × data month *t*. Target = month *t + 1*. Issue date = first day of *t + 1*.

| feature | definition | available at the issue date? |
|---|---|---|
| rainfall | rainfall of *t* (mm) | no: CHIRPS final for *t* appears ~3 weeks into *t + 1* (see below) |
| rainfall_lag1, rainfall_lag2 | rainfall of *t − 1*, *t − 2* | yes |
| rainfall_3month | total of *t − 2 … t* | same as rainfall |
| oni | ONI of the season centred on *t − 1* (latest with `available_at` ≤ issue date) | yes |
| oni_lag1 | ONI centred on *t − 2* | yes |
| spi3, spi3_lag1 | SPI-3 ending in *t* and *t − 1* | same as rainfall |
| month_sin, month_cos | sin/cos(2π · target month / 12) | yes |
| province_id | ISO 3166-2:PH code, one-hot encoded inside the model pipeline | yes |
| **target_class** | drought class of SPI-3 in *t + 1* | — |
| **target_spi3** | SPI-3 ending in *t + 1* | — |

- Lags and targets are computed per province on the complete calendar, sorted by date. A gap stops the build.
- ONI is selected with an as-of join on `available_at`, so a value CPC had not published by the issue date is
  never used. A unit test checks this.
- Rows whose features are complete but whose target month is not yet observed are kept as `inference_row`.

## Retrospective vs operational

Month-*t* rainfall is not released until about three weeks into *t + 1*, so the experiment is a
**retrospective next-month prediction**. Operationally the lead time to the end of the target month is about
one week, not one month. The model metadata and `LIMITATIONS.md` both state this.
