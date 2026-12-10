# Match condo-unit sales (SR1A lists only the complex's block/lot) to the MOD-IV unit: qualifier, then address, then assessment.
import pandas as pd, re
M=pd.read_pickle('modiv.pkl'); S=pd.read_pickle('sales_raw.pkl'); S=S[~S.multi]
def norm(a):
    a=(a or '').upper().replace('.','').replace(',',' ')
    a=re.sub(r'\b(UNIT|APT|#|NO)\b',' ',a); a=a.replace('#',' ')
    rep={'STREET':'ST','AVENUE':'AVE','ROAD':'RD','DRIVE':'DR','COURT':'CT','PLACE':'PL','LANE':'LN','TERRACE':'TER','BOULEVARD':'BLVD','PARKWAY':'PKWY','CIRCLE':'CIR','HIGHWAY':'HWY','NORTH':'N','SOUTH':'S','EAST':'E','WEST':'W'}
    return ' '.join(rep.get(w,w) for w in a.split())
C=M[(M.pclass=='2')&M.qual.str.startswith('C')].copy(); C['na']=C['loc'].map(norm)
grp={k:g for k,g in C.groupby(['muni','block','lot'])}
out=[]
for r in S.itertuples():
    g=grp.get((r.muni,r.block,r.lot))
    if g is None or len(g)<2: continue
    if r.squal:
        h=g[g.qual==r.squal]
        if len(h)==1: out.append((r.Index,h.index[0],'qual')); continue
    h=g[g.na==norm(r.addr)]
    if len(h)==1: out.append((r.Index,h.index[0],'addr')); continue
    if r.tot:
        h=g[(g.net25==r.tot)|(g.net26==r.tot)]
        if len(h)==1: out.append((r.Index,h.index[0],'assess')); continue
    out.append((r.Index,None,'none'))
O=pd.DataFrame(out,columns=['s','m','how']); print(O.how.value_counts().to_dict()); O.to_pickle('condo_match.pkl')
