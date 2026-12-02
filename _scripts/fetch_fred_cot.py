"""Fetch FRED daily series and CFTC disaggregated COT (gold) into the repo."""
import io, os, re, sys, zipfile, datetime as dt
import requests, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CA = os.environ.get("REQUESTS_CA_BUNDLE") or r"C:\Users\Maroun\Projects\win-roots.pem"
S = requests.Session(); S.verify = CA
S.headers["User-Agent"] = "Mozilla/5.0 (research data fetch)"
START = "2010-01-01"; TODAY = dt.date.today().isoformat()
log = []

SERIES = ["DFII10", "DGS10", "DGS2", "DGS3MO", "T10YIE", "DTWEXBGS", "VIXCLS", "DCOILWTICO", "SP500"]

def fred():
    out = os.path.join(ROOT, "fred"); os.makedirs(out, exist_ok=True)
    notes = []
    for sid in SERIES:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={START}&coed={TODAY}"
        r = S.get(url, timeout=60); r.raise_for_status()
        df = pd.read_csv(io.StringIO(r.text))
        df.columns = ["date", "value"]
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df[(df.date >= START) & (df.date <= TODAY)].drop_duplicates("date").sort_values("date")
        df.to_csv(os.path.join(out, f"{sid}.csv.gz"), index=False, compression="gzip")
        # series page for release / notes
        page = S.get(f"https://fred.stlouisfed.org/series/{sid}", timeout=60).text
        def grab(label):
            m = re.search(label + r".{0,400}?</[^>]+>\s*(.*?)</", page, re.S | re.I)
            return re.sub(r"<[^>]+>|\s+", " ", m.group(1)).strip() if m else ""
        upd = re.search(r'Updated:\s*</span>\s*<span[^>]*>([^<]+)', page)
        rel = re.search(r'Release:\s*</span>.*?<a[^>]*>([^<]+)</a>', page, re.S)
        nt = re.search(r'id="series-notes"[^>]*>(.*?)</div>', page, re.S)
        notes.append({
            "series": sid, "url": url,
            "release": rel.group(1).strip() if rel else "",
            "last_updated": upd.group(1).strip() if upd else "",
            "notes": re.sub(r"<[^>]+>|\s+", " ", nt.group(1)).strip() if nt else "",
            "rows": len(df), "non_null": int(df.value.notna().sum()),
            "first": df.date.iloc[0], "last": df.date.iloc[-1],
        })
        print(sid, len(df), df.date.iloc[0], df.date.iloc[-1], flush=True)
    pd.DataFrame(notes).to_csv(os.path.join(out, "_series_info.csv"), index=False)

def cot():
    out = os.path.join(ROOT, "cot"); os.makedirs(out, exist_ok=True)
    urls = ["https://www.cftc.gov/files/dea/history/fut_disagg_txt_hist_2006_2016.zip"]
    urls += [f"https://www.cftc.gov/files/dea/history/fut_disagg_txt_{y}.zip" for y in range(2017, dt.date.today().year + 1)]
    frames = []
    for u in urls:
        r = S.get(u, timeout=120)
        if r.status_code != 200:
            print("COT FAIL", u, r.status_code); log.append(f"COT {u} -> {r.status_code}"); continue
        z = zipfile.ZipFile(io.BytesIO(r.content))
        for n in z.namelist():
            df = pd.read_csv(z.open(n), low_memory=False)
            frames.append(df)
        print("COT ok", u, flush=True)
    df = pd.concat(frames, ignore_index=True)
    df.columns = [c.strip() for c in df.columns]
    name = df["Market_and_Exchange_Names"].astype(str).str.strip()
    g = df[name.str.upper().str.startswith("GOLD - COMMODITY EXCHANGE INC")].copy()
    datecol = [c for c in g.columns if c.startswith("Report_Date_as_YYYY")][0]
    g["report_date"] = pd.to_datetime(g[datecol]).dt.date
    keep = {
        "Open_Interest_All": "open_interest",
        "Prod_Merc_Positions_Long_All": "producer_long",
        "Prod_Merc_Positions_Short_All": "producer_short",
        "M_Money_Positions_Long_All": "managed_money_long",
        "M_Money_Positions_Short_All": "managed_money_short",
    }
    g = g[["report_date"] + list(keep)].rename(columns=keep)
    g = g[g.report_date >= dt.date(2010, 1, 1)].drop_duplicates("report_date").sort_values("report_date")
    # Standard release: Friday 15:30 ET after the Tuesday report date (holiday weeks slip; see README)
    g["release_date_est"] = [d + dt.timedelta(days=(4 - d.weekday()) % 7 or 7) for d in g.report_date]
    g.to_csv(os.path.join(out, "gold_cot_disaggregated.csv"), index=False)
    print("COT rows", len(g), g.report_date.iloc[0], g.report_date.iloc[-1])

if __name__ == "__main__":
    what = sys.argv[1:] or ["fred", "cot"]
    if "fred" in what: fred()
    if "cot" in what: cot()
    if log: print("\n".join(log))
