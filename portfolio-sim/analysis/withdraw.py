"""Experiment 6 (for fun): the lead mix while taking money out every year.

Lead mix: equal weight Nifty 100 / Midcap 150 / Gold / S&P 500, ±5 checked each December. Each April (start of the
financial year) a withdrawal is taken by selling every holding in proportion, so the weights don't change; the gains it
realises are taxed with the rest of the year's at the next March, paid from your pocket like all tax in these reports.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/withdraw.py
Writes reports/experiments/withdraw/report.html and reports/analysis/experiment_withdraw.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from experiments import BASE, Strategy, build, prices  # noqa: E402

pct = lambda x, d=1: f"{x * 100:.{d}f}%".replace("-", "−")
L = lambda x: f"₹{x / 1e5:,.1f} L" if x >= 1e5 else f"₹{x:,.0f}"


def main():
    pm, _ = prices()
    strats = [
        Strategy("base", "Lead mix, nothing withdrawn", BASE),
        Strategy("w1", "Lead mix, withdraw 1% of the value every April", BASE, color="--c1", run_kw={"withdraw": 0.01}),
        Strategy("w1f", "Lead mix, withdraw ₹10,000 a year rising 6% a year (1% of the start)", BASE, color="--c2",
                 run_kw={"withdraw_fixed": 10_000, "withdraw_growth": 0.06}),
        Strategy("w4", "Lead mix, withdraw 4% of the value every April", BASE, color="--c3", run_kw={"withdraw": 0.04}),
        Strategy("n500w1", "Nifty 500 alone, withdraw 1% every April", {"N": 100}, ref=True, run_kw={"withdraw": 0.01}),
        Strategy("n500", "Nifty 500 index fund only", {"N": 100}, ref=True),
    ]
    R = {st.key: st.run(pm) for st in strats}

    def yearly(r):
        f = [(d, a) for d, a in r.flows if a > 0 and d != r.dates[-1]]
        return f

    def verdict(T, C, roll):
        b, w1, wf, w4, nw = (R[k] for k in ("base", "w1", "w1f", "w4", "n500w1"))
        y1, yf, y4 = yearly(w1), yearly(wf), yearly(w4)
        tot = lambda r: r.withdrawn + r.final_after_tax
        at = lambda ys, year: next(a for d, a in ys if d.year == year)
        return [
            f"<b>1% a year:</b> you'd have taken out {L(w1.withdrawn)} over {len(y1)} withdrawals (from {L(y1[0][1])} in {y1[0][0].year} to {L(y1[-1][1])} in {y1[-1][0].year}, because 1% of a growing pot grows) and still ended with {L(w1.final_after_tax)} after tax, vs {L(b.final_after_tax)} if you took nothing. Taken out plus left: {L(tot(w1))}.",
            f"<b>The return rate doesn't change</b> ({pct(T.loc['w1'].cagr, 2)} a year XIRR vs {pct(T.loc['base'].cagr, 2)}): a withdrawal is your own money coming back, not a cost, and each rupee left invested goes through the same ups and downs, so the four goals score the same. It is even a touch higher, because each year's withdrawal realises some long-term gains inside the ₹1.25 lakh a year that is tax-free. Total tax is lower ({L(w1.total_tax)} vs {L(b.total_tax)}) mainly because less is left to be taxed at the end.",
            f"<b>A fixed ₹10,000 a year rising 6% (for inflation):</b> {L(wf.withdrawn)} taken out (the last one {L(yf[-1][1])}), {L(wf.final_after_tax)} left. It starts smaller than 1% of the pot and shrinks as a share of it, since the pot grew faster than 6% a year.",
            f"<b>4% a year (the classic retirement rule, for contrast):</b> {L(w4.withdrawn)} taken out, {L(w4.final_after_tax)} left; the pot still grew from ₹10 L, because the mix made more than 4% a year after tax. The first withdrawal was {L(y4[0][1])}, the last {L(y4[-1][1])}.",
            f"<b>Same 1% from Nifty 500 alone:</b> {L(nw.withdrawn)} taken out and {L(nw.final_after_tax)} left (total {L(tot(nw))} vs {L(tot(w1))} for the mix). After the 2008 crash the yearly 1% fell from {L(at(y1, 2008))} to {L(at(y1, 2009))} with the mix ({pct(at(y1, 2009) / at(y1, 2008) - 1, 0)}) and from {L(at(yearly(nw), 2008))} to {L(at(yearly(nw), 2009))} with Nifty 500 ({pct(at(yearly(nw), 2009) / at(yearly(nw), 2008) - 1, 0)}): with a percentage rule, a smoother pot means a steadier income.",
        ]

    method = [
        "Withdrawals: each April from the second year, sold from every holding in proportion to its value, so the mix's weights stay put; the usual ±5 check each December still rebalances. Tax on the gains each sale realises is paid at the next March, from your pocket, as for all tax in these reports. The pot is never topped up.",
        "Return here is XIRR on every flow (the ₹10 lakh in, each withdrawal and each tax bill, and the final after-tax value), so it is comparable with the no-withdrawal run. Worst fall and the other risk measures use the value per unit, which withdrawals don't move.",
    ]
    T, goals = build("withdraw", "Just for fun: the lead mix while withdrawing every year",
                     "If you took 1% (or more) out of the lead mix every year, how much would you get and what would be left?",
                     strats, verdict, method, exposure_label="Share invested", promotion=False,
                     extra={"promoteNote": "<b>Promotion doesn't apply here:</b> withdrawing is a way of using the lead mix, not a different mix; the goals are the same because the value per rupee invested is the same."})
    for k, r in R.items():
        print(k, "withdrawn", round(r.withdrawn), "final", round(r.final_after_tax), "tax", round(r.total_tax), "xirr", round(r.xirr, 4))


if __name__ == "__main__":
    main()
