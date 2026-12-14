# retail-kpi (`retail-kpi-dashboard`)

Zero-server Python CLI and offline HTML BI engine for any retail CSV. Auto-maps English and Spanish columns, audits data quality, computes MoM growth and Pareto 80/20 concentration, and compiles a standalone interactive HTML dashboard with zero external CDNs.

[![Tests](https://github.com/MgnumX/retail-kpi-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/MgnumX/retail-kpi-dashboard/actions/workflows/tests.yml)

**Live demo (upload your own CSV privately in-browser):** [mgnumx.github.io/retail-kpi-dashboard](https://mgnumx.github.io/retail-kpi-dashboard/) · **Case study:** [mgnumx.github.io/work/retail-kpi-dashboard](https://mgnumx.github.io/work/retail-kpi-dashboard/)

![Retail KPI Dashboard light theme showing monthly trend, Pareto 80/20 chart, and live filters](assets/preview-light.png)

## Why `retail-kpi`

Spreadsheets hide broken rows and require manual formulas whenever someone sends a new export. `retail-kpi` turns any messy sales CSV into a self-contained HTML report with live client-side filtering, or lets you drop a local CSV straight into the live GitHub Pages demo without uploading data to a server.

## Key capabilities

- **EN/ES schema auto-mapper:** Detects `date`/`fecha`, `revenue`/`venta_total`, `cost`/`costo_total`, `profit`/`beneficio`, `category`, `product`, `region`, `discount`, and `payment_method`, with `--map` and `--config` overrides.
- **Zero-CDN interactive HTML:** Native SVG charts with hover tooltips, live month/category/region/payment filters, Light/Dark mode, filtered CSV export, and Print/PDF layout.
- **Retail analytics beyond totals:** Gross margin, Average Order Value (AOV), latest Month-over-Month (`MoM %`) growth, Pareto 80/20 SKU concentration, and data-quality audit (dropped rows, duplicates, negative-margin orders).
- **Private in-browser CSV upload:** Load any local CSV directly inside `dashboard.html` with zero network calls.

![Retail KPI Dashboard dark theme](assets/preview-dark.png)

## Install & CLI usage

Requires Python 3.10+:

```bash
pip install .
```

Compile a dashboard from any CSV:

```bash
retail-kpi build sales.csv --out dashboard.html --title "Q4 Store KPIs" --currency "$"
```

Audit CSV quality and print KPIs in the terminal:

```bash
retail-kpi inspect sales.csv
retail-kpi inspect sales.csv --map "date=fecha_op,revenue=total_neto" --json
```

Generate the 5,000-order synthetic demo:

```bash
retail-kpi demo --out dashboard.html
```

## Run tests

```bash
pip install -e . pytest playwright
python -m playwright install chromium
python -m pytest -v
python tests/verify_browser.py
```

## Status & limits

Active `v2.0.0` deployed via GitHub Actions. The live GitHub Pages demo runs on **5,000 synthetic orders** and is labeled `SYNTHETIC DEMO` in the UI; it does not represent real retailer results. Client-side CSV upload runs in browser memory only and does not persist across page reloads.

## License

MIT — see [LICENSE](LICENSE).
