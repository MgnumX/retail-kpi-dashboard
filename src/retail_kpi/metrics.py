"""Pure KPI, MoM growth, Pareto 80/20, and discount-margin analytics."""

from __future__ import annotations

from typing import Any

import pandas as pd


def compute_summary(df: pd.DataFrame, has_profit: bool = True) -> dict[str, Any]:
    """Compute core revenue, profit, margin, order count, AOV, and MoM growth."""
    if df.empty:
        return {
            "total_revenue": 0.0,
            "total_profit": 0.0 if has_profit else None,
            "margin_pct": 0.0 if has_profit else None,
            "total_orders": 0,
            "aov": 0.0,
            "mom_growth_pct": None,
            "latest_month": None,
            "prev_month": None,
            "has_profit": has_profit,
        }

    total_revenue = float(df["revenue"].sum())
    total_orders = int(len(df))
    aov = total_revenue / total_orders if total_orders else 0.0

    if has_profit:
        total_profit = float(df["profit"].sum())
        margin_pct = (total_profit / total_revenue) * 100.0 if total_revenue else 0.0
    else:
        total_profit = None
        margin_pct = None

    monthly = df.groupby("month", sort=True)["revenue"].sum()
    mom_growth_pct = None
    latest_month = str(monthly.index[-1]) if len(monthly) >= 1 else None
    prev_month = str(monthly.index[-2]) if len(monthly) >= 2 else None
    if len(monthly) >= 2:
        prev_val = float(monthly.iloc[-2])
        curr_val = float(monthly.iloc[-1])
        if prev_val > 0:
            mom_growth_pct = ((curr_val - prev_val) / prev_val) * 100.0

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2) if total_profit is not None else None,
        "margin_pct": round(margin_pct, 2) if margin_pct is not None else None,
        "total_orders": total_orders,
        "aov": round(aov, 2),
        "mom_growth_pct": round(mom_growth_pct, 2) if mom_growth_pct is not None else None,
        "latest_month": latest_month,
        "prev_month": prev_month,
        "has_profit": has_profit,
    }


def compute_monthly(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df.empty:
        return []
    grouped = (
        df.groupby("month", sort=True)
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("revenue", "count"))
        .reset_index()
    )
    return [
        {
            "month": str(r["month"]),
            "revenue": round(float(r["revenue"]), 2),
            "profit": round(float(r["profit"]), 2),
            "orders": int(r["orders"]),
        }
        for _, r in grouped.iterrows()
    ]


def compute_breakdown(df: pd.DataFrame, col: str) -> list[dict[str, Any]]:
    if df.empty or col not in df.columns:
        return []
    grouped = (
        df.groupby(col, sort=False)
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("revenue", "count"))
        .reset_index()
        .sort_values("revenue", ascending=False)
    )
    rows = []
    for _, r in grouped.iterrows():
        rev = float(r["revenue"])
        prof = float(r["profit"])
        rows.append({
            "label": str(r[col]),
            "revenue": round(rev, 2),
            "profit": round(prof, 2),
            "margin_pct": round((prof / rev) * 100.0, 2) if rev else 0.0,
            "orders": int(r["orders"]),
        })
    return rows


def compute_pareto(df: pd.DataFrame, top_n: int = 10) -> dict[str, Any]:
    """Compute Pareto 80/20 product concentration."""
    if df.empty:
        return {"items": [], "skus_for_80_pct": 0, "total_skus": 0, "top_20_pct_share": 0.0}

    grouped = (
        df.groupby("product", sort=False)
        .agg(revenue=("revenue", "sum"), profit=("profit", "sum"))
        .reset_index()
        .sort_values("revenue", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = float(grouped["revenue"].sum())
    total_skus = int(len(grouped))
    if total_rev <= 0:
        return {"items": [], "skus_for_80_pct": 0, "total_skus": total_skus, "top_20_pct_share": 0.0}

    grouped["share_pct"] = (grouped["revenue"] / total_rev) * 100.0
    grouped["cum_pct"] = grouped["share_pct"].cumsum()

    skus_80 = int((grouped["cum_pct"] < 80.0).sum()) + 1
    skus_80 = min(skus_80, total_skus)

    top_20_count = max(1, round(total_skus * 0.2))
    top_20_pct_share = float(grouped.head(top_20_count)["share_pct"].sum())

    items = []
    for _, r in grouped.head(top_n).iterrows():
        rev = float(r["revenue"])
        prof = float(r["profit"])
        items.append({
            "product": str(r["product"]),
            "revenue": round(rev, 2),
            "share_pct": round(float(r["share_pct"]), 2),
            "cum_pct": round(min(100.0, float(r["cum_pct"])), 2),
            "margin_pct": round((prof / rev) * 100.0, 2) if rev else 0.0,
        })

    return {
        "items": items,
        "skus_for_80_pct": skus_80,
        "total_skus": total_skus,
        "top_20_pct_share": round(top_20_pct_share, 2),
    }


def compute_discount_impact(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df.empty:
        return []
    bins = [-0.001, 0.0, 0.10, 0.20, 1.0]
    labels = ["0%", "1-10%", "11-20%", ">20%"]
    work = df.copy()
    work["bucket"] = pd.cut(work["discount"], bins=bins, labels=labels)
    grouped = (
        work.groupby("bucket", observed=False)
        .agg(orders=("revenue", "count"), revenue=("revenue", "sum"), profit=("profit", "sum"))
        .reset_index()
    )
    out = []
    for _, r in grouped.iterrows():
        rev = float(r["revenue"])
        prof = float(r["profit"])
        out.append({
            "bucket": str(r["bucket"]),
            "orders": int(r["orders"]),
            "revenue": round(rev, 2),
            "avg_margin_pct": round((prof / rev) * 100.0, 2) if rev else 0.0,
        })
    return out
