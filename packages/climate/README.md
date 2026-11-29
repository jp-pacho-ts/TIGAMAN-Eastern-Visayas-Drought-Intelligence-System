# TIGAMAN climate utilities

`tigaman-climate` requires Python 3.12 and uses the Python standard library at runtime. It reads the SPI-3 classes and labels from the repository's `packages/contracts/drought-classes.json`.

To consume it from `services/api`, set up an editable uv path dependency so it can find the shared contract next to the climate project.

```toml
[tool.uv.sources]
tigaman-climate = { path = "../../packages/climate", editable = true }
```

Include `tigaman-climate` in the API's project dependencies and import from `tigaman_climate`.
