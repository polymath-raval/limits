"""Your mix vs Indian mutual funds: an interactive report (reports/mixfunds/report.html).

Build any mix from the portfolio builder's holdings (portfolio_sim/builder.py: Indian broad and factor indices,
gold, S&P 500, MSCI World, cash, arbitrage, G-Sec, each after a typical yearly fund cost) and see where it would
have ranked among ~430 live Direct-plan Growth equity and hybrid mutual funds (portfolio_sim/mf.py, NAVs from
mfapi.in) since January 2013, when Direct plans began.

Everything is computed in the page at month-ends:
- the mix runs on Mix Lab's engine (mixlab/engine.js, the JavaScript port of portfolio_sim/flows.py): lump sum or a
  monthly SIP, the chosen rebalance rule, tax either flat 12.5% on all gains (the same as the funds) or the full
  Indian rules;
- funds are bought at their month-end NAV and sold at the end, 12.5% tax on the gain.

The build checks the engine against the Python engine on the lead mix (node needed; skipped without it).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/mixfunds.py
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim import study as st
from portfolio_sim.builder import LEAD, PRESETS, TAX_CLASS, UNIVERSE, load_universe
from portfolio_sim.flows import FlowConfig, simulate_flows
from portfolio_sim.mf import clean_navs, load_navs

ROOT = Path(__file__).resolve().parents[1]
START = "2013-01-31"          # first month-end with Direct-plan NAVs
OUT = ROOT / "reports" / "mixfunds" / "report.html"
TEMPLATE = Path(__file__).with_name("mixfunds_template.html")
EXTRA_PRESETS = [
    ("Midcap 150 only", {"Nifty Midcap 150": 100}),
    ("India only: N100 50 / Mid 50", {"Nifty 100": 50, "Nifty Midcap 150": 50}),
]


def short_name(n: str) -> str:
    n = re.sub(r"\s*-\s*Direct( Plan)?\s*-?\s*Growth( Option)?( Plan)?.*$", "", n, flags=re.I)
    n = re.sub(r"\s*-\s*Direct.*$", "", n, flags=re.I)
    n = re.sub(r"\(.*?\)", "", n)
    return re.sub(r"\s+", " ", n).strip()


def fund_block(dates: pd.DatetimeIndex) -> tuple[list, list, dict]:
    meta, navs = load_navs(ROOT / "data" / "mf")
    navs, quality = clean_navs(navs, st.daily_prices(["N"])["N"])
    navs = navs.drop(columns=list(quality["excluded"]))
    first = meta.set_index("code")["first_date"].dropna()
    navs = navs[[c for c in navs.columns if c in first.index]]
    navs = navs.reindex(navs.index.union(dates)).ffill(limit=10).reindex(dates)
    info = meta.set_index("code")
    cats = sorted(info.loc[navs.columns, "category"].dropna().unique())
    funds = []
    for c in navs.columns:
        s = navs[c].copy()
        s[s.index < first[c]] = np.nan
        if s.iloc[-1] != s.iloc[-1] or s.notna().sum() < 13:   # gone before the end, or under a year of history
            continue
        i0 = int(np.argmax(s.notna().to_numpy()))
        v = s.iloc[i0:].to_numpy()
        if np.isnan(v).any():
            continue
        lr = np.round(np.diff(np.log(v)) * 1e5).astype(int)    # monthly log returns in 0.001% steps
        funds.append({"n": short_name(info.at[c, "name"]), "h": info.at[c, "house"].replace(" Mutual Fund", ""),
                      "c": cats.index(info.at[c, "category"]), "s": i0, "r": lr.tolist()})
    q = {"fixed": len(quality["spikes_fixed"]), "excluded": [short_name(info.at[c, "name"]) for c in quality["excluded"]
                                                            if c in info.index]}
    return funds, cats, q


def parity(px: pd.DataFrame) -> str:
    """Lead mix, flat 12.5% and full rules, lump sum and SIP: the page's engine against flows.py."""
    node = shutil.which("node")
    if not node:
        print("WARNING: node not found; skipped the JavaScript/Python parity check")
        return "skipped"
    cls = dict(zip(px.columns, TAX_CLASS))
    cases = []
    for opts in ({"initial": 1e6, "band": 0.05, "stEq": .125, "lt": .125, "slab": .125, "exemption": 0},
                 {"initial": 1e6, "band": 0.05},
                 {"initial": 0, "sip": 1e4, "band": 0.05, "stEq": .125, "lt": .125, "slab": .125, "exemption": 0}):
        cols = list(LEAD)
        sub = px[cols].loc[START:]
        w = tuple(LEAD[c] / 100 for c in cols)
        kw = {{"stEq": "st_eq"}.get(k, k): v for k, v in opts.items()}
        kw.setdefault("sip", 0.0)
        r = simulate_flows(sub, FlowConfig(weights=w, classes=tuple(cls[c] for c in cols), **kw))
        cases.append({"dates": [d.strftime("%Y-%m-%d") for d in sub.index], "px": sub.round(6).to_numpy().tolist(),
                      "weights": list(w), "classes": [cls[c] for c in cols], "opts": opts,
                      "expect": {"xirr": r.xirr, "final_after_tax": r.final_after_tax, "total_tax": r.total_tax,
                                 "trades": r.trades}})
    tmp = ROOT / "build" / "mixfunds_parity.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps({"cases": cases}))
    res = subprocess.run([node, str(ROOT / "mixlab" / "parity_cases.js"), str(tmp)], capture_output=True, text=True)
    print(res.stdout.strip())
    if res.returncode != 0:
        raise SystemExit("JavaScript engine does not match the Python engine\n" + res.stderr)
    return res.stdout.strip()


def main():
    px, _ = load_universe()
    px = px.round(6)
    parity(px)
    px = px.loc[START:]
    dates = px.index
    funds, cats, quality = fund_block(dates)
    names = [u[0] for u in UNIVERSE]
    payload = {
        "dates": [d.strftime("%Y-%m-%d") for d in dates],
        "assets": names, "short": [u[1] for u in UNIVERSE], "groups": [u[4] for u in UNIVERSE],
        "classes": TAX_CLASS, "costs": [u[5] for u in UNIVERSE],
        "prices": px.to_numpy().tolist(),
        "lead": LEAD,
        "presets": [{"name": n, "weights": w} for n, w in PRESETS + EXTRA_PRESETS],
        "funds": funds, "categories": cats, "quality": quality,
    }
    tpl = TEMPLATE.read_text(encoding="utf-8")
    html = (tpl.replace("/*__BASE_CSS__*/", st.BASE_CSS.read_text(encoding="utf-8"), 1)
               .replace("/*__ENGINE__*/", (ROOT / "mixlab" / "engine.js").read_text(encoding="utf-8"), 1)
               .replace("/*__DATA__*/null", json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
                        .replace("</", "<\\/"), 1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT}: {len(names)} holdings, {len(funds)} funds, {len(dates)} months, "
          f"{OUT.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
