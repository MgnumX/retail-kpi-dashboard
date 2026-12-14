"""Schema detection, money parsing, and data-quality auditing for retail CSVs."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ALIASES: dict[str, tuple[str, ...]] = {
    "date": ("date", "fecha", "order_date", "fecha_venta", "created_at", "timestamp", "dia"),
    "revenue": (
        "revenue", "venta_total", "total", "sales", "amount", "monto",
        "importe", "ventas", "net_sales", "gross_sales",
    ),
    "cost": ("cost", "costo_total", "costo", "cogs", "cost_total", "gasto"),
    "profit": ("profit", "beneficio", "ganancia", "utilidad", "net_profit", "margen"),
    "category": ("category", "categoria", "cat", "department", "departamento", "linea"),
    "product": ("product", "producto", "item", "sku", "articulo", "product_name"),
    "region": ("region", "country", "pais", "zona", "city", "ciudad", "store", "tienda"),
    "discount": ("discount", "descuento", "dto", "discount_pct", "promo"),
    "payment_method": ("payment_method", "metodo_pago", "payment", "pago", "forma_pago"),
}


def _norm(name: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(name).strip().lower())
    ascii_str = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[\s\-]+", "_", ascii_str)


def parse_money_series(series: pd.Series) -> pd.Series:
    """Parse mixed currency strings ('$1,250.50', '1.250,50 €', '(45.00)') to float."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")

    def _parse_one(val: Any) -> float:
        if val is None or (isinstance(val, float) and np.isnan(val)):
            return float("nan")
        s = str(val).strip()
        if not s:
            return float("nan")
        negative = s.startswith("(") and s.endswith(")")
        s = re.sub(r"[^\d.,\-]", "", s)
        if not s or s in {"-", ".", ","}:
            return float("nan")
        if "," in s and "." in s:
            if s.index(",") < s.index("."):
                s = s.replace(",", "")
            else:
                s = s.replace(".", "").replace(",", ".")
        elif "," in s:
            parts = s.split(",")
            if len(parts) == 2 and len(parts[1]) == 3:
                s = s.replace(",", "")
            else:
                s = s.replace(",", ".")
        elif "." in s:
            parts = s.split(".")
            if len(parts) == 2 and len(parts[1]) == 3:
                try:
                    if abs(float(parts[0])) < 1000:
                        s = s.replace(".", "")
                except ValueError:
                    pass
        try:
            num = float(s)
            return -abs(num) if negative else num
        except ValueError:
            return float("nan")

    return series.map(_parse_one)


def parse_discount_series(series: pd.Series) -> pd.Series:
    """Normalize discount values (0.15 or '15%') to a fraction in [0, 1]."""
    if pd.api.types.is_numeric_dtype(series):
        vals = pd.to_numeric(series, errors="coerce").fillna(0.0)
    else:
        cleaned = series.astype(str).str.replace("%", "", regex=False).str.replace(",", ".", regex=False).str.strip()
        vals = pd.to_numeric(cleaned, errors="coerce").fillna(0.0)
    return np.where(vals > 1.0, vals / 100.0, vals).clip(0.0, 1.0)


def detect_columns(columns: list[str], mapping: dict[str, str] | None = None) -> dict[str, str]:
    """Resolve canonical column names from actual CSV headers plus optional overrides."""
    norm_to_orig = {_norm(c): c for c in columns}
    resolved: dict[str, str] = {}

    if mapping:
        for canonical, custom_col in mapping.items():
            if canonical not in ALIASES:
                raise ValueError(f"Unknown canonical field '{canonical}'. Valid fields: {', '.join(ALIASES)}")
            if custom_col in columns:
                resolved[canonical] = custom_col
            elif _norm(custom_col) in norm_to_orig:
                resolved[canonical] = norm_to_orig[_norm(custom_col)]
            else:
                raise ValueError(f"Mapped column '{custom_col}' not found in CSV headers: {columns}")

    for canonical, aliases in ALIASES.items():
        if canonical in resolved:
            continue
        for alias in aliases:
            if alias in norm_to_orig:
                resolved[canonical] = norm_to_orig[alias]
                break

    return resolved


def load_and_normalize(
    source: str | Path | pd.DataFrame,
    mapping: dict[str, str] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load a CSV or DataFrame, normalize columns/types, and return (clean_df, audit)."""
    if isinstance(source, pd.DataFrame):
        raw_df = source.copy()
    else:
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"CSV file not found: {path}")
        raw_df = pd.read_csv(path)

    raw_rows = int(len(raw_df))
    duplicate_rows = int(raw_df.duplicated().sum()) if raw_rows > 0 else 0
    cols = [str(c) for c in raw_df.columns]
    resolved = detect_columns(cols, mapping=mapping)

    missing = [req for req in ("date", "revenue") if req not in resolved]
    if missing:
        raise ValueError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Found headers: {', '.join(cols)}"
        )

    dates = pd.to_datetime(raw_df[resolved["date"]], errors="coerce")
    revenue = parse_money_series(raw_df[resolved["revenue"]])

    dropped_invalid_dates = int(dates.isna().sum())
    dropped_invalid_revenue = int((~dates.isna() & revenue.isna()).sum())

    has_profit = "profit" in resolved or "cost" in resolved
    if "profit" in resolved:
        profit = parse_money_series(raw_df[resolved["profit"]]).fillna(0.0)
    elif "cost" in resolved:
        cost = parse_money_series(raw_df[resolved["cost"]]).fillna(0.0)
        profit = revenue - cost
    else:
        profit = pd.Series(0.0, index=raw_df.index)

    def _cat_series(key: str, default: str) -> pd.Series:
        if key in resolved:
            return raw_df[resolved[key]].fillna(default).astype(str).str.strip().replace("", default)
        return pd.Series(default, index=raw_df.index)

    discount = (
        parse_discount_series(raw_df[resolved["discount"]])
        if "discount" in resolved
        else pd.Series(0.0, index=raw_df.index)
    )

    out = pd.DataFrame({
        "date": dates,
        "month": dates.dt.to_period("M").astype(str),
        "revenue": revenue,
        "profit": profit,
        "category": _cat_series("category", "General"),
        "product": _cat_series("product", "Unspecified"),
        "region": _cat_series("region", "All Regions"),
        "payment_method": _cat_series("payment_method", "Other"),
        "discount": discount,
    })

    valid_mask = out["date"].notna() & out["revenue"].notna()
    clean_df = out.loc[valid_mask].sort_values("date").reset_index(drop=True)

    negative_margin_rows = int((clean_df["profit"] < 0).sum()) if has_profit and len(clean_df) else 0
    date_min = clean_df["date"].min().strftime("%Y-%m-%d") if len(clean_df) else None
    date_max = clean_df["date"].max().strftime("%Y-%m-%d") if len(clean_df) else None

    audit = {
        "raw_rows": raw_rows,
        "valid_rows": int(len(clean_df)),
        "dropped_invalid_dates": dropped_invalid_dates,
        "dropped_invalid_revenue": dropped_invalid_revenue,
        "duplicate_rows": duplicate_rows,
        "negative_margin_rows": negative_margin_rows,
        "has_profit": has_profit,
        "date_min": date_min,
        "date_max": date_max,
        "detected_mapping": resolved,
    }
    return clean_df, audit
