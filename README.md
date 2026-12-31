# NJ Tax Appeal Check

A prototype that tells whether a New Jersey home (single-family, townhouse, two- to four-family, or condo unit) is over-assessed for property tax, and by how much the owner may be overpaying.

Enter a county, municipality, address and the home's living area. The tool picks three to five comparable sales nearby, adjusts their prices to the subject home, estimates its market value as of the valuation date, and applies New Jersey's Chapter 123 test.

**Live site:** https://my3281.github.io/nj-tax-appeal/

## Coverage

| | |
|---|---|
| Area | 20 of New Jersey's 21 counties |
| Not covered | Hudson (missing building classes and condo unit numbers); South Plainfield, Delran, Upper Twp, Paterson and Plainfield (key fields missing) |
| Homes | 1,767,445 detached single-family homes, 166,037 townhouses and semi-detached homes, 117,222 two- to four-family homes, 254,837 condo units (all Class 2) |
| Release standard | A property type is published in a county only with at least 30 testable sales and a median error of 20% or less (`HOLD` in `pipeline/counties.py`), and is left out of a single town when its median error there is over 20% on at least 15 tested sales, 27 cases in 25 towns (`HOLD_TOWN`) |
| Comparable sales | 109,021 SR-1A sales, Jan 2024 – Jun 2026, of which 13,761 are NU 27 sales |
| Tax year | 2026 (valuation date October 1, 2025) |

## Data sources (all public)

| Data | Source | Used for |
|---|---|---|
| 2026 MOD-IV tax list | NJ Division of Taxation | Assessments (land, improvement, net), prior-year assessment, 2025 tax billed |
| SR-1A sales, 2025 and 2026 files | NJ Division of Taxation | Comparable sales, living area, usable-sale flag |
| Parcels and MOD-IV Composite | NJ Office of GIS | Parcel coordinates (distance only, not a valuation feature) |
| 2026 Chapter 123 average ratios | NJ Division of Taxation | Average ratio and common level range per municipality |
| 2026 approved revaluations and reassessments (updated May 13, 2026) | NJ Division of Taxation | Which towns are held to 100% of market value |
| 2024 and 2025 General Tax Rates | NJ Division of Taxation | General and effective tax rates |

Home features are read straight from MOD-IV (`pipeline/build_homes.py`, `pipeline/bdesc.py`). Fields that need MLS-type data (renovation, condition, bedrooms, baths, basement, pool, fireplaces, central air) are not used yet.

**Townhouse / semi-detached** is not a state property class: these homes are Class 2 like the rest. They are told apart by the building class in the state's Real Property Appraisal Manual: 27–30 semi-detached, 33–39 row/town house (detached homes are 12–23). A unit with a condo qualifier (C…) stays a condo. See `pipeline/modiv_types.py`.

## Method

1. **Comparable selection.** Same municipality and same property type (single-family, townhouse / semi-detached, two-, three- or four-family, condo); usable single-lot sale (state `U`, or non-usable only as NU 27, and no NU code from the assessor on any record of the deed) in the pre-tax year, 10/1/2024–9/30/2025, as the state and county tax board guides require. The window is never widened and later sales are never used. Hard limits, never relaxed: living area 80–120% of the subject's, lot 75–125%, year built ±10/±15/±20/±30 years for a subject under 20, 20–49, 50–79 and 80+ years old. Within ±1 building class and the same stories; if fewer than 3 qualify, these two (not the dates) are relaxed once to ±2 classes and any stories. Sales with no location are left out. Qualifying sales on the subject's street within 0.8 km (for a condo, units in the same complex) come first; the rest are ranked by distance, living area, age, lot, class and sale date. Comps are adjusted in that order and up to five within the 25% gross / 15% net limits are used (appeals take 3 to 5). The comparable grid shows the comps used, then every other candidate sale, each adjusted, with its similarity points per feature and the rule or limit it fails marked in red.
2. **Adjustments.** One log-price regression per municipality and property type, fitted only on sales up to 9/30/2025: living area and lot (logs), age, stories, garage spaces, building class as bands (each band its own price level), shrunk toward the county model for that type when sales are few, with extra shrinkage on the class bands; condos are not adjusted for lot or stories. Coefficients with an implausible sign are set to zero. Time is one straight-line trend per county and property type (`fit_time.py`): a robust (Huber) log-price regression on the county's sales in the comp window, with the same features and municipality fixed effects; a two- to four-family type with fewer than 100 such sales uses the county's pooled two- to four-family trend (with a term for each unit count). Slopes are in `pipeline/time_slopes.csv`. A comp whose gross adjustment exceeds 25% or net adjustment exceeds 15% is replaced.
3. **Value.** Weighted average of the 3–5 adjusted prices (lower gross adjustment, higher weight).
4. **Chapter 123.** Assessment ÷ value compared with the municipality's average ratio ±15% (ratios above 100% count as 100%). In towns that revalued for 2026 the standard is 100% of market value, flagged only beyond a 10% margin. Over-assessed homes get a corrected assessment (value × average ratio) and an estimated yearly overpayment.
5. **Confidence.** Low-confidence results (fewer than three comps, or a comp over the adjustment limits) give no verdict and are marked for manual review.

Leave-one-out test on sales of 10/1/2024 – 9/30/2025 (median of |estimate ÷ price − 1|):

| Type | Sales tested | Median abs. error | Mean abs. error | Within 10% | No result |
|---|---|---|---|---|---|
| Single-family | 30,754 | 10.5% | 14.7% | 48% | 4,084 |
| Townhouse / semi-detached | 4,295 | 7.3% | 11.4% | 62% | 458 |
| Two-family | 1,873 | 13.0% | 18.4% | 40% | 677 |
| Three-family | 392 | 14.4% | 19.0% | 38% | 96 |
| Four-family | 86 | 11.7% | 15.8% | 45% | 94 |
| Condo unit | 6,680 | 6.9% | 10.4% | 64% | 378 |

The test sales are state-usable (`U`) sales only; NU 27 sales serve as comps. "No result" counts sales with no comp inside the hard limits; they are not in the error columns. The table includes the held-back county and town pairs.

Median absolute error by county (a dash = held back):

| County | Single-family | Townhouse / semi-detached | Two-family | Three-family | Four-family | Condo unit |
|---|---|---|---|---|---|---|
| Atlantic | 12.5% | 9.1% | – | – | – | 12.0% |
| Bergen | 10.8% | 6.2% | 10.8% | – | – | 6.9% |
| Burlington | 9.8% | 6.2% | 16.7% | – | – | 5.4% |
| Camden | 11.4% | 12.4% | – | – | – | 6.9% |
| Cape May | 16.1% | – | 7.3% | – | – | 10.6% |
| Cumberland | 15.7% | – | 19.0% | – | – | – |
| Essex | 12.9% | 7.8% | 13.0% | 14.7% | 11.7% | 7.9% |
| Gloucester | 8.3% | 5.1% | – | – | – | 4.8% |
| Hunterdon | 9.6% | 7.7% | – | – | – | 5.4% |
| Mercer | 9.9% | 9.7% | 15.8% | – | – | 5.7% |
| Middlesex | 8.7% | 6.5% | 14.7% | – | – | 6.3% |
| Monmouth | 9.6% | 6.9% | – | – | – | 6.3% |
| Morris | 10.2% | 5.9% | – | – | – | 4.8% |
| Ocean | 10.9% | 7.7% | 13.4% | – | – | 8.1% |
| Passaic | 9.2% | 5.2% | 10.1% | – | – | 5.0% |
| Salem | 15.0% | – | – | – | – | – |
| Somerset | 9.3% | 5.0% | 8.9% | – | – | 5.5% |
| Sussex | 11.0% | 8.4% | – | – | – | 5.8% |
| Union | 11.4% | 9.2% | 13.0% | – | – | 6.0% |
| Warren | 8.6% | 5.6% | – | – | – | 7.3% |

Four-family results rest on few sales. Class 4C apartment buildings (5+ units) are not covered: 74 usable sales in the window, unit counts mostly missing, and they are normally valued by the income approach.

## Run locally

The page loads its data with `fetch`, so it must be served, not opened as a file.

```
cd docs
python -m http.server 8000
```

Then open http://localhost:8000. On Windows, double-click `docs/start.bat`.

## Rebuild the data

Put the raw files in `raw/` (not committed):

- One MOD-IV file per covered county, such as `Bergen 26 RE.txt` (from the 2026 MOD-IV download)
- `Sales2025.txt`, `Sales2026.txt` (SR-1A)
- `nj_c2_<county>.csv` (centroids of all Class 2 parcels from the NJOGIS service; `python download_parcels.py`)

The covered counties are listed once, in `pipeline/counties.py`. To add one, add its towns to `pipeline/municipal_2026.csv` (Chapter 123 ratios, tax rates, revaluation flag) and its name to `COVERED`.

Then, from `pipeline/`:

```
python build_homes.py        # single-family homes from MOD-IV
python build_comps.py        # comparable-sales library
python fit_adjust.py         # coefficients per municipality
python prep_v2.py            # homes + assessments + municipal parameters
python build_site_v2.py      # docs/data/*.json
python assemble_page.py      # docs/index.html
node validate2.js            # leave-one-out accuracy
```

Townhouses, two- to four-family homes and condo units are added afterwards by the scripts in `pipeline/types/` (see its README).

Then run `python fit_time.py` (needs statsmodels) and `python assemble_page.py`. Sales that the assessor coded non-usable are not used as comps. NU 27 sales (closed before a revaluation or reassessment took effect) are used and labelled when the assessor gave no code of their own.

For a new tax year, replace the inputs (MOD-IV list, Chapter 123 table, tax rates, newer SR-1A files), update the valuation date in `fit_adjust.py` and `engine2.js`, and rerun.

## Known limitations

- 2026 general tax rates were not yet published; overpayment uses each home's 2025 billed rate (rescaled in revaluation towns).
- Small municipalities have few sales, so their adjustment rates lean on the county model.
- Living area is entered by the owner and strongly affects the result.
