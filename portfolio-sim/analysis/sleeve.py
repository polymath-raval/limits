"""Experiment 3: a 'safe' sleeve other than gold: arbitrage fund vs liquid fund (and 10-year government bonds, which
were dropped earlier, for reference), as 10% or 20% of the portfolio.

Base: equal weight Nifty 100 / Midcap 150 / Gold / S&P 500, ±5 checked each December. Each sleeve takes 10% or 20%
and the four parts share the rest equally. Also shown: putting that 10–20% into extra gold instead (the incumbent
cushion). Arbitrage funds are taxed as equity (12.5% after a year with the ₹1.25 lakh exemption); liquid funds and
bonds at the slab rate.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/sleeve.py
Writes reports/experiments/sleeve/report.html and reports/analysis/experiment_sleeve.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from experiments import BASE, Strategy, build  # noqa: E402

pct = lambda x, d=1: f"{x * 100:.{d}f}%".replace("-", "−")
pts = lambda x: f"{'+' if x >= 0 else '−'}{abs(x) * 100:.1f} pts"


def with_sleeve(asset: str, share: int) -> dict:
    rest = 100 - share
    mix = {a: rest / 4 for a in BASE}
    mix[asset] = mix.get(asset, 0) + share
    return mix


def main():
    strats = [Strategy("base", "Equal weight, no sleeve (base)", BASE, ref=True)]
    for share in (10, 20):
        dash = share == 10                                  # same colour per sleeve type; 10% dashed, 20% solid
        strats += [
            Strategy(f"ar{share}", f"{share}% arbitrage fund", with_sleeve("AR", share), color="--c1", dash=dash),
            Strategy(f"lq{share}", f"{share}% liquid fund", with_sleeve("LQ", share), color="--c2", dash=dash),
            Strategy(f"gs{share}", f"{share}% 10-year G-Sec", with_sleeve("GS", share), color="--c3", dash=dash),
            Strategy(f"g{share}", f"{share}% extra gold", with_sleeve("G", share), color="--c4", dash=dash),
        ]
    strats.append(Strategy("n500", "Nifty 500 index fund only", {"N": 100}, ref=True))

    def verdict(T, C, roll):
        b = T.loc["base"]
        gfc = next(c for c in C if c["name"].startswith("2008"))["ret"]
        lines = []
        for s in (10, 20):
            a, l, g, x = (T.loc[f"{k}{s}"] for k in ("ar", "lq", "gs", "g"))
            lines.append(f"<b>{s}% sleeve:</b> arbitrage {pct(a.cagr, 2)} (worst fall {pct(a.max_dd, 0)}, tax {a.tax / 1e5:.1f} L), liquid {pct(l.cagr, 2)} ({pct(l.max_dd, 0)}, tax {l.tax / 1e5:.1f} L), G-Sec {pct(g.cagr, 2)} ({pct(g.max_dd, 0)}), extra gold {pct(x.cagr, 2)} ({pct(x.max_dd, 0)}), against {pct(b.cagr, 2)} and {pct(b.max_dd, 0)} with no sleeve.")
        a20, l20, x20 = T.loc["ar20"], T.loc["lq20"], T.loc["g20"]
        lines.insert(0, f"<b>Arbitrage vs liquid: {pts(a20.cagr - l20.cagr)} a year for arbitrage at 20%</b>, the same cushion (both barely move) but taxed as equity instead of at the slab rate. The gap is the tax: the two funds earned about the same before tax.")
        lines.append(f"<b>Cash-like sleeves cushion falls, but cost return:</b> a 20% arbitrage sleeve cut the 2008 fall to {pct(gfc['ar20'], 0)} (no sleeve {pct(gfc['base'], 0)}) for {pts(a20.cagr - b.cagr)} a year. 20% more gold instead: {pct(gfc['g20'], 0)} in 2008, {pts(x20.cagr - b.cagr)} a year (helped by gold's 2005–2026 run; see the stress scenarios).")
        lines.append(f"<b>Return per risk:</b> {', '.join(f'{T.loc[k, 'name']} {T.loc[k, 'per_vol']:.2f}' for k in ('base', 'ar20', 'lq20', 'gs20', 'g20'))} (return ÷ volatility).")
        return lines

    method = [
        "Each sleeve takes 10% or 20% of the portfolio; Nifty 100, Midcap 150, gold and the S&P 500 share the rest equally ('extra gold' adds the sleeve to gold's quarter). Rebalanced back to target when any holding is more than 5 points off, checked each December.",
        "Arbitrage funds hold stocks hedged with futures, so they earn roughly short-term interest with equity taxation; liquid funds hold short-term debt and are taxed at your slab rate; the 10-year G-Sec moves with interest rates (bigger swings, slab-rate tax).",
    ]
    build("sleeve", "A safe sleeve: arbitrage fund vs liquid fund (vs bonds, vs more gold)",
          "As a 10–20% cushion next to the four parts, is an arbitrage fund (taxed like equity) better than a liquid fund, government bonds or more gold?",
          strats, verdict, method, exposure_label="Share in the four parts")


if __name__ == "__main__":
    main()
