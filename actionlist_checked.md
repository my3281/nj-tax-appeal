# Property tax appeal action list

## Short term

- [x] **Confirm the arm’s-length sales filter excludes all 33 non-usable (NU) categories under N.J.A.C. 18:12-1.1.** Match the final comparable sales to raw SR1A records. Verify that every sale is marked `U` and flag any conflicting NU codes for review.
  > **Comment: Checked.**
  >
  > **Conflicting NU codes:** 958 comps (563 in the comp window) are marked `U` by the state but carry an NU code from the assessor, on the `U` record (926) or on a later `N` record of the same deed (32), mostly 07, 26 and 10. All 958 are removed from the comps. The list is in `nu_conflict_review.csv`.
  >
  > | Scope | Comps | With assessor NU code | Share |
  > | --- | --- | --- | --- |
  > | All comps | 22,708 | 958 | 4.2% |
  > | In comp window (10/1/2024–9/30/2025) | 11,819 | 563 | 4.8% |
  >
  > **Code 27** (state code, sale before a revaluation or reassessment takes effect): used as comps when the assessor gave no NU code of their own, and labelled “NU 27 sale” in the app. Those with an assessor code stay out.
- [ ] **Expand coverage to all New Jersey municipalities across all 21 counties.** Keep comparable sales within the subject property’s municipality, including when search criteria are relaxed.
- [x] **Show straight-line distance in miles and compass direction** from the subject property to each comparable sale (e.g., “0.4 mi NW”).
  > **Comment: Done.**
- [x] **Investigate missing coordinates and increase the scoring penalty for unknown distances.** The current penalty treats an unlocated sale like one only 200 meters away.
  > **Comment: Done.**
  >
  > Re-downloaded all Class 2 parcels. Homes with no location: single-family 0.3%, two- to four-family 0%, condo 2.2% (before 0.5%, 6.2–16.1%, 3.8%). Two- to four-family homes located only by block center: under 1% (before 84–92%).
  >
  > Sales with no location are no longer used as comps.
- [x] **Explain each closer qualifying sale skipped in favor of a farther one.** Cite the deciding difference, such as a closer match in living area. The project’s research checklist calls for this so appeal reviewers can see why the farther sale is more comparable. No specific NJ authority is cited.
  > **Comment: Done.**
- [x] **Test a hard ±20% gross living area (GLA) limit.** Only allow comps with 80% to 120% of the subject’s GLA, even when fewer than three qualify. Apply an extra ranking penalty for differences greater than 15% in either direction. Measure the impact on comp availability and valuation accuracy.
  > **Comment: Done.**
- [x] **Clarify the homeowner’s living area input.** Ask for finished above-grade square footage only. Exclude all basements, even finished ones, when entering or confirming the recorded area.
  > **Comment: Done.**
- [x] **Verify whether SR1A living area consistently excludes finished basements.** Document any exceptions or uncertainties.
  > **Comment: Checked.**
  >
  > Per the state appraisal manual, living area is finished, heated space above ground; basements are priced separately. SR1A does not say.
- [x] **Report average comp counts per subject property by property type.** Show the average number of qualifying sales and the average number of those sales with low similarity scores (high similarity). Define and display the score cutoff. Count all qualifying sales before final selection and include properties with zero matches.
  > **Comment: Done.**
  >
  > 20 counties in the app (Hudson not covered), published county and type pairs only. Test subjects are sales the state marked `U`; NU 27 sales count as comps.
  >
  > | Type | Sales in window (test subjects) | Avg. qualifying sales | Median qualifying sales | Avg. high-similarity (score ≤ 10) | Subjects with zero qualifying | Subjects with fewer than 3 high-similarity |
  > | --- | --- | --- | --- | --- | --- | --- |
  > | Single-family | 34,838 | 18.9 | 6 | 5.2 | 4,084 | 19,522 |
  > | Townhouse / semi-detached | 4,692 | 13.7 | 8 | 7.9 | 439 | 1,550 |
  > | Two-family | 2,115 | 7.9 | 3 | 2.7 | 454 | 1,428 |
  > | Three-family | 304 | 24.5 | 20.5 | 6.1 | 11 | 129 |
  > | Four-family | 64 | 8.5 | 4 | 1.4 | 11 | 49 |
  > | Condo | 7,036 | 26.4 | 14 | 11.8 | 376 | 1,673 |
  >
  > Cutoff: score ≤ 10 = high similarity. With fewer than 3 high-similarity comps the result shows “Few close matches” and is at most medium confidence.
  >
  > Newark City (Essex) drives the two- to four-family averages:
  >
  > | Type | Overall average | Newark share of test subjects | Newark average | Average without Newark |
  > | --- | --- | --- | --- | --- |
  > | Two-family | 7.9 | 13% (282) | 24.2 | 5.4 |
  > | Three-family | 24.5 | 84% (254) | 28.5 | 4.2 |
  > | Four-family | 8.5 | 66% (42) | 12.3 | 1.2 |
  >
  > What counts as a qualifying sale, by its status in the app's comparable grid:
  >
  > | Position in the grid | Status | Meaning | Counted as qualifying |
  > | --- | --- | --- | --- |
  > | Comp 1–5 | used | Passes the limits and the adjustment limits, used in the value | Yes |
  > | Comp with * | used, over limit | Passes the limits but its adjustments exceed 25% gross or 15% net, used because fewer than three comps passed | Yes |
  > | Candidate | skipped: gross / net adjustment over… | Passes the limits but its adjustments exceed 25% gross or 15% net, not used | Yes |
  > | Candidate | qualifies, not needed | Passes all limits, not used because five comps were already chosen | Yes |
  > | Candidate | fails: living area / lot / year built… | Breaks at least one limit (marked in red) | No |
  >
  > All candidates (the N in “X used of N candidates”) = every same-type, located sale in the municipality in the window, including those that fail.
- [ ] **Display architectural style** for the subject property and each comparable sale when available.
  > **Comment: Checked. Not feasible yet.**
  >
  > Style is known for 12% of single-family homes (parsed from MOD-IV building descriptions, mostly in 11 of 117 towns) and for none of the other types.
- [ ] **Investigate sources of architectural style data**, starting with RentCast, to fill gaps in the property records.
  > **Comment: Checked.**
  >
  > RentCast (Frank's Edgewater 07020 sample, 149 properties) adds only bedrooms and bathrooms (about 70% of single-family homes). Its `architectureType` is mostly “Townhouse” or “Condo / Apartment”, not a style, and it has no condition or quality and almost no basement, garage, pool or fireplace data.
  >
  > Still missing, by priority: (1) architectural style, condition and quality; (2) basement, garage, pool and fireplace.
- [ ] **Find a data source for property condition on a 1–5 scale** (Poor, Fair, Good, Very Good, Excellent).
  > **Comment: Checked.**
  >
  > No bulk source: ATTOM returned condition for 0 of 136 sample homes; RentCast has no condition field. Options: assessor property record cards (rated Excellent to Unsound, needs mapping to 1–5), MLS, or owner input with photos.
- [x] **Confirm whether the model needs building class (12–25)** for comparable selection or price adjustments alongside physical condition.
  > **Comment: Checked. Keep it.**
  >
  > Without building class, single-family median error rises from 10.1% to 10.6%. Class measures construction quality, not condition.
- [x] **Use the original English names for all data sources and fields.** Replace Chinese names and labels throughout the data pipeline and app with the original English terms from each provider.
  > **Comment: Done.**
- [x] **Set the maximum year-built difference by the subject property’s age.** Keep each limit fixed even when fewer than three comparable sales qualify.
  - Under 20 years old → ±10 years
  - 20–49 years old → ±15 years
  - 50–79 years old → ±20 years
  - 80 years or older → ±30 years
  > **Comment: Done.**
- [x] **Set a hard ±25% lot-size limit.** When both lot sizes are known, accept only comps with 75% to 125% of the subject’s lot size. Keep this limit even when fewer than three sales qualify.
  > **Comment: Done.**
- [x] **Find alternative data sources for missing tax block and lot identifiers.** Prioritize 2–4-unit homes and condos, where the gaps are concentrated.
  > **Comment: Checked.**
  >
  > Block and lot are complete in MOD-IV; nothing was missing. The gaps were in coordinates (fixed, see the coordinates item) and in condo matching.
  >
  > Condo matching: SR1A lists only the complex's block and lot, so each sale is matched to its MOD-IV unit (block, lot and qualifier) by the qualifier in the SR1A additional-lot field, then the unit number in the address, then the assessed value at sale. Of 2,731 usable condo sales in the comp window, 2,544 (93%) are matched to a unit: qualifier 16, address 2,368, assessed value 160. The other 187 are not used as comps:
  >
  > | Reason not matched | Sales |
  > | --- | --- |
  > | Several units share the address (no unit number in MOD-IV or SR1A) and the same assessed value | 173 |
  > | SR1A address not found under that block and lot in MOD-IV | 9 |
  > | SR1A address has no house number | 3 |
  > | Several units share the address and none has the assessed value | 2 |
  >
  > Mostly in Hackensack (92) and Newark (28).
- [ ] **Find individual apartment sales for Class 4C properties.** Identify a source for unit-level transactions and exclude whole-building sales from unit-level comparisons.
  > **Comment: Checked.**
  >
  > Unit-level 4C sales essentially do not exist: 9 of 1,904 statewide 4C sales carry a unit code. Value 4C buildings separately, by income or whole-building sales.
- [x] **Label each selected comp relative to the subject in the results table.** Show living area (larger, smaller or equal) separately from overall comparability (superior, inferior or similar). Mark the overall comparison as undetermined if evidence is insufficient.
  > **Comment: Checked.**
  >
  > Proposed rule: living area “equal” within 100 sq ft; overall “inferior” / “superior” when the net adjustment excluding time is above +5% / below −5%, otherwise “similar”; “undetermined” when lot, year built or class is missing. Labels exclude condition (no data).
- [ ] **Add a location adjustment using grouped sales medians.**
  - Use 18–24 months of usable SR1A sales before the valuation date in the same municipality, matched on architectural style and a narrow GLA range. Use this longer window only to estimate the location adjustment.
  - Group sales by the subject’s location or exposure (A) and the comp’s (B), such as an arterial road versus a quiet street. Check that the groups have similar median GLA, age and condition before using the ratio.
  - For each group, calculate the median of individual sale prices per square foot after adjusting prices to October 1. Apply `(median A / median B) − 1` to the comp’s time-adjusted sale price before other property adjustments. For example, $305/sq ft versus $325/sq ft gives −6.15%, or −$40,000 on a $650,000 comp using the unrounded ratio.
  > **Comment: Checked.**
  >
  > Not feasible as specified yet: (1) no field for location or exposure (arterial vs quiet street); it would have to be derived from the state road layer; (2) style is known for only 12% of single-family homes, so grouping by style drops 88% of sales; (3) SR1A files are complete only from June 2024, about 16 months before 10/1/2025, not 18–24. Even without style, town × 10% GLA groups have a median of 3 sales, before splitting by location. Next steps: derive road exposure from the state road layer, add the 2024 SR1A file, and group without style (town × 20% GLA band: median 5 sales).
- [ ] **Find a data source for municipal market trends.** Use a municipality-level repeat-sales index or rolling median sale price per square foot to calculate time adjustments.
  > **Comment: Checked.**
  >
  > **Time adjustment now in the app:** one straight-line trend per county and property type, replacing the municipal three-segment trends that some outliers pushed to large adjustments (up to 24% in Oakland Boro). Each slope comes from a robust (Huber) log-price regression on the county's usable sales in the comp window (10/1/2024–9/30/2025), with living area, lot, age, building class, stories, garage spaces and a term for each municipality. Single-family and condo use their own slope. A two- to four-family type with 100 or more sales uses its own slope; with fewer, it uses the county's pooled two- to four-family slope (all those sales together, with a term for each unit count). The other rates are unchanged.
  >
  > | County | Single-family | Two-family | Three-family | Four-family | Condo |
  > | --- | --- | --- | --- | --- | --- |
  > | Bergen | +11.9% (2,886) | +1.0% (368) | +1.5% (34, pooled) | +1.5% (8, pooled) | +9.2% (978) |
  > | Essex | +9.6% (2,054) | +8.1% (535) | +5.9% (304) | +9.1% (63, pooled) | +2.7% (522) |
  > | Middlesex | +6.4% (2,413) | −3.3% (175) | −2.4% (14, pooled) | −2.4% (10, pooled) | +3.7% (898) |
  >
  > Annual change, with the number of sales in brackets. Pooled two- to four-family sales: Bergen 410, Essex 902, Middlesex 199. Slopes are in `pipeline/time_slopes.csv`. The Bergen and Middlesex two-family and pooled slopes are not distinguishable from zero.
  >
  > Result: the largest time adjustment falls from 24% to 11%. Median error changes by 0.1–0.4 points (single-family 10.4% → 10.5%, two-family 12.3% → 12.7%, condo 6.8% → 7.0%).
- [x] **Set a 100 sq ft minimum difference for GLA adjustments.** Apply $0 when the absolute difference is under 100 sq ft. Apply the usual adjustment at 100 sq ft or more.
  > **Comment: Done.**
- [x] **Apply $0 lot-size adjustment within ±10%** of the subject’s lot size, including both endpoints.
  > **Comment: Done.**

## Long term (before rollout)

- [ ] **Review the 10% overassessment threshold for tax year 2027.** Verify which municipalities implemented a qualifying town-wide revaluation or reassessment for 2027. Record the source and effective tax year for each town. Use that list to decide which threshold applies.
  - **0% above market value** for qualifying municipalities.
  - **15% above the Director’s Ratio** as the standard upper limit elsewhere, subject to applicable Chapter 123 exceptions.
  - Decide separately whether to keep the existing 10% margin as a confidence warning. Test both scenarios before rollout.
- [ ] **Account for neighborhood boundaries, school attendance zones, flood zones and exposure to major roads** when selecting comparable sales.
- [ ] **Find a source for basement data** covering basement type, square footage, percentage finished and walkout status for subject properties and comparable sales.
- [ ] **Adjust for finished basement space separately from above-grade GLA.** Homes with the same GLA can differ in value because of a finished basement. Estimate its value per square foot separately.
- [ ] **Require an exact architectural style match** between the subject property and comparable sales once style data is sufficiently available.
- [ ] **Flag site features for the subject property and comparable sales.** Identify corner lots, cul-de-sacs, steep terrain, waterfront locations and views.
- [ ] **Find a data source to fill missing lot sizes** for single-family and multifamily homes.
- [ ] **Find data sources for garages, HVAC and amenities** for subject properties and comparable sales. Cover garage type and stall count, heating and central A/C, porches, decks, in-ground pools and fireplaces.
