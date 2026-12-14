"""Reproducible synthetic retail dataset generator (explicitly labeled synthetic)."""

from __future__ import annotations

from datetime import datetime, timedelta
import random

import numpy as np
import pandas as pd

CATALOG: dict[str, list[str]] = {
    "Electrónica": ["Laptop", "Smartphone", "Tablet", "Auriculares", "Smartwatch"],
    "Ropa": ["Camiseta", "Pantalón", "Chaqueta", "Zapatos", "Gorra"],
    "Hogar": ["Sofá", "Mesa", "Silla", "Lámpara", "Cama"],
    "Deportes": ["Bicicleta", "Balón", "Raqueta", "Pesas", "Cinta de correr"],
    "Juguetes": ["Muñeca", "Coche RC", "Puzzle", "Lego", "Peluche"],
}
REGIONS = ["Norte", "Sur", "Este", "Oeste", "Centro"]
PAYMENTS = ["Tarjeta de Crédito", "PayPal", "Transferencia", "Efectivo"]


def generate_synthetic_orders(n_rows: int = 5000, seed: int = 42) -> pd.DataFrame:
    """Generate n_rows synthetic retail orders with realistic seasonal weighting."""
    rng = np.random.default_rng(seed)
    py_rng = random.Random(seed)

    categories = list(CATALOG.keys())
    month_weights = np.array([0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.0, 0.95, 1.05, 1.15, 1.45, 1.65])
    month_probs = month_weights / month_weights.sum()

    rows = []
    for _ in range(n_rows):
        month_idx = int(rng.choice(np.arange(1, 13), p=month_probs))
        day_offset = int(rng.integers(0, 28))
        fecha = datetime(2025, month_idx, 1) + timedelta(days=day_offset)

        categoria = py_rng.choice(categories)
        producto = py_rng.choice(CATALOG[categoria])
        region = py_rng.choice(REGIONS)
        metodo = py_rng.choice(PAYMENTS)

        precio_base = py_rng.uniform(45, 1400) if categoria == "Electrónica" else py_rng.uniform(12, 280)
        cantidad = int(py_rng.randint(1, 8))
        costo_unitario = precio_base * py_rng.uniform(0.45, 0.72)
        precio_venta = precio_base * py_rng.uniform(0.92, 1.22)
        descuento = py_rng.choice([0.0, 0.0, 0.0, 0.05, 0.10, 0.15, 0.20])

        venta_total = (precio_venta * cantidad) * (1.0 - descuento)
        costo_total = costo_unitario * cantidad
        beneficio = venta_total - costo_total

        rows.append({
            "Fecha": fecha.strftime("%Y-%m-%d"),
            "Categoria": categoria,
            "Producto": producto,
            "Region": region,
            "Metodo_Pago": metodo,
            "Cantidad": cantidad,
            "Precio_Unitario": round(precio_venta, 2),
            "Costo_Unitario": round(costo_unitario, 2),
            "Descuento": descuento,
            "Venta_Total": round(venta_total, 2),
            "Costo_Total": round(costo_total, 2),
            "Beneficio": round(beneficio, 2),
        })

    df = pd.DataFrame(rows)
    return df.sort_values("Fecha").reset_index(drop=True)
