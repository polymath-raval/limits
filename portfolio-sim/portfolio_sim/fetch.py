"""Download Total Return Index history from niftyindices.com.

    python -m portfolio_sim.fetch                       # the default three indices
    python -m portfolio_sim.fetch "NIFTY 50" --start 1999-07-01

The site serves at most one year per request, so the range is fetched in
yearly chunks with a pause between requests. Output: one CSV per index in
``data/`` (Date, Total Returns Index), readable by ``portfolio_sim.data``.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

BASE = "https://www.niftyindices.com"
PAGE = BASE + "/reports/historical-data"
ENDPOINT = BASE + "/BackPage/getTotalReturnIndexString"
PRICE_ENDPOINT = BASE + "/BackPage/getHistoricaldatatabletoString"   # bond indices are already total return here
DEFAULT_INDICES = {
    "NIFTY 100": "nifty100",
    "NIFTY MIDCAP 150": "midcap150",
    "NIFTY SMALLCAP 250": "smallcap250",
}
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "application/json, text/javascript, */*; q=0.01",
                      "X-Requested-With": "XMLHttpRequest"})
    s.get(PAGE, timeout=30)  # picks up the site's cookies
    return s


def fetch_chunk(s: requests.Session, index: str, start: date, end: date, retries: int = 3,
                endpoint: str = ENDPOINT) -> list[dict]:
    fmt = lambda d: d.strftime("%d-%b-%Y")
    cinfo = {"name": index, "startDate": fmt(start), "endDate": fmt(end), "indexName": index}
    body = {"cinfo": json.dumps(cinfo).replace('"', "'")}
    for attempt in range(retries):
        r = s.post(endpoint, json=body, timeout=60, headers={
            "Content-Type": "application/json; charset=UTF-8", "Origin": BASE, "Referer": PAGE})
        if r.ok and r.text.lstrip().startswith(("[", "{")):
            data = r.json()
            if isinstance(data, dict):
                data = json.loads(data.get("d") or "[]")
            return data or []
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{index} {start}..{end}: HTTP {r.status_code}, {r.text[:120]!r}")


def fetch_index(index: str, start: date, end: date, pause: float = 1.0,
                s: requests.Session | None = None, price: bool = False) -> pd.DataFrame:
    """Daily index history. ``price=True`` uses the plain historical-data call,
    which is the one that serves fixed-income indices (already total return)."""
    s = s or _session()
    rows, cur = [], start
    while cur <= end:
        stop = min(cur + timedelta(days=364), end)
        rows += fetch_chunk(s, index, cur, stop, endpoint=PRICE_ENDPOINT if price else ENDPOINT)
        print(f"  {index}: {cur} → {stop} ({len(rows)} rows)", flush=True)
        cur = stop + timedelta(days=1)
        time.sleep(pause)
    df = pd.DataFrame(rows)
    if df.empty:
        raise RuntimeError(f"no data returned for {index}")
    dcol, vcol = ("HistoricalDate", "CLOSE") if price else ("Date", "TotalReturnsIndex")
    out = pd.DataFrame({
        "Date": pd.to_datetime(df[dcol], format="%d %b %Y"),
        "Total Returns Index": pd.to_numeric(df[vcol].astype(str).str.replace(",", ""),
                                             errors="coerce"),
    }).dropna().drop_duplicates("Date").sort_values("Date")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("indices", nargs="*", help="index names as on niftyindices.com (default: Nifty 100/Midcap 150/Smallcap 250)")
    p.add_argument("--start", default="2005-04-01")
    p.add_argument("--end", default=date.today().isoformat())
    p.add_argument("--out", default="data")
    p.add_argument("--pause", type=float, default=1.0, help="seconds between requests")
    p.add_argument("--gsec", action="store_true",
                   help="build the 10-year G-Sec total-return series (index from 2011, rebuilt from yields before)")
    p.add_argument("--cached", action="store_true", help="with --gsec: reuse downloaded index/yield files")
    p.add_argument("--global", dest="glob", action="store_true",
                   help="fetch S&P 500 TR and gold in INR from Yahoo Finance instead of Nifty indices")
    p.add_argument("--world", action="store_true", help="build MSCI World net total return in INR (Yahoo; needs usdinr.csv)")
    p.add_argument("--cash", action="store_true",
                   help="fetch liquid- and arbitrage-fund NAV histories (mfapi.in) used as cash-like sleeves")
    p.add_argument("--long", action="store_true",
                   help="long history from 1995 into data/long/ (Nifty 500 TRI, call-money rate, USD/INR, S&P 500 TR, gold)")
    a = p.parse_args(argv)
    if a.long:
        fetch_long(Path(a.out), date.fromisoformat(a.end))
        return
    if a.world:
        fetch_world(date.fromisoformat(a.start), date.fromisoformat(a.end), Path(a.out))
        return
    if a.cash:
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        fetch_cash_funds(out)
        return
    if a.gsec:
        from .bonds import build_gsec
        build_gsec(date.fromisoformat(a.start), date.fromisoformat(a.end), Path(a.out), refresh=not a.cached)
        return
    if a.glob:
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        fetch_global(date.fromisoformat(a.start), date.fromisoformat(a.end), out)
        return

    targets = {i.upper(): i.lower().replace(" ", "")
               for i in a.indices} or DEFAULT_INDICES
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    s = _session()
    for name, slug in targets.items():
        df = fetch_index(name, date.fromisoformat(a.start), date.fromisoformat(a.end), a.pause, s)
        path = out / f"{slug}.csv"
        df.to_csv(path, index=False, date_format="%Y-%m-%d")
        print(f"{name}: {len(df)} days, {df.Date.iloc[0].date()} → {df.Date.iloc[-1].date()} → {path}")



# ---------------------------------------------------------------------------
# Global assets from Yahoo Finance, converted to INR
# ---------------------------------------------------------------------------
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
GLOBAL_ASSETS = {
    # slug: (yahoo symbol, description)
    "sp500tr_inr": ("^SP500TR", "S&P 500 Total Return (USD) x USD/INR"),
    "gold_inr": ("GC=F", "COMEX gold front-month (USD/oz) x USD/INR"),
}


def yahoo_daily(sym: str, start: date, end: date) -> pd.Series:
    import calendar
    p1 = calendar.timegm(start.timetuple())
    p2 = calendar.timegm((end + timedelta(days=1)).timetuple())
    r = requests.get(YAHOO.format(sym=requests.utils.quote(sym)),
                     params={"period1": p1, "period2": p2, "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose")
    vals = adj or q["close"]
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(
        res["meta"].get("exchangeTimezoneName", "UTC")).tz_localize(None).normalize()
    s = pd.Series(vals, index=idx, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")].sort_index()


def clean_fx(s: pd.Series, max_jump: float = 0.04) -> pd.Series:
    """Drop isolated bad ticks: a day that jumps > max_jump and reverts next day."""
    r = s.pct_change()
    bad = (r.abs() > max_jump) & (r.shift(-1).abs() > max_jump) & (np.sign(r) != np.sign(r.shift(-1)))
    return s[~bad.fillna(False)]


def fetch_global(start: date, end: date, out: Path) -> None:
    fx = clean_fx(yahoo_daily("INR=X", start - timedelta(days=10), end))
    fx.rename("Close").to_frame().to_csv(out / "usdinr.csv", index_label="Date", date_format="%Y-%m-%d")
    print(f"USD/INR: {len(fx)} days, {fx.index[0].date()} → {fx.index[-1].date()}")
    for slug, (sym, desc) in GLOBAL_ASSETS.items():
        usd = yahoo_daily(sym, start - timedelta(days=10), end)
        days = usd.index.union(fx.index)
        fxa = fx.reindex(days).ffill()
        inr = (usd.reindex(days).ffill() * fxa).dropna().loc[str(start):]
        inr = inr[inr.index.isin(usd.index)]          # keep the asset's own trading days
        df = pd.DataFrame({"Date": inr.index, "Close": inr.round(4).to_numpy()})
        df.to_csv(out / f"{slug}.csv", index=False, date_format="%Y-%m-%d")
        print(f"{desc}: {len(df)} days, {df.Date.iloc[0].date()} → {df.Date.iloc[-1].date()} → {out / slug}.csv")


# MSCI World net total return in INR. MSCI's own site isn't reachable, so: the iShares MSCI World ETF (URTH, dividends
# reinvested via Yahoo's adjusted close, its 0.24% fee added back) from its Jan 2012 launch, and before that the MSCI World
# price index (^990100-USD-STRD) plus a 2.4% yearly net dividend yield (URTH vs the price index averaged 2.1% a year over
# 2012-2026 after its fee; yields were if anything higher before 2012, so the early years are slightly understated).
WORLD_YIELD, URTH_FEE = 0.024, 0.0024


def fetch_world(start: date, end: date, out: Path) -> None:
    px = yahoo_daily("^990100-USD-STRD", start - timedelta(days=10), end)
    etf = yahoo_daily("URTH", date(2012, 1, 1), end)
    t = (px.index - px.index[0]).days / 365.25
    synth = px * (1 + WORLD_YIELD) ** t
    t2 = (etf.index - etf.index[0]).days / 365.25
    real = etf * (1 + URTH_FEE) ** t2
    cut = etf.index[0]
    real = real * synth.asof(cut) / real.iloc[0]
    usd = pd.concat([synth[synth.index < cut], real])
    fx = pd.read_csv(out / "usdinr.csv", parse_dates=["Date"]).set_index("Date")["Close"]
    days = usd.index.union(fx.index)
    inr = (usd.reindex(days).ffill() * fx.reindex(days).ffill()).dropna().loc[str(start):]
    inr = inr[inr.index.isin(usd.index)]
    pd.DataFrame({"Date": inr.index, "Close": inr.round(4).to_numpy()}).to_csv(out / "msciworld_tr_inr.csv", index=False, date_format="%Y-%m-%d")
    print(f"MSCI World TR (INR): {len(inr)} days, {inr.index[0].date()} → {inr.index[-1].date()}; URTH from {cut.date()}")


# ---------------------------------------------------------------------------
# Cash-like funds (mfapi.in NAVs): parking places for the trend, volatility and safe-sleeve studies
# ---------------------------------------------------------------------------
CASH_FUNDS = {
    # slug: (mfapi scheme code, description)
    "liquid_fund": (100868, "HDFC Liquid Fund - Regular Plan - Growth"),
    "arbitrage_fund": (104075, "UTI Arbitrage Fund - Regular Plan - Growth"),
}


def fetch_cash_funds(out: Path) -> None:
    for slug, (code, name) in CASH_FUNDS.items():
        r = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=60)
        r.raise_for_status()
        rows = [(pd.to_datetime(d["date"], dayfirst=True), float(d["nav"])) for d in r.json()["data"]]
        df = pd.DataFrame(rows, columns=["Date", "NAV"]).sort_values("Date").drop_duplicates("Date")
        df = df[df.NAV > 0].reset_index(drop=True)
        # unit restructurings (e.g. a face-value change that multiplies the NAV ~100x overnight) are not returns:
        # rescale the earlier history so the series is continuous
        ratio = df.NAV / df.NAV.shift(1)
        for k in df.index[(ratio > 1.5) | (ratio < 1 / 1.5)]:
            print(f"  {name}: NAV x{ratio[k]:.2f} on {df.Date[k].date()}, treated as a unit change and rescaled")
            df.loc[:k - 1, "NAV"] *= ratio[k]
        path = out / f"{slug}.csv"
        df.to_csv(path, index=False, date_format="%Y-%m-%d")
        print(f"{name}: {len(df)} days, {df.Date.iloc[0].date()} -> {df.Date.iloc[-1].date()} -> {path}")


# ---------------------------------------------------------------------------
# Long history (from 1995) for studies that need more than one market era
# ---------------------------------------------------------------------------
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={id}"
GOLD_MONTHLY = "https://raw.githubusercontent.com/datasets/gold-prices/main/data/monthly.csv"


def _fred(series: str) -> pd.DataFrame:
    from io import StringIO
    r = requests.get(FRED.format(id=series), timeout=60)
    r.raise_for_status()
    df = pd.read_csv(StringIO(r.text))
    df.columns = ["Date", "Value"]
    df["Value"] = pd.to_numeric(df["Value"], errors="coerce")
    return df.dropna()


def fetch_long(out: Path, end: date) -> None:
    """data/long/: Nifty 500 TRI from Jan 1995 (niftyindices), India call-money rate and USD/INR monthly averages (FRED,
    from the IMF/OECD), S&P 500 total return in USD from 1988 (Yahoo) and gold in USD, monthly averages (datahub.io,
    from the World Bank / LBMA)."""
    from io import StringIO
    out = out / "long"
    out.mkdir(parents=True, exist_ok=True)
    n = fetch_index("NIFTY 500", date(1995, 1, 1), date(2006, 12, 31))
    n.to_csv(out / "nifty500_tri_1995.csv", index=False, date_format="%Y-%m-%d")
    for sid, slug in (("IRSTCI01INM156N", "callmoney_in"), ("EXINUS", "usdinr_monthly")):
        _fred(sid).to_csv(out / f"{slug}.csv", index=False)
    sp = yahoo_daily("^SP500TR", date(1988, 1, 1), date(2006, 12, 31))
    sp.rename("Close").rename_axis("Date").reset_index().to_csv(out / "sp500tr_usd_1988.csv", index=False, date_format="%Y-%m-%d")
    r = requests.get(GOLD_MONTHLY, timeout=60)
    r.raise_for_status()
    g = pd.read_csv(StringIO(r.text))
    g[g.Date >= "1985-01"].to_csv(out / "gold_usd_monthly.csv", index=False)
    for f in sorted(out.glob("*.csv")):
        d = pd.read_csv(f)
        print(f"{f}: {len(d)} rows, {d.iloc[0, 0]} -> {d.iloc[-1, 0]}")


if __name__ == "__main__":
    main()

