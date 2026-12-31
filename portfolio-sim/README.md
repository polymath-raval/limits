# portfolio-sim: does band rebalancing across Nifty large/mid/small caps pay off?

**Live reports:** https://polymath-raval.github.io/limits/ (published from this branch by `.github/workflows/pages.yml`)


**Results: [FINDINGS.md](FINDINGS.md)** (main) and [EXPERIMENTS.md](EXPERIMENTS.md) (tests and archive). Interactive reports: [`reports/index.html`](reports/index.html) (download the
folder and open it in a browser). Regenerate everything with `./make_reports.sh`.

Backtests a lump-sum portfolio split across three Nifty indices. The portfolio is
rebalanced only when an index drifts more than a set tolerance from its target weight,
which keeps trades (and capital-gains tax) rare.

## Code layout

```
portfolio_sim/            the package
  engine.py               original engine: daily prices, lump sum, band/calendar rebalancing, flat tax
                          (interactive India/global reports, original FINDINGS sections 1-7)
  flows.py                realistic engine: monthly prices, lump sum and/or SIP (optionally for N months), FIFO tax
                          lots, current Indian capital-gains rules (slab rate, cess, loss carry-forward), harvesting,
                          target weights that change over time
  builder.py              the portfolio builder page (reports/global), on mixlab/engine.js
  study.py                shared by every flows-based study: data sources, fund costs and tax classes, the named
                          mixes (b = chosen, a = growth, c = steady, ...), month-end prices after costs, run_mix,
                          after-tax CAGR, rolling windows, index-fund tracking checks, render()
  report_base.css         stylesheet inlined into every flows-based report (colours per mix and asset)
  data.py, fetch.py       loading and downloading index data; bonds.py, mf.py for bonds and mutual funds
  report.py, cli.py       the interactive report and the command line
analysis/                 one script per study + its HTML template; each writes reports/<study>/report.html and
                          reports/analysis/<study>*.csv
  headline.py             the hub's headline table (writes rows into reports/index.html)
mixlab/                   Mix Lab: interactive four-goal scorecard (browser engine ported from flows.py, see
                          mixlab/README.md)
analysis/trend.py, voltarget.py, sleeve.py
                          experiments kept outside the hub: reports/experiments/ (shared code in
                          analysis/experiments.py, page in analysis/experiment_template.html)
catalog.json              every report with its tier: main (hub), test or archive (experiments page);
                          tools/build_indexes.py builds both pages from it
analysis/replay.py        the lead mix played back month by month (reports/replay); tools/replay_video.js records
                          it as reports/replay/replay.mp4 (Playwright + ffmpeg)
tools/build_site.py       published copy of the hub (build/site + manifest of linked files)
tools/build_pages.py      GitHub Pages site (_site: reports + findings.html + data); deployed by
                          .github/workflows/pages.yml on every push that changes reports, FINDINGS.md or data
tests/                    engine, data and study helpers
```

Studies on the realistic engine: `sip`, `tax`, `goal`, `lumpsum_odds`, `walkforward`, `largemid`, `microcap`,
`rupee`, `headline`, `funds_compare`. Older studies (`rolling_*`, `check_frequency`, `bonds_*`, `scenarios`, `factors`,
`refined`) use the original engine and keep their own styles. Mix definitions live only in
`portfolio_sim/study.py`; scripts refer to them by key.

## Rules (original engine)

- Invest `₹1,00,000` (configurable) on the first day at the target weights, e.g. 33/33/33.
- Check drift daily (or at month-end). If any index's weight differs from its target by more than
  **±band percentage points** (default 10, so 33% → above 43% or below 23%), reset the whole portfolio to target.
- Selling realizes gains at **average cost**. A **flat tax** (default 12.5%) applies to net realized gains
  of that rebalance and is paid from the portfolio.
- Results show both the final value and the **after-tax-if-sold** value (as if you sell everything on the last
  day and pay the flat tax on remaining gains). The second is the fair comparison with buy & hold,
  which postpones tax rather than avoiding it.

Each run compares: buy & hold, bands of ±5/10/15/20/25 pts, calendar-year rebalancing, and 100% in each index.

## Usage

```bash
pip install -e .            # or just: pip install pandas numpy
python -m portfolio_sim.fetch                        # refresh data/*.csv from niftyindices.com
python -m portfolio_sim \
    --large data/nifty100.csv --mid data/midcap150.csv --small data/smallcap250.csv \
    --benchmark data/nifty500.csv --weights 33,33,34 --band 10 --tax 12.5 --initial 100000
```

Add more assets with `--asset NAME=CSV` (repeatable); weights follow the asset order. For example, with gold and
the S&P 500 in rupees:

```bash
python -m portfolio_sim.fetch --global     # S&P 500 TR, gold and USD/INR from Yahoo Finance -> data/*_inr.csv
python -m portfolio_sim \
    --large data/nifty100.csv --mid data/midcap150.csv --small data/smallcap250.csv \
    --asset "Gold=data/gold_inr.csv" --asset "S&P 500=data/sp500tr_inr.csv" --short "Large,Mid,Small,Gold,S&P" \
    --benchmark data/nifty500.csv --weights 25,25,0,25,25 --band 5 --check yearly --out reports/global
python -m portfolio_sim.builder --out reports/global   # the portfolio builder page (any holdings, any weights,
                                                       # lump sum + SIP until a date, full Indian tax; Mix Lab's
                                                       # engine, checked against flows.py with node; save a setup as A and compare it
                                                       # with any other, B, on the same dates)
```

Global assets are converted at the daily USD/INR rate and aligned to Indian trading days. Gold is COMEX futures ×
USD/INR, so it leaves out India's import duty (which ranged from 2% to 15%); Indian gold ETFs track the domestic price.

Government bonds: `python -m portfolio_sim.fetch --gsec` builds `data/gsec10y_tr.csv` (NIFTY 10 yr Benchmark G-Sec
total return from 2011; rebuilt from 10-year yields before that, corrected to match the real index). Add it with
`--asset "10y G-Sec=data/gsec10y_tr.csv" --debt "10y G-Sec" --debt-tax 30` so bond gains are taxed at your slab rate.

Mutual fund comparison: `python -m portfolio_sim.mf --out data/mf` downloads ~430 Direct-plan funds' NAVs from
mfapi.in (slow, cached), then `PYTHONPATH=. python analysis/funds_compare.py` writes `reports/funds/report.html`.
`PYTHONPATH=. python analysis/mixfunds.py` writes the interactive `reports/mixfunds/report.html` (build any mix from the
portfolio builder's holdings and rank it against the same funds; the page runs `mixlab/engine.js`).

`--demo` runs on synthetic data instead (for trying the tool; no demo report is published). See `data/README.md` for the data files.

Outputs in `reports/`:

- `report.html`: an interactive report (open it in a browser). Change weights, band, tax rate and start year,
  and the simulation re-runs live. It shows the growth chart, drift vs band, drawdowns, rolling 3/5/7/10-year
  returns, a rule comparison, a heatmap of every 10%-step mix, and the rebalance log. With `--benchmark` the chosen
  index (e.g. Nifty 500, held as buy & hold) appears alongside.
  The "What to buy in India" section lists ETFs and index funds tracking each asset (from `data/instruments.json`,
  as of Nov 2026), with the rupee amount for each at your current weights. Edit that file to update funds or
  expense ratios, or pass `--instruments ''` to leave the section out.
- `comparison.csv`: metrics for each rule.
- `rebalances.csv`: every rebalance, with weights, trades, realized gain and tax.
- `rolling_7y.csv`: after-tax CAGR for every monthly start, held 7 years (`--rolling N` to change).

Options: `--check daily|weekly|monthly`, `--cost <bps>` for trading costs, `--start/--end` dates,
`--names` for display names, `--band 0` for buy & hold.

## Not modelled (yet)

Separate STCG/LTCG rates and holding periods, the ₹1.25 L LTCG exemption, index-fund expense ratio and
tracking error, monthly SIPs, and using new money to rebalance instead of selling.

## Tests

```bash
python -m pytest
```

The browser report re-implements the engine in JavaScript. Its rule-comparison table is checked against
`comparison.csv` for the same inputs.
