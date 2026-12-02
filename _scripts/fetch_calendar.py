"""ForexFactory economic calendar, monthly pages 2010-01 .. now -> calendar/<year>.csv.gz (UTC)."""
import json, os, re, time, datetime as dt
import requests, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "calendar"); os.makedirs(OUT, exist_ok=True)
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ff_raw"); os.makedirs(RAW, exist_ok=True)
s = requests.Session(); s.verify = r"C:\Users\Maroun\Projects\win-roots.pem"
s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
MON = ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"]
dec = json.JSONDecoder()

def month_days(y, m):
    cache = os.path.join(RAW, f"{y}-{m:02d}.json")
    if os.path.exists(cache) and (y, m) != (dt.date.today().year, dt.date.today().month):
        return json.load(open(cache, encoding="utf-8"))
    url = f"https://www.forexfactory.com/calendar?month={MON[m-1]}.{y}"
    for a in range(5):
        try:
            r = s.get(url, timeout=60)
            if r.status_code == 200 and "calendarComponentStates" in r.text:
                t = r.text; i = t.find("days:", t.find("calendarComponentStates[1]"))
                days, _ = dec.raw_decode(t[i + 5:].lstrip())
                json.dump(days, open(cache, "w", encoding="utf-8"))
                return days
            print("bad", url, r.status_code)
        except Exception as e:
            print("err", url, e)
        time.sleep(10 * (a + 1))
    return None

def main():
    today = dt.date.today(); failed = []; rows = []
    y, m = 2010, 1
    while (y, m) <= (today.year, today.month):
        days = month_days(y, m)
        if days is None:
            failed.append(f"{y}-{m:02d}")
        else:
            n = 0
            for d in days:
                for e in d.get("events", []):
                    ts = e.get("dateline")
                    rows.append({
                        "datetime_utc": dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S") if ts else "",
                        "time_label": e.get("timeLabel", ""),
                        "time_is_exact": not e.get("timeMasked", False),
                        "currency": e.get("currency", ""),
                        "impact": e.get("impactName", ""),
                        "event": e.get("name", ""),
                        "actual": e.get("actual", ""), "forecast": e.get("forecast", ""),
                        "previous": e.get("previous", ""), "revision": e.get("revision", ""),
                        "ff_id": e.get("id"),
                    }); n += 1
            print(f"{y}-{m:02d} {n} events", flush=True)
            time.sleep(1.5)
        m += 1
        if m == 13: y, m = y + 1, 1
    df = pd.DataFrame(rows)
    df = df.drop_duplicates("ff_id").sort_values(["datetime_utc", "ff_id"])
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    future = df[df.datetime_utc > now]; df = df[df.datetime_utc <= now]
    for yr, g in df.groupby(df.datetime_utc.str[:4]):
        g.to_csv(os.path.join(OUT, f"calendar_{yr}.csv.gz"), index=False, compression="gzip")
    print("TOTAL", len(df), "dropped_future", len(future), "failed_months", failed)
    open(os.path.join(OUT, "_failed_months.txt"), "w").write("\n".join(failed) or "none\n")

if __name__ == "__main__":
    main()
