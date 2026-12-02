"""Build the hub's report cards and findings, and the experiments page, from catalog.json.

catalog.json lists every report once with its tier:
  main     shown on the hub (reports/index.html), its finding in "What it means"
  test     experiments under test (reports/experiments/index.html, first section)
  archive  finished or parked studies kept for reference (experiments page, second section)
Moving a report = change its tier and run this script. Report files and their web addresses never move.

Run from portfolio-sim/:  python tools/build_indexes.py
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HUB = ROOT / "reports" / "index.html"
EXP = ROOT / "reports" / "experiments" / "index.html"
CSS = ROOT / "portfolio_sim" / "report_base.css"


def load() -> list[dict]:
    reports = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))["reports"]
    for r in reports:
        if r["tier"] not in ("main", "test", "archive"):
            raise SystemExit(f"{r['id']}: tier must be main, test or archive")
        if not (ROOT / "reports" / r["path"]).exists():
            raise SystemExit(f"{r['id']}: {r['path']} not found under reports/")
    return reports


def card(r: dict, prefix: str = "", findings: bool = False, extra_style: str = "") -> str:
    f = "".join(f"<p class=\"finding\">{x}</p>" for x in r["findings"]) if findings else ""
    if r.get("goal"):
        f = f"<p class=\"goalline\"><b>Goal:</b> {r['goal']}</p>" + f
    style = ' style="border-color: var(--accent)"' if r["id"].startswith("mixlab") else extra_style
    return (f'    <div class="card"{style}>\n      <h3>{r["title"]}</h3>\n      <p>{r["desc"]}</p>\n{("      " + f + chr(10)) if f else ""}'
            f'      <a class="open" href="{prefix}{r["path"]}">Open report →</a>\n    </div>\n')


def replace_between(text: str, name: str, body: str) -> str:
    pat = re.compile(rf"(<!-- {name}:start -->\n).*?(\s*<!-- {name}:end -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"markers for {name} not found")
    return pat.sub(lambda m: m.group(1) + body.rstrip("\n") + m.group(2), text, count=1)


def build_hub(reports: list[dict]) -> None:
    main = [r for r in reports if r["tier"] == "main"]
    n_test = sum(r["tier"] == "test" for r in reports)
    n_arch = sum(r["tier"] == "archive" for r in reports)
    cards = "".join(card(r) for r in main)
    cards += ('    <div class="card" style="border-style: dashed">\n      <h3>Experiments →</h3>\n'
              f'      <p>{n_test} under test and {n_arch} finished or parked studies, kept apart from the main reports until we decide to merge them.</p>\n'
              '      <a class="open" href="experiments/index.html">Open experiments →</a>\n    </div>\n')
    bullets = "".join(f"      <li>{x}</li>\n" for r in main for x in r["findings"])
    bullets += '      <li class="note">More results (bonds, active funds, SIPs, tax, odds, weights, factors, microcaps, and the experiments under test) are on the <a href="experiments/index.html">experiments page</a>.</li>\n'
    text = HUB.read_text(encoding="utf-8")
    text = replace_between(text, "cards", cards)
    text = replace_between(text, "findings", bullets)
    HUB.write_text(text, encoding="utf-8")


def build_experiments(reports: list[dict]) -> None:
    test = [r for r in reports if r["tier"] == "test"]
    arch = [r for r in reports if r["tier"] == "archive"]
    css = CSS.read_text(encoding="utf-8")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Experiments</title>
<style>{css}
.cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin: 0 0 20px; }}
.card h3 {{ font-size: 15px; margin: 0 0 6px; }} .card p {{ color: var(--text-secondary); font-size: 13px; margin: 0 0 8px; }}
.card p.goalline {{ color: var(--text-primary); font-size: 12.5px; border-left: 3px solid var(--accent); padding-left: 8px; }}
.card p.finding {{ color: var(--text-primary); font-size: 12.5px; border-left: 3px solid var(--border); padding-left: 8px; }}
.card a.open {{ font-weight: 600; text-decoration: none; font-size: 13px; }}
h2 {{ margin: 18px 0 4px; }}
</style>
</head>
<body>
<main>
  <p class="back"><a href="../index.html">← Main reports</a></p>
  <h1>Experiments</h1>
  <p class="sub">Everything here is judged against the same goal as the main reports: better return per unit of risk than the parts, a real cushion in falls, and little return given up for a smoother curve. Ideas being tested, and finished studies kept for reference, apart from the main reports. Anything here can be moved to the main hub (and back) by changing its tier in <code>catalog.json</code>. Write-up: <a href="../../EXPERIMENTS.md">EXPERIMENTS.md</a>.</p>
  <h2>Under test</h2>
  <p class="note">Open questions: we haven't decided whether these belong in the main approach.</p>
  <div class="cards">
{"".join(card(r, "../", findings=True) for r in test).rstrip()}
  </div>
  <h2>Archive</h2>
  <p class="note">Finished or parked studies. They built the case for the current approach or were tried and set aside; kept for reference.</p>
  <div class="cards">
{"".join(card(r, "../", findings=True) for r in arch).rstrip()}
  </div>
</main>
</body>
</html>
"""
    EXP.write_text(page, encoding="utf-8")


def main():
    reports = load()
    build_hub(reports)
    build_experiments(reports)
    counts = {t: sum(r["tier"] == t for r in reports) for t in ("main", "test", "archive")}
    print(f"Hub and experiments page rebuilt: {counts}")


if __name__ == "__main__":
    main()
