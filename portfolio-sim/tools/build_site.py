"""Build the published copy of the hub (reports/index.html) for hosting as a single page plus linked files.

- strips the document skeleton (the host wraps the page) and pads the layout for phone safe areas;
- rewrites links that leave reports/ ("../FINDINGS.md", "../data/...") to the GitHub branch, opening in a new tab;
- writes build/site/index.html and build/site/manifest.json: {published path: source file} for every file the hub
  links to inside reports/ (reports and CSVs), which is what gets uploaded next to the page.

Run from portfolio-sim/:  python tools/build_site.py [--out build/site] [--branch claude/nifty-rubin-5drtwb]
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

REPO = "https://github.com/polymath-raval/limits"
REPORTS = Path("reports")


def github_url(rel: str, branch: str) -> str:
    target = (Path("portfolio-sim") / rel).as_posix()
    kind = "tree" if rel.endswith("/") or not Path(rel).suffix else "blob"
    return f"{REPO}/{kind}/{branch}/{target.rstrip('/')}"


def build(out: Path, branch: str) -> dict:
    html = (REPORTS / "index.html").read_text(encoding="utf-8")
    html = re.sub(r"<!doctype html>\s*<html[^>]*>\s*<head>\s*<meta charset=\"utf-8\">\s*<meta name=\"viewport\"[^>]*>\s*",
                  "", html, count=1, flags=re.I)
    html = html.replace("<title>", '<meta name="claude:viewport-fit-sides" content="cover">\n<title>', 1)
    html = re.sub(r"</head>\s*<body>\s*", "", html, count=1)
    html = re.sub(r"\s*</body>\s*</html>\s*$", "\n", html)
    html = html.replace("main { max-width: 1240px; margin: 0 auto; padding: 28px 16px 64px; }",
                        "main { max-width: 1240px; margin: 0 auto; padding-block: 28px 64px; "
                        "padding-left: max(16px, env(safe-area-inset-left, 0px)); "
                        "padding-right: max(16px, env(safe-area-inset-right, 0px)); }")

    def outside(m):
        rel = m.group(1)[3:]
        return f'href="{github_url(rel, branch)}" target="_blank" rel="noopener"'
    html = re.sub(r'href="(\.\./[^"]*)"', outside, html)

    # every file the hub links to inside reports/, and (one level down) what those pages link to, e.g. the
    # experiments page and its reports, plus videos a report links to
    files, queue = {}, [(href, Path(".")) for href in re.findall(r'href="([^"#:]+)"', html)]
    while queue:
        href, base = queue.pop()
        if href.startswith("http"):
            continue
        rel = os.path.normpath((base / href).as_posix()).replace("\\", "/")
        if rel.startswith("..") or rel == "index.html":           # outside reports/, or the hub itself
            continue
        src = (REPORTS / rel).resolve()
        if not src.is_file():
            raise SystemExit(f"broken link: {href} (from {base})")
        if rel in files:
            continue
        files[rel] = str(REPORTS / rel)
        if rel.endswith("index.html") and rel != "index.html":
            queue += [(h, Path(rel).parent) for h in re.findall(r'href="([^"#:]+)"', src.read_text(encoding="utf-8"))]
        elif rel.endswith(".html"):                                # a report's own media, e.g. the replay video
            queue += [(h, Path(rel).parent) for h in re.findall(r'(?:href|src)="([^"#:]+\.mp4)"', src.read_text(encoding="utf-8"))]
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "manifest.json").write_text(json.dumps(files, indent=1), encoding="utf-8")
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/site")
    ap.add_argument("--branch", default="claude/nifty-rubin-5drtwb")
    a = ap.parse_args()
    files = build(Path(a.out), a.branch)
    print(f"Wrote {a.out}/index.html and manifest.json ({len(files)} linked files)")
