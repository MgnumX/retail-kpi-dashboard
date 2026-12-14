import json
from pathlib import Path
import re

import pandas as pd

from retail_kpi.builder import build_dashboard_html
from retail_kpi.cli import main
from retail_kpi.schema import load_and_normalize


def test_builder_zero_external_cdns_and_xss_safe():
    df = pd.DataFrame({
        "date": ["2026-01-05", "2026-02-10"],
        "revenue": [500.0, 750.0],
        "cost": [300.0, 400.0],
        "product": ["</script><img src=x onerror=alert(1)>", "Normal SKU"],
    })
    clean, audit = load_and_normalize(df)
    html_out = build_dashboard_html(clean, audit, title="Test <Title>", currency="S/", is_synthetic=False)

    assert "cdn.plot.ly" not in html_out
    assert "fonts.googleapis.com" not in html_out
    assert not re.search(r'<script[^>]+src=["\']https?://', html_out)
    assert not re.search(r'<link[^>]+href=["\']https?://', html_out)
    assert "</script><img" not in html_out
    assert "<\\/script><img" in html_out
    assert "&lt;Title&gt;" in html_out


def test_cli_demo_build_and_inspect(tmp_path: Path, capsys):
    demo_html = tmp_path / "demo.html"
    demo_csv = tmp_path / "demo.csv"
    rc = main(["demo", "--rows", "120", "--out", str(demo_html), "--csv", str(demo_csv)])
    assert rc == 0
    assert demo_html.exists()
    assert demo_csv.exists()
    assert "SYNTHETIC DEMO" in demo_html.read_text(encoding="utf-8")

    custom_html = tmp_path / "custom.html"
    rc_build = main(["build", str(demo_csv), "--out", str(custom_html), "--title", "My Shop"])
    assert rc_build == 0
    assert custom_html.exists()
    assert "My Shop" in custom_html.read_text(encoding="utf-8")

    capsys.readouterr()
    rc_inspect = main(["inspect", str(demo_csv), "--json"])
    assert rc_inspect == 0
    captured = capsys.readouterr().out
    data = json.loads(captured)
    assert data["audit"]["valid_rows"] == 120
    assert data["summary"]["total_orders"] == 120

    rc_text = main(["inspect", str(demo_csv)])
    assert rc_text == 0
    text_out = capsys.readouterr().out
    assert "Pareto 80/20:" in text_out


def test_cli_map_and_config(tmp_path: Path):
    csv_path = tmp_path / "weird.csv"
    csv_path.write_text("fecha_op,total_neto\n2026-01-01,100\n2026-02-01,80\n", encoding="utf-8")
    out_html = tmp_path / "out.html"
    rc = main(["build", str(csv_path), "--map", "date=fecha_op,revenue=total_neto", "--out", str(out_html)])
    assert rc == 0
    assert out_html.exists()

    cfg = tmp_path / "map.json"
    cfg.write_text(json.dumps({"date": "fecha_op", "revenue": "total_neto"}), encoding="utf-8")
    out_html2 = tmp_path / "out2.html"
    rc2 = main(["build", str(csv_path), "--config", str(cfg), "--out", str(out_html2)])
    assert rc2 == 0
    assert out_html2.exists()


def test_cli_missing_file_returns_nonzero(tmp_path: Path):
    rc = main(["build", str(tmp_path / "nonexistent.csv")])
    assert rc == 1
