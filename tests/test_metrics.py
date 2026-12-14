import pandas as pd

from retail_kpi.metrics import (
    compute_breakdown,
    compute_discount_impact,
    compute_monthly,
    compute_pareto,
    compute_summary,
)


def _sample_df():
    return pd.DataFrame({
        "month": ["2026-01", "2026-01", "2026-02", "2026-02"],
        "category": ["Tech", "Home", "Tech", "Home"],
        "product": ["Laptop", "Lamp", "Laptop", "Chair"],
        "region": ["North", "South", "North", "North"],
        "payment_method": ["Card", "Cash", "Card", "Card"],
        "revenue": [800.0, 200.0, 1200.0, 300.0],
        "profit": [200.0, 50.0, 360.0, 90.0],
        "discount": [0.0, 0.10, 0.05, 0.25],
    })


def test_compute_summary_and_mom_positive():
    df = _sample_df()
    s = compute_summary(df, has_profit=True)
    assert s["total_revenue"] == 2500.0
    assert s["total_profit"] == 700.0
    assert s["margin_pct"] == 28.0
    assert s["total_orders"] == 4
    assert s["aov"] == 625.0
    assert s["mom_growth_pct"] == 50.0  # 1000 -> 1500
    assert s["prev_month"] == "2026-01"
    assert s["latest_month"] == "2026-02"


def test_compute_summary_single_month_and_no_profit():
    df = _sample_df().iloc[:2].copy()
    s = compute_summary(df, has_profit=False)
    assert s["total_profit"] is None
    assert s["margin_pct"] is None
    assert s["mom_growth_pct"] is None


def test_compute_monthly_and_breakdown():
    df = _sample_df()
    m = compute_monthly(df)
    assert [x["month"] for x in m] == ["2026-01", "2026-02"]
    assert m[0]["revenue"] == 1000.0
    assert m[1]["revenue"] == 1500.0

    cats = compute_breakdown(df, "category")
    assert cats[0]["label"] == "Tech"
    assert cats[0]["revenue"] == 2000.0


def test_compute_pareto_80_20():
    df = _sample_df()
    p = compute_pareto(df, top_n=5)
    assert p["total_skus"] == 3
    assert p["skus_for_80_pct"] == 1  # Laptop is 2000/2500 = 80.0%
    assert p["items"][0]["product"] == "Laptop"
    assert p["items"][0]["share_pct"] == 80.0


def test_compute_discount_impact():
    df = _sample_df()
    d = compute_discount_impact(df)
    buckets = {row["bucket"]: row for row in d}
    assert buckets["0%"]["orders"] == 1
    assert buckets["1-10%"]["orders"] == 2
    assert buckets[">20%"]["orders"] == 1


def test_empty_dataframe_metrics():
    empty = pd.DataFrame(columns=["month", "category", "product", "region", "payment_method", "revenue", "profit", "discount"])
    assert compute_summary(empty)["total_orders"] == 0
    assert compute_monthly(empty) == []
    assert compute_breakdown(empty, "category") == []
    assert compute_pareto(empty)["total_skus"] == 0
    assert compute_discount_impact(empty) == []


def test_negative_mom_growth():
    df = pd.DataFrame({
        "month": ["2026-01", "2026-02"],
        "revenue": [200.0, 150.0],
        "profit": [50.0, 30.0],
    })
    s = compute_summary(df)
    assert s["mom_growth_pct"] == -25.0
