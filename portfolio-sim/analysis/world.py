"""Experiment 5: MSCI World in place of the S&P 500.

Mix: Nifty 100 / Midcap 150 / Gold / MSCI World at 25% each, ±5 checked each December, against the lead mix (the same
with the S&P 500). Also: half S&P 500, half MSCI World. MSCI World (about 1,400 large and mid caps in 23 developed
markets, roughly 70% US) is net total return in rupees, built by `python -m portfolio_sim.fetch --world` (see there).

Run from portfolio-sim/:  PYTHONPATH=. python analysis/world.py
Writes reports/experiments/world/report.html and reports/analysis/experiment_world.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from experiments import BASE, Strategy, build, prices  # noqa: E402

from portfolio_sim.goals import score_mix  # noqa: E402

pct = lambda x, d=1: f"{x * 100:.{d}f}%".replace("-", "−")
pts = lambda x: f"{'+' if x >= 0 else '−'}{abs(x) * 100:.1f} pts"

WORLD = {"L": 25, "M": 25, "G": 25, "W": 25}
SPLIT = {"L": 25, "M": 25, "G": 25, "U": 12.5, "W": 12.5}
WPARTS = ["L", "M", "G", "W"]


def main():
    pm, _ = prices()
    strats = [
        Strategy("base", "Lead: Nifty 100 / Midcap 150 / Gold / S&P 500, 25 each", BASE),
        Strategy("world", "Nifty 100 / Midcap 150 / Gold / MSCI World, 25 each", WORLD, color="--c1", parts=WPARTS),
        Strategy("split", "S&P 500 and MSCI World 12.5 each, rest as the lead", SPLIT, color="--c2"),
        Strategy("w", "MSCI World alone", {"W": 100}, ref=True),
        Strategy("u", "S&P 500 alone", {"U": 100}, ref=True),
        Strategy("n500", "Nifty 500 index fund only", {"N": 100}, ref=True),
    ]
    # Cross-checks: the world mix on the lead's yardsticks (S&P 500 as a part), and the lead on MSCI World's.
    w = lambda d: {k: v / 100 for k, v in d.items()}
    cross = {"world_vs_sp": score_mix(pm, w(WORLD)), "lead_vs_world": score_mix(pm, w(BASE), parts=WPARTS)}

    def verdict(T, C, roll):
        b, x, s, wo, u = (T.loc[k] for k in ("base", "world", "split", "w", "u"))
        gfc = next(c for c in C if c["name"].startswith("2008"))["ret"]
        cov = next(c for c in C if c["name"].startswith("COVID"))["ret"]
        cor = next(c for c in C if c["name"].startswith("2024"))["ret"]
        return [
            f"<b>MSCI World instead of the S&P 500 costs return, and the ride is slightly rougher, not smoother:</b> {pct(x.cagr, 2)} a year after all tax vs {pct(b.cagr, 2)} ({pts(x.cagr - b.cagr)}); return ÷ volatility {x.per_vol:.2f} vs {b.per_vol:.2f}; worst fall {pct(x.max_dd, 0)} vs {pct(b.max_dd, 0)}; worst 12 months {pct(x.worst_12m, 0)} vs {pct(b.worst_12m, 0)}; Ulcer index {x.ulcer:.1f} vs {b.ulcer:.1f}.",
            f"<b>Why:</b> MSCI World is about 70% US already, so it moves with the S&P 500 (so it cushions no better), while the non-US 30% (Europe, Japan) lagged the US over 2006–2026. On their own in rupees: MSCI World {pct(wo.cagr, 1)} a year (worst fall {pct(wo.max_dd, 0)}), S&P 500 {pct(u.cagr, 1)} ({pct(u.max_dd, 0)}).",
            f"<b>In the crashes:</b> 2008 {pct(gfc['world'], 0)} vs {pct(gfc['base'], 0)}; COVID {pct(cov['world'], 0)} vs {pct(cov['base'], 0)}; 2024–25 correction {pct(cor['world'], 0)} vs {pct(cor['base'], 0)}.",
            f"<b>Judged on the same yardsticks:</b> against Nifty 100, Midcap 150, gold and the S&P 500 (the lead's yardsticks), the MSCI World mix meets {cross['world_vs_sp']['n_pass']}/4; against Nifty 100, Midcap 150, gold and MSCI World, the lead meets {cross['lead_vs_world']['n_pass']}/4.",
            f"<b>Half and half</b> (S&P 500 12.5, MSCI World 12.5): {pct(s.cagr, 2)} a year, return ÷ volatility {s.per_vol:.2f}, worst fall {pct(s.max_dd, 0)}.",
            f"<b>Rolling 5-year windows:</b> the MSCI World mix beat the lead in {pct(x.r5_ahead, 0)} of them (median {pct(x.r5_median)} vs {pct(b.r5_median)}, worst {pct(x.r5_worst)} vs {pct(b.r5_worst)}). The case for MSCI World is diversification if US stocks have a long bad spell (as in 2000–2009, before this history starts), not the record since 2006.",
        ]

    method = [
        "MSCI World: net total return (dividends after withholding tax) in US dollars, converted to rupees at the daily USD/INR rate. MSCI's own data isn't reachable from here, so from January 2012 it is the iShares MSCI World ETF (URTH) with dividends reinvested and its 0.24% fee added back; before that, the MSCI World price index plus a 2.4% yearly dividend yield (what URTH earned over the price index after 2012). Less 0.5% a year for costs, as for the S&P 500.",
        "For an Indian investor: through the Liberalised Remittance Scheme, an Irish-domiciled accumulating ETF such as iShares Core MSCI World (SWDA/IWDA, 0.20% a year) is the usual route; taxed like the S&P 500 here (foreign fund: slab rate within two years, 12.5% after).",
        "The MSCI World mix is judged against its own parts (Nifty 100, Midcap 150, gold, MSCI World) and against itself left untouched; the cross-check line also scores it on the S&P 500 yardsticks.",
    ]
    build("world", "MSCI World in place of the S&P 500",
          "Does swapping the S&P 500 for MSCI World (developed markets, not just the US) give a smoother ride or better return per risk?",
          strats, verdict, method, exposure_label="Share invested", own_untouched=True)
    for k, g in cross.items():
        print(k, g["passes"], round(g["mix"]["ret"], 4), round(g["mix"]["per_vol"], 3))


if __name__ == "__main__":
    main()
