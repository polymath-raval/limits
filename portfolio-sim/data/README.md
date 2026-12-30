# Index data

Put one or more CSVs per index here. Recommended (Total Return Index, so dividends count):

| Role  | Index              | Suggested file names        |
|-------|--------------------|-----------------------------|
| Large | NIFTY 100          | `nifty100.csv`              |
| Mid   | NIFTY MIDCAP 150   | `midcap150.csv`             |
| Small | NIFTY SMALLCAP 250 | `smallcap250.csv`           |

## Downloading from niftyindices.com

Automatic: `python -m portfolio_sim.fetch` (from the `portfolio-sim/` folder) writes
`nifty100.csv`, `midcap150.csv` and `smallcap250.csv` here. Pass other index names to fetch those,
e.g. `python -m portfolio_sim.fetch "NIFTY 50" --start 1999-07-01`.

Manual:

1. Open https://www.niftyindices.com/reports/historical-data
2. Choose **Total Returns Index Values**, pick the index, set a date range, and click **Submit**, then download the CSV.
   The site limits each request to about a year, so download year by year (2005 → today). The loader merges
   every file that matches the glob, and duplicate dates are fine.
3. Save the files here with the names above.

Midcap 150 and Smallcap 250 history starts on **1 Apr 2005**, which is the earliest common start date.
To use Nifty 50 / Midcap 100 / Smallcap 100 instead (from 2003/04), point `--large/--mid/--small` at those files.

Any CSV with a `Date` column and a `Total Returns Index`, `Close` or `Value` column works. Dates can be
`01 Apr 2005`, `01-Apr-2005`, `01-04-2005` (day first) or `2005-04-01`.

## Global assets (rupees)

`python -m portfolio_sim.fetch --global` writes, from Yahoo Finance:

- `usdinr.csv`: USD/INR (isolated bad ticks removed)
- `sp500tr_inr.csv`: S&P 500 Total Return index (dividends reinvested) × USD/INR
- `gold_inr.csv`: COMEX gold front-month futures (USD/oz) × USD/INR. This excludes Indian import duty, so it differs from domestic gold prices.

- `msciworld_tr_inr.csv`: MSCI World net total return in INR (`python -m portfolio_sim.fetch --world`): iShares MSCI World ETF (URTH, dividends reinvested, 0.24% fee added back) from Jan 2012; before that the MSCI World price index (^990100-USD-STRD) plus a 2.4% yearly net dividend yield; times USD/INR.
- `factors/nifty500momentum50.csv`, `factors/nifty500value50.csv`: total return indices from niftyindices.com (back-calculated before their launches in Jun 2024 and Oct 2018).
- `pe_pb.csv`: daily P/E, P/B and dividend yield of Nifty 50 and Nifty 500, 2005–2026, from niftyindices.com (`/BackPage/getpepbHistoricaldataDBtoString`, same request format as the total-return endpoint in `portfolio_sim/fetch.py`). NSE switched from standalone to consolidated earnings in Apr 2021.
