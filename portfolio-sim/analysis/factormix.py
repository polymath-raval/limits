"""Experiment 4: factor India. Replace Nifty 100 + Midcap 150 with Nifty500 Momentum 50 + Nifty500 Value 50.

Mix: 25% Nifty500 Momentum 50 / 25% Nifty500 Value 50 / 25% gold / 25% S&P 500, ±5 checked each December, against the
lead mix (equal weight Nifty 100 / Midcap 150 / Gold / S&P 500). Also: a half-and-half version (plain and factor India
side by side, in case the factors' edge fades) and the two factor indices on their own.

Both indices are back-calculated by NSE Indices to April 2005. Nifty500 Value 50 was launched in October 2018 and
Nifty500 Momentum 50 in June 2024, so most of the history is a backtest drawn up with hindsight. The report shows the
factors' edge over Nifty 500 before and after each launch, and how the real index funds have tracked them.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/factormix.py
Writes reports/experiments/factormix/report.html and reports/analysis/experiment_factormix.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from experiments import BASE, Strategy, build, prices  # noqa: E402

from portfolio_sim.goals import stats  # noqa: E402
from portfolio_sim.study import OUT, funds_vs_index, run_mix  # noqa: E402

pct = lambda x, d=1: f"{x * 100:.{d}f}%".replace("-", "−")
pts = lambda x: f"{'+' if x >= 0 else '−'}{abs(x) * 100:.1f} pts"

FACTOR = {"MO": 25, "VA": 25, "G": 25, "U": 25}
HALF = {"L": 12.5, "M": 12.5, "MO": 12.5, "VA": 12.5, "G": 25, "U": 25}
VALUE = {"VA": 50, "G": 25, "U": 25}                     # value only: Value 50 is the whole India half
VAL_L = {"L": 25, "VA": 25, "G": 25, "U": 25}            # value in place of Midcap 150, Nifty 100 kept
LAUNCH = {"VA": "2018-10-24", "MO": "2024-06-05"}       # NSE Indices launch announcements (approximate dates)
FUNDS = {"MO": {152875: "Motilal Oswal", 152881: "Nippon India", 153003: "Bandhan"},
         "VA": {151739: "UTI", 152990: "Bandhan"}}


def cagr_between(s: pd.Series, a=None, b=None) -> float:
    s = s.loc[a:b].dropna()
    return (s.iloc[-1] / s.iloc[0]) ** (365.25 / (s.index[-1] - s.index[0]).days) - 1


def main():
    pm, _ = prices()
    strats = [
        Strategy("base", "Lead: equal weight Nifty 100 / Midcap 150 / Gold / S&P 500", BASE, ref=False),
        Strategy("fv", "Momentum 50 / Value 50 / Gold / S&P 500, 25 each", FACTOR, color="--c1"),
        Strategy("half", "Half plain, half factor: N100 / Mid150 / Mom / Value 12.5 each, Gold 25, S&P 25", HALF, color="--c2"),
        Strategy("vo", "Value only: Value 50 50 / Gold 25 / S&P 500 25", VALUE, color="--c3"),
        Strategy("vl", "Nifty 100 / Value 50 / Gold / S&P 500, 25 each", VAL_L, color="--c4"),
        Strategy("mo", "Nifty500 Momentum 50 alone", {"MO": 100}, ref=True),
        Strategy("va", "Nifty500 Value 50 alone", {"VA": 100}, ref=True),
        Strategy("n500", "Nifty 500 index fund only", {"N": 100}, ref=True),
    ]

    # Before vs after launch: each factor's yearly edge over Nifty 500 (index levels after fund costs).
    launch = []
    for k, d in LAUNCH.items():
        pre = cagr_between(pm[k], None, d) - cagr_between(pm["N"], None, d)
        post = cagr_between(pm[k], d, None) - cagr_between(pm["N"], d, None)
        yrs = (pm.index[-1] - pd.Timestamp(d)).days / 365.25
        launch.append({"index": k, "launch": d, "pre_edge": pre, "post_edge": post, "post_years": yrs})
    L = {r["index"]: r for r in launch}

    # Real funds against their index (daily index levels, before our cost assumption).
    from portfolio_sim.data import load_prices
    from portfolio_sim.study import SOURCES
    daily = load_prices({k: SOURCES[k] for k in ("MO", "VA")})
    F = pd.concat([funds_vs_index(FUNDS[k], daily[k].dropna(), OUT / f"factormix_funds_{k}.csv").assign(index=k) for k in FUNDS],
                  ignore_index=True)

    # The factor mix against its own parts (goal 1 test with Momentum and Value as the parts).
    own = {k: stats(run_mix(pm, {k: 100})) for k in ("MO", "VA")}
    fvs = stats(run_mix(pm, {k: v / 100 for k, v in FACTOR.items()}))
    late = {k: {"mix": stats(run_mix(pm, {a: v / 100 for a, v in w.items()}, pd.Timestamp(LAUNCH["VA"]))),
                "n": stats(run_mix(pm, {"N": 1.0}, pd.Timestamp(LAUNCH["VA"])))} for k, w in (("fv", FACTOR), ("base", BASE), ("vo", VALUE), ("vl", VAL_L))}
    # Value is live from Oct 2018: score the value mixes (and the lead) on the four goals over that span alone.
    from portfolio_sim.goals import score_mix
    live = {k: score_mix(pm, {a: v / 100 for a, v in w.items()}, start=LAUNCH["VA"]) for k, w in (("base", BASE), ("vo", VALUE), ("vl", VAL_L))}

    def verdict(T, C, roll):
        b, f, h, mo, va, n = (T.loc[k] for k in ("base", "fv", "half", "mo", "va", "n500"))
        gfc = next(c for c in C if c["name"].startswith("2008"))["ret"]
        cov = next(c for c in C if c["name"].startswith("COVID"))["ret"]
        mf = F[F["index"] == "MO"]; vf = F[F["index"] == "VA"]
        return [
            f"<b>On the backtest, the factor mix wins on return: {pct(f.cagr, 2)} a year after all tax vs {pct(b.cagr, 2)}</b> for the lead mix ({pts(f.cagr - b.cagr)}), return ÷ volatility {f.per_vol:.2f} vs {b.per_vol:.2f}, worst fall {pct(f.max_dd, 0)} vs {pct(b.max_dd, 0)}, Ulcer index {f.ulcer:.1f} vs {b.ulcer:.1f}. 2008: {pct(gfc['fv'], 0)} vs {pct(gfc['base'], 0)}; COVID crash: {pct(cov['fv'], 0)} vs {pct(cov['base'], 0)}.",
            f"<b>Against its own parts:</b> return ÷ volatility {fvs['per_vol']:.2f} vs {own['MO']['per_vol']:.2f} for Momentum 50 and {own['VA']['per_vol']:.2f} for Value 50; worst fall {pct(fvs['max_dd'], 0)} vs {pct(own['MO']['max_dd'], 0)} and {pct(own['VA']['max_dd'], 0)}. On their own: Momentum {pct(mo.cagr, 1)} a year, Value {pct(va.cagr, 1)}, Nifty 500 {pct(n.cagr, 1)}.",
            f"<b>The big caveat: most of this is hindsight.</b> Nifty500 Momentum 50 was launched in June 2024, Value 50 in October 2018; NSE back-calculated both to 2005. Momentum's edge over Nifty 500 was {pts(L['MO']['pre_edge'])} a year before launch and {pts(L['MO']['post_edge'])} in the {L['MO']['post_years']:.1f} years since; Value's was {pts(L['VA']['pre_edge'])} before and {pts(L['VA']['post_edge'])} since ({L['VA']['post_years']:.1f} years). Factor indices tend to look best on the history they were designed on.",
            f"<b>Since Value 50's launch (Oct 2018), with live value data:</b> factor mix {pct(late['fv']['mix']['ret'])} a year, worst fall {pct(late['fv']['mix']['max_dd'], 0)}; lead mix {pct(late['base']['mix']['ret'])}, {pct(late['base']['mix']['max_dd'], 0)}; Nifty 500 {pct(late['fv']['n']['ret'])}. (Momentum's part of this period is still back-calculated until mid-2024.)",
            f"<b>Value only</b> (Value 50 at 50%, gold and the S&P 500 at 25% each): {pct(T.loc['vo'].cagr, 2)} a year, return ÷ volatility {T.loc['vo'].per_vol:.2f}, worst fall {pct(T.loc['vo'].max_dd, 0)}, worst 12 months {pct(T.loc['vo'].worst_12m, 0)}. <b>Nifty 100 + Value 50</b> (value in place of Midcap 150): {pct(T.loc['vl'].cagr, 2)}, {T.loc['vl'].per_vol:.2f}, {pct(T.loc['vl'].max_dd, 0)}.",
            "<b>On live value data only (Oct 2018 – Nov 2026), four goals:</b> " + "; ".join(f"{n} {live[k]['n_pass']}/4 ({pct(live[k]['mix']['ret'])} a year, return ÷ volatility {live[k]['mix']['per_vol']:.2f}, worst fall {pct(live[k]['mix']['max_dd'], 0)})" for k, n in (("base", "lead mix"), ("vo", "value only"), ("vl", "Nifty 100 + Value 50"))) + ". Eight years with one big crash (COVID), so a short test.",
            "<b>Real funds:</b> " + "; ".join(f"{r.amc} {'Momentum' if r.index == 'MO' else 'Value'} 50 fund {pct(r.fund_cagr)} a year since {r.since[:7]} vs the index's {pct(r.index_cagr)} ({pts(r.gap)})" for r in F.itertuples()) + f". The funds trail by about 0.4–0.9 points a year, in line with the 0.4% cost assumed here; tracking error {pct(F.tracking_error.min(), 1)}–{pct(F.tracking_error.max(), 1)} a year. Momentum funds have only existed since late 2024, through momentum's worst stretch.",
            f"<b>Half-and-half</b> (plain and factor India side by side): {pct(h.cagr, 2)} a year, return ÷ volatility {h.per_vol:.2f}, worst fall {pct(h.max_dd, 0)}: a middle path if you believe in the factors but not fully.",
            f"<b>Turnover and tax:</b> {int(f.trades)} rebalances vs {int(b.trades)}; tax paid {f.tax / 1e5:.1f} L vs {b.tax / 1e5:.1f} L. The index funds' own internal trading isn't taxed to you, but its cost shows up in the funds' tracking gap.",
        ]

    method = [
        "Factor mix: Nifty500 Momentum 50 (the 50 stocks of the Nifty 500 with the highest 6- and 12-month risk-adjusted momentum, rebuilt every six months) and Nifty500 Value 50 (the 50 cheapest on earnings, book value, sales and dividend yield, rebuilt every six months), 25% each, with gold and the S&P 500 at 25% each; back to target each December when any part is more than 5 points off.",
        "Total-return indices from niftyindices.com less 0.4% a year for each factor index fund (direct-plan expense ratios are roughly 0.3–0.5%). Both are taxed as equity.",
        "Goal 2 compares each mix with itself left untouched; goals 1, 3 and 4 use the same yardsticks as every other report (Nifty 100, Midcap 150, gold, S&P 500, Nifty 500), and the factor mix is also checked against Momentum 50 and Value 50 on their own.",
    ]
    T, goals = build("factormix", "Factor India: Nifty500 Momentum 50 + Value 50 with gold and the S&P 500",
                     "Does swapping Nifty 100 and Midcap 150 for Nifty500 Momentum 50 and Value 50 give better return per risk and smaller falls, and how much of that is hindsight?",
                     strats, verdict, method, exposure_label="Share invested", own_untouched=True,
                     extra={"launch": launch, "funds": F.to_dict("records")})
    pd.DataFrame(launch).to_csv(OUT / "experiment_factormix_launch.csv", index=False)
    print(pd.DataFrame(launch).round(4).to_string(index=False))
    print(F[["index", "amc", "since", "fund_cagr", "index_cagr", "gap", "tracking_error"]].round(4).to_string(index=False))
    print("own parts", {k: round(v["per_vol"], 2) for k, v in own.items()}, "fv", round(fvs["per_vol"], 2))
    for k, g in live.items():
        print("live", k, g["passes"], round(g["mix"]["ret"], 4), round(g["mix"]["per_vol"], 3), round(g["mix"]["max_dd"], 3), round(g["mix"]["worst_12m"], 3), "g2", g["g2"], "g3", g["g3"], "g4", g["g4"])
    print("since Oct 2018", {k: (round(v["mix"]["ret"], 4), round(v["mix"]["max_dd"], 3)) for k, v in late.items()}, round(late["fv"]["n"]["ret"], 4))


if __name__ == "__main__":
    main()
