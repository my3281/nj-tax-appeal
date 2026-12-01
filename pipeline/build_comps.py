"""Build the NJ comparable-sales library: SR1A sales (Sales2025 + Sales2026) joined to the v2 21-field dataset."""
import pandas as pd, collections, datetime as dt
import os
UP = os.environ.get('NJ_DATA', '../raw/')
v = pd.read_csv(UP + 'NJ_3县_单户住宅_21字段_v2.csv', dtype=str)

def nk(x):
    x = (x or '').ljust(9)
    base = x[:5].strip().lstrip('0') or '0'; suf = x[5:].strip().lstrip('0')
    return base + ('.' + suf if suf else '')

v['key'] = list(zip(v['③市镇代码'], v['④block'].fillna('').map(nk), v['lot'].fillna('').map(nk)))
dup = v['key'].duplicated(keep=False)
amb = set(v.loc[dup, 'key'])
vu = v[~dup].set_index('key')
print(f'v2 houses {len(v)}; ambiguous (same muni+block+lot, differ only by qualifier) {dup.sum()} rows / {len(amb)} keys -> not linked')

def num(s):
    s = s.strip(); return int(s) if s.isdigit() else None
def ymd(s):
    s = s.strip()
    if not (s.isdigit() and len(s) == 6) or s == '000000': return None
    try: return dt.date(2000 + int(s[:2]), int(s[2:4]), int(s[4:6]))
    except ValueError: return None

steps = collections.Counter(); rows = []
for f in ['Sales2025.txt', 'Sales2026.txt']:
    for line in open(UP + f, encoding='latin-1'):
        if line[0:2] not in ('02', '07', '12') or line[626:629].strip() != '2':
            continue
        steps['1 三县 Class 2 过户记录'] += 1
        key = (line[0:4], nk(line[350:359]), nk(line[359:368]))
        if key in amb: steps['x 地块号重复无法区分'] += 1; continue
        if key not in vu.index: steps['x 不在 v2 独栋清单（两户、公寓等）'] += 1; continue
        steps['2 对上 v2 独栋房'] += 1
        rows.append(dict(
            file=f, key=key, un=line[33], nu=line[34:37].strip(),
            reported=num(line[37:46]), verified=num(line[46:55]),
            land_at_sale=num(line[55:64]), bldg_at_sale=num(line[64:73]), total_at_sale=num(line[73:82]),
            deed_date=ymd(line[338:344]), recorded=ymd(line[344:350]),
            addl_lot=line[369:378].strip(), assess_year=line[624:626],
            sr1a_year_built=num(line[652:656]), living=num(line[656:663]), sr1a_addr=line[297:322].strip()))
s = pd.DataFrame(rows)
n0 = len(s)
s = s.drop_duplicates(subset=['key', 'deed_date', 'verified'])
steps['3 去掉两份文件重复的同一笔'] = len(s); print('dups across files removed', n0 - len(s))
s['price'] = s.verified.where(s.verified > 0, s.reported)
st = []
m = s.un == 'U'; st.append(('4 州政府判为可用成交 (U)', m.sum()))
m &= s.addl_lot == ''; st.append(('5 单地块出售（非多地块合并）', m.sum()))
m &= s.price >= 10000; st.append(('6 成交价 ≥ $10,000', m.sum()))
m &= s.deed_date.notna(); st.append(('7 过户日期有效', m.sum()))
m2 = m & (s.living.fillna(0) > 0); st.append(('8 有居住面积', m2.sum()))
for k_, val in sorted(steps.items()): print(f'{k_}: {val}')
for k_, val in st: print(f'{k_}: {val}')
print('NU codes among N:', s[s.un == 'N'].nu.value_counts().head(8).to_dict())
lib = s[m].copy()
lib = lib.join(vu, on='key')
lib['市镇代码'] = lib.key.map(lambda k: k[0])
d = pd.to_datetime(lib.deed_date)
print('deed date range', d.min().date(), d.max().date())
print(lib.groupby('县').size().to_dict())
pm = lib.groupby('市镇代码').size()
print('munis', len(pm), 'sales per muni: min', pm.min(), 'median', int(pm.median()), 'max', pm.max())
print('munis with <25 sales', (pm < 25).sum(), list(pm[pm < 25].index))
print('living coverage in library', f"{(lib.living.fillna(0) > 0).mean()*100:.1f}%")
print('v2 munis', v['③市镇代码'].nunique())
for c in ['②地块面积(英亩)', '⑤建造年份', '⑥建筑等级', '⑮车库类型', '⑯车位数', '⑳样式', '㉑层数']:
    print(c, f"{lib[c].notna().mean()*100:.1f}%")
cols = ['县', '市镇名称', '市镇代码', '④block', 'lot', 'qualifier', '房产地址', 'deed_date', 'price', 'reported', 'verified',
        'land_at_sale', 'bldg_at_sale', 'total_at_sale', 'assess_year', 'living', 'sr1a_year_built',
        '②地块面积(英亩)', '⑤建造年份', '⑥建筑等级', '⑮车库类型', '⑯车位数', '⑳样式', '㉑层数', '核对-原始建筑描述', 'file']
out = lib[cols].rename(columns={'deed_date': '过户日期', 'price': '成交价', 'reported': '申报成交价', 'verified': '核实成交价',
      'land_at_sale': '成交时土地评估', 'bldg_at_sale': '成交时房屋评估', 'total_at_sale': '成交时总评估', 'assess_year': '评估年份',
      'living': '①居住面积(sqft)', 'sr1a_year_built': 'SR1A建造年份', 'file': '来源文件'})
out.sort_values(['市镇代码', '过户日期']).to_csv('NJ_3县_可比房库_SR1A_2024-2026.csv', index=False, encoding='utf-8-sig')
print('rows written', len(out))
