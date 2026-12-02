"""Fix HistData UTC conversion.
Verified 2026-12-02 from US NFP releases (12:30/13:30 UTC) and the Sunday FX open: HistData stamps are
Europe/Berlin local time minus 6 h (i.e. they follow EUROPEAN daylight saving), not fixed EST.
Files were first written as stamp+5h; this rewrites them as: berlin_local = stamp + 6h -> UTC."""
import glob, os, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(glob.glob(os.path.join(ROOT, "histdata", "*", "*.csv.gz")))
for f in files:
    df = pd.read_csv(f)
    first_utc = pd.to_datetime(df.timestamp_ms_utc, unit="ms")   # = stamp + 5h
    berlin_local = first_utc + pd.Timedelta(hours=1)             # = stamp + 6h
    utc = berlin_local.dt.tz_localize("Europe/Berlin", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    bad = int(utc.isna().sum())
    df["timestamp_ms_utc"] = (utc - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1)
    df = df.dropna(subset=["timestamp_ms_utc"]).astype({"timestamp_ms_utc": "int64"})
    df = df.sort_values("timestamp_ms_utc").drop_duplicates("timestamp_ms_utc")
    df.to_csv(f, index=False, compression="gzip")
    print(os.path.basename(f), "rows", len(df), "dropped_at_dst_switch", bad, flush=True)
