#!/usr/bin/env python3
"""
Fill missing fields of the NJ three-county single-family dataset (v2) from the ATTOM Property API.

Rules
  1. Fill empty values only; never overwrite official data (MOD-IV / SR1A).
  2. Keep every raw ATTOM value in a column starting with "ATTOM-" for checking.
  3. Check that ATTOM returned the same house using year built and lot size;
     records that fail the check fill none of the 21 fields and keep only the raw values.
  4. Cache every response locally; a rerun skips houses already queried, so no calls are charged twice.

Usage
  export ATTOM_API_KEY=your_key
  # Step 1: query one house and print the full JSON to confirm field paths
  python attom_fill.py --probe "22 MEADOWBROOK LN" "FREEHOLD, NJ"
  # Step 2: trial run on 50 houses per county (recommended during the trial)
  python attom_fill.py --input nj_sf_homes_21fields_v2.csv --sample 50
  # Step 3: full run (after buying a license)
  python attom_fill.py --input nj_sf_homes_21fields_v2.csv --all

Requires: Python 3.9+, pandas, requests
"""
import argparse, json, os, re, sqlite3, sys, time
import pandas as pd
import requests

BASE = "https://api.gateway.attomdata.com/propertyapi/v1.0.0/property/detail"
CACHE_DB = "attom_cache.sqlite"
SLEEP = 0.25          # seconds between requests; raise it if rate-limited
MAX_RETRY = 4

# ---------------------------------------------------------------- address
SUFFIX = re.compile(r"\s+(BORO|BOROUGH|TWP|TOWNSHIP|CITY|VILLAGE|TOWN)$", re.I)
TOWN_FIX = {   # municipality names that differ from the postal city; add more here
    "Ho-Ho-Kus Boro": "Ho Ho Kus",
    "City of Orange Twp": "Orange",
    "South Orange Village Twp": "South Orange",
    "Washington Twp": "Washington Township",   # Washington Twp in Bergen County
    "Fair Lawn Boro": "Fair Lawn",
}

def town_for_address(name: str) -> str:
    if name in TOWN_FIX:
        return TOWN_FIX[name]
    return SUFFIX.sub("", name).strip()

# ---------------------------------------------------------------- cache
def cache_open():
    con = sqlite3.connect(CACHE_DB)
    con.execute("CREATE TABLE IF NOT EXISTS c (k TEXT PRIMARY KEY, http INTEGER, body TEXT, ts REAL)")
    return con

def cache_get(con, k):
    r = con.execute("SELECT http, body FROM c WHERE k=?", (k,)).fetchone()
    return (r[0], r[1]) if r else None

def cache_put(con, k, http, body):
    con.execute("INSERT OR REPLACE INTO c VALUES (?,?,?,?)", (k, http, body, time.time()))
    con.commit()

# ---------------------------------------------------------------- requests
FIPS = {"Bergen": "34003", "Essex": "34013", "Middlesex": "34023"}

def make_apn(cd, block, lot):
    """Build the APN in ATTOM's NJ format: municipality (2) - block (5) - block suffix - lot (5)
       e.g. Freehold Twp block 38.26 lot 2 -> 17-00038-26-00002
       the format without a suffix is unverified; confirm with --probe-apn before large runs"""
    b, bs = block[:5], block[5:].strip()
    l, ls = lot[:5], lot[5:].strip()
    apn = f"{cd[2:4]}-{b}-{bs}-{l}" if bs else f"{cd[2:4]}-{b}-{l}"
    return apn + (f"-{ls}" if ls else "")

def call(session, address1=None, address2=None, fips=None, apn=None):
    params = {"fips": fips, "APN": apn} if apn else {"address1": address1, "address2": address2}
    for i in range(MAX_RETRY):
        r = session.get(BASE, params=params, timeout=30)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(2 ** i * 2)
            continue
        return r.status_code, r.text
    return r.status_code, r.text

# ---------------------------------------------------------------- field access
def g(d, *path):
    """Get a value by path; None if the path does not exist"""
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d

def num(x):
    try:
        v = float(x)
        return v if v > 0 else None
    except (TypeError, ValueError):
        return None

def extract(prop: dict) -> dict:
    """Flatten one ATTOM property record into a dict of raw values"""
    b = prop.get("building", {}) or {}
    return {
        "attomId":        g(prop, "identifier", "attomId") or g(prop, "identifier", "Id"),
        "apn":            g(prop, "identifier", "apn"),
        "yearbuilt":      g(prop, "summary", "yearbuilt"),
        "lotsize_acres":  g(prop, "lot", "lotsize1"),
        "livingsize":     g(b, "size", "livingsize") or g(b, "size", "universalsize"),
        "beds":           g(b, "rooms", "beds"),
        "bathsfull":      g(b, "rooms", "bathsfull"),
        "bathshalf":      g(b, "rooms", "bathshalf") if g(b, "rooms", "bathshalf") is not None else g(b, "rooms", "bathspartial"),
        "bathstotal":     g(b, "rooms", "bathstotal"),
        "bsmttype":       g(b, "interior", "bsmttype"),
        "bsmtsize":       g(b, "interior", "bsmtsize"),
        "fplccount":      g(b, "interior", "fplccount"),
        "fplcind":        g(b, "interior", "fplcind"),
        "condition":      g(b, "construction", "condition"),
        "garagetype":     g(b, "parking", "garagetype"),
        "prkgSpaces":     g(b, "parking", "prkgSpaces"),
        "pooltype":       g(prop, "lot", "pooltype"),
        "poolind":        g(prop, "lot", "poolind"),
        "coolingtype":    g(prop, "utilities", "coolingtype"),
        "heatingtype":    g(prop, "utilities", "heatingtype"),
        "quality":        g(b, "summary", "quality"),
        "archStyle":      g(b, "summary", "archStyle"),
        "levels":         g(b, "summary", "levels"),
        "yearbuilteffective": g(b, "summary", "yearbuilteffective"),
    }

# ---------------------------------------------------------------- mapping to the 21 fields
def map_condition(v):
    v = (v or "").upper()
    if v in ("POOR", "UNSOUND", "VERY POOR"): return "Poor"
    if v in ("FAIR", "AVERAGE"):              return "Fair"
    if v in ("GOOD", "VERY GOOD", "EXCELLENT"): return "Good"
    return None

def map_bsmt_type(v, size=None):
    v = (v or "").upper()
    if not v:
        return "Yes, type not stated" if num(size) else None
    if "NO BASEMENT" in v or v in ("NONE", "SLAB", "CRAWL", "CRAWL SPACE"): return "None"
    if "PARTIAL" in v: return "Partial"
    if "FULL" in v:    return "Full"
    return None          # only FINISHED / UNFINISHED given: type unknown

def map_bsmt_finish(v):
    v = (v or "").upper()
    if not v: return None
    if "UNFINISHED" in v: return "None"
    if "PARTIAL" in v and "FINISH" in v: return "Partial"
    if "FINISHED" in v:   return "Full"
    return None

def map_garage(v):
    v = (v or "").upper()
    if not v: return None
    if "NONE" in v or v == "NO GARAGE": return "None"
    if "ATTACH" in v and "DETACH" not in v: return "Attached"
    if "DETACH" in v: return "Detached"
    if "BUILT" in v or "BASEMENT" in v: return "Built-in"
    if "GARAGE" in v: return "Garage, type not stated"
    return None

def map_pool(t, ind):
    t = (t or "").upper(); ind = (ind or "").upper()
    if "ABOVE" in t: return "Above ground"
    if "IN GROUND" in t or "INGROUND" in t or "IN-GROUND" in t: return "In ground"
    if "NO POOL" in t or t == "NONE": return "None"
    if t or ind in ("Y", "YES"): return "Yes, type not stated"
    return None

def map_cooling(cool, heat):
    c = (cool or "").upper(); h = (heat or "").upper()
    # forced air with air conditioning counts as central air
    if "CENTRAL" in c or ("FORCED AIR" in h and "AIR CONDITIONING" in h): return "Yes"
    if c in ("NONE", "NO"): return "No"
    return None   # only YES, window units, heat pumps, etc.: not judged; raw value kept in the ATTOM- column

def baths(a):
    """Full/half baths: left empty when the three counts disagree (full + 0.5 x half != total) or full is 0"""
    f, h, t = a["bathsfull"], a["bathshalf"], a["bathstotal"]
    try:
        f = int(f); h = int(h or 0)
    except (TypeError, ValueError):
        return (None, None)
    if f <= 0:
        return (None, None)
    if t is not None:
        try:
            if abs(f + 0.5 * h - float(t)) > 0.01:
                return (None, None)
        except (TypeError, ValueError):
            return (None, None)
    return (f, h)

def to_int(x):
    v = num(x)
    return int(round(v)) if v is not None else None

# ---------------------------------------------------------------- same-house check
def match_check(row, a):
    """Return (passed, note). If both checks are missing the house cannot be checked -> fail"""
    checks = []
    y0 = num(row["YEAR-CONSTRUCTED"]); y1 = num(a["yearbuilt"])
    if y0 and y1:
        checks.append(abs(y0 - y1) <= 2)
    l0 = num(row["CALCULATED-ACREAGE"]); l1 = num(a["lotsize_acres"])
    if l0 and l1:
        checks.append(abs(l0 - l1) / l0 <= 0.15)
    if not checks:
        return False, "cannot check"
    ok = all(checks)
    return ok, "passed" if ok else "year built or lot size does not match"

# ---------------------------------------------------------------- fill rules: empty values only
FILL = [  # (target column, function computing the new value from raw ATTOM values)
    ("LIVING-SPACE", lambda a: to_int(a["livingsize"])),
    ("YEAR-CONSTRUCTED",       lambda a: to_int(a["yearbuilt"])),
    ("CONDITION",       lambda a: map_condition(a["condition"])),
    ("BEDROOMS",         lambda a: to_int(a["beds"])),
    ("FULL-BATHS",         lambda a: baths(a)[0]),
    ("HALF-BATHS",         lambda a: baths(a)[1]),
    ("BASEMENT-TYPE",     lambda a: map_bsmt_type(a["bsmttype"], a["bsmtsize"])),
    ("BASEMENT-FINISH",     lambda a: map_bsmt_finish(a["bsmttype"])),
    ("GARAGE-TYPE",       lambda a: map_garage(a["garagetype"])),
    ("GARAGE-SPACES",         lambda a: to_int(a["prkgSpaces"])),
    ("POOL",           lambda a: map_pool(a["pooltype"], a["poolind"])),
    ("FIREPLACES",         lambda a: (int(num(a["fplccount"])) if num(a["fplccount"]) else (0 if a["fplccount"] in (0, "0") and (a["fplcind"] or "").upper() in ("N", "NO") else None))),
    ("CENTRAL-AIR",       lambda a: map_cooling(a["coolingtype"], a["heatingtype"])),
    ("STYLE",           lambda a: None if (a["archStyle"] or "").upper() in ("", "TYPE UNKNOWN", "UNKNOWN") else str(a["archStyle"]).title()),
    ("STORIES",           lambda a: num(a["levels"])),
]
# RENOVATION-LEVEL, LAST-RENOVATION-YEAR: no ATTOM field, not filled.
# yearbuilteffective (effective year built) is not a renovation year; kept in the raw columns only.

def is_blank(v):
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""

# ---------------------------------------------------------------- main
def run(args):
    key = os.environ.get("ATTOM_API_KEY")
    if not key:
        sys.exit("Set the ATTOM_API_KEY environment variable first")
    s = requests.Session()
    s.headers.update({"APIKey": key, "Accept": "application/json"})

    if args.probe_apn:
        code, body = call(s, fips=args.probe_apn[0], apn=args.probe_apn[1])
        print("HTTP", code)
        print(json.dumps(json.loads(body), indent=2, ensure_ascii=False)[:20000])
        return
    if args.probe:
        code, body = call(s, args.probe[0], args.probe[1])
        print("HTTP", code)
        print(json.dumps(json.loads(body), indent=2, ensure_ascii=False)[:20000])
        return

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False, encoding="utf-8")
    if args.sample:
        df = (df.groupby("COUNTY", group_keys=False)
                .apply(lambda x: x.sample(min(args.sample, len(x)), random_state=42)))
    elif not args.all:
        sys.exit("Give --sample N or --all")
    if args.limit:
        df = df.head(args.limit)
    df = df.reset_index(drop=True)
    print(f"{len(df)} houses to query")

    con = cache_open()
    raw_rows, n_new = [], 0
    for i, row in df.iterrows():
        a1 = row["PROPERTY-LOCATION"]
        a2 = f'{town_for_address(row["MUNICIPALITY"])}, NJ'
        code, body = None, None
        if args.apn:   # exact lookup by FIPS + APN first, then by address
            apn = make_apn(row["COUNTY-DISTRICT"], row["BLOCK"], row["lot"])
            k = f'APN|{FIPS[row["COUNTY"]]}|{apn}'
            hit = cache_get(con, k)
            if hit is None:
                code, body = call(s, fips=FIPS[row["COUNTY"]], apn=apn)
                cache_put(con, k, code, body); n_new += 1; time.sleep(SLEEP)
            else:
                code, body = hit
            try:
                if code != 200 or not json.loads(body).get("property"):
                    code, body = None, None
            except Exception:
                code, body = None, None
        if code is None:
            k = f'{a1}|{a2}'
            hit = cache_get(con, k)
            if hit is None:
                code, body = call(s, a1, a2)
                cache_put(con, k, code, body)
                n_new += 1
                time.sleep(SLEEP)
            else:
                code, body = hit
        rec = {"_status": "", "_match": ""}
        try:
            js = json.loads(body)
            props = js.get("property") or []
        except Exception:
            props = []
        if code == 200 and props:
            a = extract(props[0])
            ok, why = match_check(row, a)
            rec.update({f"ATTOM-{k2}": v for k2, v in a.items()})
            rec["_status"] = "found" if len(props) == 1 else f"found {len(props)}, first used"
            rec["_match"] = why
            if ok:
                for col, fn in FILL:
                    if is_blank(row[col]):
                        try:
                            v = fn(a)
                        except Exception:
                            v = None
                        if v is not None:
                            df.at[i, col] = (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v))
                            rec[f"FILLED-{col}"] = "ATTOM"
        else:
            rec["_status"] = f"not found (HTTP {code})"
        raw_rows.append(rec)
        if (i + 1) % 100 == 0:
            print(f"  processed {i+1}/{len(df)}, new requests {n_new}")

    raw = pd.DataFrame(raw_rows)
    fill_src = raw.filter(like="FILLED-").notna()
    out = pd.concat([df, raw.rename(columns={"_status": "ATTOM-LOOKUP", "_match": "ATTOM-CHECK"})
                       .drop(columns=list(fill_src.columns), errors="ignore")], axis=1)
    # source flag per field: ATTOM where ATTOM filled it
    out["ATTOM-FILLED-FIELDS"] = fill_src.apply(lambda r: ", ".join(c[7:] for c, v in r.items() if v), axis=1) if len(fill_src.columns) else ""
    tag = f"sample{args.sample}" if args.sample else "all"
    out_csv = f"nj_sf_homes_attom_{tag}.csv"
    out.to_csv(out_csv, index=False, encoding="utf-8")

    # coverage report: fill rate per field before/after, plus ATTOM's own raw coverage
    cols = [c for c, _ in FILL]
    before = pd.read_csv(args.input, dtype=str, keep_default_na=False, encoding="utf-8")
    before = before.set_index(["COUNTY-DISTRICT", "BLOCK", "lot", "qualifier"]).loc[
        df.set_index(["COUNTY-DISTRICT", "BLOCK", "lot", "qualifier"]).index].reset_index()
    rep = pd.DataFrame({
        "before_pct": [(before[c] != "").mean() * 100 for c in cols],
        "after_pct": [(out[c].astype(str) != "").mean() * 100 for c in cols],
    }, index=cols).round(1)
    found = (out["ATTOM-LOOKUP"].str.startswith("found")).mean() * 100
    matched = (out["ATTOM-CHECK"] == "passed").mean() * 100
    rep.to_csv(f"attom_coverage_{tag}.csv", encoding="utf-8")
    print(f"\nfound: {found:.1f}%   check passed: {matched:.1f}%")
    print(rep.to_string())
    print(f"\noutput: {out_csv}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="nj_sf_homes_21fields_v2.csv")
    p.add_argument("--sample", type=int, help="random N houses per county")
    p.add_argument("--all", action="store_true", help="query all houses")
    p.add_argument("--limit", type=int, help="maximum houses to query (debugging)")
    p.add_argument("--apn", action="store_true", help="look up by FIPS + APN first, then by address")
    p.add_argument("--probe-apn", nargs=2, metavar=("FIPS", "APN"), help="look up one house by FIPS + APN and print the JSON")
    p.add_argument("--probe", nargs=2, metavar=("ADDRESS1", "ADDRESS2"), help="look up one house and print the full JSON")
    run(p.parse_args())
