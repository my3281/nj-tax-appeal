"""Counties the pipeline covers, and the per-county input file names. Every script reads the list from here.

COVERED is what the app publishes. Set NJ_COUNTIES (comma-separated names) to build another set, for example
NJ_COUNTIES="Bergen,Essex,Middlesex" python3 build_homes.py
"""
import os

COVERED = ['Atlantic', 'Bergen', 'Burlington', 'Camden', 'Cape May', 'Cumberland', 'Essex', 'Gloucester', 'Hunterdon', 'Mercer', 'Middlesex',
           'Morris', 'Ocean', 'Passaic', 'Salem', 'Sussex', 'Union', 'Warren']
# Not covered yet:
#   Hudson               building class missing for every Jersey City home; 35% of condo sales cannot be tied to a unit
#   Monmouth, Somerset   annual reassessment: about half of their sales carry code NU 27, which is not used

# Towns left out because a field the app depends on is missing.
EXCLUDE = {
    '1222': 'South Plainfield: unit count missing for 74% of homes',
    '0310': 'Delran: unit count missing for 72% of homes',
    '0511': 'Upper Twp (Cape May): unit count missing for 67% of homes',
    '1608': 'Paterson: living area on 1% of usable sales, year built on 53% of homes',
    '2012': 'Plainfield: living area on 3% of usable sales',
}

# County and type pairs left out of the app: fewer than 30 sales could be tested leave-one-out, or their median error is
# over 20%. Their homes are not published. Bergen, Essex and Middlesex were published before this rule and are not in it.
_HOLD = {
    'Atlantic': ['2F', '3F', '4F'],
    'Burlington': ['3F', '4F'],
    'Camden': ['2F', '3F', '4F'],
    'Cape May': ['TH', '3F', '4F'],
    'Cumberland': ['TH', 'condo', '3F', '4F'],
    'Gloucester': ['2F', '3F', '4F'],
    'Hunterdon': ['2F', '3F', '4F'],
    'Mercer': ['3F', '4F'],
    'Morris': ['2F', '3F', '4F'],
    'Ocean': ['3F', '4F'],
    'Passaic': ['3F', '4F'],
    'Salem': ['TH', 'condo', '2F', '3F', '4F'],
    'Sussex': ['2F', '3F', '4F'],
    'Union': ['3F', '4F'],
    'Warren': ['2F', '3F', '4F'],
}
HOLD = {(c, t) for c, types in _HOLD.items() for t in types}

# Town and type pairs left out of the app: median error over 20% on at least 15 leave-one-out sales (error and number of
# sales tested in the comment, build of Dec 28, 2026). The town's other types stay in the app.
HOLD_TOWN = {
    '0102': ['1F'],         # Atlantic City (Atlantic): 1F 31% on 55
    '0122': ['condo'],      # Ventnor City (Atlantic): condo 22% on 47
    '0219': ['1F'],         # Fort Lee Boro (Bergen): 1F 25% on 18
    '0323': ['2F'],         # Mt Holly Twp (Burlington): 2F 20% on 26
    '0408': ['1F', 'TH'],   # Camden City (Camden): 1F 22% on 18, TH 25% on 218
    '0411': ['1F'],         # Clementon Boro (Camden): 1F 22% on 24
    '0421': ['1F'],         # Lawnside Boro (Camden): 1F 21% on 15
    '0424': ['1F'],         # Merchantville Boro (Camden): 1F 25% on 17
    '0427': ['TH'],         # Pennsauken Twp (Camden): TH 26% on 17
    '0504': ['1F'],         # Dennis Twp (Cape May): 1F 23% on 15
    '0601': ['1F'],         # Bridgeton City (Cumberland): 1F 24% on 35
    '0602': ['1F'],         # Commercial Twp (Cumberland): 1F 32% on 24
    '0705': ['1F', '2F'],   # East Orange City (Essex): 1F 22% on 57, 2F 25% on 25
    '0709': ['2F'],         # Irvington Twp (Essex): 2F 21% on 17
    '1111': ['2F'],         # Trenton City (Mercer): 2F 24% on 24
    '1509': ['1F'],         # Eagleswood Twp (Ocean): 1F 22% on 20
    '1510': ['1F'],         # Harvey Cedars Boro (Ocean): 1F 31% on 15
    '1526': ['1F'],         # Pt Pleasant Beach Boro (Ocean): 1F 24% on 28
    '1529': ['1F'],         # Ship Bottom Boro (Ocean): 1F 29% on 15
    '1708': ['1F'],         # Penns Grove Boro (Salem): 1F 25% on 19
    '1713': ['1F'],         # Salem City (Salem): 1F 30% on 22
    '2007': ['2F'],         # Hillside Twp (Union): 2F 21% on 20
}

ALL = ['Atlantic', 'Bergen', 'Burlington', 'Camden', 'Cape May', 'Cumberland', 'Essex', 'Gloucester', 'Hudson', 'Hunterdon', 'Mercer',
       'Middlesex', 'Monmouth', 'Morris', 'Ocean', 'Passaic', 'Salem', 'Somerset', 'Sussex', 'Union', 'Warren']
CODE = {name: f'{i:02d}' for i, name in enumerate(ALL, 1)}   # state county codes, 01-21 in alphabetical order

ACTIVE = [c.strip() for c in os.environ['NJ_COUNTIES'].split(',')] if os.environ.get('NJ_COUNTIES') else COVERED
assert all(c in CODE for c in ACTIVE), f'unknown county in {ACTIVE}'
NAME = {CODE[c]: c for c in ACTIVE}                       # '02' -> 'Bergen', active counties only
CODES = tuple(NAME)


def modiv_file(county): return f'{county} 26 RE.txt'
def parcel_file(county): return f"nj_c2_{county.lower().replace(' ', '_')}.csv"
