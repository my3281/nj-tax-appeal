# NJ Tax Appeal Check

A prototype that tells whether a New Jersey home (single-family, two- to four-family, or condo unit) is over-assessed for property tax, and by how much the owner may be overpaying.

Enter a county, municipality, address and the home's living area. The tool picks three to five comparable sales nearby, adjusts their prices to the subject home, estimates its market value as of the valuation date, and applies New Jersey's Chapter 123 test.

**Live site:** https://my3281.github.io/nj-tax-appeal/

## Coverage

| | |
|---|---|
| Area | Bergen, Essex and Middlesex counties (South Plainfield excluded) |
| Homes | 426,289 single-family homes, 79,712 two- to four-family homes, 82,358 condo units (Class 2) |
| Comparable sales | ~14,400 single-family and ~7,400 two- to four-family and condo usable SR-1A sales, Jan 2024 – Jun 2026 |
| Tax year | 2026 (valuation date October 1, 2025) |

## Data sources (all public)

| Data | Source | Used for |
|---|---|---|
| 2026 MOD-IV tax list | NJ Division of Taxation | Assessments (land, improvement, net), prior-year assessment, 2025 tax billed |
| SR-1A sales, 2025 and 2026 files | NJ Division of Taxation | Comparable sales, living area, usable-sale flag |
| Parcels and MOD-IV Composite | NJ Office of GIS | Parcel coordinates (distance only, not a valuation feature) |
| 2026 Chapter 123 average ratios | NJ Division of Taxation | Average ratio and common level range per municipality |
| 2024 and 2025 General Tax Rates | NJ Division of Taxation | General and effective tax rates |

Home features come from a 21-field dataset assembled for this project. Eleven fields that need MLS-type data (renovation, condition, bedrooms, baths, basement, pool, fireplaces, central air) are not used yet.

## Method

1. **Comparable selection.** Same municipality and same property type (single-family, two-, three- or four-family, condo); usable single-lot sale (state `U`, no NU code from the assessor, and no `N` record for the same deed) in the pre-tax year, 10/1/2024–9/30/2025, as the state and county tax board guides require. The window is never widened and later sales are never used. Hard limits, never relaxed: living area 80–120% of the subject's, lot 75–125%, year built ±10/±15/±20/±30 years for a subject under 20, 20–49, 50–79 and 80+ years old. Within ±1 building class and the same stories; if fewer than 3 qualify, these two (not the dates) are relaxed once to ±2 classes and any stories. Sales with no location are left out. Qualifying sales on the subject's street within 0.8 km (for a condo, units in the same complex) come first; the rest are ranked by distance, living area, age, lot, class and sale date. Comps are adjusted in that order and up to five within the 25% gross / 15% net limits are used (appeals take 3 to 5). The comparable grid shows the comps used, then every other candidate sale, each adjusted, with its similarity points per feature and the rule or limit it fails marked in red.
2. **Adjustments.** One log-price regression per municipality and property type, fitted only on sales up to 9/30/2025: living area and lot (logs), age, stories, garage spaces, building class as bands (each band its own price level), shrunk toward the county model for that type when sales are few, with extra shrinkage on the class bands; condos are not adjusted for lot or stories. Coefficients with an implausible sign are set to zero. Time is one straight-line trend per county and property type (`fit_time.py`): a robust (Huber) log-price regression on the county's sales in the comp window, with the same features and municipality fixed effects; a two- to four-family type with fewer than 100 such sales uses the county's pooled two- to four-family trend (with a term for each unit count). Slopes are in `pipeline/time_slopes.csv`. A comp whose gross adjustment exceeds 25% or net adjustment exceeds 15% is replaced.
3. **Value.** Weighted average of the 3–5 adjusted prices (lower gross adjustment, higher weight).
4. **Chapter 123.** Assessment ÷ value compared with the municipality's average ratio ±15% (ratios above 100% count as 100%). In towns that revalued for 2026 the standard is 100% of market value, flagged only beyond a 10% margin. Over-assessed homes get a corrected assessment (value × average ratio) and an estimated yearly overpayment.
5. **Confidence.** Low-confidence results (fewer than three comps, or a comp over the adjustment limits) give no verdict and are marked for manual review.

Leave-one-out test on sales of 10/1/2024 – 9/30/2025 (median of |estimate ÷ price − 1|):

| Type | Sales tested | Median abs. error | Mean abs. error | Within 10% |
|---|---|---|---|---|
| Single-family | 6,594 | 10.5% | 14.2% | 48% |
| Two-family | 851 | 12.8% | 17.6% | 41% |
| Three-family | 313 | 14.3% | 19.6% | 35% |
| Four-family | 55 | 10.9% | 16.2% | 45% |
| Condo unit | 2,252 | 7.0% | 10.1% | 63% |

Under the hard limits some sales find no qualifying comp and get no result: single-family 732, two-family 222, three-family 37, four-family 23, condo 135. They are not in the table.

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

- `nj_sf_homes_21fields_v2.csv` (21-field home dataset; column names follow the MOD-IV and SR-1A layouts, see `pipeline/names.py`). If your copy still has the earlier Chinese file name, run `python rename_local_files.py <folder>` once: it writes English-named copies with English headers and leaves the originals untouched.
- `Bergen 26 RE.txt`, `Essex 26 RE.txt`, `Middlesex 26 RE.txt` (from the 2026 MOD-IV download)
- `Sales2025.txt`, `Sales2026.txt` (SR-1A)
- `nj_c2_bergen.csv`, `nj_c2_essex.csv`, `nj_c2_middlesex.csv` (centroids of all Class 2 parcels, any number of dwellings, from the NJOGIS service; `python download_parcels.py BERGEN ESSEX MIDDLESEX`)

Then, from `pipeline/`:

```
python build_comps.py        # comparable-sales library
python fit_adjust.py         # coefficients per municipality
python prep_v2.py            # homes + assessments + municipal parameters
python build_site_v2.py      # docs/data/*.json
python assemble_page.py      # docs/index.html
node validate2.js            # leave-one-out accuracy
```

Two- to four-family homes and condo units are added afterwards by the scripts in `pipeline/types/` (see its README).

Then run `python fit_time.py` (needs statsmodels) and `python assemble_page.py`. Sales that the assessor coded non-usable, and NU 27 sales, are not used as comps.

For a new tax year, replace the inputs (MOD-IV list, Chapter 123 table, tax rates, newer SR-1A files), update the valuation date in `fit_adjust.py` and `engine2.js`, and rerun.

## Known limitations

- 2026 general tax rates were not yet published; overpayment uses each home's 2025 billed rate (rescaled in revaluation towns).
- Revaluation towns are detected from the change in assessments (median change outside 0.87–1.15) and should be verified.
- Small municipalities have few sales, so their adjustment rates lean on the county model.
- Living area is entered by the owner and strongly affects the result.
