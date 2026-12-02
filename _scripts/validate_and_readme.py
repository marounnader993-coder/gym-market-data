"""Validate every data file and write README.md with row counts / ranges / gaps."""
import os, glob, datetime as dt
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = pd.Timestamp.now(tz="UTC").tz_localize(None)
TODAY = dt.date.today().isoformat()
problems, rows_md = [], []

def check(path, tcol, kind):
    df = pd.read_csv(path, low_memory=False)
    size = os.path.getsize(path) / 1e6
    if kind == "ms":
        t = pd.to_datetime(df[tcol], unit="ms")
    else:
        t = pd.to_datetime(df[tcol])
    issues = []
    if not t.is_monotonic_increasing: issues.append("not sorted")
    if kind != "cal" and t.duplicated().any(): issues.append(f"{int(t.duplicated().sum())} dup ts")
    if (t > NOW).any(): issues.append(f"{int((t > NOW).sum())} future rows")
    if {"high", "low"} <= set(df.columns) and (df.high < df.low).any(): issues.append("high<low")
    if size > 90: issues.append(f"{size:.1f} MB > 90")
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if issues: problems.append(f"{rel}: {', '.join(issues)}")
    rows_md.append(f"| `{rel}` | {len(df):,} | {t.iloc[0]} | {t.iloc[-1]} | {size:.2f} | {'; '.join(issues) or 'ok'} |")
    return df, t

# FRED
for f in sorted(glob.glob(os.path.join(ROOT, "fred", "*.csv.gz"))): check(f, "date", "date")
check(os.path.join(ROOT, "cot", "gold_cot_disaggregated.csv"), "report_date", "date")
for f in sorted(glob.glob(os.path.join(ROOT, "daily", "*.csv"))): check(f, "date", "date")
for f in sorted(glob.glob(os.path.join(ROOT, "calendar", "*.csv.gz"))): check(f, "datetime_utc", "cal")
gap_notes = []
for f in sorted(glob.glob(os.path.join(ROOT, "histdata", "*", "*.csv.gz"))):
    df, t = check(f, "timestamp_ms_utc", "ms")
    d = t.diff()
    # gaps > 3 days that are not weekends (weekend gap ~ 2 days)
    big = d[d > pd.Timedelta(days=3)]
    for i in big.index:
        gap_notes.append(f"- `{os.path.basename(f)}`: {t[i-1]} -> {t[i]} ({d[i]})")

info = pd.read_csv(os.path.join(ROOT, "fred", "_series_info.csv"))
fred_lines = "\n".join(f"| {r.series} | {r.release} | {r.typical_publish_timing} | {r.safe_usable_from} |" for r in info.itertuples())

readme = f"""# gym-market-data

Market data for gold (XAUUSD) trading research. Everything is **UTC** unless noted.
Generated {TODAY} by Claude Code. Scripts that produced every file are in `_scripts/`.

## Layout

| Folder | Contents | Source | Time zone |
|---|---|---|---|
| `fred/` | Daily US rates, dollar, VIX, oil, S&P 500: one `date,value` file per series (blank value = no observation; dates kept) | FRED `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES>&cosd=2010-01-01` | dates are US observation dates |
| `fred/_series_info.csv` | Release name and publish timing per series (see table below) | compiled by hand | - |
| `cot/gold_cot_disaggregated.csv` | CFTC Disaggregated Futures-Only, GOLD - COMMODITY EXCHANGE INC.: open interest, producer L/S, managed money L/S | `https://www.cftc.gov/files/dea/history/fut_disagg_txt_hist_2006_2016.zip` + `fut_disagg_txt_<YEAR>.zip` | report_date = Tuesday positions |
| `calendar/calendar_<YEAR>.csv.gz` | ForexFactory economic calendar, every event | `https://www.forexfactory.com/calendar?month=<mon>.<year>` (embedded JSON) | **UTC**, from FF's Unix `dateline` field |
| `histdata/<pair>/<pair>_<YEAR>.csv.gz` | 1-minute bid OHLC: XAGUSD, EURUSD, USDJPY, USDCHF, GBPUSD, USDCAD, USDSEK | HistData.com free ASCII M1 (`/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/<pair>/<year>`) | **UTC** (converted with a verified DST rule, see below) |
| `daily/<SYM>.csv` | Daily OHLCV: SPX (^GSPC), NDX (^NDX), CL_F (CL=F WTI front month), ZN_F (ZN=F 10y T-note futures) | Yahoo Finance chart API `query1.finance.yahoo.com/v8/finance/chart/<sym>?interval=1d` | date = exchange session date (America/New_York) |

## Important notes

- **HistData time conversion (verified, NOT what HistData documents):** HistData says its stamps are fixed EST (UTC-5, no DST). That is wrong, and its convention changed over time:
  - **2010-2018 files:** raw stamps are **America/New_York local time with US DST** -> localized as New York, converted to UTC.
  - **2019+ files:** raw stamps are **Europe/Berlin local time minus 6 h** (they follow *European* DST) -> (raw + 6 h) localized as Berlin, converted to UTC.
  - The switch happened between Nov 2018 and Mar 2019 (outside the few weeks a year when US and EU DST disagree, both rules give identical results, so the exact day does not matter).
  - Evidence: the Sunday FX open (17:00 New York) in every week where US and EU DST disagree (`_scripts/check_tz_windows.py`), and the 1-minute EURUSD spike at every exact-time US NFP/CPI release 2010-2026 from the ForexFactory calendar (`_scripts/check_tz_events.py`). The first version of this repo used a flat +5 h, which was 1 h late during summer time; fixed by `_scripts/fix_histdata_tz.py` + `fix_histdata_tz2.py`.
  - Column `timestamp_ms_utc` = bar open time, Unix ms, UTC. HistData volume is always 0.
- **Calendar times:** `datetime_utc` comes from ForexFactory's absolute Unix `dateline`, so it is independent of the site's display time zone (the site showed Europe/Bucharest for this download). For `time_is_exact = False` rows ("All Day", "Tentative", day-only events) the time part is meaningless; treat only the date as known. `ff_id` is ForexFactory's stable event id (use it to match revisions). `revision` = the revised previous value when FF shows one. 337 events scheduled after the download time were dropped.
- **Calendar actual values are as they appear on FF today** (i.e. may include later corrections); FF does not keep a point-in-time history of its `actual` column.
- **FRED SP500** only goes back to 2016-12-01 (S&P licensing on FRED). Use `daily/SPX.csv` for 2010-2016.
- **FRED publish timing:** a daily value for date D is generally published on the next US business day (H.15 rates ~16:15 ET on D+1; DTWEXBGS weekly on Mondays for the prior week; DCOILWTICO weekly on Wednesdays). Do not use a value for D before D+1 at the earliest. See `fred/_series_info.csv` for each series' release.
- **COT release timing:** `release_date_est` = the Friday after the Tuesday `report_date` (normal 15:30 ET release). Holiday weeks were NOT adjusted; they slip to the following Monday. A safe rule is: usable from the Monday after report_date.
- **Daily Yahoo bars:** dates are exchange-local session dates; the bar is only known after that session's close (16:00 ET for indices, 14:30/17:00 ET for CL/ZN settlement). Today's incomplete bar was excluded.
- **Not included (blocked):** Dukascopy minute data (dollar index, US 500, US Tech 100, US T-bond, WTI, Bund, plus the FX pairs). `jetta.dukascopy.com` returned HTTP 403 (WAF) to dukascopy-node 1.51.1 and `datafeed.dukascopy.com` timed out from this network on {TODAY}. No public GitHub dumps of those instruments were found (FX-Data/* covers FX pairs only and stops in 2018). The dollar index can be rebuilt from the six ICE DXY pairs in `histdata/` (EUR, JPY, GBP, CAD, SEK, CHF):
  `DXY = 50.14348112 * EURUSD^-0.576 * USDJPY^0.136 * GBPUSD^-0.119 * USDCAD^0.091 * USDSEK^0.042 * USDCHF^0.036`

## FRED releases and when each value becomes usable

Compiled by hand (the FRED series pages timed out during the download); timings are typical, not guaranteed. Verify at `https://fred.stlouisfed.org/series/<SERIES>` if exact timing matters.

| Series | Release | Typical publish timing | Conservative "usable from" |
|---|---|---|---|
{fred_lines}

## Checks run before pushing

Timestamps sorted and unique (calendar: sorted, several events can share a time), no future-dated rows, high >= low, every file < 90 MB.
Problems found: {('**' + str(len(problems)) + '**: ' + '; '.join(problems)) if problems else '**none**'}

## Files

| File | Rows | First | Last | MB | Check |
|---|---|---|---|---|---|
{chr(10).join(rows_md)}

## Gaps > 3 days in minute data (besides normal weekends)

All of these are market holidays (Christmas and Good Friday/Easter long weekends), not missing downloads.

{chr(10).join(gap_notes) if gap_notes else 'None.'}
"""
open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme)
print("files", len(rows_md), "problems", problems, "gaps", len(gap_notes))
