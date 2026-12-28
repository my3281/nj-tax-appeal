# Townhouses, two- to four-family homes and condo units

Run from this folder after the single-family build (`build_site_v2.py`), with `NJ_DATA` pointing at the raw files
(`<County> 26 RE.txt`, `Sales2025.txt`, `Sales2026.txt`, `nj_c2_*.csv`):

1. `modiv.py`: MOD-IV TY2026 Class 2 and 4C parcels; type from `../modiv_types.py` (condo qualifier, NO-OF-DWELLINGS, then building class for townhouses).
2. `sales.py`: SR-1A Class 2 and 4C sales in the covered counties.
3. `condo_match.py`: a condo sale lists only the complex's block/lot; match it to the unit by qualifier, address, then assessment.
4. `build_mt.py`: comp library for 2F/3F/4F/TH/condo (usable, single lot or single unit, living area recorded); coordinates
   from the parcel layer, else the block centre.
5. `fit_mt.py`: per type, county models with municipal effects (outliers >3.5σ removed), then municipal ridge models shrunk
   to the county; same features as single-family, condos without lot or stories.
6. `augment.py ../../docs/data`: appends these houses and comps (type code 2/3/4/T/C) to each municipality file and the
   per-type rates (`bt`) and counts (`types`) to `meta.json`.

Validation: `node val_mt.js ../../docs/data` (leave-one-out per type and county).
