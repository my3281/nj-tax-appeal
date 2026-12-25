"""Convert the state's SR-1A sales files (fixed-width, 663 characters) into one CSV per county and file.

Usage: python sr1a_to_csv.py <folder with Sales2025.txt, Sales2026.txt> <output folder>
Field positions follow the Division of Taxation's SR1A file layout. Grantor and grantee names and mailing
addresses are left out. U/N, the state's NU code and the assessor's NU code are kept, with descriptions.
"""
import csv, os, sys
COUNTIES = ['Atlantic','Bergen','Burlington','Camden','Cape May','Cumberland','Essex','Gloucester','Hudson','Hunterdon',
            'Mercer','Middlesex','Monmouth','Morris','Ocean','Passaic','Salem','Somerset','Sussex','Union','Warren']
NU = {1:'Sales between immediate family members',2:'Love and affection stated as part of the consideration',
 3:'Between a corporation and its stockholder, subsidiary, affiliate or a commonly owned corporation',
 4:'Convenience transfer (e.g. correcting title, creating tenancy by the entirety)',5:'Transfer outside the sampling period',
 6:'Sale of part of an assessed unit (subdivision, split-off, cut-off)',7:'Substantially improved after assessment, with an added assessment',
 8:'Sale of an undivided interest',9:'Under a municipal tax sale certificate or other governmental lien',
 10:'By a guardian, testamentary trustee, executor or administrator',11:'Judicial sale (e.g. partition)',12:"Sheriff's sale",
 13:'Bankruptcy, receivership, assignment, dissolution or liquidation, or short sale',14:'Doubtful title, including quitclaim deeds',
 15:'To or from the U.S., New Jersey or a political subdivision',16:'Property assessed in more than one taxing district',
 17:'To or from a charitable, religious or benevolent organization',18:'Transfer to a financial institution in lieu of foreclosure',
 19:'Value substantially affected by demolition, fire, contamination or other damage after assessment',
 20:'Acquisition or transfer by a railroad, pipeline company or utility for an easement or right-of-way',
 21:'Low or moderate income housing under the Fair Housing Act',22:'Exchange for other real estate, stocks, bonds or personal property',
 23:'Commercial or industrial sale including machinery, inventory, licenses or goodwill of indeterminable value',
 24:'Value substantially influenced by zoning change, approval, variance or rent control after assessment',
 25:'Full consideration of $100 or less',26:'Otherwise not a sale between a willing, knowledgeable buyer and seller',
 27:'Sold July 1 to December 31 before a revaluation or reassessment is placed on the tax roll',28:'Subject to a leaseback arrangement',
 29:'After the appeal year, where assessments are set by court order, consent judgment or the Freeze Act',
 30:'Multiple parcels conveyed together that are not a single economic unit',31:'First sale after foreclosure by a financial institution',
 32:'Property record card substantially misdescribes the property, without an added assessment',
 33:'Qualified farmland, or exempt or abated property',34:'Tax-list property class does not reflect actual use',
 35:'Subject to an exception, reservation or restriction, or less than full ownership',
 36:'Assessment does not reflect municipal practice, or the sale ratio is extreme'}
# (name, start, end) with 1-based inclusive positions from the state layout
F = [('COUNTY-CODE',1,2),('DISTRICT-CODE',3,4),('U-N-TYPE',34,34),('SR-NU-CODE',35,37),('ASSESSOR-NU-CODE',639,641),
 ('REPORTED-SALES-PRICE',38,46),('VERIFIED-SALES-PRICE',47,55),('ASSESSED-VALUE-LAND',56,64),('ASSESSED-VALUE-BLDG',65,73),
 ('ASSESSED-VALUE-TOTAL',74,82),('SALES-RATIO',83,87),('REALTY-TRANSFER-FEE',88,96),('RTF-EXEMPT-CODE',98,98),('SERIAL-NUMBER',99,105),
 ('PROPERTY-LOCATION',298,322),('DEED-BOOK',329,333),('DEED-PAGE',334,338),('DEED-DATE',339,344),('DATE-RECORDED',345,350),
 ('BLOCK',351,355),('BLOCK-SUFFIX',356,359),('LOT',360,364),('LOT-SUFFIX',365,368)]
for i, s in enumerate(range(370, 620, 50), 1):
    F += [(f'ADDL-BLOCK-{i}',s,s+8),(f'ADDL-LOT-{i}',s+9,s+17),(f'ADDL-QUALIFIER-{i}',s+18,s+22),(f'ADDL-VALUE-TOTAL-{i}',s+41,s+49)]
F += [('QUALIFICATION-CODES',620,624),('ASSESS-YEAR',625,626),('PROPERTY-CLASS',627,629),('CLASS-4-TYPE',630,632),
 ('FIELD-STATUS-CODE',642,642),('YEAR-BUILT',653,656),('LIVING-SPACE',657,663)]
NUM = {'REPORTED-SALES-PRICE','VERIFIED-SALES-PRICE','ASSESSED-VALUE-LAND','ASSESSED-VALUE-BLDG','ASSESSED-VALUE-TOTAL','YEAR-BUILT','LIVING-SPACE'} \
      | {f'ADDL-VALUE-TOTAL-{i}' for i in range(1, 6)}
def date(s): return f'20{s[:2]}-{s[2:4]}-{s[4:6]}' if s.isdigit() and s.strip('0') else ''
def nu(s): return NU.get(int(s), '') if s.strip().isdigit() and int(s) else ''
def clean(name, v):
    v = v.strip()
    if name in NUM: return str(int(v)) if v.isdigit() and int(v) else ''
    if name in ('DEED-DATE', 'DATE-RECORDED'): return date(v)
    if name == 'SALES-RATIO': return f'{int(v)/100:.2f}' if v.isdigit() else ''
    if name == 'REALTY-TRANSFER-FEE': return f'{int(v)/100:.2f}' if v.isdigit() else ''
    if name.startswith('ADDL-') and set(v) <= {'0', ' '}: return ''
    return v
HEAD = ['SOURCE-FILE','COUNTY'] + [n for n, _, _ in F] + ['SR-NU-DESCRIPTION','ASSESSOR-NU-DESCRIPTION']
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
for fn in ['Sales2025.txt', 'Sales2026.txt']:
    W, n = {}, 0
    for L in open(os.path.join(src, fn), encoding='latin-1'):
        L = L.rstrip('\r\n').ljust(663)
        k = L[:2]
        if not k.isdigit() or not 1 <= int(k) <= 21: continue
        if k not in W:
            f = open(os.path.join(out, f'{fn[:-4]}_{k}_{COUNTIES[int(k)-1].replace(" ", "")}.csv'), 'w', newline='', encoding='utf-8')
            W[k] = (f, csv.writer(f)); W[k][1].writerow(HEAD)
        r = {nm: clean(nm, L[a-1:b]) for nm, a, b in F}
        W[k][1].writerow([fn, COUNTIES[int(k)-1]] + [r[nm] for nm, _, _ in F] + [nu(r['SR-NU-CODE']), nu(r['ASSESSOR-NU-CODE'])]); n += 1
    for f, _ in W.values(): f.close()
    print(fn, n, 'rows')
