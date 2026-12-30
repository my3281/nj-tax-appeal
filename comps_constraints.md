# Which comparable sales should we allow when fewer than three qualify?

**Two-, three- and four-family homes can all be compared with one another in a New Jersey tax appeal.** Keep the closest matches first, then consider a two-family sale for a four-family home or vice versa when closer matches run out.

I suggest widening **lot size for one- through four-family homes, including townhouses**, and **gross living area (GLA) for condos** only when fewer than three sales qualify. In the simulation, 3,338 additional properties reached three qualifying sales. Mark every sale that needs a wider limit as **RELAXED** and show which rule changed.

## 1. Why a two-family sale can be relevant to a four-family home

The NJ Division of Taxation addresses this directly in its [Comparable Sales Analysis Form, page 3, item 12](https://www.nj.gov/treasury/taxation/pdf/other_forms/lpt/a1compsales.pdf#page=3).

> You may compare a multi-unit dwelling with other multi-unit residences having different numbers of dwelling units, as long as they’re not single family.

The [current engine](https://github.com/my3281/nj-tax-appeal/blob/8600b648f51f3039310c1f9339da0451087da7a5/pipeline/engine2.js#L124-L139) limits the difference to one unit. That is our design choice. The state's test on page 2 is whether the same buyer would consider both properties. The [appeal instructions, page 3](https://www.nj.gov/treasury/taxation/pdf/other_forms/lpt/petappl.pdf#page=3) explain that the board can reject weak comparisons.

| Subject | First choice | Existing fallback | Proposed last resort |
|---|---|---|---|
| Two-family | Two | Three | Four |
| Three-family | Three | Two or four | Already covered |
| Four-family | Four | Three | Two |

Keep single-family homes separate. Verify the legal unit count. Two 1,600 sq ft apartments and four 800 sq ft apartments have the same total area, yet their rents, layouts and buyers can differ. The engine currently applies the subject type's coefficients without a separate unit-count adjustment.

[Fannie Mae's July 2026 appraisal guidance](https://singlefamily.fanniemae.com/originating-underwriting/appraisers/appraiser-update-july-2026) recommends showing total units and supporting any adjustment with market evidence. Its example compares three units with two and four. [Fannie Mae and Freddie Mac's FAQ, question 26](https://singlefamily.fanniemae.com/media/23286/display#page=6) also cautions against double-counting differences. These are mortgage appraisal references. For a practical cross-check, [CMAForge](https://cmaforge.com/duplex-cma) compares two- to four-unit sales by price per unit and checks rents when available.

**The main benefit is for four-family homes.** In a separate test, I added two-unit differences only after the current rules returned fewer than three qualifying sales. I kept the existing size, lot and age limits.

| Subject | Test sales | Fewer than three before → after | Reached three | Zero comps before → after |
|---|---:|---:|---:|---:|
| Two-family | 1,930 | 868 → 861 | 7 | 440 → 435 |
| Four-family | 81 | 40 → 30 | 10 | 26 → 14 |

Only two of those ten four-family cases reached three high-similarity sales. I would show two-versus-four matches for **manual review** until we verify the effect of unit count on price. The three-family median of 16 stays at 16 even with same-type sales alone. Newark accounts for 254 of 352 test sales. Outside Newark the current median is two.

## 2. Which limits leave a property short of three comps?

I tested 44,394 sales across 18 counties from October 1, 2024 through September 30, 2025. The analysis uses [main at 8600b64](https://github.com/my3281/nj-tax-appeal/tree/8600b648f51f3039310c1f9339da0451087da7a5), including the county exclusions and 24 town/property-type exclusions. Each sale served as the subject once, excluding sales of that same property. Counts include zeros and all qualifying candidates before final selection. A similarity score of 10 or less counts as a close match.

| Property type | Subjects | Median qualifying | Fewer than three qualifying | Fewer than three close matches |
|---|---:|---:|---:|---:|
| Single-family | 31,588 | 6 | 8,511 (26.9%) | 56.8% |
| Townhouse / semi-detached | 3,944 | 7 | 968 (24.5%) | 35.6% |
| Two-family | 1,930 | 3 | 868 (45.0%) | 67.6% |
| Three-family | 352 | 16 | 70 (19.9%) | 48.6% |
| Four-family | 81 | 3 | 40 (49.4%) | 81.5% |
| Condo | 6,499 | 13 | 1,012 (15.6%) | 25.4% |

Of the 22,528 subjects with fewer than three close matches, **11,469 lacked three qualifying sales**. The other 11,059 already had three or more qualifying sales. Widening eligibility alone may leave them short of close matches.

### Change one limit at a time

A candidate can fail several rules. To isolate each rule's effect, I measured the share of subjects starting below three that reached three or more when only that limit changed. Each column is an independent test. The percentages overlap.

| Property type | Lot ±35% | Lot ±50% | GLA ±25% | GLA ±30% | Add 10 years to each age limit | Remove building class |
|---|---:|---:|---:|---:|---:|---:|
| Single-family | 15.9% | **30.9%** | 13.0% | 22.1% | 16.5% | 0.8% |
| Townhouse / semi-detached | 10.5% | **20.8%** | 9.6% | 15.3% | 8.0% | 7.0% |
| Two-family | 12.0% | **23.0%** | 9.0% | 15.8% | 8.9% | 0.6% |
| Three-family | 12.9% | **31.4%** | 8.6% | 15.7% | 15.7% | 0% |
| Four-family | 2.5% | **12.5%** | 0% | 5.0% | 0% | 0% |
| Condo | — | — | 17.5% | **28.0%** | 22.2% | 0.5% |

Lot size made the largest difference for houses. For condos, GLA alone eliminated 33.2% of all same-type candidate pairs on the first pass. Dropping the stories requirement brought no additional subjects to three because the existing fallback already drops it.

## 3. Proposed fallback and what users should see

Run the current search first. If fewer than three sales qualify, try the first wider limit. Stop once three qualify. Otherwise try the second limit. Keep the municipality, dates, location requirement, sale screening, age bands and adjustment limits fixed. For houses, keep GLA within ±20%. For condos, continue to ignore lot size.

| Property type | Feature | Current | First fallback | Second fallback |
|---|---|---:|---:|---:|
| One- through four-family, including townhouses | Lot size | ±25% | ±35% | ±50% |
| Condo | GLA | ±20% | ±25% | ±30% |

I simulated that sequence using the first run that reached three, or the widest run if neither did. This test retained today's ±1-unit rule so the results isolate the lot and GLA changes. If we add two-versus-four matches, show them last for manual review. The two tests can help the same property, so their gains cannot be added together.

| Property type | Newly reached three | Of those, three within adjustment limits | Median error on subjects starting with one or two comps, before → after |
|---|---:|---:|---:|
| Single-family | 2,627 | 1,606 | 13.02% → 12.34% |
| Townhouse / semi-detached | 201 | 157 | 7.41% → 7.12% |
| Two-family | 200 | 149 | 14.24% → 12.45% |
| Three-family | 22 | 21 | 11.42% → 9.97% |
| Four-family | 5 | 3 | 25.33% → 29.09% |
| Condo | 283 | 89 | 8.10% → 8.31% |
| **Total** | **3,338** | **2,025** | **12.03% → 11.37%** |

The share below three falls from **25.8% to 18.3%**. Of the 3,338 newly reaching three, only 606 also had three close candidates and three selected comps within the 25% gross and 15% net adjustment limits. Keep the existing confidence warnings.

Prioritize the lot change for single-family homes, townhouses and two- to three-family homes. **Pilot the condo and four-family changes with manual review.** Median error rose for both groups among subjects starting with one or two comps. Only 14 four-family subjects were in that comparison.

Errors are median absolute percentage differences from sale prices, using the [existing validation method](https://github.com/my3281/nj-tax-appeal/blob/8600b648f51f3039310c1f9339da0451087da7a5/pipeline/types/validate_all.js#L9-L15) with fixed coefficients. The 1,749 subjects gaining their first estimate had 13.47% median error and are excluded from the paired comparison.

### Make every relaxation visible

- **Results summary** — Show which fallback supplied a selected comp, for example **RELAXED · 2 standard comps + 1 wider lot match**.
- **Comparable grid and any exported report** — Label each affected sale beside its address. Show the observed difference, original limit and first wider limit it needed. Keep standard matches unmarked. Apply the same labels to candidates the user can review.
- **Multiple exceptions** — Show each reason, including existing building-class, stories or unit-count exceptions. Keep adjustment warnings separate. A relaxed comp can still exceed the adjustment limits.

| Example sale | Visible label |
|---|---|
| 0.13-acre lot versus 0.10 acres | **RELAXED · Lot +30% · ±25% → ±35%** |
| 0.14-acre lot versus 0.10 acres | **RELAXED · Lot +40% · ±25% → ±50%** |
| 1,280 sq ft condo versus 1,000 sq ft | **RELAXED · GLA +28% · ±20% → ±30%** |
| Two-family sale for a four-family subject | **RELAXED · 2 units vs 4 · Manual review** |

**Coverage check.** These results reproduce the app's current treatment of exclusions. Excluded types cannot be subjects, but some of their sales remain available in the adjacent-unit fallback. Excluding them on both sides leaves nine more subjects below three at baseline. The two-versus-four test then brings five two-family and nine four-family subjects to three. The recommended order of tests stays the same.
