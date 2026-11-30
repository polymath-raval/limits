"""One fund vs two for the India part: Nifty LargeMidcap 250 against Nifty 100 + Midcap 150.

Nifty LargeMidcap 250 holds Nifty 100 and Midcap 150 at 50/50 by design (reset each half-year). Mixes compared, all
with Gold and S&P 500, ±5 band checked each December, real Indian tax, index-fund costs:
  B two funds   Nifty 100 25 / Midcap 150 20 / Gold 25 / S&P 30
  B one fund    LargeMidcap 250 45 / Gold 25 / S&P 30                (the chosen mix B)
  50/50 two     Nifty 100 22.5 / Midcap 150 22.5 / Gold 25 / S&P 30  (same split as the index, to isolate the fund)
  A two funds   growth mix A (reference), and Nifty 500 alone.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/largemid.py
Writes reports/largemid/report.html and reports/analysis/largemid_*.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from portfolio_sim.flows import month_end_prices
from portfolio_sim.study import (COSTS, OUT, SIP, cagr, daily_prices, funds_vs_index, mix as named, monthly_prices,
                                 records, render, risk, rolling_cagr, share_beating, window_stats, years_between,
                                 run_mix)

MIXES = {
    "b_two": ("B, two funds: Nifty 100 25 / Midcap 150 20 / Gold 25 / S&P 30", {"L": 25, "M": 20, "G": 25, "U": 30}),
    "b_one": ("B, one fund: LargeMidcap 250 45 / Gold 25 / S&P 30", named("b").weights),
    "b_5050": ("Two funds at 50/50: Nifty 100 22.5 / Midcap 150 22.5 / Gold 25 / S&P 30", {"L": 22.5, "M": 22.5, "G": 25, "U": 30}),
    "a_two": ("A, two funds: Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 20", named("a").weights),
    "n500": ("Nifty 500 index fund only", named("n500").weights),
}
WINDOWS = (3, 5, 7, 10)
FUNDS = {149343: "Edelweiss", 152156: "Zerodha CASE", 152482: "ICICI Prudential", 152889: "HDFC", 152976: "Mirae Asset"}


def main():
    pm = monthly_prices()
    start, end = pm.index[0], pm.index[-1]
    rows, rolling = [], {}
    for k, (name, mix) in MIXES.items():
        r = run_mix(pm, mix)
        row = {"mix": k, "name": name, "cagr": cagr(r), "sip_xirr": run_mix(pm, mix, initial=0.0, sip=SIP).xirr,
               **risk(r), "trades": r.trades, "tax": r.total_tax, "final": r.final_after_tax}
        rolling[k] = {}
        for y in WINDOWS:
            a = rolling_cagr(pm, mix, y)
            rolling[k][str(y)] = a.round(5).tolist()
            row.update(window_stats(a, f"r{y}"))
            row[f"r{y}_best"] = float(a.max())
        rows.append(row)
    T = pd.DataFrame(rows)
    for y in WINDOWS:
        base = pd.Series(rolling["b_two"][str(y)])
        T[f"r{y}_diff_vs_two_median"] = [float((pd.Series(rolling[k][str(y)]) - base).median()) for k in T.mix]
        T[f"r{y}_diff_vs_two_maxabs"] = [float((pd.Series(rolling[k][str(y)]) - base).abs().max()) for k in T.mix]
        T[f"r{y}_beats_two"] = [share_beating(rolling[k][str(y)], base) for k in T.mix]

    # how closely the index follows a 50/50 blend of its two parents (index level, before fund costs)
    raw = daily_prices(("L", "M", "LM"))
    yr = raw.resample("YE").last().pct_change().dropna()
    blend = 0.5 * yr.L + 0.5 * yr.M
    Y = pd.DataFrame({"year": yr.index.year, "nifty100": yr.L, "midcap150": yr.M, "largemid250": yr.LM, "blend_5050": blend,
                      "gap": yr.LM - blend}).reset_index(drop=True)
    m = month_end_prices(raw).pct_change().dropna()
    corr = float(m.LM.corr(0.5 * m.L + 0.5 * m.M))
    yrs = years_between(raw.index[0], raw.index[-1])
    idx_cagr = {c: float((raw[c].iloc[-1] / raw[c].iloc[0]) ** (1 / yrs) - 1) for c in raw.columns}

    OUT.mkdir(parents=True, exist_ok=True)
    funds = funds_vs_index(FUNDS, raw.LM, OUT / "largemid_funds.csv")
    T.to_csv(OUT / "largemid.csv", index=False)
    Y.to_csv(OUT / "largemid_years.csv", index=False)
    pd.set_option("display.width", 250)
    print(T[["mix", "cagr", "sip_xirr", "vol", "max_dd", "worst_12m", "r5_median", "r5_worst", "r10_median", "r10_worst",
             "r5_diff_vs_two_median", "r5_diff_vs_two_maxabs", "trades"]].round(4).to_string(index=False))
    print(Y.round(3).to_string(index=False)); print("corr", round(corr, 4), {k: round(v, 4) for k, v in idx_cagr.items()})

    payload = {"start": str(start.date()), "end": str(end.date()), "mixes": {k: v[0] for k, v in MIXES.items()},
               "rows": records(T), "years": records(Y), "corr": corr, "idx_cagr": idx_cagr, "windows": list(WINDOWS),
               "rolling": rolling, "costs": COSTS, "funds": records(funds)}
    render(Path(__file__).parent / "largemid_template.html", payload, "reports/largemid/report.html")


if __name__ == "__main__":
    main()
