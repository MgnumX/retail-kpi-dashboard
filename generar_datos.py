"""Backwards-compatible wrapper for synthetic retail data generation."""

from retail_kpi.demo import generate_synthetic_orders


def generar_datos_ventas(n_rows: int = 5000, seed: int = 42):
    df = generate_synthetic_orders(n_rows=n_rows, seed=seed)
    df.to_csv("ventas.csv", index=False)
    print(f"Archivo 'ventas.csv' generado exitosamente con {n_rows} registros.")
    return df


if __name__ == "__main__":
    generar_datos_ventas()
