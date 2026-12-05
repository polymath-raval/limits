"""The hub's top: your goal, where the lead mix stands on it, and the headline table, all on the realistic engine.

The goal (four pass/fail tests, portfolio_sim/goals.py, the same rules as Mix Lab): for an Indian investor (rupee
returns, Indian tax), a rebalanced mix should (1) have better return per unit of risk than any of its parts, (2) beat
its parts and the same mix left untouched, (3) cushion falls better than any equity part, and (4) give up little return
for a smoother curve with smaller dips.

Lead mix: equal weight Nifty 100 / Midcap 150 / Gold / S&P 500 (25 each), ±5 checked each December. Also scored: B and
A. ₹10 lakh lump sum, real Indian tax, index-fund costs, month-end prices, Apr 2005 – Nov 2026.

Writes reports/analysis/headline.csv and the blocks between <!-- goal:start/end --> and <!-- headtable:start/end -->
in reports/index.html.

Run from portfolio-sim/:  PYTHONPATH=. python analysis/headline.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from portfolio_sim.goals import THRESHOLDS, score_mix, stats
from portfolio_sim.study import OUT, mix as named, monthly_prices, run_mix, windows

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mixlab"))
from build import retrend_rupee  # noqa: E402

HUB = Path("reports/index.html")
LEAD = {"L": 25, "M": 25, "G": 25, "U": 25}
B2 = {"L": 25, "M": 20, "G": 25, "U": 30}          # B in two-fund form (same parts as the scorecard)
A = named("a").weights
PART_NAMES = {"L": "Nifty 100", "M": "Midcap 150", "G": "Gold", "U": "S&amp;P 500", "N": "Nifty 500"}
ERAS = [("2005–2012", None, "2012-12-31"), ("2013–2019", "2013-01-01", "2019-12-31"), ("2020–2026", "2020-01-01", None)]


def pct(x, d=1, plus=False):
    s = f"{abs(x) * 100:.{d}f}%"
    return ("−" if x < 0 else "+" if plus and x > 0 else "") + s


def pts(x):
    return ("−" if x < 0 else "+") + f"{abs(x) * 100:.1f} pts"


def rolling(pm, w, y=5):
    return np.array([stats(run_mix(pm, w, s, e))["ret"] for s, e in windows(pm.index, y)])


def main():
    pm = monthly_prices(("L", "M", "G", "U", "N", "FX"))
    cache = {}
    sc = {k: score_mix(pm, w, part_cache=cache) for k, w in (("lead", LEAD), ("b", B2), ("a", A))}
    lead = sc["lead"]; P = lead["parts"]; m = lead["mix"]
    eras = [(n, score_mix(pm, LEAD, s, e, part_cache=cache)) for n, s, e in ERAS]
    flat = retrend_rupee(pm, "flat")
    flat_ret = stats(run_mix(flat, LEAD))["ret"]
    r5 = {k: rolling(pm, w) for k, w in (("lead", LEAD), ("U", {"U": 100}), ("M", {"M": 100}), ("L", {"L": 100}))}
    trail_u = float((r5["lead"] < r5["U"] - 1e-9).mean()); trail_m = float((r5["lead"] < r5["M"] - 1e-9).mean())
    ahead_l = float((r5["lead"] > r5["L"] + 1e-9).mean())

    # ---------------------------------------------------------------- the goal box
    ok = lambda b: '<span class="ok">✓ Pass</span>' if b else '<span class="no">✗ Fail</span>'
    worst_eq = min(P[a]["max_dd"] for a in ("L", "M", "U"))
    rows = [
        ("1 · Best return per unit of risk", lead["passes"][0],
         f"Return ÷ volatility {m['per_vol']:.2f} vs {max(P[a]['per_vol'] for a in 'LMGU'):.2f} for the best part (S&amp;P 500); return ÷ worst fall {m['per_dd']:.2f} vs {max(P[a]['per_dd'] for a in 'LMGU'):.2f} (gold)."),
        ("2 · Better than its parts", lead["passes"][1],
         f"Better return per risk than each part in {pct(min(lead['windows'][5][a] for a in 'LMGU'), 0)}–100% of rolling 5-year windows; rebalancing beat the same mix left untouched ({pct(m['ret'])} vs {pct(lead['untouched']['ret'])} a year)."),
        ("3 · A real cushion in falls", lead["passes"][2],
         f"Worst fall {pct(m['max_dd'], 0)} vs {pct(P['L']['max_dd'], 0)} for Nifty 100 and {pct(worst_eq, 0)} for Midcap 150; worst 12 months {pct(m['worst_12m'], 0)}; at most {m['underwater']} months below a previous peak (Nifty 100: {P['L']['underwater']})."),
        ("4 · Little return given up, smoother", lead["passes"][3],
         f"{pct(m['ret'])} a year after tax vs {pct(P['M']['ret'])} for Midcap 150 ({pts(m['ret'] - P['M']['ret'])}), {pct(P['L']['ret'])} for Nifty 100 and {pct(P['N']['ret'])} for Nifty 500; dips (Ulcer index) {m['ulcer'] / P['L']['ulcer']:.0%} of Nifty 100's."),
    ]
    goal = f"""  <section class="card goal">
    <h2>Your goal</h2>
    <p>For an Indian investor (returns in rupees, after Indian tax), can a rebalanced mix of Nifty 100, Midcap 150, gold and the S&amp;P 500:</p>
    <ol class="goals-list">
      <li><b>maximise return per unit of risk</b>, better than any of its parts;</li>
      <li><b>be better than its parts</b> (and than the same mix left untouched);</li>
      <li><b>cushion falls</b> better than holding any one of the equity parts;</li>
      <li>and <b>not give up much return</b> for a smoother curve with significantly smaller dips?</li>
    </ol>
    <p class="note">Each goal is a pass/fail test (details in <a href="mixlab/report.html">Mix Lab</a>, where you can try any mix and period). Every main report and experiment is judged against these four.</p>
  </section>
  <section class="card chosen">
    <h2>Where we stand: equal weight passes all four ({lead['n_pass']}/4)</h2>
    <p class="note">Lead mix: Nifty 100 / Midcap 150 / Gold / S&amp;P 500 at 25% each, back to target each December if any is more than 5 points off. ₹10 lakh, Apr 2005 – Nov 2026, after all tax and fund costs.</p>
    <table class="scorecard"><tbody>
{"".join(f'      <tr><td class="g">{n}</td><td class="r">{ok(p)}</td><td>{t}</td></tr>{chr(10)}' for n, p, t in rows)}    </tbody></table>
    <p style="margin:12px 0 4px"><b>Where it falls short</b> (honest caveats):</p>
    <ul>
      <li><b>It wins on risk, not on raw return,</b> against the S&amp;P 500 and Midcap 150: it trailed them on return in {pct(trail_u, 0)} and {pct(trail_m, 0)} of rolling 5-year windows (but beat Nifty 100 in {pct(ahead_l, 0)}).</li>
      <li><b>Part of its edge is the falling rupee:</b> with the same rupee ups and downs but no long-run fall, it would have made {pct(flat_ret)} a year, level with Nifty 100's {pct(P['L']['ret'])}. Its cushion stays (see <a href="mixlab-stress/report.html">stress scenarios</a>).</li>
      <li><b>Not every era:</b> judged on 2005–2012, 2013–2019 and 2020–2026 separately it met {", ".join(f"{s['n_pass']}/4" for _, s in eras)} goals; in each, one part had an exceptional run (gold, the S&amp;P 500, mid caps) that no fixed mix beats.</li>
    </ul>
    <p class="note">Also scored: B (Nifty 100 25 / Midcap 150 20 / Gold 25 / S&amp;P 30, or LargeMidcap 250 45 / Gold 25 / S&amp;P 30 as three funds) {sc['b']['n_pass']}/4, {pct(sc['b']['mix']['ret'])} a year, worst fall {pct(sc['b']['mix']['max_dd'], 0)}; growth mix A (25/35/20/20) {sc['a']['n_pass']}/4. To buy: a Nifty 100 and a Midcap 150 index fund, a gold ETF, and S&amp;P 500 exposure (see the funds in <a href="global/report.html#invest">the interactive report</a>).</p>
  </section>"""

    # ---------------------------------------------------------------- the headline table
    entries = [("Lead: equal weight 25 each", sc["lead"], True), ("B: 25/20/25/30 (two-fund form)", sc["b"], False),
               ("Growth A: 25/35/20/20", sc["a"], False)]
    parts = [(PART_NAMES[a], P[a], a) for a in ("L", "M", "G", "U", "N")]
    rp = {k: rolling(pm, w) for k, w in (("b", B2), ("a", A), ("G", {"G": 100}), ("N", {"N": 100}))}
    rp.update({"lead": r5["lead"], "U": r5["U"], "M": r5["M"], "L": r5["L"]})
    keys = ["lead", "b", "a", "L", "M", "G", "U", "N"]
    body, recs = [], []
    for k, (name, s, kind) in zip(keys, [(n, x["mix"], x) for n, x, _ in entries] + [(n, x, None) for n, x, _ in parts]):
        v = rp[k]
        cells = [pct(s["ret"], 2), f"{s['per_vol']:.2f}", f"{s['per_dd']:.2f}", pct(s["max_dd"], 0), pct(s["worst_12m"], 0), f"{s['underwater']}",
                 pts(s["ret"] - P["M"]["ret"]) if k != "M" else "—", f"{s['ulcer']:.1f}", pct(float(np.median(v)), 1), pct(float(v.min()), 1, plus=True),
                 f"{kind['n_pass']}/4" if kind else "—"]
        cls = ' class="hi"' if k == "lead" else ' class="ref"' if k in ("L", "M", "G", "U", "N") else ""
        body.append(f"        <tr{cls}><td>{name}</td>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
        recs.append({"strategy": re.sub("&amp;", "&", name), **{c: s[c] for c in ("ret", "per_vol", "per_dd", "max_dd", "worst_12m", "underwater", "ulcer", "vol")},
                     "r5_median": float(np.median(v)), "r5_worst": float(v.min()), "goals": kind["n_pass"] if kind else None})
    table = f"""    <div class="table-wrap"><table class="headline sortable">
      <thead>
        <tr class="grp"><th></th><th colspan="3">Goal 1 · return per risk</th><th colspan="3">Goal 3 · cushion</th><th colspan="2">Goal 4 · given up, smoothness</th><th colspan="2">Goal 2 · rolling 5-year</th><th></th></tr>
        <tr><th>Strategy</th><th>Return a year</th><th>Return ÷ volatility</th><th>Return ÷ worst fall</th><th>Worst fall</th><th>Worst 12 months</th><th>Months below a peak</th><th>vs Midcap 150</th><th>Ulcer index</th><th>Median</th><th>Worst</th><th>Goals met</th></tr>
      </thead>
      <tbody>
{chr(10).join(body)}
      </tbody>
    </table></div>"""
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(recs).to_csv(OUT / "headline.csv", index=False)

    # ---------------------------------------------------------------- calendar years
    navs = {"lead": run_mix(pm, LEAD).nav, "b": run_mix(pm, B2).nav, "bh": run_mix(pm, LEAD, band=None).nav,
            **{a: run_mix(pm, {a: 100}).nav for a in ("L", "M", "G", "U", "N")}}
    ycols = [("lead", "Lead: equal weight"), ("bh", "Same, never rebalanced"), ("b", "B"), ("L", "Nifty 100"), ("M", "Midcap 150"),
             ("G", "Gold"), ("U", "S&amp;P 500"), ("N", "Nifty 500")]
    idx = navs["lead"].index
    ends = [d for i, d in enumerate(idx) if i == len(idx) - 1 or idx[i + 1].year != d.year]
    spans = [(idx[0] if k == 0 else ends[k - 1], e) for k, e in enumerate(ends)]
    Y = pd.DataFrame({k: [navs[k][e] / navs[k][f] - 1 for f, e in spans] for k, _ in ycols}, index=[e.year for _, e in spans])
    Y = Y.where(Y.abs() >= 0.0005, 0.0)                     # no "−0.0%"
    part = {Y.index[0]: idx[0].month != 12, Y.index[-1]: idx[-1].month != 12}
    full = [y for y in Y.index if not part.get(y)]
    parts_k = ["L", "M", "G", "U"]
    yb = []
    for y, row in Y.iterrows():
        best = row[parts_k].max()
        cells = "".join(f'<td class="{"neg " if v < 0 else ""}{"best" if k in parts_k and v == best else ""}">{pct(v)}</td>' for k, v in row.items())
        yb.append(f'        <tr><td>{y}{"*" if part.get(y) else ""}</td>{cells}</tr>')
    F = Y.loc[full]
    summ = [("Years with a loss", lambda k: f"{int((F[k] < 0).sum())} of {len(F)}"),
            ("Worst year", lambda k: f"{pct(F[k].min(), 0)} ({F[k].idxmin()})"),
            ("Best year", lambda k: f"{pct(F[k].max(), 0)} ({F[k].idxmax()})"),
            ("Years the lead did better", lambda k: "—" if k == "lead" else f"{int((F['lead'] > F[k]).sum())} of {len(F)}")]
    yb += [f'        <tr class="{"sum " if j == 0 else ""}tot"><td>{l}</td>' + "".join(f"<td>{f(k)}</td>" for k, _ in ycols) + "</tr>" for j, (l, f) in enumerate(summ)]
    years = f"""    <div class="table-wrap"><table class="years">
      <thead><tr><th>Year</th>{"".join(f"<th>{n}</th>" for _, n in ycols)}</tr></thead>
      <tbody>
{chr(10).join(yb)}
      </tbody>
    </table></div>"""
    Y.to_csv(OUT / "calendar_years.csv")

    hub = HUB.read_text(encoding="utf-8")
    if "<!-- years:start -->" not in hub:                     # first run: a new card right after the headline card
        i = hub.index("</section>", hub.index("<!-- headtable:end -->")) + len("</section>")
        hub = hub[:i] + "\n  <!-- years:start -->\n  <!-- years:end -->" + hub[i:]
    for name, block in (("goal", goal), ("headtable", table)):
        hub, n = re.subn(rf"<!-- {name}:start -->.*?<!-- {name}:end -->", lambda _: f"<!-- {name}:start -->\n{block}\n  <!-- {name}:end -->", hub, flags=re.S)
        if n != 1:
            raise SystemExit(f"{name} markers not found in reports/index.html")
    sec = f"""<!-- years:start -->
  <section class="card">
    <h2>Every calendar year</h2>
    <p class="note">How each rupee invested changed in every calendar year (December to December), before tax (tax is paid from your pocket each March in these reports). ₹10 lakh from Apr 2005, the lead mix back to target each December if any part is more than 5 points off. * = part year. Bold = the best part that year; red = a loss. Year-by-year tables for any mix and period are in <a href="mixlab/report.html">Mix Lab</a>.</p>
{years}
  </section>
  <!-- years:end -->"""
    if True:
        hub, n = re.subn(r"<!-- years:start -->.*?<!-- years:end -->", lambda _: sec, hub, flags=re.S)
    HUB.write_text(hub, encoding="utf-8")
    print(Y.round(3).to_string())
    print(pd.DataFrame(recs).round(3).to_string(index=False))
    print("lead passes", lead["passes"], "eras", [(n, s["n_pass"]) for n, s in eras], "flat rupee", round(flat_ret, 4),
          "trail U/M", round(trail_u, 2), round(trail_m, 2), "ahead L", round(ahead_l, 2))


if __name__ == "__main__":
    main()
