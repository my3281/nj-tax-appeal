import numpy as np, pandas as pd, json
REF=pd.Timestamp('2025-10-01')
FEATS=['ln_sqft','ln_lot','age','cls','stories','gar','months']; MISS=['lot_na','cls_na','sty_na','gar_na']
L=pd.read_pickle('lib_mt.pkl')
d=L[(L.muni!='1222')].copy(); d['type']=d.p_type
steps={}
def st(t,lab,n): steps.setdefault(t,[]).append((lab,int(n)))
for t,g in d.groupby('type'): st(t,'可比房库（不含 South Plainfield）',len(g))
d=d[d.sqft.between(300,15000)]; [st(t,'居住面积 300–15,000 sqft',len(g)) for t,g in d.groupby('type')]
d=d[d.price.between(75000,10_000_000)]; [st(t,'成交价 $75k–$10M',len(g)) for t,g in d.groupby('type')]
d=d[d.yb.notna()]; [st(t,'有建造年份',len(g)) for t,g in d.groupby('type')]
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
    return Z
def ridge(Z,yy,prior,lam):
    cols=list(Z.columns); mu,sd=Z.mean(),Z.std().replace(0,1).fillna(1); S=((Z-mu)/sd).values
    b0=np.array([prior.get(c,0.0)*sd[c] for c in cols]); yc=yy.values-yy.mean()
    b=np.linalg.solve(S.T@S+lam*np.eye(len(cols)),S.T@yc+lam*b0)
    coef={c:float(b[i]/sd[c]) for i,c in enumerate(cols)}; return coef, float(yy.mean()-sum(coef[c]*mu[c] for c in cols))
def predict(Z,coef,icpt): return icpt+sum(Z[c]*coef[c] for c in Z.columns)
cc={}; d['outlier']=False
for (t,cty),g in d.groupby(['type','p_cty']) if 'p_cty' in d else []: pass
cmap={'02':'Bergen','07':'Essex','12':'Middlesex'}; d['county']=d.muni.str[:2].map(cmap)
for (t,cty),g in d.groupby(['type','county']):
    idx=g.index
    for it in range(2):
        Z=design(X.loc[idx],X.loc[idx].median()); D=pd.get_dummies(d.loc[idx,'muni'],drop_first=True,dtype=float)
        ZZ=pd.concat([Z,D],axis=1); coef,icpt=ridge(ZZ,y.loc[idx],{},1.0); r=y.loc[idx]-predict(ZZ,coef,icpt)
        if it==0:
            s=1.4826*np.median(np.abs(r-np.median(r))); keep=np.abs(r-np.median(r))<3.5*s
            d.loc[idx[~keep.values],'outlier']=True; idx=idx[keep.values]
    cc[(t,cty)]={c:coef[c] for c in FEATS+MISS}
for t,g in d.groupby('type'): st(t,'剔除残差 >3.5σ 的离群成交',int((~g.outlier).sum()))
d=d[~d.outlier]; X=X.loc[d.index]; y=y.loc[d.index]
SIGN={'ln_sqft':1,'ln_lot':1,'cls':1,'gar':1,'age':-1}
res={}
for (t,cty,mun),g in d.groupby(['type','county','muni']):
    n=len(g); coef,icpt=ridge(design(X.loc[g.index],X.loc[g.index].median()),y.loc[g.index],cc[(t,cty)],max(2.0,600.0/n))
    fix=[k for k,sg in SIGN.items() if coef[k]*sg<0]
    for k in fix: coef[k]=0.0
    res.setdefault(t,{})[mun]=dict(b={k:coef[k] for k in FEATS+MISS},n=n,weight=round(n/(n+300),2),signfix=','.join(fix))
# municipalities with no sales of a type fall back to the county model
cty_b={t:{c:{k:v for k,v in cc[(t,c)].items()} for (tt,c) in cc if tt==t} for t in d.type.unique()}
json.dump({'muni':res,'county':{t:{c:cc[(t,c)] for (tt,c) in cc if tt==t} for t in d.type.unique()},'steps':steps},open('coef_mt.json','w'),ensure_ascii=False,indent=1)
d.to_pickle('comps_mt.pkl')
for t,v in steps.items(): print(t,v)
for t in res: 
    B=pd.DataFrame({m:r['b'] for m,r in res[t].items()}).T
    print(t,len(res[t]),'median: sqft %.2f lot %.2f age %.4f cls %.3f months %.4f'%tuple(B[c].median() for c in ['ln_sqft','ln_lot','age','cls','months']))
