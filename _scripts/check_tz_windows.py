"""In weeks where US and EU DST disagree, recover HistData's raw stamp of the Sunday open.
Files currently hold UTC computed with the EU rule (raw = Berlin local - 6h). Raw open stamp:
17:00 -> source followed NY DST that week; 16:00 (March window) / 18:00 (autumn window) -> source followed EU DST."""
import glob, os
import pandas as pd
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
px = pd.concat(pd.read_csv(f) for f in glob.glob(os.path.join(ROOT, "histdata", "eurusd", "*.csv.gz")))
t = pd.to_datetime(px.timestamp_ms_utc, unit="ms").sort_values().reset_index(drop=True)
opens = t[t.diff() > pd.Timedelta(hours=30)]
ny, be = ZoneInfo("America/New_York"), ZoneInfo("Europe/Berlin")
for o in opens:
    ou = o.tz_localize("UTC")
    us_dst = bool(ou.tz_convert(ny).dst()); eu_dst = bool(ou.tz_convert(be).dst())
    if us_dst != eu_dst:
        raw = (ou.tz_convert(be).tz_localize(None) - pd.Timedelta(hours=6))
        rule = "NY" if raw.hour == 17 else ("EU" if raw.hour in (16, 18) else "?")
        print(o.strftime("%Y-%m-%d %a %H:%M UTC"), "raw", raw.strftime("%H:%M"), "->", rule)
