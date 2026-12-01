# Mix Lab

An interactive check of one question: **does a rebalanced mix of Nifty 100, Midcap 150, gold and the S&P 500 (in ₹)
do better than holding any one of them?** Open `reports/mixlab/report.html` in a browser.

The report judges a mix against four goals, each a pass/fail test against the four parts:

1. **Best return per unit of risk.** Return ÷ volatility and return ÷ worst fall beat every part.
2. **Better than its parts.** Rebalancing beats the same weights left alone, and the mix has better return per risk
   than each part in at least 60% of rolling 5- and 7-year windows.
3. **A real cushion in falls.** Smaller worst fall, milder worst 12 months and shorter time below a previous peak
   than every equity part, and no more than 60% of Nifty 100's falling months.
4. **Not much return given up, a smoother ride.** Return within 1.5 points a year of Midcap 150, at least Nifty 100's
   and Nifty 500's, and an Ulcer index (depth × length of dips) at most 55% of Nifty 100's.

All four = approved, three = approved with caveats, fewer = rejected. The page opens on equal weight (25 each), the
preset with the fewest material shortcomings over the full history; B, A and C are one click away. Thresholds live in `build.py` (`THRESHOLDS`).

You can pick any period (sliders or quick buttons), any weights and the rebalancing rule; everything is recalculated
in the browser. Market events are marked on the charts.

Charts: **⤢ Full screen** (or double-click a chart); click names in a legend to hide or show a line in every chart of
that section; log/linear switch on growth charts; hover for a crosshair and values sorted high to low; names at the
line ends. The scorecard's first chart has a **Show** picker (growth, value relative to Nifty 100, rolling 1-year
return, rolling 3-year return, volatility and return ÷ volatility, fall from peak), and clicking any row of the
side-by-side table charts that measure for every holding.

## Stress version

`reports/mixlab-stress/report.html` is the same page with a scenario switch and a side-by-side table:

- **Actual history.**
- **No gold rally after 2024:** from January 2025 gold keeps its real month-to-month moves but grows at its median
  calendar-year return of 2006–2024 (12.3% a year in rupees) instead of its actual 22.6%.
- **Rupee depreciation halved:** the same rupee ups and downs, but half the long-run fall (1.8% a year instead of
  3.6%) over the whole period; gold and the S&P 500 in rupees are repriced.
- **Both:** the rupee change first, then gold's post-2024 trend set to the median of that scenario's own history (10.3%).

Built by the same `build.py` (`scenario_set()`), from the same template.

## Files

| File | What it does |
|---|---|
| `build.py` | Prepares month-end prices after fund costs, the presets, rules, events and periods; runs the Python engine for 53 reference cases; checks the JavaScript engine matches; writes the report |
| `engine.js` | The browser engine: a port of `portfolio_sim/flows.py` (FIFO tax lots, current Indian tax, December band rebalancing) plus the metrics |
| `parity.js` | Node script `build.py` runs to compare `engine.js` with the Python engine |
| `template.html` | The report page (uses the shared stylesheet `portfolio_sim/report_base.css`) |

Run from `portfolio-sim/`:

```bash
PYTHONPATH=. python3 mixlab/build.py
```

The parity check needs Node; without it the report is still built and a warning is printed.
`tests/test_mixlab.py` runs the same check under pytest.
