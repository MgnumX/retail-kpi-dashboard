import pandas as pd

from generar_dashboard import compute_kpis, crear_dashboard
from generar_datos import generar_datos_ventas


def test_generar_datos_schema_and_profit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    generar_datos_ventas(n_rows=100)
    csv_path = tmp_path / "ventas.csv"
    assert csv_path.exists()

    df = pd.read_csv(csv_path)
    assert len(df) == 100
    expected_cols = {
        "Fecha", "Categoria", "Producto", "Region", "Metodo_Pago",
        "Cantidad", "Precio_Unitario", "Costo_Unitario", "Descuento",
        "Venta_Total", "Costo_Total", "Beneficio",
    }
    assert expected_cols.issubset(df.columns)
    assert not df.isna().any().any()
    diff = (df["Beneficio"] - (df["Venta_Total"] - df["Costo_Total"])).abs()
    assert (diff <= 0.02).all()


def test_compute_kpis_exact():
    df = pd.DataFrame({
        "Venta_Total": [100.0, 200.0],
        "Beneficio": [25.0, 50.0],
    })
    kpis = compute_kpis(df)
    assert kpis["total_ventas"] == 300.0
    assert kpis["total_beneficio"] == 75.0
    assert kpis["margen_promedio"] == 25.0
    assert kpis["total_ordenes"] == 2


def test_compute_kpis_zero_sales():
    df = pd.DataFrame({"Venta_Total": [0.0], "Beneficio": [0.0]})
    kpis = compute_kpis(df)
    assert kpis["margen_promedio"] == 0.0
    assert kpis["total_ordenes"] == 1


def test_crear_dashboard_generates_html(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    generar_datos_ventas(n_rows=50)
    crear_dashboard()
    html_path = tmp_path / "dashboard.html"
    assert html_path.exists()
    content = html_path.read_text(encoding="utf-8")
    assert "Retail KPI Dashboard" in content
    assert "50" in content
