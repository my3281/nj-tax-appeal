"""Build the detached single-family home file straight from the 2026 MOD-IV tax lists -> nj_sf_homes.csv.

Replaces the hand-assembled three-county 21-field file. Living area comes from the latest Class 2 SR-1A deed of the parcel
(any usability code: it describes the house, not the price), or from a description that states it.
"""
import os, pandas as pd
import bdesc
from counties import ACTIVE, CODES, modiv_file
from modiv_types import property_type
UP = os.environ.get('NJ_DATA', '../raw/')


def nk(x):
    x = (x or '').ljust(9); b = x[:5].strip().lstrip('0') or '0'; s = x[5:].strip().lstrip('0')
    return b + ('.' + s if s else '')


names = pd.read_csv('municipal_2026.csv', dtype=str).set_index('code').name.to_dict()
living = {}
for f in ['Sales2025.txt', 'Sales2026.txt']:
    for L in open(UP + f, encoding='latin-1'):
        if L[0:2] not in CODES or L[626:629].strip() != '2': continue
        a, d = L[656:663].strip(), L[338:344].strip()
        if not a.isdigit() or int(a) == 0 or not d.isdigit() or d == '000000': continue
        k = (L[0:4], nk(L[350:359]), nk(L[359:368])); date = f'20{d[:2]}-{d[2:4]}-{d[4:]}'
        if k not in living or date >= living[k][0]: living[k] = (date, int(a), L[652:656])
rows, keys, skipped = [], [], {}
for county in ACTIVE:
    for L in open(UP + modiv_file(county), encoding='latin-1'):
        bd, cls = L[83:98].strip(), L[410:415].strip()
        if L[55:58].strip() != '2' or property_type('2', L[22:33].strip(), L[350:352], cls, bd) != '1F': continue
        if L[0:4] not in names: skipped[L[0:4]] = skipped.get(L[0:4], 0) + 1; continue      # not in municipal_2026.csv
        yb = L[415:419].strip(); acres = L[118:127].strip(); acres = int(acres) / 1e4 if acres.isdigit() else 0
        keys.append((L[0:4], nk(L[4:13]), nk(L[13:22])))
        rows.append({'COUNTY': county, 'MUNICIPALITY': names[L[0:4]], 'PROPERTY-LOCATION': L[58:83].strip(), 'LOT': L[13:22].rstrip(), 'QUALIFIER': L[22:33].strip(),
                     'LIVING-SPACE': bdesc.living_area(bd), 'CALCULATED-ACREAGE': acres or None, 'COUNTY-DISTRICT': L[0:4], 'BLOCK': L[4:13].rstrip(),
                     'YEAR-CONSTRUCTED': yb if yb.isdigit() and 1700 <= int(yb) <= 2026 else None, 'BUILDING-CLASS-CODE': cls,
                     'GARAGE-TYPE': bdesc.garage_type(bd), 'GARAGE-SPACES': bdesc.garage_spaces(bd), 'STYLE': bdesc.style(bd), 'STORIES': bdesc.stories(bd),
                     'BUILDING-DESCRIPTION': bd, 'CHECK-LIVING-SPACE-SOURCE': 'MOD-IV building description' if bdesc.living_area(bd) else ''})
seen = pd.Series(keys).value_counts()
for r, k in zip(rows, keys):
    if seen[k] == 1 and k in living and not r['LIVING-SPACE']:
        r['LIVING-SPACE'] = living[k][1]; r['CHECK-LIVING-SPACE-SOURCE'] = f'SR1A sale {living[k][0]}'
D = pd.DataFrame(rows); D['GARAGE-SPACES'] = D['GARAGE-SPACES'].astype('Int64'); D['LIVING-SPACE'] = D['LIVING-SPACE'].astype('Int64')
D.to_csv('nj_sf_homes.csv', index=False)
print('single-family homes', len(D), D.groupby('COUNTY').size().to_dict())
print('skipped, town not in municipal_2026.csv:', skipped)
print('coverage %', {c: round(D[c].replace('', None).notna().mean() * 100, 1) for c in ['LIVING-SPACE', 'CALCULATED-ACREAGE', 'YEAR-CONSTRUCTED', 'BUILDING-CLASS-CODE', 'GARAGE-SPACES', 'STORIES', 'STYLE']})
