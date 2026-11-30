# Task list

Running list of what's done, in progress and next. Updated as work happens.
Assumptions for planning analyses (change any time): **₹25,000 monthly SIP, 15-year horizon, ₹1.5 crore target.**

## In progress

- [ ] **Cash-flow + tax-lot engine**: monthly SIPs, FIFO tax lots, current Indian tax rules
  (short-term 20% under 12 months; long-term 12.5% with ₹1.25 lakh yearly exemption for Indian equity; gold and
  international funds taxed on their own rules), rebalancing with new money, band selling, LTCG harvesting.
- [ ] **Analysis 1: SIP with cash-flow rebalancing**: put each SIP into whichever asset is underweight vs SIP at
  target weights with band selling vs a hybrid; rolling 10- and 15-year SIP windows; XIRR, corpus, tax, trades.
- [ ] **Analysis 2: Real Indian tax rules**: rerun the rebalancing rules (every year, ±5 year-end, ±10) with real
  tax lots; test yearly harvesting of the ₹1.25 lakh LTCG exemption.
- [ ] **Analysis 3: Goal probability**: block bootstrap of joint monthly returns; chance of reaching the target and
  the range of outcomes per mix; a conservative lower-return scenario.

## Next

- [ ] Make the plain no-small-caps mix (Nifty 100 25 / Midcap 150 35 / Gold 20 / S&P 500 20, ±5 year-end) the main
  candidate in the hub and FINDINGS; mark the Refined (factor) mix as tested, not recommended.

## Backlog

- [ ] Spending phase: monthly withdrawals (SWP), safe withdrawal rate, sequence-of-returns risk.
- [ ] Real fund NAVs instead of index values for the main candidate (tracking error, gold ETF domestic price).
- [ ] Rupee stress test: S&P 500 results if the rupee stays flat against the dollar.

## Decided not to do

- Valuation-based timing (P/E bands): easy to overfit, weak evidence.
- More factor or index variants: second-order (see FINDINGS section 7).

## Done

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
