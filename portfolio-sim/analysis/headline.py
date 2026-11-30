"""The hub's headline table, on the realistic engine (flows.py): real Indian tax, index-fund costs, month-end prices.

Rows: the two benchmarks (Nifty 500, Midcap 150 alone), the chosen mix B and the growth mix A. ₹10 lakh lump sum,
±5 band checked each December, everything sold and taxed at the end. Rolling windows: every month-end start with a
fresh ₹10 lakh held 3, 5 or 7 years.

Writes reports/analysis/headline.csv and the rows between <!-- headline:start --> and <!-- headline:end --> in
reports/index.html.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/headline.py
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from portfolio_sim.study import OUT, Mix, cagr, mix as named, monthly_prices, risk, rolling_cagr, run_mix, share_beating

ROWS = [
    (named("n500", name="Nifty 500 index fund"), False),
    (Mix("m150", "100% Midcap 150 index fund", {"M": 100}), False),
    (named("b", name="Chosen B: LargeMidcap 250 45 / Gold 25 / S&amp;P 30, ±5 year-end"), True),
    (named("a", name="Growth A: Nifty 100 25 / Midcap 35 / Gold 20 / S&amp;P 20, ±5 year-end"), False),
]
YEARS = (3, 5, 7)
HUB = Path("reports/index.html")


def pct(x: float, d: int = 1, plus: bool = False) -> str:
    s = f"{abs(x) * 100:.{d}f}%"
    return ("−" if x < 0 else "+" if plus and x > 0 else "") + s


def main():
    pm = monthly_prices()
    bench = {y: rolling_cagr(pm, named("n500"), y) for y in YEARS}
    recs, html = [], []
    for m, highlight in ROWS:
        r = run_mix(pm, m)
        rec = {"strategy": re.sub("&amp;", "&", m.name), "cagr": cagr(r), **risk(r), "trades": r.trades}
        cells = [pct(rec["cagr"], 2), pct(rec["max_dd"]), str(r.trades)]
        for y in YEARS:
            v = rolling_cagr(pm, m, y)
            rec.update({f"r{y}_median": float(pd.Series(v).median()), f"r{y}_worst": float(v.min()),
                        f"r{y}_lost": float((v < 0).mean()), f"r{y}_beats_n500": share_beating(v, bench[y]), f"r{y}_n": len(v)})
            cells += [pct(rec[f"r{y}_median"], 2), pct(rec[f"r{y}_worst"], 2, plus=True)]
            if y < 7:
                cells.append(pct(rec[f"r{y}_lost"]) if rec[f"r{y}_lost"] else "0%")
            else:
                cells.append("—" if m.key == "n500" else pct(rec[f"r{y}_beats_n500"], 0))
        recs.append(rec)
        cls = ' class="hi"' if highlight else ""
        html.append(f"        <tr{cls}><td>{m.name}</td>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    T = pd.DataFrame(recs)
    OUT.mkdir(parents=True, exist_ok=True)
    T.to_csv(OUT / "headline.csv", index=False)
    pd.set_option("display.width", 250)
    print(T.round(4).to_string(index=False))

    hub = HUB.read_text(encoding="utf-8")
    block = "<!-- headline:start -->\n" + "\n".join(html) + "\n        <!-- headline:end -->"
    new, n = re.subn(r"<!-- headline:start -->.*?<!-- headline:end -->", lambda _: block, hub, flags=re.S)
    if n != 1:
        raise SystemExit("headline markers not found in reports/index.html")
    HUB.write_text(new, encoding="utf-8")
    print(f"Updated {HUB} ({len(html)} rows, windows: " + ", ".join(f"{y}y {len(bench[y])}" for y in YEARS) + ")")


if __name__ == "__main__":
    main()
