"""Indian mutual fund NAV history from mfapi.in (AMFI data), for comparing the
backtested strategies with actively managed funds.

Universe: live, open-ended, Direct-plan Growth-option schemes in diversified
equity categories (large, mid, small, flexi, multi, large & mid, ELSS, focused,
value/contra/dividend yield) and hybrids that resemble a multi-asset mix
(aggressive hybrid, balanced advantage / dynamic asset allocation, multi-asset).
Sector/thematic funds, index funds, ETFs and fund-of-funds are left out.

Direct plans exist from 1 January 2013, so fund histories start there at the
earliest. NAVs are net of the fund's expenses. Only funds alive today are
included, so merged or closed funds (often poor performers) are missing:
survivorship bias flatters the fund side.

    python -m portfolio_sim.mf            # download/refresh into data/mf/
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

API = "https://api.mfapi.in"
KEEP = {
    "Large Cap Fund", "Large & Mid Cap Fund", "Mid Cap Fund", "Small Cap Fund", "Flexi Cap Fund",
    "Multi Cap Fund", "ELSS", "Focused Fund", "Value Fund", "Contra Fund", "Dividend Yield Fund",
    "Aggressive Hybrid Fund", "Balanced Advantage / Dynamic Asset Allocation", "Multi Asset Allocation",
}
HYBRID = {"Aggressive Hybrid Fund", "Balanced Advantage / Dynamic Asset Allocation", "Multi Asset Allocation"}


def norm_category(c: str) -> str:
    c = c.replace("Schemes", "Scheme")
    c = re.sub(r"^(Equity|Hybrid) Scheme - ", "", c).strip()
    return {
        "ELSS- Tax Saver Fund": "ELSS",
        "Balanced Advantage Fund/ Dynamic Asset Allocation": "Balanced Advantage / Dynamic Asset Allocation",
        "Dynamic Asset Allocation or Balanced Advantage": "Balanced Advantage / Dynamic Asset Allocation",
        "Multi Asset Allocation Fund": "Multi Asset Allocation",
    }.get(c, c)


def _get(path: str, retries: int = 4):
    for attempt in range(retries):
        try:
            r = requests.get(API + path, timeout=90, headers={"Accept": "application/json"})
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            if attempt == retries - 1:
                raise
            time.sleep(3 * (attempt + 1))


def universe(latest: list[dict], year: str) -> list[dict]:
    out = []
    for x in latest:
        cat = norm_category(x.get("schemeCategory") or "")
        name = (x.get("schemeName") or "").lower()
        if (x.get("date", "").endswith(year) and "Open Ended" in (x.get("schemeType") or "")
                and cat in KEEP and "direct" in name and "growth" in name
                and not re.search(r"idcw|dividend option|payout|bonus|reinvest", name)):
            out.append({"code": x["schemeCode"], "name": x["schemeName"], "house": x.get("fundHouse"),
                        "category": cat, "hybrid": cat in HYBRID})
    return out


def download(out: Path, pause: float = 0.3, year: str | None = None) -> pd.DataFrame:
    """Fetch the universe and every scheme's NAV history (cached per scheme)."""
    out.mkdir(parents=True, exist_ok=True)
    cache = out / "nav"
    cache.mkdir(exist_ok=True)
    latest = _get("/mf/latest")
    year = year or max(x["date"][-4:] for x in latest if x.get("date"))
    funds = universe(latest, year)
    print(f"{len(funds)} funds in the universe (live in {year})")
    for i, f in enumerate(funds, 1):
        path = cache / f"{f['code']}.csv"
        if not path.exists():
            data = _get(f"/mf/{f['code']}").get("data", [])
            s = pd.DataFrame(data)
            if not s.empty:
                s = pd.DataFrame({"Date": pd.to_datetime(s["date"], format="%d-%m-%Y"),
                                  "Close": pd.to_numeric(s["nav"], errors="coerce")}).dropna()
                s = s[s.Close > 0].sort_values("Date").drop_duplicates("Date")
            s.to_csv(path, index=False, date_format="%Y-%m-%d")
            time.sleep(pause)
        if i % 50 == 0:
            print(f"  {i}/{len(funds)}", flush=True)
    meta = pd.DataFrame(funds)
    meta.to_csv(out / "universe.csv", index=False)
    pack(out)
    return meta


def pack(out: Path) -> Path:
    """Combine the per-scheme cache into one compressed wide CSV (dates x scheme codes)."""
    frames = {}
    for p in sorted((out / "nav").glob("*.csv")):
        if p.stat().st_size < 30:
            continue
        s = pd.read_csv(p, parse_dates=["Date"]).set_index("Date")["Close"]
        if not s.empty:
            frames[int(p.stem)] = s
    wide = pd.DataFrame(frames).sort_index()
    path = out / "navs.csv.gz"
    wide.to_csv(path, float_format="%.4f", date_format="%Y-%m-%d", compression="gzip")
    print(f"packed {wide.shape[1]} schemes × {wide.shape[0]} days → {path} ({path.stat().st_size / 1e6:.1f} MB)")
    return path


def load_navs(out: Path, min_start: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (meta with first_date, wide NAV frame) for cached schemes."""
    meta = pd.read_csv(out / "universe.csv")
    packed = out / "navs.csv.gz"
    wide = None
    if packed.exists() and not (out / "nav").is_dir():
        wide = pd.read_csv(packed, index_col=0, parse_dates=True)
        wide.columns = wide.columns.astype(int)
    series, firsts = {}, {}
    for code in meta.code:
        if wide is not None:
            if code not in wide.columns:
                continue
            s = wide[code].dropna()
        else:
            p = out / "nav" / f"{code}.csv"
            if not p.exists() or p.stat().st_size < 30:
                continue
            s = pd.read_csv(p, parse_dates=["Date"]).set_index("Date")["Close"]
        if s.empty:
            continue
        firsts[code] = s.index[0]
        if min_start is None or s.index[0] <= pd.Timestamp(min_start):
            series[code] = s
    meta["first_date"] = meta.code.map(firsts)
    return meta, pd.DataFrame(series).sort_index()


def clean_navs(navs: pd.DataFrame, market: pd.Series, spike: float = 0.10, jump: float = 0.15,
               calm: float = 0.05) -> tuple[pd.DataFrame, dict]:
    """Fix data glitches in a wide NAV frame (dates x schemes).

    1. One-day spikes: a move larger than ``spike`` that reverses the next day
       (opposite sign, also larger than 80% of ``spike``) is treated as a bad
       print and replaced by the previous NAV.
    2. Funds that still show a single-day move larger than ``jump`` on a day the
       market (``market``, e.g. Nifty 500) moved less than ``calm`` are flagged
       as unreliable and returned in ``excluded`` with the dates.
    """
    clean = navs.copy()
    fixed = {}
    for c in clean.columns:
        s = clean[c].dropna()
        r = s.pct_change()
        bad = (r.abs() > spike) & (r.shift(-1).abs() > spike * 0.8) & (np.sign(r) != np.sign(r.shift(-1)))
        if bad.any():
            fixed[c] = [str(d.date()) for d in bad[bad].index]
            s[bad] = np.nan
            clean[c] = s.ffill().reindex(clean.index)
    mr = market.reindex(clean.index).ffill().pct_change().abs()
    excluded = {}
    for c in clean.columns:
        r = clean[c].pct_change(fill_method=None).abs()
        hits = r[(r > jump) & (mr < calm)].index
        if len(hits):
            excluded[c] = [str(d.date()) for d in hits]
    return clean, {"spikes_fixed": fixed, "excluded": excluded}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/mf")
    ap.add_argument("--pause", type=float, default=0.3)
    ap.add_argument("--pack-only", action="store_true", help="only rebuild navs.csv.gz from the cache")
    a = ap.parse_args()
    pack(Path(a.out)) if a.pack_only else download(Path(a.out), a.pause)
