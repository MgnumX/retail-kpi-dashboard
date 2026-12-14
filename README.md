# Retail KPI Dashboard

Python pipeline that generates 5,000 synthetic retail orders, computes sales and margin KPIs with Pandas, and compiles a standalone interactive Plotly dashboard (`dashboard.html`) with no backend server.

[![Tests](https://github.com/MgnumX/retail-kpi-dashboard/actions/workflows/tests.yml/badge.svg)](https://github.com/MgnumX/retail-kpi-dashboard/actions/workflows/tests.yml)

**Live demo:** [mgnumx.github.io/retail-kpi-dashboard](https://mgnumx.github.io/retail-kpi-dashboard/) · **Case study:** [mgnumx.github.io/work/retail-kpi-dashboard](https://mgnumx.github.io/work/retail-kpi-dashboard/)

![Retail KPI Dashboard preview showing synthetic sales KPIs and monthly trend charts](preview.png)

## Status & data notice

Public portfolio demo deployed via GitHub Actions on GitHub Pages. All numbers in `ventas.csv` and the live dashboard are **synthetic** (generated with fixed seeds in `generar_datos.py`) and do not represent real client results.

## Run locally & test

Requires Python 3.11+:

```bash
pip install -r requirements.txt
python generar_datos.py
python generar_dashboard.py
```

Open `dashboard.html` in any browser. To run the pipeline tests:

```bash
pip install pytest
pytest -v
```

## License

MIT — see [LICENSE](LICENSE).
