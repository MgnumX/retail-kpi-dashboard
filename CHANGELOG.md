# Changelog

## v2.0.0 - 2026-12-14

- **Installable Python CLI (`retail-kpi`):** Added `pyproject.toml` and `src/retail_kpi/` (`demo`, `build`, `inspect`) with EN/ES column auto-detection, money/discount parsing, `--map`/`--config` overrides, and data-quality audit.
- **Zero-CDN interactive HTML engine:** Replaced Plotly CDN and Google Fonts with native interactive SVG charts, live month/category/region/payment filters, Light/Dark mode, filtered CSV export, and client-side CSV upload.
- **Analytics:** Added Average Order Value (AOV), Month-over-Month (`MoM %`) growth, Pareto 80/20 SKU concentration, and negative-margin/duplicate auditing.
- **Testing & CI:** Added 22 `pytest` tests + Playwright browser verification (`0` external requests, live filters, dark mode, custom CSV upload) and updated `deploy.yml` to build via `retail-kpi demo`.

## v1.0.0 - 2026-12-14

- Extracted `compute_kpis()` in `generar_dashboard.py` and added 4 pytest pipeline tests.
- Added GitHub Actions `Tests` workflow, `.gitattributes`, and MIT `LICENSE`.
