"""Backwards-compatible wrapper for Retail KPI dashboard generation."""

from pathlib import Path
import pandas as pd

from retail_kpi.builder import build_dashboard_html
from retail_kpi.schema import load_and_normalize


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute core revenue, profit, margin, and order-count KPIs."""
    total_ventas = float(df["Venta_Total"].sum())
    total_beneficio = float(df["Beneficio"].sum())
    margen_promedio = (total_beneficio / total_ventas) * 100 if total_ventas else 0.0
    total_ordenes = int(len(df))
    return {
        "total_ventas": total_ventas,
        "total_beneficio": total_beneficio,
        "margen_promedio": margen_promedio,
        "total_ordenes": total_ordenes,
    }


def crear_dashboard():
    csv_path = Path("ventas.csv")
    if not csv_path.exists():
        print("Error: 'ventas.csv' no encontrado. Ejecuta generar_datos.py primero.")
        return
    clean_df, audit = load_and_normalize(csv_path)
    html_content = build_dashboard_html(clean_df, audit, is_synthetic=True)
    Path("dashboard.html").write_text(html_content, encoding="utf-8")
    print("Dashboard generado exitosamente en 'dashboard.html'.")


if __name__ == "__main__":
    crear_dashboard()
