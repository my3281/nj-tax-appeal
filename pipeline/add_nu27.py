"""Add sales coded NU 27 (sale before a revaluation or reassessment takes effect) as comparable sales.

A sale qualifies when the state marked it non-usable with code 27 and no other code (the assessor's code is blank
or also 27), it is a single-parcel Class 2 sale in the comp window (10/1/2024-9/30/2025), the price is $75k-$10M,
SR1A gives a living area of 400-15,000 sq ft, and it matches exactly one non-condo home in the site data.
Each added row carries a flag ('nu27') so the app can label it. Run after the site data is built:
    NJ_DATA=../raw/ python add_nu27.py
Re-running replaces the rows added before."""
import os, json, glob, datetime as dt
RAW = os.environ.get('NJ_DATA', '../raw/'); DATA = '../docs/data/'
def nk(x):
    x = (x or '').ljust(9); b = x[:5].strip().lstrip('0') or '0'; s = x[5:].strip().lstrip('0'); return b + ('.' + s if s else '')
num = lambda s: int(s) if s.strip().isdigit() else None
def ymd(s):
    try: return str(dt.date(2000 + int(s[:2]), int(s[2:4]), int(s[4:6])))
    except ValueError: return None
sales = {}
for f in ['Sales2025.txt', 'Sales2026.txt']:
    for L in open(RAW + f, encoding='latin-1'):
        if L[33] != 'N' or L[34:37].strip() != '27' or L[638:641].strip() not in ('', '27'): continue
        if L[626:629].strip() != '2' or L[369:378].strip(): continue
        d = L[338:344]; d = ymd(d) if d.isdigit() else None
        rep, ver, liv = num(L[37:46]), num(L[46:55]), num(L[656:663])
        price = ver if ver else rep
        if not d or not ('2024-10-01' <= d <= '2025-09-30') or not price or not (75000 <= price <= 10_000_000) or not liv or not (400 <= liv <= 15000): continue
        sales[(L[:4], nk(L[350:359]), nk(L[359:368]), d, price)] = liv
n = 0
for p in sorted(glob.glob(DATA + 'm[0-9]*.json')):
    m = p[-9:-5]; D = json.load(open(p))
    D['c'] = [r for r in D['c'] if not (len(r) > 17 and r[17] == 'nu27')]
    have = {(r[0], r[1], r[3], r[4]) for r in D['c']}
    homes = {}
    for h in D['h']:
        t = (h[20] if len(h) > 20 else '') or '1'
        if t != 'C': homes.setdefault((h[0], h[1]), []).append(h)
    for (mu, b, l, d, price), liv in sales.items():
        if mu != m or (b, l, d, price) in have or len(homes.get((b, l), [])) != 1: continue
        h = homes[(b, l)][0]; t = (h[20] if len(h) > 20 else '') or '1'
        D['c'].append([b, l, h[3], d, price, liv, h[10], h[11], h[12], h[13], h[14], h[17], h[18], h[6], h[7], t, '', 'nu27']); n += 1
    json.dump(D, open(p, 'w'), separators=(',', ':'))
print('NU 27 sales added:', n)
