"""Fit NJ comparable-sales adjustment coefficients, one set per municipality.

Model (per municipality, log-linear hedonic on SR1A usable sales):
  ln(price) = a + b_sqft*ln(living) + b_lot*ln(acres) + b_age*age + b_cls*class
              + b_sty*stories + b_gar*garage_spaces + b_t*months + missing-indicators
Municipal coefficients are ridge-shrunk toward the county model; the fewer the sales, the stronger the pull.
"""
import numpy as np, pandas as pd, json

SRC = 'NJ_3县_可比房库_SR1A_2024-2026.csv'
REF = pd.Timestamp('2025-10-01')             # TY2026 valuation date; months measured relative to it
FEATS = ['ln_sqft', 'ln_lot', 'age', 'cls', 'stories', 'gar', 'months']
MISS = ['lot_na', 'cls_na', 'sty_na', 'gar_na']
SEED = 7

d = pd.read_csv(SRC, dtype=str)
d = d[d['市镇代码'] != '1222'].copy()                       # South Plainfield excluded by decision
num = lambda c: pd.to_numeric(d[c], errors='coerce')
d['price'] = num('成交价'); d['sqft'] = num('①居住面积(sqft)'); d['acres'] = num('②地块面积(英亩)')
yb = num('⑤建造年份').where(lambda x: x.between(1700, 2026)); d['yb'] = yb.fillna(pd.to_numeric(d['SR1A建造年份'], errors='coerce'))
d['clsv'] = num('⑥建筑等级'); d['sty'] = num('㉑层数'); d['garv'] = num('⑯车位数')
d['date'] = pd.to_datetime(d['过户日期'])

steps = [('可比房库（不含 South Plainfield）', len(d))]
d = d[d.sqft.between(400, 15000)]; steps.append(('居住面积 400–15,000 sqft', len(d)))
d = d[d.price.between(75000, 10_000_000)]; steps.append(('成交价 $75k–$10M', len(d)))
d = d[d.yb.notna()]; steps.append(('有建造年份', len(d)))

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
d['muni'] = d['市镇代码']; d['county'] = d['县']
GMED = X.median()


def design(Xs, med):
    med = med.fillna(GMED)
    Z = Xs[FEATS + MISS].copy()
    for c in FEATS:
        Z[c] = Z[c].fillna(med[c])          # missing filled with municipal median; indicator absorbs the level shift
    return Z


def ridge(Z, yy, prior, lam):
    """Ridge toward prior on standardized features. Returns coef dict (raw units) and intercept."""
    cols = list(Z.columns)
    mu, sd = Z.mean(), Z.std().replace(0, 1).fillna(1)
    S = ((Z - mu) / sd).values
    b0 = np.array([prior.get(c, 0.0) * sd[c] for c in cols])
    yc = yy.values - yy.mean()
    A = S.T @ S + lam * np.eye(len(cols))
    b = np.linalg.solve(A, S.T @ yc + lam * b0)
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
            s = 1.4826 * np.median(np.abs(r - np.median(r)))
            keep = np.abs(r - np.median(r)) < 3.5 * s
            d.loc[idx[~keep], 'outlier'] = True
            idx = idx[keep.values]
    county_coef[cty] = {c: coef[c] for c in FEATS + MISS}
d['outlier'] = d.get('outlier', False)
d['outlier'] = d['outlier'].fillna(False).astype(bool)
steps.append(('剔除县模型残差 >3.5σ 的异常成交', int((~d.outlier).sum())))
d = d[~d.outlier]; X = X.loc[d.index]; y = y.loc[d.index]
d.to_pickle('comps_clean.pkl')

# 2) Municipal models, shrunk to county; hold-out test on a random 20%
rng = np.random.default_rng(SEED)
d['test'] = rng.random(len(d)) < 0.2
out, acc = [], []
for (cty, mun), g in d.groupby(['county', 'muni']):
    n = len(g)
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
    out.append(dict(县=cty, 市镇代码=mun, 市镇名称=g['市镇名称'].iloc[0], 成交笔数=n, 本镇数据权重=round(w, 2),
                    中位成交价=int(np.exp(y.loc[g.index].median())), 中位面积=int(d.loc[g.index, 'sqft'].median()),
                    **{f'b_{c}': coef[c] for c in FEATS + MISS}, intercept=icpt,
                    **{f'med_{c}': float(med[c]) for c in FEATS}))
res = pd.DataFrame(out)
SIGN = {'b_ln_sqft': 1, 'b_ln_lot': 1, 'b_cls': 1, 'b_gar': 1, 'b_age': -1}
flags = []
for c, sg in SIGN.items():
    bad = res[c] * sg < 0
    flags.append(bad.map(lambda b, c=c: c[2:] if b else ''))
    res.loc[bad, c] = 0.0
res['符号修正'] = pd.concat(flags, axis=1).apply(lambda r: ','.join(x for x in r if x), axis=1)

# Practical rates
res['面积每+1%'] = res.b_ln_sqft                                  # elasticity: % price per 1% more living area
res['地块每+1%'] = res.b_ln_lot
res['房龄每+1年'] = np.exp(res.b_age) - 1
res['建筑等级每+1级'] = np.exp(res.b_cls) - 1
res['层数每+1层'] = np.exp(res.b_stories) - 1
res['车位每+1个'] = np.exp(res.b_gar) - 1
res['每月时间趋势'] = np.exp(res.b_months) - 1
res['年化时间趋势'] = np.exp(res.b_months * 12) - 1

ae = pd.DataFrame(acc, columns=['muni', 'err'])
ae['abs'] = ae.err.abs()
by = ae.groupby('muni').agg(检验笔数=('abs', 'size'), 中位绝对误差=('abs', 'median'), 误差10内占比=('abs', lambda s: (s < 0.1).mean()))
res = res.join(by, on='市镇代码')
res.to_csv('NJ_调整系数_按市镇.csv', index=False, encoding='utf-8-sig')
json.dump({'county_coef': county_coef, 'ref_date': str(REF.date()), 'steps': steps}, open('county_coef.json', 'w'), ensure_ascii=False, indent=1)

for s, n in steps: print(f'{s}: {n}')
print('\nOverall hold-out: n', len(ae), 'median abs err', round(ae['abs'].median(), 3), 'within10', round((ae['abs'] < .1).mean(), 3),
      'median signed', round(ae.err.median(), 3))
for cty in ['Bergen', 'Essex', 'Middlesex']:
    m = ae.muni.isin(res[res.县 == cty].市镇代码)
    print(cty, 'median abs', round(ae[m]['abs'].median(), 3), 'within10', round((ae[m]['abs'] < .1).mean(), 3))
print('\nCounty coefficients (practical):')
for cty, c in county_coef.items():
    print(cty, {'sqft_elast': round(c['ln_sqft'], 3), 'lot_elast': round(c['ln_lot'], 3), 'age/yr': f"{(np.exp(c['age'])-1)*100:.2f}%",
                'class/lvl': f"{(np.exp(c['cls'])-1)*100:.1f}%", 'story': f"{(np.exp(c['stories'])-1)*100:.1f}%",
                'garage': f"{(np.exp(c['gar'])-1)*100:.1f}%", 'trend/yr': f"{(np.exp(c['months']*12)-1)*100:.1f}%"})
q = res[['面积每+1%', '地块每+1%', '房龄每+1年', '建筑等级每+1级', '车位每+1个', '年化时间趋势', '中位绝对误差']].describe(percentiles=[.1, .5, .9]).round(3)
print('\nAcross municipalities:\n', q.loc[['count', '10%', '50%', '90%', 'min', 'max']].to_string())
