"""For every exact-time high-impact USD NFP/CPI release, find where the EURUSD 1-min range spike sits:
offset 0 = correct UTC, +60 = data late by 1h, -60 = early. Prints counts per (year, month)."""
import glob, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cal = pd.concat(pd.read_csv(f) for f in glob.glob(os.path.join(ROOT, "calendar", "*.csv.gz")))
ev = cal[(cal.currency == "USD") & cal.time_is_exact &
         cal.event.isin(["Non-Farm Employment Change", "CPI m/m"])].copy()
ev["t"] = pd.to_datetime(ev.datetime_utc)
px = pd.concat(pd.read_csv(f) for f in glob.glob(os.path.join(ROOT, "histdata", "eurusd", "*.csv.gz")))
px["t"] = pd.to_datetime(px.timestamp_ms_utc, unit="ms")
rng = (px.set_index("t").high - px.set_index("t").low)
rows = []
for t in ev.t:
    best, bestv = None, -1
    for off in (-60, 0, 60):
        v = rng.get(t + pd.Timedelta(minutes=off), float("nan"))
        if pd.notna(v) and v > bestv:
            best, bestv = off, v
    rows.append((t, best))
r = pd.DataFrame(rows, columns=["t", "off"]).dropna()
r["ym"] = r.t.dt.strftime("%m")
print("overall:", r.off.value_counts().to_dict())
print("by month:"); print(r.groupby("ym").off.value_counts().unstack(fill_value=0).to_string())
print("by year:"); print(r.groupby(r.t.dt.year).off.value_counts().unstack(fill_value=0).to_string())
bad = r[r.off != 0]
print("misses:"); print(bad.to_string(index=False))
