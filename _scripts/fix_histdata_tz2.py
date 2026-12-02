"""Second fix: HistData changed its clock convention between Nov 2018 and Mar 2019.
  - files <= 2018: raw stamps are America/New_York local time (with US DST)
  - files >= 2019: raw stamps are Europe/Berlin local time minus 6 h (EU DST)  [already applied by fix_histdata_tz.py]
Determined from the Sunday FX open (17:00 New York) in every week where US and EU DST disagree, and from
NFP/CPI release minutes (see check_tz_windows.py, check_tz_events.py).
This script converts the <=2018 files from the EU-rule UTC back to raw and re-localizes as New York."""
import glob, os, re
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for f in sorted(glob.glob(os.path.join(ROOT, "histdata", "*", "*.csv.gz"))):
    year = int(re.search(r"_(\d{4})\.csv\.gz$", f).group(1))
    if year > 2018:
        continue
    df = pd.read_csv(f)
    utc_eu = pd.to_datetime(df.timestamp_ms_utc, unit="ms").dt.tz_localize("UTC")
    raw = utc_eu.dt.tz_convert("Europe/Berlin").dt.tz_localize(None) - pd.Timedelta(hours=6)
    utc = raw.dt.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    bad = int(utc.isna().sum())
    df["timestamp_ms_utc"] = (utc - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1)
    df = df.dropna(subset=["timestamp_ms_utc"]).astype({"timestamp_ms_utc": "int64"})
    df = df.sort_values("timestamp_ms_utc").drop_duplicates("timestamp_ms_utc")
    df.to_csv(f, index=False, compression="gzip")
    print(os.path.basename(f), len(df), "nat", bad, flush=True)
