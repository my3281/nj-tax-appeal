# Parse MOD-IV TY2026 for Class 2 and 4C parcels in the covered counties, with the property type.
import pandas as pd
import sys; sys.path.insert(0,'..')
from counties import ACTIVE, modiv_file
from modiv_types import property_type
import os; UP=os.environ.get('NJ_DATA','../../raw/')
def nk(x):
    x=(x or '').ljust(9); b=x[:5].strip().lstrip('0') or '0'; s=x[5:].strip().lstrip('0'); return b+('.'+s if s else '')
num=lambda s: int(s.strip()) if s.strip().isdigit() else None
R=[]
for f in map(modiv_file,ACTIVE):
    for L in open(UP+f,encoding='latin-1'):
        pc=L[55:58].strip()
        if pc not in ('2','4C'): continue
        t=L[600:609].strip()
        R.append(dict(muni=L[0:4],block=nk(L[4:13]),lot=nk(L[13:22]),qual=L[22:33].strip(),pclass=pc,loc=L[58:83].strip(),
            bdesc=L[83:98].strip(),ldesc=L[98:118].strip(),acres=(int(L[118:127])/1e4 if L[118:127].strip().isdigit() else None),
            dwell=L[350:352].strip(),bcls=L[410:415].strip(),yb=L[415:419].strip(),land26=num(L[420:429]),impr26=num(L[429:438]),
            net26=num(L[438:447]),tax25=(int(t)/100 if t.isdigit() else None),net25=num(L[682:691])))
M=pd.DataFrame(R); M['type']=[property_type(*t) for t in zip(M.pclass,M.qual,M.dwell,M.bcls,M.bdesc)]; M.to_pickle('modiv.pkl'); print(len(M)); print(M.groupby(['pclass','type']).size())
