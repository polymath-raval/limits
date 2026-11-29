"""Indian 10-year government bond total-return series.

The NIFTY 10 yr Benchmark G-Sec index (total return) starts in January 2011.
For April 2005 – December 2010 the series is rebuilt from monthly 10-year
G-Sec yields (IMF International Financial Statistics via FRED, series
INTGSBINM193N) by pricing a 10-year par bond each month:

    monthly return = coupon accrued for the month + price change of a bond
                     bought at par at last month's yield and repriced at
                     this month's yield one month later.

The rebuild is checked against the real index over Feb 2011 – May 2017, where
both exist (see ``validate``). It tracks the index's ups and downs but runs
about 2% a year higher: the benchmark index rolls into each newly issued
10-year bond and trades richer than generic yield data. So the rebuilt months
get a constant monthly drag that makes the rebuild match the real index's
return over the overlap. Days within a rebuilt month are interpolated
geometrically, which is fine for monthly-scale rebalancing but understates
day-to-day bond volatility before 2011. Treat bond results before 2011 as
approximate; the 2011+ part is the real index.
"""
from __future__ import annotations

import json

import io
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
YIELD_SERIES = "INTGSBINM193N"        # India, government bond yield, % p.a., monthly (IMF IFS)
GSEC_INDEX = "NIFTY 10 YR BENCHMARK G-SEC"


def fred_series(sid: str) -> pd.Series:
    import time
    for attempt in range(4):
        try:
            r = requests.get(FRED.format(sid=sid), timeout=60)  # FRED refuses browser-like user agents
            r.raise_for_status()
            break
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    df = pd.read_csv(io.StringIO(r.text))
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(),
                  index=pd.to_datetime(df.iloc[:, 0]), name=sid).dropna()
    return s


def bond_price(coupon: float, yld: float, years: float, freq: int = 2) -> float:
    """Clean-ish price per 100 of a bond with ``years`` to maturity (fractional periods allowed)."""
    n = years * freq
    c, y = coupon / freq, yld / freq
    if abs(y) < 1e-12:
        return 100 * (1 + c * n)
    return 100 * (c * (1 - (1 + y) ** -n) / y + (1 + y) ** -n)


def monthly_returns_from_yields(yields_pct: pd.Series, maturity: float = 10.0) -> pd.Series:
    """Total return of a constant-maturity par bond, rolled monthly."""
    y = yields_pct / 100.0
    out = {}
    for (d0, y0), (d1, y1) in zip(y.items(), list(y.items())[1:]):
        price = bond_price(y0, y1, maturity - 1 / 12)
        out[d1] = price / 100 - 1 + y0 / 12
    return pd.Series(out)


def validate(index: pd.Series, yields_pct: pd.Series) -> dict:
    """Compare rebuilt monthly returns with the real index where both exist."""
    # Yields are monthly averages, so compare with month-average index levels.
    idx_m = index.resample("MS").mean()
    real = (idx_m / idx_m.shift(1) - 1).dropna()
    rebuilt = monthly_returns_from_yields(yields_pct)
    both = pd.concat({"real": real, "rebuilt": rebuilt}, axis=1).dropna()
    yrs = len(both) / 12
    ann = lambda r: (1 + r).prod() ** (1 / yrs) - 1
    return {
        "months": len(both), "from": both.index[0].date(), "to": both.index[-1].date(),
        "real_cagr": ann(both.real), "rebuilt_cagr": ann(both.rebuilt),
        "real_vol": both.real.std() * np.sqrt(12), "rebuilt_vol": both.rebuilt.std() * np.sqrt(12),
        "corr": both.real.corr(both.rebuilt),
    }


def build_gsec(start: date, end: date, out: Path, calendar_csv: Path | None = None,
               refresh: bool = True) -> pd.Series:
    from .fetch import fetch_index
    from .data import load_series

    out.mkdir(parents=True, exist_ok=True)
    idx_path, yld_path = out / "gsec10y_index.csv", out / "gsec10y_yield_imf.csv"
    if refresh or not idx_path.exists():
        idx_df = fetch_index(GSEC_INDEX, date(2011, 1, 1), end, price=True)
        idx_df.to_csv(idx_path, index=False, date_format="%Y-%m-%d")
    index = load_series(idx_path)
    if refresh or not yld_path.exists():
        fred_series(YIELD_SERIES).rename("Close").to_frame().to_csv(
            yld_path, index_label="Date", date_format="%Y-%m-%d")
    ylds = load_series(yld_path)

    v = validate(index, ylds)
    # constant monthly drag that makes the rebuild earn what the real index earned over the overlap
    drag = (1 + v["rebuilt_cagr"]) ** (1 / 12) - (1 + v["real_cagr"]) ** (1 / 12)
    v["monthly_drag"] = drag
    print(f"Validation {v['from']} → {v['to']} ({v['months']} months): real {v['real_cagr']:.2%}/yr "
          f"vol {v['real_vol']:.2%}; rebuilt {v['rebuilt_cagr']:.2%}/yr vol {v['rebuilt_vol']:.2%}; "
          f"monthly correlation {v['corr']:.2f}; applying drag {drag * 12:.2%}/yr to 2005–2010")
    (out / "gsec10y_validation.json").write_text(json.dumps(
        {k: (str(x) if isinstance(x, date) else round(float(x), 6) if not isinstance(x, int) else x)
         for k, x in v.items()}, indent=2))

    # Rebuild Apr 2005 – Jan 2011 at month starts, then interpolate across trading days.
    first_idx_day = index.index[0]
    m = monthly_returns_from_yields(ylds.loc[pd.Timestamp(start) - pd.DateOffset(months=1):first_idx_day])
    m = m.loc[:first_idx_day] - drag
    # Average yields describe mid-month, so anchor each month's level on the 15th.
    anchors = pd.concat([pd.Series({m.index[0] - pd.DateOffset(months=1): 1.0}), (1 + m).cumprod()])
    anchors.index = anchors.index + pd.Timedelta(days=14)
    cal_src = calendar_csv or (out / "nifty100.csv")
    days = load_series(cal_src).index if Path(cal_src).exists() else pd.bdate_range(start, end)
    days = days[(days >= pd.Timestamp(start)) & (days < first_idx_day)]
    t = anchors.index.map(pd.Timestamp.toordinal).to_numpy(dtype=float)
    lv = np.log(anchors.to_numpy())
    back = pd.Series(np.exp(np.interp(days.map(pd.Timestamp.toordinal).to_numpy(dtype=float), t, lv)), index=days)
    # Scale the real index to continue from the rebuilt level on its first day.
    level_at_join = float(np.exp(np.interp(first_idx_day.toordinal(), t, lv)))
    series = pd.concat([back, index * (level_at_join / index.iloc[0])])
    series = series[~series.index.duplicated(keep="last")].loc[str(start):]
    series = 1000 * series / series.iloc[0]
    pd.DataFrame({"Date": series.index, "Close": series.round(4).to_numpy()}).to_csv(
        out / "gsec10y_tr.csv", index=False, date_format="%Y-%m-%d")
    print(f"10y G-Sec TR: {len(series)} days, {series.index[0].date()} → {series.index[-1].date()} "
          f"(rebuilt from yields before {first_idx_day.date()}) → {out / 'gsec10y_tr.csv'}")
    yr = series.groupby(series.index.year).last().pct_change().dropna() * 100
    print("Calendar-year returns: " + ", ".join(f"{y} {r:.1f}%" for y, r in yr.items()))
    return series
