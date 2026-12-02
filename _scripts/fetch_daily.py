"""Daily OHLC (Stooq blocked by JS challenge -> Yahoo Finance chart API) -> daily/<name>.csv"""
import os, time, datetime as dt
import requests, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "daily"); os.makedirs(OUT, exist_ok=True)
s = requests.Session(); s.verify = r"C:\Users\Maroun\Projects\win-roots.pem"
s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SYMS = {"SPX": "^GSPC", "NDX": "^NDX", "CL_F": "CL=F", "ZN_F": "ZN=F"}
p1 = int(dt.datetime(2010, 1, 1, tzinfo=dt.timezone.utc).timestamp()); p2 = int(time.time())
for name, sym in SYMS.items():
    r = s.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
              params={"period1": p1, "period2": p2, "interval": "1d", "events": "history"}, timeout=60)
    r.raise_for_status(); res = r.json()["chart"]["result"][0]
    tz = res["meta"].get("exchangeTimezoneName")
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({"date": pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(tz).date,
                       "open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"], "volume": q["volume"]})
    df = df.dropna(subset=["close"]).drop_duplicates("date", keep="last").sort_values("date")
    df = df[df.date < dt.date.today()]  # drop today's incomplete bar
    df.to_csv(os.path.join(OUT, f"{name}.csv"), index=False)
    print(name, sym, tz, len(df), df.date.iloc[0], df.date.iloc[-1], "bad_hl", int((df.high < df.low).sum()))
