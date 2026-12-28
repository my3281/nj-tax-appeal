import numpy as np, pandas as pd, json, os
import sys; sys.path.insert(0,'..')
from counties import EXCLUDE, NAME
REF=pd.Timestamp('2025-10-01'); FIT_TO=pd.Timestamp('2025-09-30')
# Same model form as single-family: class bands and time knots shared from ../county_coef.json, extra shrinkage on them.
CC=json.load(open(os.environ.get('SF_COEF','../county_coef.json'))); CLS_E=CC['cls_edges']; MK=CC['months_knots']
PEN={'months':25.0,'cls':5.0}
COLS=['ln_sqft','ln_lot','age','stories','gar']+[f'cls_s{j}' for j in range(1,len(CLS_E)+1)]+['months']+[f'months_h{j}' for j in range(1,len(MK)+1)]
FEATS=['ln_sqft','ln_lot','age','cls','stories','gar','months']; MISS=['lot_na','cls_na','sty_na','gar_na']
L=pd.read_pickle('lib_mt.pkl')
d=L[~L.muni.isin(EXCLUDE)].copy(); d['type']=d.p_type
steps={}
def st(t,lab,n): steps.setdefault(t,[]).append((lab,int(n)))
for t,g in d.groupby('type'): st(t,'comp library (excluding South Plainfield)',len(g))
d=d[d.sqft.between(300,15000)]; [st(t,'living area 300-15,000 sq ft',len(g)) for t,g in d.groupby('type')]
d=d[d.price.between(75000,10_000_000)]; [st(t,'price $75k-$10M',len(g)) for t,g in d.groupby('type')]
d=d[d.yb.notna()]; [st(t,'year built known',len(g)) for t,g in d.groupby('type')]
X=pd.DataFrame(index=d.index)
X['ln_sqft']=np.log(d.sqft); X['lot_na']=(d.acres.isna()|(d.acres<=0)).astype(float)
X['ln_lot']=np.log(d.acres.where(d.acres>0).clip(0.02,10)); X['age']=(2026-d.yb).clip(0,150)
X['cls_na']=(d.clsv.isna()|(d.clsv<12)|(d.clsv>25)).astype(float); X['cls']=d.clsv.where(X.cls_na==0)
X['sty_na']=d.sty.isna().astype(float); X['stories']=d.sty.clip(1,3)
X['gar_na']=d.garv.isna().astype(float); X['gar']=d.garv.clip(0,4)
X['months']=(d.date-REF).dt.days/30.44
y=np.log(d.price)
GMED=X.median()
def design(Xs,med):
    med=med.fillna(GMED); Z=Xs[FEATS+MISS].copy()
    for c in FEATS: Z[c]=Z[c].fillna(med[c]).fillna(0)
    band=np.searchsorted(CLS_E,Xs['cls'].values,side='right')
    for j in range(1,len(CLS_E)+1): Z[f'cls_s{j}']=((band==j)&Xs['cls'].notna().values).astype(float)
    for j,k in enumerate(MK,1): Z[f'months_h{j}']=np.maximum(Z['months']-k,0)
    return Z[COLS+MISS]
def ridge(Z,yy,prior,lam):
    cols=list(Z.columns); mu,sd=Z.mean(),Z.std().replace(0,1).fillna(1); S=((Z-mu)/sd).values
    b0=np.array([prior.get(c,0.0)*sd[c] for c in cols]); yc=yy.values-yy.mean()
    Lv=lam*np.array([PEN.get(c.split('_h')[0] if c.startswith('months') else c.split('_s')[0],1.0) for c in cols])
    b=np.linalg.solve(S.T@S+np.diag(Lv),S.T@yc+Lv*b0)
    coef={c:float(b[i]/sd[c]) for i,c in enumerate(cols)}; return coef, float(yy.mean()-sum(coef[c]*mu[c] for c in cols))
def predict(Z,coef,icpt): return icpt+sum(Z[c]*coef[c] for c in Z.columns)
cc={}; d['outlier']=False
for (t,cty),g in d.groupby(['type','p_cty']) if 'p_cty' in d else []: pass
d['county']=d.muni.str[:2].map(NAME)
# A county with few sales of a type cannot fix its own rates: below MIN_CTY sales its model is pulled toward the model of all
# covered counties for that type, the more the fewer its sales. With no sales at all it uses that model as it is.
MIN_CTY=150; state={}
for t,g in d.groupby('type'):
    g=g[g.date<=FIT_TO]; Z=design(X.loc[g.index],X.loc[g.index].median()); D=pd.get_dummies(d.loc[g.index,'muni'],drop_first=True,dtype=float)
    ZZ=pd.concat([Z,D],axis=1); c0,i0=ridge(ZZ,y.loc[g.index],{},1.0); r=y.loc[g.index]-predict(ZZ,c0,i0); s=1.4826*np.median(np.abs(r-np.median(r)))
    k=(np.abs(r-np.median(r))<3.5*s).values; c0,_=ridge(ZZ[k],y.loc[g.index][k],{},1.0); state[t]={c:c0[c] for c in COLS+MISS}
for (t,cty),g in d.groupby(['type','county']):
    idx=g.index; small=len(g)<MIN_CTY; prior,lam=(state[t],600.0/len(g)) if small else ({},1.0)
    for it in range(2):
        Z=design(X.loc[idx],X.loc[idx].median()); D=pd.get_dummies(d.loc[idx,'muni'],drop_first=True,dtype=float)
        ZZ=pd.concat([Z,D],axis=1); coef,icpt=ridge(ZZ,y.loc[idx],prior,lam); r=y.loc[idx]-predict(ZZ,coef,icpt)
        if it==0:
            s=1.4826*np.median(np.abs(r-np.median(r))); keep=np.abs(r-np.median(r))<3.5*s
            d.loc[idx[~keep.values],'outlier']=True; idx=idx[keep.values]
            idx=idx[(d.loc[idx,'date']<=FIT_TO).values]          # county rates from pre-valuation-date sales
    cc[(t,cty)]={c:coef[c] for c in COLS+MISS}
for t in state:
    for cty in NAME.values(): cc.setdefault((t,cty),state[t])
for t,g in d.groupby('type'): st(t,'outliers over 3.5 sigma removed',int((~g.outlier).sum()))
d=d[~d.outlier]; X=X.loc[d.index]; y=y.loc[d.index]
SIGN={'ln_sqft':1,'ln_lot':1,'gar':1,'age':-1}
def tf(b,m): return b['months']*m+sum(b[f'months_h{j}']*max(m-k,0) for j,k in enumerate(MK,1))
res={}
for (t,cty,mun),g0 in d.groupby(['type','county','muni']):
    g=g0[g0.date<=FIT_TO]; n=len(g)
    if n<3: continue                                      # county model is used
    coef,icpt=ridge(design(X.loc[g.index],X.loc[g.index].median()),y.loc[g.index],cc[(t,cty)],max(2.0,600.0/n))
    fix=[k for k,sg in SIGN.items() if coef[k]*sg<0]
    for k in fix: coef[k]=0.0
    if max(abs(tf(coef,0)-tf(coef,m)) for m in np.arange(-12,0.01,0.5))>0.25:
        for k in ['months']+[f'months_h{j}' for j in range(1,len(MK)+1)]: coef[k]=cc[(t,cty)][k]
        fix.append('time→county')
    res.setdefault(t,{})[mun]=dict(b={k:coef[k] for k in COLS+MISS},n=n,weight=round(n/(n+300),2),signfix=','.join(fix))
# municipalities with no sales of a type fall back to the county model
cty_b={t:{c:{k:v for k,v in cc[(t,c)].items()} for (tt,c) in cc if tt==t} for t in d.type.unique()}
json.dump({'muni':res,'county':{t:{c:cc[(t,c)] for (tt,c) in cc if tt==t} for t in d.type.unique()},'steps':steps},open('coef_mt.json','w'),ensure_ascii=False,indent=1)
d.to_pickle('comps_mt.pkl')
for t,v in steps.items(): print(t,v)
for t in res: 
    B=pd.DataFrame({m:r['b'] for m,r in res[t].items()}).T
    print(t,len(res[t]),'median: sqft %.2f lot %.2f age %.4f'%tuple(B[c].median() for c in ['ln_sqft','ln_lot','age']))
