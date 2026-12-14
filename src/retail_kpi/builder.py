"""Self-contained zero-CDN HTML dashboard compiler."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

import pandas as pd

TEMPLATE_PATH = Path(__file__).parent / "template.html"


def build_dashboard_html(
    df: pd.DataFrame,
    audit: dict[str, Any],
    *,
    title: str = "Retail KPI Dashboard",
    currency: str = "$",
    is_synthetic: bool = False,
) -> str:
    """Compile normalized retail DataFrame + audit metadata into a standalone HTML string."""
    rows = [
        [
            str(r["month"]),
            str(r["category"]),
            str(r["product"]),
            str(r["region"]),
            str(r["payment_method"]),
            round(float(r["revenue"]), 2),
            round(float(r["profit"]), 2),
            round(float(r["discount"]), 4),
        ]
        for _, r in df.iterrows()
    ]

    payload = {
        "meta": {
            "title": title,
            "currency": currency,
            "is_synthetic": is_synthetic,
        },
        "audit": audit,
        "rows": rows,
    }
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    return (
        template.replace("__PAGE_TITLE__", html.escape(title))
        .replace("__DATA_JSON__", safe_json)
    )
