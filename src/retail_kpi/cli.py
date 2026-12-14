"""Command-line interface for retail-kpi."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from retail_kpi.builder import build_dashboard_html
from retail_kpi.demo import generate_synthetic_orders
from retail_kpi.metrics import compute_pareto, compute_summary
from retail_kpi.schema import load_and_normalize


def _parse_mapping(map_arg: str | None, config_path: str | None) -> dict[str, str]:
    mapping: dict[str, str] = {}
    if config_path:
        data = json.loads(Path(config_path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("--config JSON must be an object mapping canonical -> column name")
        mapping.update({str(k): str(v) for k, v in data.items()})
    if map_arg:
        for pair in map_arg.split(","):
            pair = pair.strip()
            if not pair:
                continue
            if "=" not in pair:
                raise ValueError(f"Invalid --map entry '{pair}'. Expected canonical=column_name")
            k, v = pair.split("=", 1)
            mapping[k.strip()] = v.strip()
    return mapping


def cmd_demo(args: argparse.Namespace) -> int:
    raw_df = generate_synthetic_orders(n_rows=args.rows, seed=args.seed)
    if args.csv:
        csv_out = Path(args.csv)
        csv_out.parent.mkdir(parents=True, exist_ok=True)
        raw_df.to_csv(csv_out, index=False)
    clean_df, audit = load_and_normalize(raw_df)
    html_str = build_dashboard_html(
        clean_df,
        audit,
        title=args.title,
        currency=args.currency,
        is_synthetic=True,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_str, encoding="utf-8")
    print(f"Generated synthetic demo dashboard ({len(clean_df)} orders) -> {out_path}")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    mapping = _parse_mapping(args.map, args.config)
    clean_df, audit = load_and_normalize(args.input_csv, mapping=mapping or None)
    html_str = build_dashboard_html(
        clean_df,
        audit,
        title=args.title,
        currency=args.currency,
        is_synthetic=False,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_str, encoding="utf-8")
    print(f"Built dashboard ({audit['valid_rows']}/{audit['raw_rows']} valid rows) -> {out_path}")
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    mapping = _parse_mapping(args.map, args.config)
    clean_df, audit = load_and_normalize(args.input_csv, mapping=mapping or None)
    summary = compute_summary(clean_df, has_profit=audit["has_profit"])
    pareto = compute_pareto(clean_df)
    report = {"audit": audit, "summary": summary, "pareto": pareto}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(f"File: {args.input_csv}")
    print(f"Rows: {audit['valid_rows']} valid / {audit['raw_rows']} raw (duplicates: {audit['duplicate_rows']})")
    print(f"Date range: {audit['date_min']} -> {audit['date_max']}")
    print(f"Revenue: {summary['total_revenue']:,.2f} | Orders: {summary['total_orders']} | AOV: {summary['aov']:,.2f}")
    if summary["has_profit"]:
        print(f"Profit: {summary['total_profit']:,.2f} | Margin: {summary['margin_pct']:.2f}%")
    if summary["mom_growth_pct"] is not None:
        print(f"Latest MoM ({summary['prev_month']} -> {summary['latest_month']}): {summary['mom_growth_pct']:+.2f}%")
    print(f"Pareto 80/20: {pareto['skus_for_80_pct']} of {pareto['total_skus']} SKUs drive 80% of revenue")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="retail-kpi", description="Zero-server CSV-to-HTML Retail BI Engine")
    sub = parser.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("demo", help="Generate synthetic demo orders and compile dashboard HTML")
    p_demo.add_argument("--rows", type=int, default=5000)
    p_demo.add_argument("--seed", type=int, default=42)
    p_demo.add_argument("--out", default="dashboard.html")
    p_demo.add_argument("--csv", default=None, help="Optional path to also write synthetic CSV")
    p_demo.add_argument("--title", default="Retail KPI Dashboard")
    p_demo.add_argument("--currency", default="$")
    p_demo.set_defaults(func=cmd_demo)

    p_build = sub.add_parser("build", help="Compile any retail CSV into an interactive offline HTML dashboard")
    p_build.add_argument("input_csv")
    p_build.add_argument("--out", default="dashboard.html")
    p_build.add_argument("--title", default="Retail KPI Dashboard")
    p_build.add_argument("--currency", default="$")
    p_build.add_argument("--map", default=None, help="Comma-separated overrides: date=col,revenue=col")
    p_build.add_argument("--config", default=None, help="JSON file with column mapping")
    p_build.set_defaults(func=cmd_build)

    p_inspect = sub.add_parser("inspect", help="Audit CSV quality and print KPIs in terminal")
    p_inspect.add_argument("input_csv")
    p_inspect.add_argument("--map", default=None)
    p_inspect.add_argument("--config", default=None)
    p_inspect.add_argument("--json", action="store_true")
    p_inspect.set_defaults(func=cmd_inspect)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
