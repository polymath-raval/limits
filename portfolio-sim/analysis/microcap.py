"""Nifty Microcap 250: alone, and as a 5–10% slice of the chosen mix B.

Microcap 250 = the 250 companies ranked 501–750 by size. The index launched recently; its history back to 2005 is
calculated by NSE, so treat pre-launch figures with care. The only index fund (Motilal Oswal) started in 2023 and
trailed its index by about 1.5% a year, which is the cost charged here (see portfolio_sim/study.py COSTS).

Mixes (±5 band checked each December, real Indian tax, index-fund costs):
  B            LargeMidcap 250 45 / Gold 25 / S&P 30
  B + micro 5  LargeMidcap 250 40 / Microcap 250 5 / Gold 25 / S&P 30
  B + micro 10 LargeMidcap 250 35 / Microcap 250 10 / Gold 25 / S&P 30
Single indices: Microcap 250, Smallcap 250, Midcap 150, LargeMidcap 250, Nifty 500.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/microcap.py
Writes reports/microcap/report.html and reports/analysis/microcap_*.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from portfolio_sim.flows import month_end_prices
from portfolio_sim.study import (DEFAULT_ASSETS, NAMES, OUT, SIP, cagr, daily_prices, funds_vs_index, mix as named,
                                 monthly_prices, records, render, risk, rolling_cagr, run_mix, share_beating,
                                 window_stats)

MIXES = {
    "b": ("Chosen B: LargeMidcap 250 45 / Gold 25 / S&P 30", named("b").weights),
    "b_mc5": ("B + micro 5: LargeMidcap 40 / Microcap 5 / Gold 25 / S&P 30", {"LM": 40, "MC": 5, "G": 25, "U": 30}),
    "b_mc10": ("B + micro 10: LargeMidcap 35 / Microcap 10 / Gold 25 / S&P 30", {"LM": 35, "MC": 10, "G": 25, "U": 30}),
    "mc": ("Microcap 250 alone", {"MC": 100}),
    "s": ("Smallcap 250 alone", {"S": 100}),
    "m": ("Midcap 150 alone", {"M": 100}),
    "lm": ("LargeMidcap 250 alone", named("lm").weights),
    "n500": ("Nifty 500 alone", named("n500").weights),
}
WINDOWS = (3, 5, 7, 10)
FUND = {151814: "Motilal Oswal"}          # Nifty Microcap 250 Index Fund, Direct Growth (mfapi.in)


def main():
    assets = (*DEFAULT_ASSETS, "MC")
    raw = daily_prices(assets)
    pm = monthly_prices(assets)
    start, end = pm.index[0], pm.index[-1]
    e24 = pm.index[pm.index <= "2024-12-31"][-1]
    OUT.mkdir(parents=True, exist_ok=True)
    F = funds_vs_index(FUND, raw.MC, OUT / "microcap_fund.csv")
    fund = records(F)[0] if len(F) else {}
    live = pm.index[pm.index >= pd.Timestamp(fund.get("since", "2023-08-01"))][0]

    rows, rolling = [], {}
    for k, (name, mix) in MIXES.items():
        r = run_mix(pm, mix)
        row = {"mix": k, "name": name, "cagr": cagr(r), "cagr_to_2024": cagr(run_mix(pm, mix, start, e24)),
               "cagr_live": cagr(run_mix(pm, mix, live, end)), "sip_xirr": run_mix(pm, mix, initial=0.0, sip=SIP).xirr,
               **risk(r)}
        rolling[k] = {}
        for y in WINDOWS:
            a = rolling_cagr(pm, mix, y)
            rolling[k][str(y)] = a.round(5).tolist()
            row.update(window_stats(a, f"r{y}"))
        rows.append(row)
    T = pd.DataFrame(rows)
    for y in WINDOWS:
        T[f"r{y}_beats_b"] = [share_beating(rolling[k][str(y)], rolling["b"][str(y)]) for k in T.mix]
        T[f"r{y}_beats_small"] = [share_beating(rolling[k][str(y)], rolling["s"][str(y)]) for k in T.mix]

    m = month_end_prices(raw).pct_change().dropna()
    corr = m[["MC", "S", "M", "LM", "N", "G", "U"]].corr().round(3)
    yr = raw[["MC", "S", "M", "LM"]].resample("YE").last().pct_change().dropna()
    Y = yr.reset_index(drop=True).assign(year=yr.index.year)
    T.to_csv(OUT / "microcap.csv", index=False)
    Y.to_csv(OUT / "microcap_years.csv", index=False)
    pd.set_option("display.width", 250)
    print(T[["mix", "cagr", "cagr_to_2024", "cagr_live", "sip_xirr", "vol", "max_dd", "worst_12m", "r5_median", "r5_worst",
             "r10_median", "r10_worst", "r5_beats_b", "r5_beats_small"]].round(3).to_string(index=False))
    print(corr); print(fund)

    payload = {"start": str(start.date()), "end": str(end.date()), "live": str(live.date()),
               "mixes": {k: v[0] for k, v in MIXES.items()}, "rows": records(T), "corr": corr.to_dict(), "names": NAMES,
               "years": records(Y), "fund": fund, "rolling": rolling, "windows": list(WINDOWS)}
    render(Path(__file__).parent / "microcap_template.html", payload, "reports/microcap/report.html")


if __name__ == "__main__":
    main()
