# Task list

Running list of what's done, in progress and next. Updated as work happens.
Assumptions for planning analyses (change any time): **₹25,000 monthly SIP, 15-year horizon, ₹1.5 crore target.**

## Next

- [ ] Decide whether to promote any experiment under test (trend filter, volatility targeting, safe sleeve) to main.
- [ ] US index choice inside B: S&P 500 vs Nasdaq 100 vs MSCI World, and correct S&P 500 returns for dividend
  withholding (~0.2–0.4%/yr).
- [ ] Real fund NAVs for the chosen mix B (LargeMidcap 250 fund, gold ETF domestic price, S&P 500 fund).

## Backlog

- [ ] Spending phase: monthly withdrawals (SWP), safe withdrawal rate, sequence-of-returns risk; selling down over
  several financial years to use each year's exemption.

## Decided not to do

- Valuation-based timing (P/E bands): easy to overfit, weak evidence.
- More factor or index variants: second-order (see EXPERIMENTS.md, Factor indices).

## Done

- [x] Main vs experiments: `catalog.json` lists every report with a tier (main / test / archive);
  `tools/build_indexes.py` builds the hub cards and findings and the experiments page from it. FINDINGS.md keeps the
  main topics; EXPERIMENTS.md holds tests under way and the archive. Moving a report = change its tier, rebuild.
- [x] Mix Lab stress version (`reports/mixlab-stress/report.html`): no gold rally after 2024, rupee depreciation
  halved, both. Equal weight 15.8% → 15.5% / 14.8% / 14.6% (4/4, 4/4, 4/4, 3/4); worst fall ~−32% throughout.
- [x] Mix Lab (`mixlab/`, `reports/mixlab/report.html`): four-goal scorecard for Nifty 100 / Midcap 150 / Gold / S&P 500,
  period slider, events on charts, browser engine checked against Python. Full history: B two-fund approved 4/4,
  A rejected 0/4; no fixed mix beats every part in 7-year sub-periods. Added rolling 3/5/7/10/12-year comparison,
  robustness table and a computed "where this mix falls short" panel (B: trails the S&P 500 on return in most windows;
  depends on a falling rupee). Mix Lab opens on equal weight (25 each): same return as B, fewer material shortcomings.
- [x] Code cleanup: shared `portfolio_sim/study.py` (sources, costs, named mixes, runner, rolling windows, fund
  tracking, render) and `report_base.css` for the flows-based studies; mixes named once (b/a/c); hub headline table
  generated on the realistic engine (`analysis/headline.py`); site build in `tools/build_site.py`; tests for the
  helpers. Rolling windows now always include the final month (SIP/tax window figures moved ≤0.1 pt in medians).
- [x] Rupee stress test: B 16.1% (actual) → 15.0% (rupee −2%/yr) → 13.9% (flat) → 12.7% (rupee +2%/yr); worst fall
  stays ~−31 to −34% vs −64% for India alone. A is less rupee-exposed. Report: `reports/rupee/report.html`.
- [x] Microcaps: alone −80% worst fall, not the best index; 5–10% slice in B +0.1–0.4%/yr backtested, ~+0.1 live;
  fund trails index 1.5%/yr. Skip or ≤5%. Report: `reports/microcap/report.html`.
- [x] **Decision: chosen mix B = Nifty LargeMidcap 250 45 / Gold 25 / S&P 500 30, ±5 checked each December.** Headline
  in the hub and FINDINGS; goal and lump-sum reports rerun with it; Refined (factor) mix marked tested, not recommended.
- [x] One India fund or two: Nifty LargeMidcap 250 45 / Gold 25 / S&P 30 = same result as Nifty 100 25 / Midcap 150 20
  (16.08% vs 16.09%; worst fall −31% vs −30%). Suits choice B. Report: `reports/largemid/report.html`.
- [x] Allocation methods walk-forward (no small caps): inverse volatility / risk parity / max diversification matched
  or beat 25/35/20/20 out of sample (14.8–15.4% vs 14.2%) with smaller falls (−13 to −17% vs −20%); main mix wins
  most 5-year windows; return forecasts didn't help. Report: `reports/walkforward/report.html`.
- [x] Lump-sum return odds: ₹10 lakh, main mix, 10 years: median 15.8%/yr after tax; ≥12% in 76% of futures, ≥15%
  in 55%, loss 0.2% (Nifty 500: 13.6%, 59%, 4%). Report: `reports/lumpsum/report.html`.
- [x] Analysis 3, goal probability (block bootstrap, 3,000 futures): ₹25k/month for 15 years reaches ₹1.5 Cr in ~60%
  of futures for the main mix (33% with returns 3%/yr lower; Nifty 500 alone 45%). 80% needs ~₹32–42k/month or
  20 years. Report: `reports/goal/report.html`.

- [x] Cash-flow + tax-lot engine (`portfolio_sim/flows.py`): SIPs, FIFO lots, current Indian tax rules, harvesting.
- [x] Analysis 1, SIP rebalancing: selling at ±5 each December beat sending new money to the underweight asset
  (14.89% vs 14.38% after tax; won in 84–98% of SIP windows). Report: `reports/sip/report.html`.
- [x] Analysis 2, real tax rules: flat 12.5% was within 0.2%/yr; rule ranking holds; harvesting the ₹1.25 lakh
  exemption always helps but modestly (+0.1–0.2%/yr). Report: `reports/tax/report.html`.
- [x] Band-rebalancing backtest of Nifty 100 / Midcap 150 / Smallcap 250 (2005–2026), interactive reports.
- [x] Research on rebalancing; India-only result: rebalancing barely matters (correlations 0.86–0.97).
- [x] Gold + S&P 500 (in ₹): rebalancing pays; 5-asset mix.
- [x] Rolling 3/5/7-year windows; short-term table merged into the hub's headline results; sortable tables.
- [x] Indian ETFs/index funds per asset in every report (`data/instruments.json`).
- [x] Government bonds: tested, dropped (gold did the same job better).
- [x] Drift-check frequency (daily / month / quarter / year-end): ±5 checked at year-end chosen; quarterly rejected.
- [x] Strategies vs 431 active mutual funds.
- [x] Five allocation scenarios with research and stress tests.
- [x] Factor indices (11 NSE indices) and a refined factor mix: modest, mostly backtested edge; not needed.
- [x] Published hub: https://claude.ai/artifact/PqKvEvrTTvN38MtGY7ifKx
