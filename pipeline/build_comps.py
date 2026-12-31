"""Build the NJ comparable-sales library: SR1A sales (Sales2025 + Sales2026) joined to the single-family home file (build_homes.py)."""
import pandas as pd, collections, datetime as dt
import os
from counties import CODES, NU27_CODES
UP = os.environ.get('NJ_DATA', '../raw/')
v = pd.read_csv('nj_sf_homes.csv', dtype=str)

def nk(x):
    x = (x or '').ljust(9)
    base = x[:5].strip().lstrip('0') or '0'; suf = x[5:].strip().lstrip('0')
    return base + ('.' + suf if suf else '')

v['key'] = list(zip(v['COUNTY-DISTRICT'], v['BLOCK'].fillna('').map(nk), v['LOT'].fillna('').map(nk)))
dup = v['key'].duplicated(keep=False)
amb = set(v.loc[dup, 'key'])
vu = v[~dup].set_index('key')
print(f'single-family homes {len(v)}; ambiguous (same muni+block+lot, differ only by qualifier) {dup.sum()} rows / {len(amb)} keys -> not linked')

def num(s):
    s = s.strip(); return int(s) if s.isdigit() else None
def ymd(s):
    s = s.strip()
    if not (s.isdigit() and len(s) == 6) or s == '000000': return None
    try: return dt.date(2000 + int(s[:2]), int(s[2:4]), int(s[4:6]))
    except ValueError: return None

steps = collections.Counter(); rows = []
for f in ['Sales2025.txt', 'Sales2026.txt']:
    for line in open(UP + f, encoding='latin-1'):
        if line[0:2] not in CODES or line[626:629].strip() != '2':
            continue
        steps['1 Class 2 deeds, covered counties'] += 1
        key = (line[0:4], nk(line[350:359]), nk(line[359:368]))
        if key in amb: steps['x block/lot shared, cannot tell apart'] += 1; continue
        if key not in vu.index: steps['x not in the single-family file (two-family, condo, etc.)'] += 1; continue
        steps['2 matched to a single-family home'] += 1
        rows.append(dict(
            file=f, key=key, un=line[33], nu=line[34:37].strip(), anu=line[638:641].strip(),
            reported=num(line[37:46]), verified=num(line[46:55]),
            land_at_sale=num(line[55:64]), bldg_at_sale=num(line[64:73]), total_at_sale=num(line[73:82]),
            deed_date=ymd(line[338:344]), recorded=ymd(line[344:350]),
            addl_lot=line[369:378].strip(), assess_year=line[624:626],
            sr1a_year_built=num(line[652:656]), living=num(line[656:663]), sr1a_addr=line[297:322].strip()))
s = pd.DataFrame(rows)
# A deed (same parcel, deed date and prices) with an NU code from the assessor on any of its records is never used,
# even where the state marked it U: these are the 958 sales in nu_conflict_review.csv.
K = ['key', 'deed_date', 'reported', 'verified']
bad = set(map(tuple, s.loc[s.anu != '', K].astype(str).values))
s['bad'] = [t in bad for t in map(tuple, s[K].astype(str).values)]
n0 = len(s)
s = s.drop_duplicates(subset=['key', 'deed_date', 'verified'])
steps['3 same sale in both files removed'] = len(s); print('dups across files removed', n0 - len(s))
s['price'] = s.verified.where(s.verified > 0, s.reported)
st = []
s['nu27'] = (s.un == 'N') & (s.nu == '27') & s.key.map(lambda k: k[0][:2] in NU27_CODES)      # see counties.NU27
m = (s.un == 'U') | s.nu27; st.append(('4 usable per the state (U), or NU 27 only in a county that takes them', m.sum()))
m &= ~s.bad; st.append(('4b no NU code from the assessor on any record of the deed', m.sum()))
m &= s.addl_lot == ''; st.append(('5 single-parcel sale', m.sum()))
m &= s.price >= 10000; st.append(('6 price >= $10,000', m.sum()))
m &= s.deed_date.notna(); st.append(('7 valid deed date', m.sum()))
m2 = m & (s.living.fillna(0) > 0); st.append(('8 living area recorded', m2.sum()))
for k_, val in sorted(steps.items()): print(f'{k_}: {val}')
for k_, val in st: print(f'{k_}: {val}')
print('NU codes among N:', s[s.un == 'N'].nu.value_counts().head(8).to_dict())
lib = s[m].copy(); lib['NU-TAG'] = lib.nu27.map({True: 'nu27', False: ''}); print('NU 27 sales kept', int(lib.nu27.sum()))
lib = lib.join(vu, on='key')
lib['COUNTY-DISTRICT'] = lib.key.map(lambda k: k[0])
d = pd.to_datetime(lib.deed_date)
print('deed date range', d.min().date(), d.max().date())
print(lib.groupby('COUNTY').size().to_dict())
pm = lib.groupby('COUNTY-DISTRICT').size()
print('munis', len(pm), 'sales per muni: min', pm.min(), 'median', int(pm.median()), 'max', pm.max())
print('munis with <25 sales', (pm < 25).sum(), list(pm[pm < 25].index))
print('living coverage in library', f"{(lib.living.fillna(0) > 0).mean()*100:.1f}%")
print('munis with homes', v['COUNTY-DISTRICT'].nunique())
for c in ['CALCULATED-ACREAGE', 'YEAR-CONSTRUCTED', 'BUILDING-CLASS-CODE', 'GARAGE-TYPE', 'GARAGE-SPACES', 'STYLE', 'STORIES']:
    print(c, f"{lib[c].notna().mean()*100:.1f}%")
cols = ['COUNTY', 'MUNICIPALITY', 'COUNTY-DISTRICT', 'BLOCK', 'LOT', 'QUALIFIER', 'PROPERTY-LOCATION', 'deed_date', 'price', 'reported', 'verified',
        'land_at_sale', 'bldg_at_sale', 'total_at_sale', 'assess_year', 'living', 'sr1a_year_built',
        'CALCULATED-ACREAGE', 'YEAR-CONSTRUCTED', 'BUILDING-CLASS-CODE', 'GARAGE-TYPE', 'GARAGE-SPACES', 'STYLE', 'STORIES', 'BUILDING-DESCRIPTION', 'file', 'NU-TAG']
out = lib[cols].rename(columns={'deed_date': 'DEED-DATE', 'price': 'SALE-PRICE', 'reported': 'REPORTED-SALES-PRICE', 'verified': 'VERIFIED-SALES-PRICE',
      'land_at_sale': 'ASSESSED-VALUE-LAND', 'bldg_at_sale': 'ASSESSED-VALUE-BLDG', 'total_at_sale': 'ASSESSED-VALUE-TOTAL', 'assess_year': 'ASSESSMENT-YEAR',
      'living': 'LIVING-SPACE', 'sr1a_year_built': 'YEAR-BUILT', 'file': 'SOURCE-FILE'})
out.sort_values(['COUNTY-DISTRICT', 'DEED-DATE']).to_csv('nj_sf_comps_sr1a_2024_2026.csv', index=False, encoding='utf-8')
print('rows written', len(out))
