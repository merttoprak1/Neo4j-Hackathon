"""Export the camera and PC demos from the read-only API for GitHub Pages."""

from __future__ import annotations

import argparse
import json
import shutil
from itertools import product
from pathlib import Path
from typing import Any

from kitwise.server import handle
from kitwise.store import Store

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SETUP_URL = "https://github.com/merttoprak1/Neo4j-Hackathon#setup-and-run"


def _write_json(output: Path, route: str, data: object) -> None:
    path = output / (route.lstrip("/") + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _export_reports(output: Path, camera: Store, pc: Store) -> None:
    def request(route: str, confirmations: list[dict] | None = None) -> Any:
        body = None if confirmations is None else json.dumps(
            {"confirmations": confirmations}
        ).encode("utf-8")
        status, _, payload = handle(
            camera, "GET" if body is None else "POST", route, body, pc_store=pc
        )
        if status != 200:
            raise RuntimeError(f"{route} returned {status}: {payload.decode('utf-8')}")
        return json.loads(payload)

    for prefix in ("/api", "/api/pc"):
        _write_json(output, prefix + "/health", request(prefix + "/health"))
        kits = request(prefix + "/kits")
        _write_json(output, prefix + "/kits", kits)
        for kit in kits:
            route = f"{prefix}/kits/{kit['kit_id']}/evaluate"
            report = request(route)
            _write_json(output, route, report)
            variants = {}
            options = [
                [None] + [
                    {"mention_id": item["id"], "text": item["text"], "product_id": candidate["product_id"]}
                    for candidate in item["candidates"]
                ]
                for item in report["unknowns"] if item.get("id") and item.get("candidates")
            ]
            for selection in product(*options):
                choices = [choice for choice in selection if choice is not None]
                if choices:
                    key = ",".join(sorted(
                        f"{choice['mention_id']}:{choice['product_id']}" for choice in choices
                    ))
                    variants[key] = request(route, choices)
            if variants:
                _write_json(output, route + "-choices", variants)
        print(f"{prefix}: exported {len(kits)} demo reports")


def _export_web(output: Path) -> None:
    static = output / "static"
    static.mkdir()
    for asset in ("app.js", "pc.js", "graph.js", "motion.js", "stage.js", "feel.js", "pages-demo.js"):
        shutil.copyfile(WEB / asset, static / asset)
    shutil.copytree(WEB / "fonts", static / "fonts")
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    (static / "styles.css").write_text(
        css.replace('url("/static/fonts/', 'url("./fonts/'), encoding="utf-8"
    )
    for name in ("index.html", "pc.html"):
        page = (WEB / name).read_text(encoding="utf-8")
        page = page.replace('<html lang="en">', '<html lang="en" data-pages-demo>')
        page = page.replace('="/static/', '="./static/').replace('href="/#', 'href="./#')
        page = page.replace('href="/pc"', 'href="./pc.html"')
        page = page.replace('href="/pc#', 'href="./pc.html#')
        page = page.replace(
            "<!-- Online demo video -->",
            '<a href="https://youtu.be/Wz1324iPt4Y">Watch the demo</a>',
        )
        page = page.replace('href="README.md#setup-and-run"', f'href="{SETUP_URL}"')
        first_script = '  <script src="./static/'
        demo_script = '  <script src="./static/pages-demo.js"></script>\n'
        page = page.replace(first_script, demo_script + first_script, 1)
        (output / name).write_text(page, encoding="utf-8")


def main() -> None:
    """Build the static demo into an empty output directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error("output must be an empty directory")
    output.mkdir(parents=True, exist_ok=True)
    _export_web(output)
    with Store(ROOT / "data/kitwise.rl") as camera, Store(ROOT / "data/pc.rl") as pc:
        _export_reports(output, camera, pc)


if __name__ == "__main__":
    main()
