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

import pandas as pd
import requests

BASE = "https://www.niftyindices.com"
PAGE = BASE + "/reports/historical-data"
ENDPOINT = BASE + "/BackPage/getTotalReturnIndexString"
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


def fetch_chunk(s: requests.Session, index: str, start: date, end: date, retries: int = 3) -> list[dict]:
    fmt = lambda d: d.strftime("%d-%b-%Y")
    cinfo = {"name": index, "startDate": fmt(start), "endDate": fmt(end), "indexName": index}
    body = {"cinfo": json.dumps(cinfo).replace('"', "'")}
    for attempt in range(retries):
        r = s.post(ENDPOINT, json=body, timeout=60, headers={
            "Content-Type": "application/json; charset=UTF-8", "Origin": BASE, "Referer": PAGE})
        if r.ok and r.text.lstrip().startswith(("[", "{")):
            data = r.json()
            if isinstance(data, dict):
                data = json.loads(data.get("d") or "[]")
            return data or []
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{index} {start}..{end}: HTTP {r.status_code}, {r.text[:120]!r}")


def fetch_index(index: str, start: date, end: date, pause: float = 1.0,
                s: requests.Session | None = None) -> pd.DataFrame:
    s = s or _session()
    rows, cur = [], start
    while cur <= end:
        stop = min(cur + timedelta(days=364), end)
        rows += fetch_chunk(s, index, cur, stop)
        print(f"  {index}: {cur} → {stop} ({len(rows)} rows)", flush=True)
        cur = stop + timedelta(days=1)
        time.sleep(pause)
    df = pd.DataFrame(rows)
    if df.empty:
        raise RuntimeError(f"no data returned for {index}")
    out = pd.DataFrame({
        "Date": pd.to_datetime(df["Date"], format="%d %b %Y"),
        "Total Returns Index": pd.to_numeric(df["TotalReturnsIndex"].astype(str).str.replace(",", ""),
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
    a = p.parse_args(argv)

    targets = {i.upper(): i.lower().replace("nifty", "").replace(" ", "") or "nifty50"
               for i in a.indices} or DEFAULT_INDICES
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    s = _session()
    for name, slug in targets.items():
        df = fetch_index(name, date.fromisoformat(a.start), date.fromisoformat(a.end), a.pause, s)
        path = out / f"{slug}.csv"
        df.to_csv(path, index=False, date_format="%Y-%m-%d")
        print(f"{name}: {len(df)} days, {df.Date.iloc[0].date()} → {df.Date.iloc[-1].date()} → {path}")


if __name__ == "__main__":
    main()
