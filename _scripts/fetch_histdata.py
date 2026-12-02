"""HistData.com free ASCII 1-minute bars -> histdata/<pair>/<pair>_<year>.csv.gz (UTC).
HistData timestamps are fixed EST (UTC-5, no DST) -> add 5h.
Usage: py fetch_histdata.py xagusd eurusd ...  (resumable)"""
import io, os, re, sys, time, zipfile, datetime as dt
import requests, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "histdata")
s = requests.Session(); s.verify = r"C:\Users\Maroun\Projects\win-roots.pem"
s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "histdata_log.txt")
def log(m):
    line = f"{dt.datetime.now():%H:%M:%S} {m}"; print(line, flush=True)
    open(LOG, "a").write(line + "\n")

def download(pair, path):
    url = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair}/{path}"
    for a in range(5):
        try:
            r = s.get(url, timeout=60)
            form = re.search(r'<form[^>]*id="file_down".*?</form>', r.text, re.S)
            if not form:
                return None  # no file for this period
            data = dict(re.findall(r'name="(\w+)"[^>]*value="([^"]*)"', form.group(0)))
            z = s.post("https://www.histdata.com/get.php", data=data, headers={"Referer": url}, timeout=300)
            if z.content[:2] == b"PK":
                return z.content
            log(f"  not zip {pair} {path} {z.status_code}")
        except Exception as e:
            log(f"  err {pair} {path} {e}")
        time.sleep(10 * (a + 1))
    raise RuntimeError(f"failed {pair} {path}")

def parse(blob):
    zf = zipfile.ZipFile(io.BytesIO(blob))
    name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
    df = pd.read_csv(zf.open(name), sep=";", header=None,
                     names=["t", "open", "high", "low", "close", "volume"], dtype={"t": str})
    est = pd.to_datetime(df.t, format="%Y%m%d %H%M%S")
    utc = est + pd.Timedelta(hours=5)
    df.insert(0, "timestamp_ms_utc", (utc - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1))
    return df.drop(columns="t")

def do_pair(pair):
    os.makedirs(os.path.join(OUT, pair), exist_ok=True)
    today = dt.date.today()
    for y in range(2010, today.year + 1):
        f = os.path.join(OUT, pair, f"{pair}_{y}.csv.gz")
        if os.path.exists(f) and y != today.year:
            continue
        parts = []
        if y < today.year:
            b = download(pair, str(y))
            if b: parts.append(parse(b))
            else:  # some years only exist as monthly files
                for m in range(1, 13):
                    b = download(pair, f"{y}/{m}"); parts.append(parse(b)) if b else None
        else:
            for m in range(1, today.month + 1):
                try:
                    b = download(pair, f"{y}/{m}")
                except RuntimeError:
                    if m == today.month:  # current month not published yet
                        log(f"  current month not available {pair} {y}/{m}"); continue
                    raise
                if b: parts.append(parse(b))
                else: log(f"  no file {pair} {y}/{m}")
        if not parts:
            log(f"NOTHING {pair} {y}"); continue
        df = pd.concat(parts).sort_values("timestamp_ms_utc").drop_duplicates("timestamp_ms_utc")
        bad = int((df.high < df.low).sum()); df = df[df.high >= df.low]
        now_ms = int(time.time() * 1000); df = df[df.timestamp_ms_utc <= now_ms]
        df.to_csv(f, index=False, compression="gzip")
        log(f"DONE {pair} {y} rows={len(df)} bad_hl={bad} mb={os.path.getsize(f)/1e6:.1f}")
        time.sleep(1)

if __name__ == "__main__":
    for p in sys.argv[1:]:
        try: do_pair(p)
        except Exception as e: log(f"FAILED {p}: {e}")
    log("ALL FINISHED " + " ".join(sys.argv[1:]))
