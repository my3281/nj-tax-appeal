"""Write per-municipality data files + meta.json for the v2 page."""
import pandas as pd, numpy as np, json, os, shutil
OUT = '../docs/data'; shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
nk = lambda x: (lambda x: ((x[:5].strip().lstrip('0') or '0') + ('.' + x[5:].strip().lstrip('0') if x[5:].strip().lstrip('0') else '')))((x or '').ljust(9))
H = pd.read_pickle('houses_v2.pkl')
C = pd.read_pickle('comps_clean.pkl')
M = pd.DataFrame(json.load(open('munis_v2.json')))
R = pd.read_csv('nj_coefficients_by_municipality.csv', dtype={'COUNTY-DISTRICT': str})
CC = json.load(open('county_coef.json'))
nf = lambda v, f=float: None if pd.isna(v) else f(v)
H['b'] = H['BLOCK'].fillna('').map(nk); H['l'] = H['LOT'].fillna('').map(nk)
C['b'] = C['BLOCK'].fillna('').map(nk); C['l'] = C['LOT'].fillna('').map(nk)
# current assessment / last tax for comps, from the house table (unambiguous keys only)
hk = H[~H.ambiguous].set_index(['COUNTY-DISTRICT', 'b', 'l'])[['net26', 'tax25', 'LAT', 'LON']]
C = C.join(hk, on=['COUNTY-DISTRICT', 'b', 'l'])
num = lambda s: pd.to_numeric(s, errors='coerce')
meta = {'valuation_date': '2025-10-01', 'tax_year': 2026, 'munis': {}}
for _, m in M.iterrows():
    code = m.code
    r = R[R['COUNTY-DISTRICT'] == code]
    if r.empty: print('no coefficients for', code, m['name']); continue
    r = r.iloc[0]
    hs = H[H['COUNTY-DISTRICT'] == code]
    houses = [[t.b, t.l, t.QUALIFIER if isinstance(t.QUALIFIER, str) else '', (t.addr or '').strip().upper() if isinstance(t.addr, str) else '',
               nf(t.land26, int), nf(t.impr26, int), nf(t.net26, int), nf(t.tax25), nf(t.net25, int),
               nf(num(t.c6), int), nf(num(t.c7)), nf(num(t.c9), int), nf(num(t.c11)), nf(num(t.c26)), nf(num(t.c21), int),
               t.c20 if isinstance(t.c20, str) else '', t.c25 if isinstance(t.c25, str) else '',
               nf(num(t.LAT)), nf(num(t.LON)), int(bool(t.ambiguous))]
              for t in hs.sort_values('PROPERTY-LOCATION').rename(columns={'PROPERTY-LOCATION': 'addr', 'LIVING-SPACE': 'c6', 'CALCULATED-ACREAGE': 'c7', 'YEAR-CONSTRUCTED': 'c9', 'BUILDING-CLASS-CODE': 'c11',
                                          'STORIES': 'c26', 'GARAGE-SPACES': 'c21', 'GARAGE-TYPE': 'c20', 'STYLE': 'c25'}).sort_values('addr').itertuples()]
    cs = C[C['COUNTY-DISTRICT'] == code]
    comps = [[t.b, t.l, (t.addr or '').strip().upper(), str(t.date.date()), int(t.price), int(t.sqft), nf(t.acres), nf(t.yb, int),
              nf(t.clsv), nf(t.sty), nf(t.garv, int), nf(t.LAT), nf(t.LON), nf(t.net26, int), nf(t.tax25), t.nu_tag if isinstance(t.nu_tag, str) else '']
             for t in cs.rename(columns={'PROPERTY-LOCATION': 'addr', 'NU-TAG': 'nu_tag'}).itertuples()]
    json.dump({'h': houses, 'c': comps}, open(f'{OUT}/m{code}.json', 'w'), separators=(',', ':'))
    b = {k[2:]: float(r[k]) for k in r.index if k.startswith('b_') and pd.notna(r[k])}
    b['cls_e'] = CC['cls_edges']; b['months_k'] = CC['months_knots']
    meta['munis'][code] = dict(name=m['name'], county=m.county, n=len(houses), nsales=int(r['n_sales']), weight=float(r['own_data_weight']),
        b=b, ch123=m.ch123, reval26=bool(m.reval26), assess_change=m.assess_change, g25=m.g25, e25=m.e25, g26_est=m.g26_est,
        signfix='' if pd.isna(r['sign_fixes']) else r['sign_fixes'],
        acc=None if pd.isna(r['median_abs_error']) else dict(n=int(r['n_tested']), mdae=float(r['median_abs_error']), w10=float(r['share_within_10pct'])))
json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1, default=float)
tot = sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT))
print('files', len(os.listdir(OUT)), 'total MB', round(tot / 1e6, 1), 'max MB', round(max(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) / 1e6, 2))
print('comps with coords', C.LAT.notna().mean().round(3), 'comps with net26', C.net26.notna().mean().round(3))
