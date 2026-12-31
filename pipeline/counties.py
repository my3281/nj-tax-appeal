"""Counties the pipeline covers, and the per-county input file names. Every script reads the list from here.

COVERED is what the app publishes. Set NJ_COUNTIES (comma-separated names) to build another set, for example
NJ_COUNTIES="Bergen,Essex,Middlesex" python3 build_homes.py
"""
import os

COVERED = ['Atlantic', 'Bergen', 'Burlington', 'Camden', 'Cape May', 'Cumberland', 'Essex', 'Gloucester', 'Hunterdon', 'Mercer', 'Middlesex',
           'Monmouth', 'Morris', 'Ocean', 'Passaic', 'Salem', 'Somerset', 'Sussex', 'Union', 'Warren']
# Not covered yet: Hudson (building class missing for every Jersey City home; 35% of condo sales cannot be tied to a unit)

# Towns left out because a field the app depends on is missing.
EXCLUDE = {
    '1222': 'South Plainfield: unit count missing for 74% of homes',
    '0310': 'Delran: unit count missing for 72% of homes',
    '0511': 'Upper Twp (Cape May): unit count missing for 67% of homes',
    '1608': 'Paterson: living area on 1% of usable sales, year built on 53% of homes',
    '2012': 'Plainfield: living area on 3% of usable sales',
}

# One release standard for every county: a property type is published only if at least 30 sales could be tested leave-one-out
# and their median error is 20% or less. The pairs below fail it and their homes are not published.
# Tested on state-usable sales only, on the build of Dec 31, 2026 (NU 27 sales in the comps). Re-check after a rebuild.
_HOLD = {
    'Atlantic': ['2F', '3F', '4F'],
    'Bergen': ['3F', '4F'],
    'Burlington': ['3F', '4F'],
    'Camden': ['2F', '3F', '4F'],
    'Cape May': ['TH', '3F', '4F'],
    'Cumberland': ['TH', '3F', '4F', 'condo'],
    'Gloucester': ['2F', '3F', '4F'],
    'Hunterdon': ['2F', '3F', '4F'],
    'Mercer': ['3F', '4F'],
    'Middlesex': ['3F', '4F'],
    'Monmouth': ['2F', '3F', '4F'],
    'Morris': ['2F', '3F', '4F'],
    'Ocean': ['3F', '4F'],
    'Passaic': ['3F', '4F'],
    'Salem': ['TH', '2F', '3F', '4F', 'condo'],
    'Somerset': ['3F', '4F'],
    'Sussex': ['2F', '3F', '4F'],
    'Union': ['3F', '4F'],
    'Warren': ['2F', '3F', '4F'],
}
HOLD = {(c, t) for c, types in _HOLD.items() for t in types}

# Town and type pairs left out of the app: median error over 20% on at least 15 leave-one-out sales (error and number of
# sales tested in the comment, build of Dec 31, 2026). The town's other types stay in the app.
HOLD_TOWN = {
    '0102': ['1F'],         # Atlantic City (Atlantic): 1F 30.9% on 55
    '0122': ['condo'],      # Ventnor City (Atlantic): condo 22.4% on 47
    '0219': ['1F'],         # Fort Lee Boro (Bergen): 1F 23.7% on 18
    '0323': ['2F'],         # Mt Holly Twp (Burlington): 2F 20.5% on 26
    '0408': ['1F', 'TH'],   # Camden City (Camden): 1F 20.8% on 18, TH 25.2% on 218
    '0411': ['1F'],         # Clementon Boro (Camden): 1F 21.9% on 24
    '0414': ['TH'],         # Gloucester City (Camden): TH 20.2% on 66
    '0421': ['1F'],         # Lawnside Boro (Camden): 1F 21.6% on 15
    '0424': ['1F'],         # Merchantville Boro (Camden): 1F 25.2% on 17
    '0427': ['TH'],         # Pennsauken Twp (Camden): TH 27.5% on 18
    '0504': ['1F'],         # Dennis Twp (Cape May): 1F 22.8% on 15
    '0601': ['1F'],         # Bridgeton City (Cumberland): 1F 23.6% on 35
    '0602': ['1F'],         # Commercial Twp (Cumberland): 1F 32.1% on 24
    '0610': ['2F'],         # Millville City (Cumberland): 2F 20.1% on 35
    '0705': ['1F', '2F'],   # East Orange City (Essex): 1F 22.8% on 57, 2F 24.4% on 25
    '0709': ['2F'],         # Irvington Twp (Essex): 2F 20.9% on 17
    '1111': ['2F'],         # Trenton City (Mercer): 2F 23.9% on 24
    '1329': ['1F'],         # Manasquan Boro (Monmouth): 1F 24.6% on 18
    '1509': ['1F'],         # Eagleswood Twp (Ocean): 1F 21.3% on 20
    '1510': ['1F'],         # Harvey Cedars Boro (Ocean): 1F 31.1% on 15
    '1526': ['1F'],         # Pt Pleasant Beach Boro (Ocean): 1F 24.6% on 29
    '1529': ['1F'],         # Ship Bottom Boro (Ocean): 1F 29.5% on 15
    '1708': ['1F'],         # Penns Grove Boro (Salem): 1F 24.1% on 19
    '1713': ['1F'],         # Salem City (Salem): 1F 29.7% on 22
    '2007': ['2F'],         # Hillside Twp (Union): 2F 21.0% on 20
}

ALL = ['Atlantic', 'Bergen', 'Burlington', 'Camden', 'Cape May', 'Cumberland', 'Essex', 'Gloucester', 'Hudson', 'Hunterdon', 'Mercer',
       'Middlesex', 'Monmouth', 'Morris', 'Ocean', 'Passaic', 'Salem', 'Somerset', 'Sussex', 'Union', 'Warren']
CODE = {name: f'{i:02d}' for i, name in enumerate(ALL, 1)}   # state county codes, 01-21 in alphabetical order

# A sale the state marked non-usable only as NU 27 (sold before a revaluation or reassessment took effect) is used like a usable
# sale, provided the assessor gave it no NU code. The code is about the old assessment level, not the price: rates fitted without
# these sales estimate them with a median signed error of +0.6%. The sale keeps the tag 'nu27' all the way to the page.
# NU27 lists the counties where this applies. NJ_NU27 (comma-separated names, or 'none') overrides it for test runs.
NU27 = set(ALL)
if os.environ.get('NJ_NU27'): NU27 = {c for c in os.environ['NJ_NU27'].split(',') if c in CODE}
NU27_CODES = {CODE[c] for c in NU27}

ACTIVE = [c.strip() for c in os.environ['NJ_COUNTIES'].split(',')] if os.environ.get('NJ_COUNTIES') else COVERED
assert all(c in CODE for c in ACTIVE), f'unknown county in {ACTIVE}'
NAME = {CODE[c]: c for c in ACTIVE}                       # '02' -> 'Bergen', active counties only
CODES = tuple(NAME)


def modiv_file(county): return f'{county} 26 RE.txt'
def parcel_file(county): return f"nj_c2_{county.lower().replace(' ', '_')}.csv"
