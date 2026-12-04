# Feature dictionary

| name            | unit      | dtype    | definition                                                                | availability                            |
|:----------------|:----------|:---------|:--------------------------------------------------------------------------|:----------------------------------------|
| rainfall        | mm        | float    | CHIRPS area-weighted provincial rainfall for data month t                 | after CHIRPS release (~3rd week of t+1) |
| rainfall_lag1   | mm        | float    | rainfall of t−1                                                           | available                               |
| rainfall_lag2   | mm        | float    | rainfall of t−2                                                           | available                               |
| rainfall_3month | mm        | float    | sum of rainfall t−2..t                                                    | as rainfall                             |
| oni             | °C        | float    | ONI of the season centred on t−1 (latest published at issue date)         | available_at ≤ issue date               |
| oni_lag1        | °C        | float    | ONI of the season centred on t−2                                          | available                               |
| spi3            | SPI units | float    | SPI-3 ending in month t                                                   | as rainfall                             |
| spi3_lag1       | SPI units | float    | SPI-3 ending in month t−1                                                 | available                               |
| month_sin       | —         | float    | sin(2π·target month/12)                                                   | known                                   |
| month_cos       | —         | float    | cos(2π·target month/12)                                                   | known                                   |
| province_id     | —         | category | ISO 3166-2:PH code, one of PH-BIL, PH-EAS, PH-LEY, PH-NSA, PH-SLE, PH-WSA | known                                   |
| target_class    | class 0–3 | int      | drought class of SPI-3 in month t+1 (contract thresholds)                 | target                                  |
| target_spi3     | SPI units | float    | SPI-3 ending in month t+1                                                 | target                                  |