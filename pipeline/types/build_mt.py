import pandas as pd, numpy as np, re, json
import sys; sys.path.insert(0,'..')
import bdesc
from counties import ACTIVE, NU27_CODES, parcel_file
import os; UP=os.environ.get('NJ_DATA','../../raw/')
M=pd.read_pickle('modiv.pkl'); S=pd.read_pickle('sales_raw.pkl')
O=pd.read_pickle('condo_match.pkl')
steps=[]
S=S[S.pclass=='2'].copy(); steps.append(('Class 2 deeds, covered counties', len(S)))
K=['muni','block','lot','squal','deed_date','addr','reported','verified']   # a deed with an assessor NU code on any record is never used
bad=set(map(tuple,S.loc[S.anu!='',K].astype(str).values))
S['bad']=[t in bad for t in map(tuple,S[K].astype(str).values)]
n0=len(S); S=S.drop_duplicates(subset=['muni','block','lot','squal','deed_date','verified','addr']); steps.append(('same sale in both files removed', len(S)))
# link to parcel
cnt=M.groupby(['muni','block','lot']).size().rename('nrec')
S=S.join(cnt,on=['muni','block','lot'])
Mi=M.set_index(['muni','block','lot'])
single=M[M.groupby(['muni','block','lot']).muni.transform('size')==1].set_index(['muni','block','lot'])
S['midx']=None
one=S.nrec==1
S.loc[one,'midx']=[single.index.get_loc(k) if False else None for k in []] if False else None
link=pd.Series(index=S.index,dtype=object)
ss=M[M.groupby(['muni','block','lot']).muni.transform('size')==1]; sk=pd.Series(ss.index,index=pd.MultiIndex.from_frame(ss[['muni','block','lot']]))
link.loc[one]=[sk.get(k) for k in zip(S.muni[one],S.block[one],S.lot[one])]
om=O.dropna(subset=['m']).set_index('s')['m']
link.loc[om.index.intersection(S.index)]=om.loc[om.index.intersection(S.index)]
S['m']=link
S=S[S.m.notna()].copy(); S['m']=S.m.astype(int)
P=M.reset_index(drop=True)
for c in ['type','qual','bdesc','acres','bcls','yb','net26','tax25','loc']: S['p_'+c]=P.loc[S.m,c].values
steps.append(('matched to a MOD-IV parcel (condos to the unit)', len(S)))
S=S[S.p_type.isin(['2F','3F','4F','TH','condo'])]; steps.append(('two- to four-family, townhouse or condo', len(S)))
print(S.p_type.value_counts().to_dict())
S['price']=S.verified.where(S.verified>0,S.reported)
S['nu27']=(S.un=='N')&(S.nu=='27')&S.muni.str[:2].isin(NU27_CODES)      # see counties.NU27
def funnel(D,lab):
    out=[]; m=(D.un=='U')|D.nu27; out.append(('usable per the state (U), or NU 27 only in a county that takes them',int(m.sum())))
    m&=~D.bad; out.append(('no NU code from the assessor on any record of the deed',int(m.sum())))
    m&=~D.multi; out.append(('single-parcel (or single condo unit) sale',int(m.sum())))
    m&=D.price>=10000; m&=D.deed_date.notna(); out.append(('price >= $10k and valid date',int(m.sum())))
    m&=D.living.fillna(0)>0; out.append(('living area recorded',int(m.sum())))
    return m,out
m,f=funnel(S,''); L=S[m].copy()
for t in ['2F','3F','4F','TH','condo']:
    _,ft=funnel(S[S.p_type==t],t); print(t,len(S[S.p_type==t]),ft)
# features
def stories(b):
    b=b or ''; m_=re.search(r'(\d(?:\.\d)?)\s*S(?![A-Z]{2})',b); return float(m_.group(1)) if m_ else None
def gar(b):
    b=b or ''; m_=re.search(r'(\d)\s*G|G\s*(\d)',b); return int(m_.group(1) or m_.group(2)) if m_ else None
L['sqft']=L.living.astype(float)
L['yb']=pd.to_numeric(L.p_yb,errors='coerce').where(lambda x:x.between(1700,2026)).fillna(L.yb_s.where(L.yb_s.between(1700,2026)))
L['acres']=L.p_acres; L['clsv']=pd.to_numeric(L.p_bcls,errors='coerce'); L['sty']=pd.to_numeric(L.p_bdesc.map(stories)); L['garv']=pd.to_numeric(L.p_bdesc.map(gar)).astype(float)
th=L.p_type=='TH'; L.loc[th,'sty']=pd.to_numeric(L.p_bdesc[th].map(bdesc.stories)); L.loc[th,'garv']=pd.to_numeric(L.p_bdesc[th].map(bdesc.garage_spaces)).astype(float)
L.loc[L.p_type=='condo',['acres','sty']]=np.nan            # complex acreage / building stories not unit features
L['date']=pd.to_datetime(L.deed_date); L['cx']=L.block+'|'+L.lot
# coordinates: parcel file (condos and any listed lot), else block centroid
G=pd.concat([pd.read_csv(UP+parcel_file(k),dtype=str,usecols=['PCL_MUN','PCLBLOCK','PCLLOT','LAT','LON']) for k in ACTIVE])
G=G[G.LAT.notna()].copy(); G['LAT']=G.LAT.astype(float); G['LON']=G.LON.astype(float)
def nkc(x):
    x=str(x or '').strip()
    if '.' in x: b,s=x.split('.',1); b=b.lstrip('0') or '0'; s=s.strip().lstrip('0'); return b+('.'+s if s else '')
    return x.lstrip('0') or '0'
G['b']=G.PCLBLOCK.map(nkc); G['l']=G.PCLLOT.map(nkc)
lotc=G.groupby(['PCL_MUN','b','l'])[['LAT','LON']].mean(); blkc=G.groupby(['PCL_MUN','b'])[['LAT','LON']].mean()
a=L.join(lotc,on=['muni','block','lot']); L['LAT'],L['LON']=a.LAT,a.LON; L['loc_src']=np.where(a.LAT.notna(),'lot','')
b=L.loc[L.LAT.isna(),['muni','block']].join(blkc,on=['muni','block'])
L.loc[b.index,'LAT']=b.LAT; L.loc[b.index,'LON']=b.LON; L.loc[b.index[b.LAT.notna()],'loc_src']='block'
print(L.groupby('p_type').loc_src.value_counts().unstack())
L.to_pickle('lib_mt.pkl'); json.dump(steps,open('steps_mt.json','w'),ensure_ascii=False)
print(steps)
