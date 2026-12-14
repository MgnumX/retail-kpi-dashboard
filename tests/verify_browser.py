"""Headless Chromium verification for retail-kpi-dashboard v2.0."""

from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import tempfile
import threading

from playwright.sync_api import sync_playwright

from retail_kpi.cli import main as cli_main


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def verify(screenshots_dir: Path | None = None) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        html_path = tmp_path / "index.html"
        assert cli_main(["demo", "--rows", "5000", "--out", str(html_path)]) == 0

        handler = partial(_QuietHandler, directory=str(tmp_path))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            with sync_playwright() as p:
                launch_kwargs = {"headless": True}
                if not os.environ.get("CI") and Path("/usr/bin/google-chrome").exists():
                    launch_kwargs["executable_path"] = "/usr/bin/google-chrome"
                browser = p.chromium.launch(**launch_kwargs)
                page = browser.new_page(viewport={"width": 1400, "height": 900})

                external_reqs: list[str] = []
                page.on(
                    "request",
                    lambda req: external_reqs.append(req.url)
                    if not req.url.startswith(f"http://127.0.0.1:{port}")
                    and not req.url.startswith("data:")
                    and not req.url.startswith("blob:")
                    else None,
                )

                page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="networkidle")
                assert page.locator("#datasetBadge").inner_text().strip() == "SYNTHETIC DEMO"
                assert page.locator("#kpiOrders").inner_text().strip() == "5,000"
                assert external_reqs == [], f"Unexpected external requests: {external_reqs}"

                if screenshots_dir:
                    screenshots_dir.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(screenshots_dir / "preview-light.png"))

                # Test live category filter
                page.select_option("#filterCategory", "Electrónica")
                filtered_orders = int(page.locator("#kpiOrders").inner_text().replace(",", ""))
                assert 0 < filtered_orders < 5000

                # Reset filters and toggle dark mode
                page.click("#btnResetFilters")
                assert page.locator("#kpiOrders").inner_text().strip() == "5,000"
                page.click("#btnTheme")
                assert page.evaluate("document.documentElement.dataset.theme") == "dark"

                if screenshots_dir:
                    page.screenshot(path=str(screenshots_dir / "preview-dark.png"))

                # Test client-side custom CSV upload
                custom_csv = tmp_path / "custom.csv"
                custom_csv.write_text(
                    "date,revenue,cost,category,product,region\n"
                    "2026-01-10,1000,600,Hardware,Sensor A,North\n"
                    "2026-02-10,1500,900,Hardware,Sensor B,South\n",
                    encoding="utf-8",
                )
                page.set_input_files("#csvUploadInput", str(custom_csv))
                assert page.locator("#kpiOrders").inner_text().strip() == "2"
                assert page.locator("#kpiRevenue").inner_text().strip() == "$2,500.00"
                assert page.locator("#kpiMom").inner_text().strip() == "+50.0%"
                assert page.locator("#datasetBadge").inner_text().strip() == "CUSTOM DATASET"
                assert external_reqs == []

                browser.close()
        finally:
            server.shutdown()

    print("Browser verification passed: 0 external requests, filters, dark mode, and client-side CSV upload.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path, default=None)
    args = parser.parse_args()
    verify(screenshots_dir=args.screenshots)
