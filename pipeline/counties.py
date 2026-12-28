"""Counties the pipeline covers, and the per-county input file names. Every script reads the list from here.

COVERED is what the app publishes. Set NJ_COUNTIES (comma-separated names) to build another set, for example
NJ_COUNTIES="Bergen,Essex,Middlesex" python3 build_homes.py
"""
import os

COVERED = ['Bergen', 'Camden', 'Essex', 'Middlesex']
EXCLUDE = {'1222'}                                        # South Plainfield: unit counts missing for 74% of homes

# County and type pairs left out of the app because the model is not accurate enough there. Their homes are not published.
# Camden two- to four-family: 84 sales in the window, median error 24% on the 51 two-family sales that could be tested.
HOLD = {('Camden', '2F'), ('Camden', '3F'), ('Camden', '4F')}

ALL = ['Atlantic', 'Bergen', 'Burlington', 'Camden', 'Cape May', 'Cumberland', 'Essex', 'Gloucester', 'Hudson', 'Hunterdon', 'Mercer',
       'Middlesex', 'Monmouth', 'Morris', 'Ocean', 'Passaic', 'Salem', 'Somerset', 'Sussex', 'Union', 'Warren']
CODE = {name: f'{i:02d}' for i, name in enumerate(ALL, 1)}   # state county codes, 01-21 in alphabetical order

ACTIVE = [c.strip() for c in os.environ['NJ_COUNTIES'].split(',')] if os.environ.get('NJ_COUNTIES') else COVERED
assert all(c in CODE for c in ACTIVE), f'unknown county in {ACTIVE}'
NAME = {CODE[c]: c for c in ACTIVE}                       # '02' -> 'Bergen', active counties only
CODES = tuple(NAME)


def modiv_file(county): return f'{county} 26 RE.txt'
def parcel_file(county): return f"nj_c2_{county.lower().replace(' ', '_')}.csv"
