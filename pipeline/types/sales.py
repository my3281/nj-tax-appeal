import pandas as pd, datetime as dt, collections
import os; UP=os.environ.get('NJ_DATA','../../raw/')
M=pd.read_pickle('modiv.pkl')
def ty(r):
    if r.pclass=='4C': return '4C'
    if r.qual.startswith('C'): return 'condo'
    return {'1':'1F','2':'2F','3':'3F','4':'4F'}.get(r.dwell.lstrip('0') if r.dwell else '', 'unk')
M['type']=M.apply(ty,axis=1)
print(M.groupby(['pclass','type']).size())
def nk(x):
    x=(x or '').ljust(9); b=x[:5].strip().lstrip('0') or '0'; s=x[5:].strip().lstrip('0'); return b+('.'+s if s else '')
num=lambda s: int(s.strip()) if s.strip().isdigit() else None
def ymd(s):
    try: return dt.date(2000+int(s[:2]),int(s[2:4]),int(s[4:6]))
    except: return None
rows=[]
for f in ['Sales2025.txt','Sales2026.txt']:
    for L in open(UP+f,encoding='latin-1'):
        if L[0:2] not in ('02','07','12'): continue
        pc=L[626:629].strip()
        if pc not in ('2','4C'): continue
        mb,ml=nk(L[350:359]),nk(L[359:368]); ab,al,aq=nk(L[369:378]) if L[369:378].strip() else '',nk(L[378:387]) if L[378:387].strip() else '',L[387:392].strip()
        a2=L[419:428].strip()
        qual=''; multi=False
        if L[369:378].strip():
            if ab==mb and al==ml and aq.startswith('C') and not a2: qual=aq
            else: multi=True
        rows.append(dict(file=f,muni=L[0:4],block=mb,lot=ml,squal=qual,multi=multi,pclass=pc,un=L[33],nu=L[34:37].strip(),anu=L[638:641].strip(),
            reported=num(L[37:46]),verified=num(L[46:55]),deed_date=ymd(L[338:344]),yb_s=num(L[652:656]),living=num(L[656:663]),addr=L[297:322].strip(),tot=num(L[73:82]),ayr=L[624:626]))
S=pd.DataFrame(rows); S.to_pickle('sales_raw.pkl'); print(len(S)); print(S.groupby(['pclass','multi']).size()); print('condo-qual sales',(S.squal!='').sum())
