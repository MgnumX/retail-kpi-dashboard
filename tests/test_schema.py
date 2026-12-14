import pandas as pd
import pytest

from retail_kpi.schema import detect_columns, load_and_normalize, parse_discount_series, parse_money_series


def test_parse_money_series_mixed_formats():
    s = pd.Series(["$1,250.50", "S/ 45.00", "1.250,50 €", "(100.00)", "bad", ""])
    res = parse_money_series(s)
    assert res.iloc[0] == 1250.50
    assert res.iloc[1] == 45.00
    assert res.iloc[2] == 1250.50
    assert res.iloc[3] == -100.00
    assert pd.isna(res.iloc[4])
    assert pd.isna(res.iloc[5])


def test_parse_discount_series_percentages():
    s = pd.Series(["15%", "0.10", "20", None])
    res = parse_discount_series(s)
    assert list(res) == [0.15, 0.10, 0.20, 0.0]


def test_detect_columns_spanish_and_english():
    cols_es = ["Fecha Venta", "Venta Total", "Costo Total", "Categoría", "Producto", "Región"]
    m_es = detect_columns(cols_es)
    assert m_es["date"] == "Fecha Venta"
    assert m_es["revenue"] == "Venta Total"
    assert m_es["cost"] == "Costo Total"
    assert m_es["category"] == "Categoría"

    cols_en = ["order_date", "sales", "cogs", "region"]
    m_en = detect_columns(cols_en)
    assert m_en["date"] == "order_date"
    assert m_en["revenue"] == "sales"
    assert m_en["cost"] == "cogs"


def test_custom_mapping_override():
    df = pd.DataFrame({
        "dia_op": ["2026-01-10", "2026-01-11"],
        "facturado": ["$100.00", "$200.00"],
    })
    clean, audit = load_and_normalize(df, mapping={"date": "dia_op", "revenue": "facturado"})
    assert len(clean) == 2
    assert clean["revenue"].sum() == 300.0
    assert audit["has_profit"] is False
    assert audit["detected_mapping"]["date"] == "dia_op"


def test_missing_cost_graceful_fallback():
    df = pd.DataFrame({"date": ["2026-01-01"], "revenue": [500.0]})
    clean, audit = load_and_normalize(df)
    assert audit["has_profit"] is False
    assert clean["profit"].iloc[0] == 0.0
    assert clean["category"].iloc[0] == "General"


def test_dirty_rows_and_duplicate_audit():
    df = pd.DataFrame({
        "date": ["2026-01-01", "2026-01-01", "not-a-date", "2026-01-02"],
        "revenue": ["100.00", "100.00", "50.00", "invalid"],
        "cost": ["120.00", "120.00", "10.00", "10.00"],
    })
    clean, audit = load_and_normalize(df)
    assert audit["raw_rows"] == 4
    assert audit["valid_rows"] == 2
    assert audit["dropped_invalid_dates"] == 1
    assert audit["dropped_invalid_revenue"] == 1
    assert audit["duplicate_rows"] == 1
    assert audit["negative_margin_rows"] == 2


def test_missing_required_column_raises():
    df = pd.DataFrame({"product": ["A"], "qty": [2]})
    with pytest.raises(ValueError, match="Missing required column"):
        load_and_normalize(df)
