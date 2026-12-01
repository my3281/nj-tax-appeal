#!/usr/bin/env python3
"""
用 ATTOM Property API 补全 NJ 三县单户住宅数据集（v2）中的缺失字段。

原则
  1. 只补空值，不覆盖已有的官方数据（MOD-IV / SR1A）。
  2. 每条 ATTOM 返回的原始值另存为 "ATTOM-" 开头的列，方便核对。
  3. 用建造年份和地块面积核对 ATTOM 返回的是不是同一套房子；
     核对不通过的记录不往 21 个字段里填，只保留原始值。
  4. 所有请求结果缓存到本地，中断后重跑会跳过已查过的房子，不重复扣调用次数。

用法
  export ATTOM_API_KEY=你的key
  # 第一步：先查 1 套，打印完整 JSON，确认字段路径
  python attom_fill.py --probe "22 MEADOWBROOK LN" "FREEHOLD, NJ"
  # 第二步：每县抽 50 套试跑（试用期建议用这个）
  python attom_fill.py --input NJ_3县_单户住宅_21字段_v2.csv --sample 50
  # 第三步：正式全量（买了授权之后）
  python attom_fill.py --input NJ_3县_单户住宅_21字段_v2.csv --all

依赖：Python 3.9+、pandas、requests
"""
import argparse, json, os, re, sqlite3, sys, time
import pandas as pd
import requests

BASE = "https://api.gateway.attomdata.com/propertyapi/v1.0.0/property/detail"
CACHE_DB = "attom_cache.sqlite"
SLEEP = 0.25          # 每次请求间隔（秒），被限流时调大
MAX_RETRY = 4

# ---------------------------------------------------------------- 地址
SUFFIX = re.compile(r"\s+(BORO|BOROUGH|TWP|TOWNSHIP|CITY|VILLAGE|TOWN)$", re.I)
TOWN_FIX = {   # 市镇名与邮政城市名不一致的，可在这里继续补
    "Ho-Ho-Kus Boro": "Ho Ho Kus",
    "City of Orange Twp": "Orange",
    "South Orange Village Twp": "South Orange",
    "Washington Twp": "Washington Township",   # Bergen 县的 Washington Twp
    "Fair Lawn Boro": "Fair Lawn",
}

def town_for_address(name: str) -> str:
    if name in TOWN_FIX:
        return TOWN_FIX[name]
    return SUFFIX.sub("", name).strip()

# ---------------------------------------------------------------- 缓存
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

# ---------------------------------------------------------------- 请求
FIPS = {"Bergen": "34003", "Essex": "34013", "Middlesex": "34023"}

def make_apn(cd, block, lot):
    """按 ATTOM 在 NJ 的 APN 格式拼：市镇2位-block5位-block后缀-lot5位
       例：Freehold Twp block 38.26 lot 2 -> 17-00038-26-00002
       block/lot 没有后缀时的写法未经核实，跑 --probe-apn 确认后再大规模用"""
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

# ---------------------------------------------------------------- 取值
def g(d, *path):
    """按路径安全取值，路径不存在返回 None"""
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
    """把 ATTOM 一条 property 记录取成扁平字典（原始值）"""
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

# ---------------------------------------------------------------- 映射到 21 字段的取值口径
def map_condition(v):
    v = (v or "").upper()
    if v in ("POOR", "UNSOUND", "VERY POOR"): return "差"
    if v in ("FAIR", "AVERAGE"):              return "一般"
    if v in ("GOOD", "VERY GOOD", "EXCELLENT"): return "良好"
    return None

def map_bsmt_type(v, size=None):
    v = (v or "").upper()
    if not v:
        return "有（类型未注明）" if num(size) else None
    if "NO BASEMENT" in v or v in ("NONE", "SLAB", "CRAWL", "CRAWL SPACE"): return "无"
    if "PARTIAL" in v: return "部分"
    if "FULL" in v:    return "全"
    return None          # 只写了 FINISHED / UNFINISHED 时，类型未知

def map_bsmt_finish(v):
    v = (v or "").upper()
    if not v: return None
    if "UNFINISHED" in v: return "无"
    if "PARTIAL" in v and "FINISH" in v: return "部分"
    if "FINISHED" in v:   return "全"
    return None

def map_garage(v):
    v = (v or "").upper()
    if not v: return None
    if "NONE" in v or v == "NO GARAGE": return "无"
    if "ATTACH" in v and "DETACH" not in v: return "附属"
    if "DETACH" in v: return "独立"
    if "BUILT" in v or "BASEMENT" in v: return "内置"
    if "GARAGE" in v: return "有（类型未注明）"
    return None

def map_pool(t, ind):
    t = (t or "").upper(); ind = (ind or "").upper()
    if "ABOVE" in t: return "地上"
    if "IN GROUND" in t or "INGROUND" in t or "IN-GROUND" in t: return "地下"
    if "NO POOL" in t or t == "NONE": return "无"
    if t or ind in ("Y", "YES"): return "有（类型未注明）"
    return None

def map_cooling(cool, heat):
    c = (cool or "").upper(); h = (heat or "").upper()
    # 暖风管道系统带空调（FORCED AIR WITH AIR CONDITIONING）即中央空调
    if "CENTRAL" in c or ("FORCED AIR" in h and "AIR CONDITIONING" in h): return "有"
    if c in ("NONE", "NO"): return "无"
    return None   # 只写 YES、窗机、热泵等：不判断，原始值保留在 ATTOM- 列

def baths(a):
    """全卫/半卫：三个数对不上（全卫 + 0.5×半卫 ≠ 总数）或全卫为 0 时视为不可靠，都不填"""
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

# ---------------------------------------------------------------- 同一套房子核对
def match_check(row, a):
    """返回 (是否通过, 说明)。两项都缺时视为无法核对 -> 不通过"""
    checks = []
    y0 = num(row["⑤建造年份"]); y1 = num(a["yearbuilt"])
    if y0 and y1:
        checks.append(abs(y0 - y1) <= 2)
    l0 = num(row["②地块面积(英亩)"]); l1 = num(a["lotsize_acres"])
    if l0 and l1:
        checks.append(abs(l0 - l1) / l0 <= 0.15)
    if not checks:
        return False, "无法核对"
    ok = all(checks)
    return ok, "通过" if ok else "建造年份或地块面积不一致"

# ---------------------------------------------------------------- 填充规则：只补空值
FILL = [  # (目标列, 由 ATTOM 原始值算出新值的函数)
    ("①居住面积(sqft)", lambda a: to_int(a["livingsize"])),
    ("⑤建造年份",       lambda a: to_int(a["yearbuilt"])),
    ("⑨维护状况",       lambda a: map_condition(a["condition"])),
    ("⑩卧室数",         lambda a: to_int(a["beds"])),
    ("⑪全卫数",         lambda a: baths(a)[0]),
    ("⑫半卫数",         lambda a: baths(a)[1]),
    ("⑬地下室类型",     lambda a: map_bsmt_type(a["bsmttype"], a["bsmtsize"])),
    ("⑭地下室装修",     lambda a: map_bsmt_finish(a["bsmttype"])),
    ("⑮车库类型",       lambda a: map_garage(a["garagetype"])),
    ("⑯车位数",         lambda a: to_int(a["prkgSpaces"])),
    ("⑰泳池",           lambda a: map_pool(a["pooltype"], a["poolind"])),
    ("⑱壁炉数",         lambda a: (int(num(a["fplccount"])) if num(a["fplccount"]) else (0 if a["fplccount"] in (0, "0") and (a["fplcind"] or "").upper() in ("N", "NO") else None))),
    ("⑲中央空调",       lambda a: map_cooling(a["coolingtype"], a["heatingtype"])),
    ("⑳样式",           lambda a: None if (a["archStyle"] or "").upper() in ("", "TYPE UNKNOWN", "UNKNOWN") else str(a["archStyle"]).title()),
    ("㉑层数",           lambda a: num(a["levels"])),
]
# ⑦翻新程度、⑧最近翻新年份：ATTOM 没有对应字段，不填。
# yearbuilteffective（有效建成年份）不等于翻新年份，只放在原始列里供参考。

def is_blank(v):
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""

# ---------------------------------------------------------------- 主流程
def run(args):
    key = os.environ.get("ATTOM_API_KEY")
    if not key:
        sys.exit("请先设置环境变量 ATTOM_API_KEY")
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

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if args.sample:
        df = (df.groupby("县", group_keys=False)
                .apply(lambda x: x.sample(min(args.sample, len(x)), random_state=42)))
    elif not args.all:
        sys.exit("请指定 --sample N 或 --all")
    if args.limit:
        df = df.head(args.limit)
    df = df.reset_index(drop=True)
    print(f"待查询 {len(df)} 套")

    con = cache_open()
    raw_rows, n_new = [], 0
    for i, row in df.iterrows():
        a1 = row["房产地址"]
        a2 = f'{town_for_address(row["市镇名称"])}, NJ'
        code, body = None, None
        if args.apn:   # 先用 FIPS + APN 精确查，查不到再退回地址
            apn = make_apn(row["③市镇代码"], row["④block"], row["lot"])
            k = f'APN|{FIPS[row["县"]]}|{apn}'
            hit = cache_get(con, k)
            if hit is None:
                code, body = call(s, fips=FIPS[row["县"]], apn=apn)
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
            rec["_status"] = "找到" if len(props) == 1 else f"找到{len(props)}条，取第一条"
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
                            rec[f"补-{col}"] = "ATTOM"
        else:
            rec["_status"] = f"未找到（HTTP {code}）"
        raw_rows.append(rec)
        if (i + 1) % 100 == 0:
            print(f"  已处理 {i+1}/{len(df)}，新请求 {n_new}")

    raw = pd.DataFrame(raw_rows)
    fill_src = raw.filter(like="补-").notna()
    out = pd.concat([df, raw.rename(columns={"_status": "ATTOM-查询结果", "_match": "ATTOM-核对结果"})
                       .drop(columns=list(fill_src.columns), errors="ignore")], axis=1)
    # 每个字段的来源标记：被 ATTOM 补的记为 ATTOM
    out["ATTOM-补全字段"] = fill_src.apply(lambda r: "、".join(c[2:] for c, v in r.items() if v), axis=1) if len(fill_src.columns) else ""
    tag = f"sample{args.sample}" if args.sample else "all"
    out_csv = f"NJ_3县_单户住宅_ATTOM补全_{tag}.csv"
    out.to_csv(out_csv, index=False, encoding="utf-8-sig")

    # 覆盖率报告：补全前/后 各字段填写率，以及 ATTOM 自身的原始覆盖率
    cols = [c for c, _ in FILL]
    before = pd.read_csv(args.input, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    before = before.set_index(["③市镇代码", "④block", "lot", "qualifier"]).loc[
        df.set_index(["③市镇代码", "④block", "lot", "qualifier"]).index].reset_index()
    rep = pd.DataFrame({
        "补全前%": [(before[c] != "").mean() * 100 for c in cols],
        "补全后%": [(out[c].astype(str) != "").mean() * 100 for c in cols],
    }, index=cols).round(1)
    found = (out["ATTOM-查询结果"].str.startswith("找到")).mean() * 100
    matched = (out["ATTOM-核对结果"] == "通过").mean() * 100
    rep.to_csv(f"ATTOM覆盖率报告_{tag}.csv", encoding="utf-8-sig")
    print(f"\n查到记录：{found:.1f}%   核对通过：{matched:.1f}%")
    print(rep.to_string())
    print(f"\n结果：{out_csv}")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="NJ_3县_单户住宅_21字段_v2.csv")
    p.add_argument("--sample", type=int, help="每县随机抽 N 套")
    p.add_argument("--all", action="store_true", help="全量查询")
    p.add_argument("--limit", type=int, help="最多查询多少套（调试用）")
    p.add_argument("--apn", action="store_true", help="先按 FIPS+APN 查询，查不到再用地址")
    p.add_argument("--probe-apn", nargs=2, metavar=("FIPS", "APN"), help="按 FIPS+APN 查一套并打印 JSON")
    p.add_argument("--probe", nargs=2, metavar=("ADDRESS1", "ADDRESS2"), help="查一套并打印完整 JSON")
    run(p.parse_args())
