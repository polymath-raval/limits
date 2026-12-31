#!/usr/bin/env bash
# Regenerate every report and analysis table from the CSVs in data/.
# Pass --fetch to refresh the data first (niftyindices.com + Yahoo Finance).
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH=.

if [[ "${1:-}" == "--fetch" ]]; then
  python3 -m portfolio_sim.fetch
  python3 -m portfolio_sim.fetch "NIFTY 500"
  python3 -m portfolio_sim.fetch "NIFTY LargeMidcap 250"
  python3 -m portfolio_sim.fetch "NIFTY MICROCAP 250"
  python3 -m portfolio_sim.fetch --global
  python3 -m portfolio_sim.fetch --gsec
  python3 -m portfolio_sim.fetch --cash      # liquid and arbitrage fund NAVs (mfapi.in)
  python3 -m portfolio_sim.fetch --out data/factors "NIFTY200 MOMENTUM 30" "NIFTY MIDCAP150 MOMENTUM 50" \
    "NIFTY200 QUALITY 30" "NIFTY MIDCAP150 QUALITY 50" "NIFTY100 LOW VOLATILITY 30" "NIFTY200 VALUE 30" \
    "NIFTY ALPHA 50" "NIFTY ALPHA LOW-VOLATILITY 30" "NIFTY QUALITY LOW-VOLATILITY 30" \
    "NIFTY500 MULTIFACTOR MQVLV 50" "NIFTY100 EQUAL WEIGHT" "NIFTY500 MOMENTUM 50" "NIFTY500 VALUE 50"
  python3 -m portfolio_sim.fetch --world     # MSCI World net total return in INR (after --global: needs usdinr.csv)
  python3 -m portfolio_sim.fetch --long      # history from 1995 (Nifty 500 TRI, call rate, USD/INR, S&P 500, gold)
  python3 -m portfolio_sim.mf --out data/mf      # ~434 mutual fund NAV histories from mfapi.in (slow)
fi

INDIA=(--large data/nifty100.csv --mid data/midcap150.csv --small data/smallcap250.csv --benchmark data/nifty500.csv --hub ../index.html)

echo "== India only: 33/33/33, ±10 pts"
python3 -m portfolio_sim "${INDIA[@]}" --out reports/india

echo "== India + gold + S&P 500, lead mix 25/25/0/25/25, ±5 pts at year-end (CSV tables in reports/global)"
python3 -m portfolio_sim "${INDIA[@]}" \
  --asset "Gold=data/gold_inr.csv" --asset "S&P 500=data/sp500tr_inr.csv" \
  --short "Large,Mid,Small,Gold,S&P" --weights 25,25,0,25,25 --band 5 --check yearly --out reports/global
echo "== Portfolio builder (replaces reports/global/report.html): 23 holdings, any weights"
python3 -m portfolio_sim.builder --out reports/global

echo "== India + gold + S&P 500 + 10y G-Sec: 20/16/12/16/16/20, ±10 pts, bonds taxed at 30%"
python3 -m portfolio_sim "${INDIA[@]}" \
  --asset "Gold=data/gold_inr.csv" --asset "S&P 500=data/sp500tr_inr.csv" --asset "10y G-Sec=data/gsec10y_tr.csv" \
  --debt "10y G-Sec" --debt-tax 30 \
  --short "Large,Mid,Small,Gold,S&P,Bonds" --weights 20,16,12,16,16,20 --out reports/bonds


echo "== Rolling 7-year analyses (detail)"
mkdir -p reports/analysis
python3 analysis/rolling_7y_india.py
python3 analysis/rolling_7y_global.py

echo "== Rolling 3/5/7-year comparison of all strategies"
python3 analysis/rolling_windows.py

echo "== Factor indices"
python3 analysis/factors.py

echo "== SIP rebalancing (real tax rules)"
python3 analysis/sip.py

echo "== Real tax rules and harvesting"
python3 analysis/tax.py

echo "== Goal probability (block bootstrap, ~8 min)"
python3 analysis/goal.py

echo "== Lump sum return odds (~2 min)"
python3 analysis/lumpsum_odds.py

echo "== Microcaps"
python3 analysis/microcap.py

echo "== Rupee stress test"
python3 analysis/rupee.py

echo "== One India fund (LargeMidcap 250) or two"
python3 analysis/largemid.py

echo "== Allocation methods, walk-forward"
python3 analysis/walkforward.py

echo "== Refined mix"
python3 analysis/refined.py

echo "== Allocation scenarios"
python3 analysis/scenarios.py

echo "== Drift-check frequency"
python3 analysis/check_frequency.py

echo "== Adding government bonds"
python3 analysis/bonds_mix.py
python3 analysis/bonds_vs_gold.py

if [[ -f data/mf/universe.csv ]]; then
  echo "== Lead mix vs mutual funds"
  python3 analysis/funds_compare.py --nav-dir data/mf
  echo "== Your mix vs mutual funds (interactive)"
  python3 analysis/mixfunds.py
else
  echo "== Skipping mutual fund comparison: run 'python3 -m portfolio_sim.mf --out data/mf' first"
fi

echo "== Mix Lab (checks the browser engine against Python; needs node)"
python3 mixlab/build.py

echo "== Experiments (separate pages under reports/experiments/)"
python3 analysis/trend.py
python3 analysis/voltarget.py
python3 analysis/sleeve.py
python3 analysis/factormix.py
python3 analysis/world.py
python3 analysis/withdraw.py
python3 analysis/stagger.py
python3 analysis/target.py
python3 analysis/momvalue.py

echo "== Replay of the lead mix (page; the video needs node + ffmpeg: node tools/replay_video.js)"
python3 analysis/replay.py

echo "== Hub cards and the experiments page (from catalog.json)"
python3 tools/build_indexes.py

echo "== Hub headline table (real tax, fund costs)"
python3 analysis/headline.py

echo "== Published copy of the hub (build/site, not committed)"
python3 tools/build_site.py
