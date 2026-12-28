"""Fit NJ comparable-sales adjustment coefficients, one set per municipality.

Model (per municipality, log-linear hedonic on SR1A usable sales):
  ln(price) = a + b_sqft*ln(living) + b_lot*ln(acres) + b_age*age + b_cls*class
              + b_sty*stories + b_gar*garage_spaces + b_t*months + missing-indicators
Municipal coefficients are ridge-shrunk toward the county model; the fewer the sales, the stronger the pull.
Building class enters as steps (one level shift per class band) and sale month as a piecewise-linear trend with
three knots, so seasonal swings are not forced onto one straight line. Coefficients are fitted only on sales up to
the valuation date (FIT_TO); later sales stay in the comp library but never inform the rates.
"""
import numpy as np, pandas as pd, json
from counties import ACTIVE, EXCLUDE

SRC = 'nj_sf_comps_sr1a_2024_2026.csv'
REF = pd.Timestamp('2025-10-01')             # TY2026 valuation date; months measured relative to it
FEATS = ['ln_sqft', 'ln_lot', 'age', 'cls', 'stories', 'gar', 'months']
MISS = ['lot_na', 'cls_na', 'sty_na', 'gar_na']
SEED = 7
# Extra shrinkage toward the county for the time trend and class bands: a town's few sales cannot pin down a
# four-segment trend or eight class steps on their own.
PEN = {'months': 25.0, 'cls': 5.0}
FIT_TO = pd.Timestamp('2025-09-30')       # only pre-valuation-date sales inform the coefficients
MIN_CLS = 20                             # class levels with fewer fitting sales merge into the neighbouring band

d = pd.read_csv(SRC, dtype=str)
d = d[~d['COUNTY-DISTRICT'].isin(EXCLUDE)].copy()                       # South Plainfield excluded by decision
num = lambda c: pd.to_numeric(d[c], errors='coerce')
d['price'] = num('SALE-PRICE'); d['sqft'] = num('LIVING-SPACE'); d['acres'] = num('CALCULATED-ACREAGE')
yb = num('YEAR-CONSTRUCTED').where(lambda x: x.between(1700, 2026)); d['yb'] = yb.fillna(pd.to_numeric(d['YEAR-BUILT'], errors='coerce'))
d['clsv'] = num('BUILDING-CLASS-CODE'); d['sty'] = num('STORIES'); d['garv'] = num('GARAGE-SPACES')
d['date'] = pd.to_datetime(d['DEED-DATE'])

steps = [('comp library (excluding South Plainfield)', len(d))]
d = d[d.sqft.between(400, 15000)]; steps.append(('living area 400-15,000 sq ft', len(d)))
d = d[d.price.between(75000, 10_000_000)]; steps.append(('price $75k-$10M', len(d)))
d = d[d.yb.notna()]; steps.append(('year built known', len(d)))

X = pd.DataFrame(index=d.index)
X['ln_sqft'] = np.log(d.sqft)
X['lot_na'] = (d.acres.isna() | (d.acres <= 0)).astype(float)
X['ln_lot'] = np.log(d.acres.where(d.acres > 0).clip(0.02, 10))
X['age'] = (2026 - d.yb).clip(0, 150)
X['cls_na'] = (d.clsv.isna() | (d.clsv < 12) | (d.clsv > 25)).astype(float)   # class 10 and out-of-range treated as unknown
X['cls'] = d.clsv.where(X.cls_na == 0)
X['sty_na'] = d.sty.isna().astype(float); X['stories'] = d.sty.clip(1, 3)
X['gar_na'] = d.garv.isna().astype(float); X['gar'] = d.garv.clip(0, 4)
X['months'] = (d.date - REF).dt.days / 30.44
y = np.log(d.price)
d['muni'] = d['COUNTY-DISTRICT']; d['county'] = d['COUNTY']
GMED = X.median()
FIT = d.date <= FIT_TO
lv = X.loc[FIT, 'cls'].round().value_counts().sort_index(); lv = [float(v) for v, k in lv.items() if k >= MIN_CLS]
CLS_E = [(a + b) / 2 for a, b in zip(lv[:-1], lv[1:])]              # band edges between common class levels
MK = [float(v) for v in X.loc[FIT, 'months'].quantile([.25, .5, .75])]   # knots of the time trend
COLS = ['ln_sqft', 'ln_lot', 'age', 'stories', 'gar'] + [f'cls_s{j}' for j in range(1, len(CLS_E) + 1)] \
       + ['months'] + [f'months_h{j}' for j in range(1, len(MK) + 1)]


def design(Xs, med):
    med = med.fillna(GMED)
    Z = Xs[FEATS + MISS].copy()
    for c in FEATS:
        Z[c] = Z[c].fillna(med[c])          # missing filled with municipal median; indicator absorbs the level shift
    band = np.searchsorted(CLS_E, Xs['cls'].values, side='right')       # 0 = lowest band (reference)
    for j in range(1, len(CLS_E) + 1):
        Z[f'cls_s{j}'] = ((band == j) & Xs['cls'].notna().values).astype(float)
    for j, k in enumerate(MK, 1):
        Z[f'months_h{j}'] = np.maximum(Z['months'] - k, 0)
    return Z[COLS + MISS]


def ridge(Z, yy, prior, lam):
    """Ridge toward prior on standardized features. Returns coef dict (raw units) and intercept."""
    cols = list(Z.columns)
    mu, sd = Z.mean(), Z.std().replace(0, 1).fillna(1)
    S = ((Z - mu) / sd).values
    b0 = np.array([prior.get(c, 0.0) * sd[c] for c in cols])
    yc = yy.values - yy.mean()
    L = lam * np.array([PEN.get(c.split('_h')[0] if c.startswith('months') else c.split('_s')[0], 1.0) for c in cols])
    A = S.T @ S + np.diag(L)
    b = np.linalg.solve(A, S.T @ yc + L * b0)
    coef = {c: float(b[i] / sd[c]) for i, c in enumerate(cols)}
    icpt = float(yy.mean() - sum(coef[c] * mu[c] for c in cols))
    return coef, icpt


def predict(Z, coef, icpt):
    return icpt + sum(Z[c] * coef[c] for c in Z.columns)


# 1) County models (with municipal fixed effects), trimmed for outliers
county_coef = {}
for cty, g in d.groupby('county'):
    idx = g.index
    for it in range(2):
        med = X.loc[idx].median()
        Z = design(X.loc[idx], med)
        D = pd.get_dummies(d.loc[idx, 'muni'], drop_first=True, dtype=float)
        ZZ = pd.concat([Z, D], axis=1)
        coef, icpt = ridge(ZZ, y.loc[idx], {}, 1.0)
        r = y.loc[idx] - predict(ZZ, coef, icpt)
        if it == 0:
            s_ = 1.4826 * np.median(np.abs(r - np.median(r)))
            keep = np.abs(r - np.median(r)) < 3.5 * s_
            d.loc[idx[~keep], 'outlier'] = True
            idx = idx[keep.values]
            idx = idx[FIT.loc[idx].values]                   # county coefficients from pre-valuation-date sales
    county_coef[cty] = {c: coef[c] for c in COLS + MISS}
d['outlier'] = d.get('outlier', False)
d['outlier'] = d['outlier'].fillna(False).astype(bool)
steps.append(('outliers over 3.5 sigma from the county model removed', int((~d.outlier).sum())))
d = d[~d.outlier]; X = X.loc[d.index]; y = y.loc[d.index]; FIT = FIT.loc[d.index]
d.to_pickle('comps_clean.pkl')

# 2) Municipal models, shrunk to county; hold-out test on a random 20%
rng = np.random.default_rng(SEED)
d['test'] = rng.random(len(d)) < 0.2
out, acc = [], []
for (cty, mun), g0 in d.groupby(['county', 'muni']):
    g = g0[FIT.loc[g0.index].values]          # fit on pre-valuation-date sales only
    n = len(g)
    if n == 0:
        out.append({'COUNTY': cty, 'COUNTY-DISTRICT': mun, 'MUNICIPALITY': g0['MUNICIPALITY'].iloc[0], 'n_sales': len(g0), 'n_fit': 0, 'own_data_weight': 0.0,
                        'median_price': int(np.exp(y.loc[g0.index].median())), 'median_living_area': int(d.loc[g0.index, 'sqft'].median()),
                        **{f'b_{c}': county_coef[cty][c] for c in COLS + MISS}, 'intercept': float('nan')})
        continue
    lam = max(2.0, 600.0 / n)                # few sales -> strong pull to county
    prior = county_coef[cty]
    # hold-out evaluation
    tr, te = g[~g.test].index, g[g.test].index
    if len(tr) >= 8 and len(te) >= 3:
        med = X.loc[tr].median()
        coef_t, icpt_t = ridge(design(X.loc[tr], med), y.loc[tr], prior, max(2.0, 600.0 / len(tr)))
        e = np.exp(predict(design(X.loc[te], med), coef_t, icpt_t) - y.loc[te]) - 1
        acc += [(mun, float(v)) for v in e]
    med = X.loc[g.index].median()
    coef, icpt = ridge(design(X.loc[g.index], med), y.loc[g.index], prior, lam)
    w = n / (n + 600.0 / 2)                  # rough share of the municipal data in the estimate, for reporting
    out.append({'COUNTY': cty, 'COUNTY-DISTRICT': mun, 'MUNICIPALITY': g['MUNICIPALITY'].iloc[0], 'n_sales': len(g0), 'n_fit': n, 'own_data_weight': round(w, 2),
                    'median_price': int(np.exp(y.loc[g.index].median())), 'median_living_area': int(d.loc[g.index, 'sqft'].median()),
                    **{f'b_{c}': coef[c] for c in COLS + MISS}, 'intercept': icpt,
                    **{f'med_{c}': float(med[c]) for c in FEATS}})
res = pd.DataFrame(out)
SIGN = {'b_ln_sqft': 1, 'b_ln_lot': 1, 'b_gar': 1, 'b_age': -1}
flags = []
for c, sg in SIGN.items():
    bad = res[c] * sg < 0
    flags.append(bad.map(lambda b, c=c: c[2:] if b else ''))
    res.loc[bad, c] = 0.0
res['sign_fixes'] = pd.concat(flags, axis=1).apply(lambda r: ','.join(x for x in r if x), axis=1)
# A town whose own time curve moves a 2024/10–2025/9 sale by more than 25% is not credible: use its county's curve.
TCOL = ['b_months'] + [f'b_months_h{j}' for j in range(1, len(MK) + 1)]
def tf(row, m): return row.b_months * m + sum(row[f'b_months_h{j}'] * max(m - k, 0) for j, k in enumerate(MK, 1))
wild = res.apply(lambda row: max(abs(tf(row, 0) - tf(row, m)) for m in np.arange(-12, 0.01, 0.5)) > 0.25, axis=1)
for i in res.index[wild]:
    for c in TCOL: res.loc[i, c] = county_coef[res.loc[i, 'COUNTY']][c[2:]]
res.loc[wild, 'sign_fixes'] = res.loc[wild, 'sign_fixes'].map(lambda x: ','.join([v for v in [x, 'time→county'] if v]))
print('time curve replaced by county:', list(res.loc[wild, 'MUNICIPALITY']))

# Practical rates
res['per_1pct_living_area'] = res.b_ln_sqft                                  # elasticity: % price per 1% more living area
res['per_1pct_lot'] = res.b_ln_lot
res['per_year_of_age'] = np.exp(res.b_age) - 1
res['top_vs_bottom_class_band'] = np.exp(res[f'b_cls_s{len(CLS_E)}']) - 1
res['per_story'] = np.exp(res.b_stories) - 1
res['per_garage_space'] = np.exp(res.b_gar) - 1
seg = res.b_months + sum(res[f'b_months_h{j}'] for j, k in enumerate(MK, 1) if k < 0)   # slope of the segment holding 10/1/2025
res['monthly_time_trend'] = np.exp(seg) - 1
res['annual_time_trend'] = np.exp(seg * 12) - 1

ae = pd.DataFrame(acc, columns=['muni', 'err'])
ae['abs'] = ae.err.abs()
by = ae.groupby('muni').agg(n_tested=('abs', 'size'), median_abs_error=('abs', 'median'), share_within_10pct=('abs', lambda s: (s < 0.1).mean()))
res = res.join(by, on='COUNTY-DISTRICT')
res.to_csv('nj_coefficients_by_municipality.csv', index=False, encoding='utf-8')
json.dump({'county_coef': county_coef, 'ref_date': str(REF.date()), 'fit_to': str(FIT_TO.date()), 'cls_edges': CLS_E, 'months_knots': MK, 'steps': steps}, open('county_coef.json', 'w'), ensure_ascii=False, indent=1)

for s, n in steps: print(f'{s}: {n}')
print('\nOverall hold-out: n', len(ae), 'median abs err', round(ae['abs'].median(), 3), 'within10', round((ae['abs'] < .1).mean(), 3),
      'median signed', round(ae.err.median(), 3))
for cty in ACTIVE:
    m = ae.muni.isin(res[res['COUNTY'] == cty]['COUNTY-DISTRICT'])
    print(cty, 'median abs', round(ae[m]['abs'].median(), 3), 'within10', round((ae[m]['abs'] < .1).mean(), 3))
print('\nCounty coefficients (practical):')
for cty, c in county_coef.items():
    print(cty, {'sqft_elast': round(c['ln_sqft'], 3), 'lot_elast': round(c['ln_lot'], 3), 'age/yr': f"{(np.exp(c['age'])-1)*100:.2f}%",
'story': f"{(np.exp(c['stories'])-1)*100:.1f}%",
                'garage': f"{(np.exp(c['gar'])-1)*100:.1f}%", 'trend/yr (first segment)': f"{(np.exp(c['months']*12)-1)*100:.1f}%"})
q = res[['per_1pct_living_area', 'per_1pct_lot', 'per_year_of_age', 'top_vs_bottom_class_band', 'per_garage_space', 'annual_time_trend', 'median_abs_error']].describe(percentiles=[.1, .5, .9]).round(3)
print('\nAcross municipalities:\n', q.loc[['count', '10%', '50%', '90%', 'min', 'max']].to_string())
