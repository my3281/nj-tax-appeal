# Property tax appeal action list

## Short term

- [ ] **Confirm the arm’s-length sales filter excludes all 33 non-usable (NU) categories under N.J.A.C. 18:12-1.1.** Match the final comparable sales to raw SR1A records. Verify that every sale is marked `U` and flag any conflicting NU codes for review.
- [ ] **Expand coverage to all New Jersey municipalities across all 21 counties.** Keep comparable sales within the subject property’s municipality, including when search criteria are relaxed.
- [ ] **Show straight-line distance in miles and compass direction** from the subject property to each comparable sale (e.g., “0.4 mi NW”).
- [ ] **Investigate missing coordinates and increase the scoring penalty for unknown distances.** The current penalty treats an unlocated sale like one only 200 meters away.
- [ ] **Explain each closer qualifying sale skipped in favor of a farther one.** Cite the deciding difference, such as a closer match in living area. The project’s research checklist calls for this so appeal reviewers can see why the farther sale is more comparable. No specific NJ authority is cited.
- [ ] **Test a hard ±20% gross living area (GLA) limit.** Only allow comps with 80% to 120% of the subject’s GLA, even when fewer than three qualify. Apply an extra ranking penalty for differences greater than 15% in either direction. Measure the impact on comp availability and valuation accuracy.
- [ ] **Clarify the homeowner’s living area input.** Ask for finished above-grade square footage only. Exclude all basements, even finished ones, when entering or confirming the recorded area.
- [ ] **Verify whether SR1A living area consistently excludes finished basements.** Document any exceptions or uncertainties.
- [ ] **Report average comp counts per subject property by property type.** Show the average number of qualifying sales and the average number of those sales with low similarity scores (high similarity). Define and display the score cutoff. Count all qualifying sales before final selection and include properties with zero matches.
- [ ] **Display architectural style** for the subject property and each comparable sale when available.
- [ ] **Investigate sources of architectural style data**, starting with RentCast, to fill gaps in the property records.
- [ ] **Find a data source for property condition on a 1–5 scale** (Poor, Fair, Good, Very Good, Excellent).
- [ ] **Confirm whether the model needs building class (12–25)** for comparable selection or price adjustments alongside physical condition.
- [ ] **Use the original English names for all data sources and fields.** Replace Chinese names and labels throughout the data pipeline and app with the original English terms from each provider.
- [ ] **Set the maximum year-built difference by the subject property’s age.** Keep each limit fixed even when fewer than three comparable sales qualify.
  - Under 20 years old → ±10 years
  - 20–49 years old → ±15 years
  - 50–79 years old → ±20 years
  - 80 years or older → ±30 years
- [ ] **Set a hard ±25% lot-size limit.** When both lot sizes are known, accept only comps with 75% to 125% of the subject’s lot size. Keep this limit even when fewer than three sales qualify.
- [ ] **Find alternative data sources for missing tax block and lot identifiers.** Prioritize 2–4-unit homes and condos, where the gaps are concentrated.
- [ ] **Find individual apartment sales for Class 4C properties.** Identify a source for unit-level transactions and exclude whole-building sales from unit-level comparisons.
- [ ] **Label each selected comp relative to the subject in the results table.** Show living area (larger, smaller or equal) separately from overall comparability (superior, inferior or similar). Mark the overall comparison as undetermined if evidence is insufficient.
- [ ] **Add a location adjustment using grouped sales medians.**
  - Use 18–24 months of usable SR1A sales before the valuation date in the same municipality, matched on architectural style and a narrow GLA range. Use this longer window only to estimate the location adjustment.
  - Group sales by the subject’s location or exposure (A) and the comp’s (B), such as an arterial road versus a quiet street. Check that the groups have similar median GLA, age and condition before using the ratio.
  - For each group, calculate the median of individual sale prices per square foot after adjusting prices to October 1. Apply `(median A / median B) − 1` to the comp’s time-adjusted sale price before other property adjustments. For example, $305/sq ft versus $325/sq ft gives −6.15%, or −$40,000 on a $650,000 comp using the unrounded ratio.
- [ ] **Find a data source for municipal market trends.** Use a municipality-level repeat-sales index or rolling median sale price per square foot to calculate time adjustments.
- [ ] **Set a 100 sq ft minimum difference for GLA adjustments.** Apply $0 when the absolute difference is under 100 sq ft. Apply the usual adjustment at 100 sq ft or more.
- [ ] **Apply $0 lot-size adjustment within ±10%** of the subject’s lot size, including both endpoints.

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
