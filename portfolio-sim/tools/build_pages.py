"""Assemble the GitHub Pages site from the committed reports (no data download, no re-running analyses).

  _site/                     reports/ as is (hub at the root, every report in its folder, analysis CSVs)
  _site/findings.html        FINDINGS.md rendered as a page (links to reports rewritten)
  _site/experiments-writeup.html  EXPERIMENTS.md rendered the same way
  _site/data/                the index data and instruments.json, with an index page

Links in the hub that pointed outside reports/ ("../FINDINGS.md", "../data/...") are rewritten to these copies, so
the site works for people who can't see the (private) repository. Every page gets <meta name="robots"
content="noindex"> so search engines don't list it; anyone with the link can still open it.

Run from portfolio-sim/:  python tools/build_pages.py [--out _site]      (needs: pip install markdown)
The GitHub Actions workflow .github/workflows/pages.yml runs this and deploys the result.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
NOINDEX = '<meta name="robots" content="noindex">'
DATA_SKIP = {"mf"}                         # mutual-fund NAV archive: large and not linked from the hub

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{noindex}
<title>{title}</title>
<style>
:root {{ color-scheme: light; --bg: #f7f7f5; --fg: #191919; --muted: #666; --line: #e3e3e0; --card: #fff; --accent: #1b64be; }}
@media (prefers-color-scheme: dark) {{ :root {{ color-scheme: dark; --bg: #111; --fg: #efefef; --muted: #9c9c9c; --line: #2e2e2e; --card: #191919; --accent: #6aabf1; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 15px/1.6 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width: 980px; margin: 0 auto; padding: 24px 16px 64px; }}
a {{ color: var(--accent); }} .back {{ font-size: 13px; color: var(--muted); }}
h1 {{ font-size: 26px; line-height: 1.25; }} h2 {{ font-size: 20px; margin-top: 2em; border-top: 1px solid var(--line); padding-top: 1em; }} h3 {{ font-size: 16px; }}
table {{ border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; display: block; overflow-x: auto; max-width: 100%; }}
th, td {{ border-bottom: 1px solid var(--line); padding: 5px 8px; text-align: left; vertical-align: top; }}
th {{ color: var(--muted); font-weight: 600; }}
code {{ font: 12.5px ui-monospace, SFMono-Regular, Menlo, monospace; background: var(--card); border: 1px solid var(--line); border-radius: 4px; padding: 0 4px; }}
pre {{ background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 10px; overflow-x: auto; }} pre code {{ border: 0; padding: 0; }}
ul.files {{ padding-left: 18px; }} ul.files li {{ margin: 3px 0; }}
</style>
</head>
<body><main>
<p class="back"><a href="{home}">← All reports</a></p>
{body}
</main></body>
</html>
"""


def add_noindex(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if NOINDEX not in text:
        text = re.sub(r"(<meta charset=\"utf-8\">)", r"\1\n" + NOINDEX, text, count=1, flags=re.I)
        path.write_text(text, encoding="utf-8")


DOCS = {"FINDINGS.md": ("findings.html", "Findings"), "EXPERIMENTS.md": ("experiments-writeup.html", "Experiments")}


def findings(out: Path) -> None:
    """Render FINDINGS.md and EXPERIMENTS.md as pages; links between them and to reports point inside the site."""
    for src, (dst, title) in DOCS.items():
        md = (ROOT / src).read_text(encoding="utf-8")
        md = re.sub(r"\]\(reports/", "](", md)                   # report links are relative to the site root
        for other, (page, _) in DOCS.items():
            md = md.replace(f"]({other})", f"]({page})")
        body = markdown.markdown(md, extensions=["tables", "fenced_code", "toc"])
        (out / dst).write_text(PAGE.format(noindex=NOINDEX, title=title, home="index.html", body=body), encoding="utf-8")


def data(out: Path) -> None:
    src, dst = ROOT / "data", out / "data"
    items = []
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if p.is_dir() or rel.parts[0] in DATA_SKIP:
            continue
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst / rel)
        items.append(f'<li><a href="{html.escape(rel.as_posix())}">{html.escape(rel.as_posix())}</a> '
                     f'<span class="back">({p.stat().st_size / 1024:,.0f} KB)</span></li>')
    readme = markdown.markdown((src / "README.md").read_text(encoding="utf-8"), extensions=["tables"]) if (src / "README.md").exists() else ""
    body = f"<h1>Data</h1><p>Index history used by the reports (month-end and daily CSVs). Sources: niftyindices.com; Yahoo Finance for gold, S&amp;P 500 total return and USD/INR.</p><ul class=\"files\">{''.join(items)}</ul>{readme}"
    (dst / "index.html").write_text(PAGE.format(noindex=NOINDEX, title="Data", home="../index.html", body=body), encoding="utf-8")


def build(out: Path) -> int:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "reports", out)
    hub = out / "index.html"
    text = hub.read_text(encoding="utf-8")
    text = text.replace('href="../FINDINGS.md"', 'href="findings.html"').replace('href="../data/', 'href="data/')
    if re.search(r'href="\.\./', text):
        raise SystemExit("hub still links outside the site: " + ", ".join(set(re.findall(r'href="(\.\./[^"]*)"', text))))
    hub.write_text(text, encoding="utf-8")
    exp = out / "experiments" / "index.html"
    if exp.exists():
        exp.write_text(exp.read_text(encoding="utf-8").replace('href="../../EXPERIMENTS.md"', 'href="../experiments-writeup.html"'), encoding="utf-8")
    findings(out)
    data(out)
    (out / ".nojekyll").write_text("")
    pages = list(out.rglob("*.html"))
    for p in pages:
        add_noindex(p)
    return len(pages)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_site")
    a = ap.parse_args()
    n = build(Path(a.out))
    print(f"Wrote {a.out}/ ({n} pages)")
