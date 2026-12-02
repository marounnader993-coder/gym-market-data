# gym-market-data

Market data for gold (XAUUSD) trading research. Everything is **UTC** unless noted.
Generated 2026-12-02 by Claude Code. Scripts that produced every file are in `_scripts/`.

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
- **Not included (blocked):** Dukascopy minute data (dollar index, US 500, US Tech 100, US T-bond, WTI, Bund, plus the FX pairs). `jetta.dukascopy.com` returned HTTP 403 (WAF) to dukascopy-node 1.51.1 and `datafeed.dukascopy.com` timed out from this network on 2026-12-02. No public GitHub dumps of those instruments were found (FX-Data/* covers FX pairs only and stops in 2018). The dollar index can be rebuilt from the six ICE DXY pairs in `histdata/` (EUR, JPY, GBP, CAD, SEK, CHF):
  `DXY = 50.14348112 * EURUSD^-0.576 * USDJPY^0.136 * GBPUSD^-0.119 * USDCAD^0.091 * USDSEK^0.042 * USDCHF^0.036`

## FRED releases and when each value becomes usable

Compiled by hand (the FRED series pages timed out during the download); timings are typical, not guaranteed. Verify at `https://fred.stlouisfed.org/series/<SERIES>` if exact timing matters.

| Series | Release | Typical publish timing | Conservative "usable from" |
|---|---|---|---|
| DFII10 | H.15 Selected Interest Rates (Federal Reserve) | Value for date D posted ~16:15 ET on next business day D+1 | D+1 17:00 ET |
| DGS10 | H.15 Selected Interest Rates (Federal Reserve) | Value for date D posted ~16:15 ET on D+1 | D+1 17:00 ET |
| DGS2 | H.15 Selected Interest Rates (Federal Reserve) | Value for date D posted ~16:15 ET on D+1 | D+1 17:00 ET |
| DGS3MO | H.15 Selected Interest Rates (Federal Reserve) | Value for date D posted ~16:15 ET on D+1 | D+1 17:00 ET |
| T10YIE | Interest Rate Spreads (derived by FRED from H.15) | Same timing as its H.15 inputs: D+1 afternoon ET | D+1 17:00 ET |
| DTWEXBGS | H.10 Foreign Exchange Rates (Federal Reserve) | Weekly: Monday afternoon ET for the prior week's daily values | Monday after the week ends 17:00 ET |
| VIXCLS | CBOE Volatility Index (Cboe via FRED) | Close of date D, on FRED next morning | D+1 09:00 ET (VIX close itself is known at D 16:15 ET) |
| DCOILWTICO | Spot Prices (EIA) | Weekly, usually Wednesday, covering prior days; can lag ~1 week | D+8 (conservative) |
| SP500 | S&P 500 (S&P Dow Jones Indices via FRED) | Close of date D, on FRED next morning; history limited to last ~10 years | D+1 09:00 ET (close known at D 16:00 ET) |

## Checks run before pushing

Timestamps sorted and unique (calendar: sorted, several events can share a time), no future-dated rows, high >= low, every file < 90 MB.
Problems found: **none**

## Files

| File | Rows | First | Last | MB | Check |
|---|---|---|---|---|---|
| `fred/DCOILWTICO.csv.gz` | 4,407 | 2010-01-04 00:00:00 | 2026-11-24 00:00:00 | 0.02 | ok |
| `fred/DFII10.csv.gz` | 4,411 | 2010-01-04 00:00:00 | 2026-11-30 00:00:00 | 0.02 | ok |
| `fred/DGS10.csv.gz` | 4,411 | 2010-01-04 00:00:00 | 2026-11-30 00:00:00 | 0.02 | ok |
| `fred/DGS2.csv.gz` | 4,411 | 2010-01-04 00:00:00 | 2026-11-30 00:00:00 | 0.02 | ok |
| `fred/DGS3MO.csv.gz` | 4,411 | 2010-01-04 00:00:00 | 2026-11-30 00:00:00 | 0.01 | ok |
| `fred/DTWEXBGS.csv.gz` | 4,410 | 2010-01-04 00:00:00 | 2026-11-27 00:00:00 | 0.03 | ok |
| `fred/SP500.csv.gz` | 2,608 | 2016-12-01 00:00:00 | 2026-11-30 00:00:00 | 0.02 | ok |
| `fred/T10YIE.csv.gz` | 4,411 | 2010-01-04 00:00:00 | 2026-11-30 00:00:00 | 0.02 | ok |
| `fred/VIXCLS.csv.gz` | 4,411 | 2010-01-04 00:00:00 | 2026-11-30 00:00:00 | 0.02 | ok |
| `cot/gold_cot_disaggregated.csv` | 882 | 2010-01-05 00:00:00 | 2026-11-24 00:00:00 | 0.05 | ok |
| `daily/CL_F.csv` | 4,254 | 2010-01-04 00:00:00 | 2026-12-01 00:00:00 | 0.39 | ok |
| `daily/NDX.csv` | 4,254 | 2010-01-04 00:00:00 | 2026-12-01 00:00:00 | 0.37 | ok |
| `daily/SPX.csv` | 4,254 | 2010-01-04 00:00:00 | 2026-12-01 00:00:00 | 0.38 | ok |
| `daily/ZN_F.csv` | 4,253 | 2010-01-04 00:00:00 | 2026-12-01 00:00:00 | 0.26 | ok |
| `calendar/calendar_2010.csv.gz` | 4,525 | 2010-01-01 00:00:00 | 2010-12-31 07:00:00 | 0.08 | ok |
| `calendar/calendar_2011.csv.gz` | 4,537 | 2011-01-01 01:00:00 | 2011-12-30 11:00:00 | 0.08 | ok |
| `calendar/calendar_2012.csv.gz` | 4,484 | 2012-01-01 01:00:00 | 2012-12-31 21:00:00 | 0.08 | ok |
| `calendar/calendar_2013.csv.gz` | 4,512 | 2013-01-01 00:00:00 | 2013-12-31 22:00:00 | 0.08 | ok |
| `calendar/calendar_2014.csv.gz` | 4,469 | 2014-01-01 00:00:00 | 2014-12-31 21:00:00 | 0.07 | ok |
| `calendar/calendar_2015.csv.gz` | 4,531 | 2015-01-01 00:00:00 | 2015-12-31 21:00:00 | 0.08 | ok |
| `calendar/calendar_2016.csv.gz` | 4,583 | 2016-01-01 00:00:00 | 2016-12-30 14:45:00 | 0.08 | ok |
| `calendar/calendar_2017.csv.gz` | 4,675 | 2017-01-01 01:00:00 | 2017-12-31 21:00:00 | 0.08 | ok |
| `calendar/calendar_2018.csv.gz` | 4,662 | 2018-01-01 00:00:00 | 2018-12-31 21:00:00 | 0.08 | ok |
| `calendar/calendar_2019.csv.gz` | 4,692 | 2019-01-01 00:00:00 | 2019-12-31 21:30:00 | 0.08 | ok |
| `calendar/calendar_2020.csv.gz` | 4,811 | 2020-01-01 00:00:00 | 2020-12-31 21:00:00 | 0.09 | ok |
| `calendar/calendar_2021.csv.gz` | 4,798 | 2021-01-01 00:00:00 | 2021-12-31 07:02:00 | 0.09 | ok |
| `calendar/calendar_2022.csv.gz` | 4,790 | 2022-01-02 20:00:00 | 2022-12-31 01:30:00 | 0.09 | ok |
| `calendar/calendar_2023.csv.gz` | 4,829 | 2023-01-01 20:00:00 | 2023-12-31 21:00:00 | 0.09 | ok |
| `calendar/calendar_2024.csv.gz` | 4,918 | 2024-01-01 00:00:00 | 2024-12-31 21:30:00 | 0.09 | ok |
| `calendar/calendar_2025.csv.gz` | 5,056 | 2025-01-01 00:00:00 | 2025-12-31 21:00:00 | 0.09 | ok |
| `calendar/calendar_2026.csv.gz` | 4,788 | 2026-01-01 00:00:00 | 2026-12-02 10:05:00 | 0.08 | ok |
| `histdata/eurusd/eurusd_2010.csv.gz` | 352,320 | 2010-01-03 22:00:00 | 2010-12-31 19:58:00 | 2.28 | ok |
| `histdata/eurusd/eurusd_2011.csv.gz` | 358,369 | 2011-01-02 22:00:00 | 2011-12-30 21:58:00 | 2.45 | ok |
| `histdata/eurusd/eurusd_2012.csv.gz` | 372,161 | 2012-01-02 07:00:00 | 2012-12-31 21:58:00 | 3.50 | ok |
| `histdata/eurusd/eurusd_2013.csv.gz` | 370,611 | 2013-01-01 22:00:00 | 2013-12-31 20:59:00 | 3.37 | ok |
| `histdata/eurusd/eurusd_2014.csv.gz` | 366,477 | 2014-01-01 22:00:00 | 2014-12-31 21:59:00 | 3.16 | ok |
| `histdata/eurusd/eurusd_2015.csv.gz` | 372,210 | 2015-01-01 18:00:00 | 2015-12-31 21:58:00 | 3.52 | ok |
| `histdata/eurusd/eurusd_2016.csv.gz` | 372,679 | 2016-01-03 22:00:00 | 2016-12-30 21:58:00 | 3.40 | ok |
| `histdata/eurusd/eurusd_2017.csv.gz` | 371,635 | 2017-01-02 07:00:00 | 2017-12-29 21:57:00 | 3.33 | ok |
| `histdata/eurusd/eurusd_2018.csv.gz` | 372,607 | 2018-01-01 22:00:00 | 2018-12-31 21:59:00 | 3.39 | ok |
| `histdata/eurusd/eurusd_2019.csv.gz` | 372,470 | 2019-01-01 22:02:00 | 2019-12-31 21:59:00 | 3.13 | ok |
| `histdata/eurusd/eurusd_2020.csv.gz` | 372,275 | 2020-01-01 22:00:00 | 2020-12-31 21:58:00 | 3.37 | ok |
| `histdata/eurusd/eurusd_2021.csv.gz` | 369,442 | 2021-01-03 22:00:00 | 2021-12-31 21:58:00 | 3.21 | ok |
| `histdata/eurusd/eurusd_2022.csv.gz` | 372,805 | 2022-01-02 22:03:00 | 2022-12-30 21:58:00 | 3.49 | ok |
| `histdata/eurusd/eurusd_2023.csv.gz` | 322,578 | 2023-01-01 22:04:00 | 2023-12-29 21:58:00 | 2.88 | ok |
| `histdata/eurusd/eurusd_2024.csv.gz` | 372,379 | 2024-01-01 22:00:00 | 2024-12-31 21:58:00 | 3.18 | ok |
| `histdata/eurusd/eurusd_2025.csv.gz` | 372,024 | 2025-01-01 22:00:00 | 2025-12-31 21:57:00 | 3.39 | ok |
| `histdata/eurusd/eurusd_2026.csv.gz` | 323,489 | 2026-01-01 22:04:00 | 2026-11-13 21:58:00 | 2.84 | ok |
| `histdata/gbpusd/gbpusd_2010.csv.gz` | 348,663 | 2010-01-03 22:00:00 | 2010-12-31 19:59:00 | 2.32 | ok |
| `histdata/gbpusd/gbpusd_2011.csv.gz` | 349,323 | 2011-01-02 22:00:00 | 2011-12-30 21:58:00 | 2.34 | ok |
| `histdata/gbpusd/gbpusd_2012.csv.gz` | 371,796 | 2012-01-02 07:00:00 | 2012-12-31 21:58:00 | 3.45 | ok |
| `histdata/gbpusd/gbpusd_2013.csv.gz` | 370,762 | 2013-01-01 22:00:00 | 2013-12-31 20:59:00 | 3.44 | ok |
| `histdata/gbpusd/gbpusd_2014.csv.gz` | 368,916 | 2014-01-01 22:00:00 | 2014-12-31 21:58:00 | 3.28 | ok |
| `histdata/gbpusd/gbpusd_2015.csv.gz` | 372,231 | 2015-01-01 18:01:00 | 2015-12-31 21:58:00 | 3.50 | ok |
| `histdata/gbpusd/gbpusd_2016.csv.gz` | 372,480 | 2016-01-03 22:00:00 | 2016-12-30 21:57:00 | 3.58 | ok |
| `histdata/gbpusd/gbpusd_2017.csv.gz` | 371,204 | 2017-01-02 07:00:00 | 2017-12-29 21:57:00 | 3.39 | ok |
| `histdata/gbpusd/gbpusd_2018.csv.gz` | 372,261 | 2018-01-01 22:00:00 | 2018-12-31 21:58:00 | 3.45 | ok |
| `histdata/gbpusd/gbpusd_2019.csv.gz` | 372,336 | 2019-01-01 22:06:00 | 2019-12-31 21:58:00 | 3.39 | ok |
| `histdata/gbpusd/gbpusd_2020.csv.gz` | 372,997 | 2020-01-01 22:02:00 | 2020-12-31 21:58:00 | 3.58 | ok |
| `histdata/gbpusd/gbpusd_2021.csv.gz` | 370,338 | 2021-01-03 22:00:00 | 2021-12-31 21:58:00 | 3.38 | ok |
| `histdata/gbpusd/gbpusd_2022.csv.gz` | 372,434 | 2022-01-02 22:01:00 | 2022-12-30 21:58:00 | 3.61 | ok |
| `histdata/gbpusd/gbpusd_2023.csv.gz` | 322,407 | 2023-01-01 23:04:00 | 2023-12-29 21:58:00 | 3.01 | ok |
| `histdata/gbpusd/gbpusd_2024.csv.gz` | 372,047 | 2024-01-01 22:00:00 | 2024-12-31 21:58:00 | 3.32 | ok |
| `histdata/gbpusd/gbpusd_2025.csv.gz` | 371,031 | 2025-01-01 22:01:00 | 2025-12-31 21:57:00 | 3.44 | ok |
| `histdata/gbpusd/gbpusd_2026.csv.gz` | 323,206 | 2026-01-01 22:00:00 | 2026-11-13 21:58:00 | 2.94 | ok |
| `histdata/usdcad/usdcad_2010.csv.gz` | 325,765 | 2010-01-03 22:00:00 | 2010-12-31 19:57:00 | 1.99 | ok |
| `histdata/usdcad/usdcad_2011.csv.gz` | 321,834 | 2011-01-02 22:00:00 | 2011-12-30 21:58:00 | 1.99 | ok |
| `histdata/usdcad/usdcad_2012.csv.gz` | 367,869 | 2012-01-02 07:00:00 | 2012-12-31 21:58:00 | 3.20 | ok |
| `histdata/usdcad/usdcad_2013.csv.gz` | 364,836 | 2013-01-01 22:00:00 | 2013-12-31 20:58:00 | 3.06 | ok |
| `histdata/usdcad/usdcad_2014.csv.gz` | 358,110 | 2014-01-01 22:00:00 | 2014-12-31 21:58:00 | 3.03 | ok |
| `histdata/usdcad/usdcad_2015.csv.gz` | 368,537 | 2015-01-01 18:01:00 | 2015-12-31 21:58:00 | 3.41 | ok |
| `histdata/usdcad/usdcad_2016.csv.gz` | 369,715 | 2016-01-03 22:00:00 | 2016-12-30 21:57:00 | 3.51 | ok |
| `histdata/usdcad/usdcad_2017.csv.gz` | 366,222 | 2017-01-02 07:00:00 | 2017-12-29 21:58:00 | 3.30 | ok |
| `histdata/usdcad/usdcad_2018.csv.gz` | 367,942 | 2018-01-01 22:00:00 | 2018-12-31 21:58:00 | 3.33 | ok |
| `histdata/usdcad/usdcad_2019.csv.gz` | 372,245 | 2019-01-01 22:06:00 | 2019-12-31 21:58:00 | 3.18 | ok |
| `histdata/usdcad/usdcad_2020.csv.gz` | 372,233 | 2020-01-01 22:00:00 | 2020-12-31 21:58:00 | 3.44 | ok |
| `histdata/usdcad/usdcad_2021.csv.gz` | 369,364 | 2021-01-03 22:00:00 | 2021-12-31 21:58:00 | 3.35 | ok |
| `histdata/usdcad/usdcad_2022.csv.gz` | 371,340 | 2022-01-02 22:07:00 | 2022-12-30 21:58:00 | 3.52 | ok |
| `histdata/usdcad/usdcad_2023.csv.gz` | 321,279 | 2023-01-01 23:11:00 | 2023-12-29 21:58:00 | 2.93 | ok |
| `histdata/usdcad/usdcad_2024.csv.gz` | 370,884 | 2024-01-01 22:04:00 | 2024-12-31 21:58:00 | 3.22 | ok |
| `histdata/usdcad/usdcad_2025.csv.gz` | 371,992 | 2025-01-01 22:04:00 | 2025-12-31 21:57:00 | 3.31 | ok |
| `histdata/usdcad/usdcad_2026.csv.gz` | 323,515 | 2026-01-01 22:01:00 | 2026-11-13 21:58:00 | 2.81 | ok |
| `histdata/usdchf/usdchf_2010.csv.gz` | 345,932 | 2010-01-03 22:01:00 | 2010-12-31 19:58:00 | 2.10 | ok |
| `histdata/usdchf/usdchf_2011.csv.gz` | 333,896 | 2011-01-02 22:00:00 | 2011-12-30 21:58:00 | 2.11 | ok |
| `histdata/usdchf/usdchf_2012.csv.gz` | 371,726 | 2012-01-02 07:00:00 | 2012-12-31 21:58:00 | 3.34 | ok |
| `histdata/usdchf/usdchf_2013.csv.gz` | 370,700 | 2013-01-01 22:00:00 | 2013-12-31 20:58:00 | 3.29 | ok |
| `histdata/usdchf/usdchf_2014.csv.gz` | 366,487 | 2014-01-01 22:00:00 | 2014-12-31 21:58:00 | 3.05 | ok |
| `histdata/usdchf/usdchf_2015.csv.gz` | 370,863 | 2015-01-01 18:01:00 | 2015-12-31 21:58:00 | 3.39 | ok |
| `histdata/usdchf/usdchf_2016.csv.gz` | 371,548 | 2016-01-03 22:00:00 | 2016-12-30 21:58:00 | 3.28 | ok |
| `histdata/usdchf/usdchf_2017.csv.gz` | 369,892 | 2017-01-02 07:00:00 | 2017-12-29 21:58:00 | 3.23 | ok |
| `histdata/usdchf/usdchf_2018.csv.gz` | 370,264 | 2018-01-01 22:00:00 | 2018-12-31 21:58:00 | 3.18 | ok |
| `histdata/usdchf/usdchf_2019.csv.gz` | 371,081 | 2019-01-01 22:05:00 | 2019-12-31 21:59:00 | 3.04 | ok |
| `histdata/usdchf/usdchf_2020.csv.gz` | 370,347 | 2020-01-01 22:04:00 | 2020-12-31 21:58:00 | 3.20 | ok |
| `histdata/usdchf/usdchf_2021.csv.gz` | 365,490 | 2021-01-03 22:00:00 | 2021-12-31 21:58:00 | 3.05 | ok |
| `histdata/usdchf/usdchf_2022.csv.gz` | 369,348 | 2022-01-02 22:10:00 | 2022-12-30 21:58:00 | 3.36 | ok |
| `histdata/usdchf/usdchf_2023.csv.gz` | 320,733 | 2023-01-01 22:13:00 | 2023-12-29 21:58:00 | 2.85 | ok |
| `histdata/usdchf/usdchf_2024.csv.gz` | 370,974 | 2024-01-01 22:04:00 | 2024-12-31 21:58:00 | 3.19 | ok |
| `histdata/usdchf/usdchf_2025.csv.gz` | 371,205 | 2025-01-01 22:04:00 | 2025-12-31 21:57:00 | 3.26 | ok |
| `histdata/usdchf/usdchf_2026.csv.gz` | 323,511 | 2026-01-01 22:04:00 | 2026-11-13 21:58:00 | 2.79 | ok |
| `histdata/usdjpy/usdjpy_2010.csv.gz` | 328,836 | 2010-01-03 22:00:00 | 2010-12-31 19:57:00 | 1.84 | ok |
| `histdata/usdjpy/usdjpy_2011.csv.gz` | 300,286 | 2011-01-02 22:00:00 | 2011-12-30 21:58:00 | 1.64 | ok |
| `histdata/usdjpy/usdjpy_2012.csv.gz` | 365,686 | 2012-01-02 07:00:00 | 2012-12-31 21:58:00 | 3.03 | ok |
| `histdata/usdjpy/usdjpy_2013.csv.gz` | 370,808 | 2013-01-01 22:00:00 | 2013-12-31 20:59:00 | 3.40 | ok |
| `histdata/usdjpy/usdjpy_2014.csv.gz` | 366,741 | 2014-01-01 22:00:00 | 2014-12-31 21:59:00 | 3.20 | ok |
| `histdata/usdjpy/usdjpy_2015.csv.gz` | 371,891 | 2015-01-01 18:01:00 | 2015-12-31 21:57:00 | 3.41 | ok |
| `histdata/usdjpy/usdjpy_2016.csv.gz` | 372,417 | 2016-01-03 22:00:00 | 2016-12-30 21:57:00 | 3.56 | ok |
| `histdata/usdjpy/usdjpy_2017.csv.gz` | 371,298 | 2017-01-02 07:00:00 | 2017-12-29 21:58:00 | 3.43 | ok |
| `histdata/usdjpy/usdjpy_2018.csv.gz` | 371,800 | 2018-01-01 22:00:00 | 2018-12-31 21:58:00 | 3.33 | ok |
| `histdata/usdjpy/usdjpy_2019.csv.gz` | 372,525 | 2019-01-01 22:00:00 | 2019-12-31 21:58:00 | 3.17 | ok |
| `histdata/usdjpy/usdjpy_2020.csv.gz` | 372,140 | 2020-01-01 22:00:00 | 2020-12-31 21:58:00 | 3.27 | ok |
| `histdata/usdjpy/usdjpy_2021.csv.gz` | 369,333 | 2021-01-03 22:00:00 | 2021-12-31 21:58:00 | 3.16 | ok |
| `histdata/usdjpy/usdjpy_2022.csv.gz` | 372,536 | 2022-01-02 22:00:00 | 2022-12-30 21:58:00 | 3.57 | ok |
| `histdata/usdjpy/usdjpy_2023.csv.gz` | 322,896 | 2023-01-01 22:00:00 | 2023-12-29 21:58:00 | 3.10 | ok |
| `histdata/usdjpy/usdjpy_2024.csv.gz` | 372,023 | 2024-01-01 22:00:00 | 2024-12-31 21:58:00 | 3.58 | ok |
| `histdata/usdjpy/usdjpy_2025.csv.gz` | 371,643 | 2025-01-01 22:04:00 | 2025-12-31 21:57:00 | 3.63 | ok |
| `histdata/usdjpy/usdjpy_2026.csv.gz` | 323,844 | 2026-01-01 22:04:00 | 2026-11-13 21:58:00 | 2.99 | ok |
| `histdata/usdsek/usdsek_2010.csv.gz` | 365,270 | 2010-01-03 22:03:00 | 2010-12-31 19:59:00 | 3.35 | ok |
| `histdata/usdsek/usdsek_2011.csv.gz` | 361,733 | 2011-01-02 22:01:00 | 2011-12-30 21:53:00 | 3.38 | ok |
| `histdata/usdsek/usdsek_2012.csv.gz` | 371,195 | 2012-01-02 07:03:00 | 2012-12-31 21:58:00 | 4.23 | ok |
| `histdata/usdsek/usdsek_2013.csv.gz` | 368,923 | 2013-01-01 22:00:00 | 2013-12-31 20:59:00 | 4.06 | ok |
| `histdata/usdsek/usdsek_2014.csv.gz` | 367,745 | 2014-01-01 22:02:00 | 2014-12-31 21:58:00 | 3.91 | ok |
| `histdata/usdsek/usdsek_2015.csv.gz` | 370,933 | 2015-01-01 18:00:00 | 2015-12-31 21:58:00 | 4.03 | ok |
| `histdata/usdsek/usdsek_2016.csv.gz` | 372,312 | 2016-01-03 22:01:00 | 2016-12-30 21:56:00 | 4.00 | ok |
| `histdata/usdsek/usdsek_2017.csv.gz` | 371,451 | 2017-01-02 07:01:00 | 2017-12-29 21:54:00 | 4.08 | ok |
| `histdata/usdsek/usdsek_2018.csv.gz` | 372,094 | 2018-01-01 22:03:00 | 2018-12-31 21:58:00 | 4.27 | ok |
| `histdata/usdsek/usdsek_2019.csv.gz` | 369,217 | 2019-01-01 22:06:00 | 2019-12-31 21:58:00 | 4.23 | ok |
| `histdata/usdsek/usdsek_2020.csv.gz` | 368,413 | 2020-01-01 22:06:00 | 2020-12-31 21:58:00 | 4.38 | ok |
| `histdata/usdsek/usdsek_2021.csv.gz` | 368,319 | 2021-01-03 22:10:00 | 2021-12-31 21:58:00 | 4.23 | ok |
| `histdata/usdsek/usdsek_2022.csv.gz` | 365,525 | 2022-01-02 22:29:00 | 2022-12-30 21:58:00 | 4.50 | ok |
| `histdata/usdsek/usdsek_2023.csv.gz` | 320,978 | 2023-01-01 22:04:00 | 2023-12-29 21:58:00 | 3.94 | ok |
| `histdata/usdsek/usdsek_2024.csv.gz` | 370,969 | 2024-01-01 22:04:00 | 2024-12-31 21:58:00 | 4.44 | ok |
| `histdata/usdsek/usdsek_2025.csv.gz` | 371,018 | 2025-01-01 22:04:00 | 2025-12-31 21:57:00 | 4.46 | ok |
| `histdata/usdsek/usdsek_2026.csv.gz` | 323,669 | 2026-01-01 22:04:00 | 2026-11-13 21:58:00 | 3.78 | ok |
| `histdata/xagusd/xagusd_2010.csv.gz` | 298,572 | 2010-01-03 23:00:00 | 2010-12-31 19:56:00 | 1.82 | ok |
| `histdata/xagusd/xagusd_2011.csv.gz` | 332,009 | 2011-01-02 23:00:00 | 2011-12-30 21:58:00 | 2.13 | ok |
| `histdata/xagusd/xagusd_2012.csv.gz` | 347,324 | 2012-01-02 23:03:00 | 2012-12-31 21:57:00 | 3.03 | ok |
| `histdata/xagusd/xagusd_2013.csv.gz` | 342,532 | 2013-01-01 22:00:00 | 2013-12-31 20:59:00 | 2.91 | ok |
| `histdata/xagusd/xagusd_2014.csv.gz` | 335,480 | 2014-01-01 23:05:00 | 2014-12-31 21:58:00 | 2.58 | ok |
| `histdata/xagusd/xagusd_2015.csv.gz` | 333,551 | 2015-01-01 23:01:00 | 2015-12-31 21:44:00 | 2.51 | ok |
| `histdata/xagusd/xagusd_2016.csv.gz` | 338,733 | 2016-01-03 23:01:00 | 2016-12-30 21:50:00 | 2.64 | ok |
| `histdata/xagusd/xagusd_2017.csv.gz` | 322,329 | 2017-01-02 23:01:00 | 2017-12-29 21:58:00 | 2.32 | ok |
| `histdata/xagusd/xagusd_2018.csv.gz` | 345,881 | 2018-01-01 23:01:00 | 2018-12-31 21:58:00 | 2.47 | ok |
| `histdata/xagusd/xagusd_2019.csv.gz` | 334,830 | 2019-01-01 23:00:00 | 2019-12-31 21:58:00 | 2.49 | ok |
| `histdata/xagusd/xagusd_2020.csv.gz` | 351,420 | 2020-01-01 23:00:00 | 2020-12-31 21:58:00 | 3.06 | ok |
| `histdata/xagusd/xagusd_2021.csv.gz` | 350,676 | 2021-01-03 23:00:00 | 2021-12-31 21:58:00 | 3.00 | ok |
| `histdata/xagusd/xagusd_2022.csv.gz` | 351,300 | 2022-01-02 23:00:00 | 2022-12-30 21:57:00 | 2.99 | ok |
| `histdata/xagusd/xagusd_2023.csv.gz` | 304,497 | 2023-01-02 23:02:00 | 2023-12-29 21:57:00 | 2.59 | ok |
| `histdata/xagusd/xagusd_2024.csv.gz` | 353,319 | 2024-01-01 23:04:00 | 2024-12-31 21:57:00 | 3.16 | ok |
| `histdata/xagusd/xagusd_2025.csv.gz` | 353,641 | 2025-01-01 23:00:00 | 2025-12-31 21:57:00 | 3.33 | ok |
| `histdata/xagusd/xagusd_2026.csv.gz` | 308,342 | 2026-01-01 23:06:00 | 2026-11-13 21:58:00 | 3.40 | ok |

## Gaps > 3 days in minute data (besides normal weekends)

All of these are market holidays (Christmas and Good Friday/Easter long weekends), not missing downloads.

- `eurusd_2015.csv.gz`: 2015-12-24 18:59:00 -> 2015-12-27 22:07:00 (3 days 03:08:00)
- `eurusd_2017.csv.gz`: 2017-12-22 21:59:00 -> 2017-12-25 22:00:00 (3 days 00:01:00)
- `gbpusd_2015.csv.gz`: 2015-12-24 18:59:00 -> 2015-12-27 22:06:00 (3 days 03:07:00)
- `gbpusd_2017.csv.gz`: 2017-12-22 21:59:00 -> 2017-12-25 22:00:00 (3 days 00:01:00)
- `usdcad_2015.csv.gz`: 2015-12-24 18:59:00 -> 2015-12-27 22:08:00 (3 days 03:09:00)
- `usdcad_2017.csv.gz`: 2017-12-22 21:58:00 -> 2017-12-25 22:00:00 (3 days 00:02:00)
- `usdchf_2015.csv.gz`: 2015-12-24 18:59:00 -> 2015-12-27 22:07:00 (3 days 03:08:00)
- `usdchf_2017.csv.gz`: 2017-12-22 21:59:00 -> 2017-12-25 22:00:00 (3 days 00:01:00)
- `usdjpy_2015.csv.gz`: 2015-12-24 18:59:00 -> 2015-12-27 22:06:00 (3 days 03:07:00)
- `usdjpy_2017.csv.gz`: 2017-12-22 21:59:00 -> 2017-12-25 22:00:00 (3 days 00:01:00)
- `usdsek_2015.csv.gz`: 2015-12-24 18:59:00 -> 2015-12-27 22:03:00 (3 days 03:04:00)
- `usdsek_2017.csv.gz`: 2017-12-22 21:59:00 -> 2017-12-25 22:03:00 (3 days 00:04:00)
- `xagusd_2011.csv.gz`: 2011-12-23 21:59:00 -> 2011-12-26 23:15:00 (3 days 01:16:00)
- `xagusd_2014.csv.gz`: 2014-04-17 21:14:00 -> 2014-04-20 22:00:00 (3 days 00:46:00)
- `xagusd_2015.csv.gz`: 2015-12-24 18:45:00 -> 2015-12-27 23:01:00 (3 days 04:16:00)
- `xagusd_2016.csv.gz`: 2016-03-24 21:00:00 -> 2016-03-27 22:01:00 (3 days 01:01:00)
- `xagusd_2016.csv.gz`: 2016-12-23 21:59:00 -> 2016-12-26 23:01:00 (3 days 01:02:00)
- `xagusd_2017.csv.gz`: 2017-04-13 20:59:00 -> 2017-04-16 22:01:00 (3 days 01:02:00)
- `xagusd_2017.csv.gz`: 2017-12-22 21:58:00 -> 2017-12-25 23:01:00 (3 days 01:03:00)
- `xagusd_2018.csv.gz`: 2018-03-29 20:59:00 -> 2018-04-01 22:01:00 (3 days 01:02:00)
- `xagusd_2019.csv.gz`: 2019-04-18 20:59:00 -> 2019-04-21 22:00:00 (3 days 01:01:00)
- `xagusd_2020.csv.gz`: 2020-04-09 20:59:00 -> 2020-04-12 22:00:00 (3 days 01:01:00)
- `xagusd_2020.csv.gz`: 2020-12-24 18:44:00 -> 2020-12-27 23:00:00 (3 days 04:16:00)
- `xagusd_2021.csv.gz`: 2021-04-01 20:59:00 -> 2021-04-04 22:00:00 (3 days 01:01:00)
- `xagusd_2021.csv.gz`: 2021-12-23 21:58:00 -> 2021-12-26 23:00:00 (3 days 01:02:00)
- `xagusd_2022.csv.gz`: 2022-04-14 20:58:00 -> 2022-04-17 22:00:00 (3 days 01:02:00)
- `xagusd_2022.csv.gz`: 2022-12-23 21:58:00 -> 2022-12-26 23:00:00 (3 days 01:02:00)
- `xagusd_2023.csv.gz`: 2023-04-06 20:58:00 -> 2023-04-09 22:05:00 (3 days 01:07:00)
- `xagusd_2023.csv.gz`: 2023-12-22 21:58:00 -> 2023-12-25 23:04:00 (3 days 01:06:00)
- `xagusd_2024.csv.gz`: 2024-03-28 20:58:00 -> 2024-03-31 22:00:00 (3 days 01:02:00)
- `xagusd_2025.csv.gz`: 2025-04-17 20:58:00 -> 2025-04-20 22:00:00 (3 days 01:02:00)
- `xagusd_2026.csv.gz`: 2026-04-02 20:58:00 -> 2026-04-05 22:00:00 (3 days 01:02:00)
