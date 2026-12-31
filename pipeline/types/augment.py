import pandas as pd, numpy as np, json, re, os, sys
sys.path.insert(0,'..')
import bdesc
from counties import ACTIVE, EXCLUDE, HOLD, HOLD_TOWN, NAME, parcel_file
DATA=sys.argv[1]   # docs/data dir to augment in place
M=pd.read_pickle('modiv.pkl')
d=pd.read_pickle('comps_mt.pkl'); K=json.load(open('coef_mt.json'))
TC={'2F':'2','3F':'3','4F':'4','TH':'T','condo':'C'}
import os; UP=os.environ.get('NJ_DATA','../../raw/')
G=pd.concat([pd.read_csv(UP+parcel_file(k),dtype=str,usecols=['PCL_MUN','PCLBLOCK','PCLLOT','LAT','LON']) for k in ACTIVE])
G=G[G.LAT.notna()].copy(); G['LAT']=G.LAT.astype(float); G['LON']=G.LON.astype(float)
def nkc(x):
    x=str(x or '').strip()
    if '.' in x: b,s=x.split('.',1); b=b.lstrip('0') or '0'; s=s.strip().lstrip('0'); return b+('.'+s if s else '')
    return x.lstrip('0') or '0'
G['b']=G.PCLBLOCK.map(nkc); G['l']=G.PCLLOT.map(nkc)
lotc=G.groupby(['PCL_MUN','b','l'])[['LAT','LON']].mean(); blkc=G.groupby(['PCL_MUN','b'])[['LAT','LON']].mean()
H=M[M.type.isin(TC)&~M.muni.isin(EXCLUDE)].copy()
H=H[[(NAME[m[:2]],t) not in HOLD and t not in HOLD_TOWN.get(m,[]) for m,t in zip(H.muni,H.type)]].copy()
a=H.join(lotc,on=['muni','block','lot']); H['LAT'],H['LON']=a.LAT.values,a.LON.values
miss=H.LAT.isna(); b=H.loc[miss,['muni','block']].join(blkc,on=['muni','block']); H.loc[miss,'LAT']=b.LAT; H.loc[miss,'LON']=b.LON
def stories(s):
    m_=re.search(r'(\d(?:\.\d)?)\s*S(?![A-Z]{2})',s or ''); return float(m_.group(1)) if m_ else None
def gar(s):
    m_=re.search(r'(\d)\s*G|G\s*(\d)',s or ''); return int(m_.group(1) or m_.group(2)) if m_ else None
H['addr']=H['loc'].str.upper().str.replace(r'\.$','',regex=True).str.strip()
dup=H.duplicated(['muni','addr'],keep=False)&(H.type=='condo')
H.loc[dup,'addr']=H.loc[dup,'addr']+' #'+H.loc[dup,'qual']
H['amb']=H.duplicated(['muni','block','lot','qual'],keep=False)
# recorded living area from the latest usable sale of the same unit/parcel
last=d.sort_values('date').groupby('m').sqft.last()
P=M.reset_index(drop=True)
H['sqftRec']=[last.get(i) for i in H.index]   # M index == P index (modiv.pkl saved with default RangeIndex)
f=lambda v,t=float: None if v is None or (isinstance(v,float) and np.isnan(v)) else t(v)
meta=json.load(open(f'{DATA}/meta.json'))
CC=json.load(open(os.environ.get('SF_COEF','../county_coef.json')))
cnt={}
for code,mm in meta['munis'].items():
    J=json.load(open(f'{DATA}/m{code}.json'))
    held=HOLD_TOWN.get(code,[]); mm['held']=[{'1F':'1',**TC}[t] for t in held]      # the page says why these types are missing
    if '1F' in held: J['h']=[]; mm['n']=0
    J['h']=[r[:20]+['1'] for r in J['h']]; J['c']=[r[:15]+['1','']+r[15:16]*(r[15:16]!=['']) for r in J['c']]      # 18th field, the 'nu27' tag, only where it applies
    hs=H[H.muni==code].sort_values('addr')
    for t in hs.itertuples():
        cond=t.type=='condo'; yb=pd.to_numeric(t.yb,errors='coerce'); cl=pd.to_numeric(t.bcls,errors='coerce')
        J['h'].append([t.block,t.lot,t.qual,t.addr,f(t.land26,int),f(t.impr26,int),f(t.net26,int),f(t.tax25),f(t.net25,int),f(t.sqftRec,int),
            None if cond else f(t.acres),f(yb if 1700<=yb<=2026 else None,int) if pd.notna(yb) else None,f(cl) if pd.notna(cl) else None,
            None if cond else (bdesc.stories if t.type=='TH' else stories)(t.bdesc),(bdesc.garage_spaces if t.type=='TH' else gar)(t.bdesc),'','',f(t.LAT),f(t.LON),int(bool(t.amb)),TC[t.type]])
    cs=d[d.muni==code]
    for t in cs.itertuples():
        J['c'].append([t.block,t.lot,(t.addr or '').strip().upper(),str(t.date.date()),int(t.price),int(t.sqft),f(t.acres),f(t.yb,int),
            f(t.clsv),f(t.sty),f(t.garv,int),f(t.LAT),f(t.LON),f(t.p_net26,int),f(t.p_tax25),TC[t.type],t.p_qual if t.type=='condo' else '']+['nu27']*bool(t.nu27))
    json.dump(J,open(f'{DATA}/m{code}.json','w'),separators=(',',':'))
    cty=mm['county']; bt={}; nt={}
    for t,c in TC.items():
        r=K['muni'].get(t,{}).get(code)
        b=(r['b'] if r else K['county'][t][cty]); b={k:float(v) for k,v in b.items()}; b['cls_e']=CC['cls_edges']; b['months_k']=CC['months_knots']
        if t=='condo': b['ln_lot']=0.0; b['stories']=0.0
        bt[c]=b; nt[c]=dict(n=int((hs.type==t).sum()),nsales=int((cs.type==t).sum()),own=bool(r),signfix=r['signfix'] if r else '')
    mm['bt']=bt; mm['types']=nt
json.dump(meta,open(f'{DATA}/meta.json','w'),indent=1)
print('houses added',len(H),'comps added',len(d)); print(H.type.value_counts().to_dict())
