# Property record cards

## What this adds to the appeal app

A property record card is the local assessor’s description of a property. It can tell us whether a house is a Cape Cod or a Colonial, how the assessor rated its condition, and which parts of the basement are finished. These details help us choose comparable sales and explain why two similarly sized homes might sell for different prices.

**Potential reach in our app is 1,767 of 11,851 comparable sales (14.9%).** Those sales were in towns where our sample returned a populated card. We tested one address per town, so we do not know how many of those sales have a usable card.

### What a card looks like

[Open the assessor’s card for 24 Cambridge Drive, Allendale, NJ](https://taxrecords-nj.com/pub/cgi/prc.cgi?h00=2201&h01=20&h02=&ccdd=0201). The link generates a PDF. This address worked even though the assessment page had no visible card button.

The card describes a **Cape Cod** in **typical** condition with 5 bedrooms, 3 bathrooms and 3,794 sq ft of living area. It also lists a 1,480 sq ft basement with 1,332 sq ft finished, a basement garage and a fireplace. The source is marked “estimated,” so the details may need confirmation.

| Field | Filled on the 158 populated cards | Share |
|---|---:|---:|
| Architectural style | 152 | 96.2% |
| Condition | 149 | 94.3% |
| Quality code | 158 | 100.0% |
| Bedrooms | 147 | 93.0% |
| Bathrooms | 153 | 96.8% |

### The homeowner’s side of the comparison

**Collecting cards only for sold homes leaves a major gap.** We still need the same facts for the homeowner’s property. Like square footage, architectural style may need confirmation. Condition is harder. A homeowner may call a house “excellent” because it is well maintained, while the assessor considers a similar house “typical” for its age.

Try to retrieve the homeowner’s card first. If it is missing, show illustrated style choices and ask about specific work, such as when the kitchen and bathrooms were last updated. Allow “unsure.” Until we can compare condition consistently, flag the uncertainty and skip any automatic dollar adjustment for it.

### Coverage by county

In December 2026 we tested one property in each of New Jersey’s 564 municipalities. **158 towns (28.0%)** returned a populated card. A blank result for one address does not establish that the whole town lacks cards.

The table counts municipalities, with each town weighted equally. The sales figures above and below use actual sales volume from October 1, 2024 through October 1, 2025, inclusive.

| County | Municipalities with a populated sample | Municipalities tested | Share |
|---|---:|---:|---:|
| Atlantic | 0 | 23 | 0.0% |
| Bergen | 20 | 70 | 28.6% |
| Burlington | 39 | 40 | 97.5% |
| Camden | 0 | 36 | 0.0% |
| Cape May | 0 | 16 | 0.0% |
| Cumberland | 0 | 14 | 0.0% |
| Essex | 1 | 22 | 4.5% |
| Gloucester | 24 | 24 | 100.0% |
| Hudson | 0 | 12 | 0.0% |
| Hunterdon | 0 | 26 | 0.0% |
| Mercer | 0 | 12 | 0.0% |
| Middlesex | 1 | 25 | 4.0% |
| Monmouth | 53 | 53 | 100.0% |
| Morris | 9 | 39 | 23.1% |
| Ocean | 0 | 33 | 0.0% |
| Passaic | 4 | 16 | 25.0% |
| Salem | 3 | 15 | 20.0% |
| Somerset | 0 | 21 | 0.0% |
| Sussex | 2 | 24 | 8.3% |
| Union | 1 | 21 | 4.8% |
| Warren | 1 | 22 | 4.5% |
| **New Jersey** | **158** | **564** | **28.0%** |

The repo covers 115 municipalities across Bergen, Essex and Middlesex. The 1,767 comparable sales in successful towns break down as 1,471 in Bergen, 215 in Essex and 81 in Middlesex. In the separate statewide dataset, successful towns accounted for **15,043 of 62,232 usable residential sales (24.2%)**. The statewide dataset includes transactions that our app’s filters may exclude.

---

## For the AI assistant only — human readers can stop here

### Reproduce the coverage calculation

- Use the comparable records in the `c` array of each [municipality file](./data/) named `m####.json`. The four digits are the district code. Count rows whose sale date at zero-based index `3` falls within the inclusive window above. Use the branch data as of commit `2099e88`. A missing file means the town is outside the repo dataset.
- For the statewide comparison, use the [NJ Division of Taxation SR1A files](https://www.nj.gov/treasury/taxation/lpt/statdata.shtml) for 2025 and 2026. Filter to Class 2, usability flag `U` and the same deed dates. Deduplicate on district, block, lot, address, qualifier, verified price and deed date.
- For either dataset, divide sales in the districts below by all eligible sales in that dataset. These are the 158 positive samples, grouped by county. Use them to reproduce the test or prioritize follow-up. Do not treat them as an exhaustive list of supported towns.

- **Bergen** 0201, 0212, 0213, 0220, 0221, 0223, 0228, 0232, 0233, 0236, 0239, 0247, 0250, 0251, 0254, 0256, 0257, 0260, 0263, 0265
- **Burlington** 0301, 0302, 0303, 0304, 0305, 0306, 0307, 0308, 0309, 0310, 0311, 0312, 0313, 0314, 0315, 0316, 0317, 0318, 0319, 0321, 0322, 0323, 0324, 0325, 0326, 0327, 0328, 0329, 0330, 0331, 0332, 0333, 0334, 0335, 0336, 0337, 0338, 0339, 0340
- **Essex** 0712
- **Gloucester** 0801, 0802, 0803, 0804, 0805, 0806, 0807, 0808, 0809, 0810, 0811, 0812, 0813, 0814, 0815, 0816, 0817, 0818, 0819, 0820, 0821, 0822, 0823, 0824
- **Middlesex** 1201
- **Monmouth** 1301, 1302, 1303, 1304, 1305, 1306, 1307, 1308, 1309, 1310, 1311, 1312, 1313, 1314, 1315, 1316, 1317, 1318, 1319, 1320, 1321, 1322, 1323, 1324, 1325, 1326, 1327, 1328, 1329, 1330, 1331, 1332, 1333, 1334, 1335, 1336, 1337, 1338, 1339, 1340, 1341, 1342, 1343, 1344, 1345, 1346, 1347, 1348, 1349, 1350, 1351, 1352, 1353
- **Morris** 1402, 1403, 1414, 1415, 1416, 1417, 1421, 1436, 1438
- **Passaic** 1607, 1608, 1610, 1615
- **Salem** 1708, 1709, 1713
- **Sussex** 1902, 1918
- **Union** 2015
- **Warren** 2108

### Retrieve and validate a card

1. Resolve the subject property and each sale to the 2026 MOD-IV parcel using district, block, lot and qualifier. Keep identifiers as strings. Preserve leading zeros in district codes and decimal suffixes such as `1106.03`. The repo may store that block as `1106.3`. Recover the original value from MOD-IV before requesting a card. Keep the unit qualifier for condos.
2. Use the publicly available lookup for the district. Set `h00` to block, `h01` to lot, `h02` to qualifier (empty if none) and `ccdd` to the four-digit district. URL-encode values. The two URL templates used in this test were

   ```text
   https://taxrecords-nj.com/pub/cgi/prc.cgi?h00={block}&h01={lot}&h02={qualifier}&ccdd={district}
   https://tax1.co.monmouth.nj.us/cgi-bin/prc.cgi?h00={block}&h01={lot}&h02={qualifier}&ccdd={district}
   ```

   Use the second template for Monmouth (district prefix `13`). The response may link to a temporary PDF. Resolve the relative link and retain the original lookup URL for future use. Confirm terms and bulk access with the provider before scaling.
3. Verify the parcel identifiers and normalized property address. Inspect every page for secondary buildings. For the audit we selected the largest living area when multiple sections existed. In production flag ambiguous cases, especially when the sale’s living area differs.
4. Count a match as populated if it has style, condition, a quality code or positive living area. Five matched cards qualified on quality alone. Of the other 406 samples, 402 returned blank documents, two had empty PDF pages and two contained only zero living area with no other qualifying field.
5. Keep network failures separate from blank records. After three consecutive blanks, check [1838 Ivy Court, Teaneck](https://taxrecords-nj.com/pub/cgi/prc.cgi?h00=5302&h01=10&h02=&ccdd=0260). If the known card fails, pause and mark the last three inconclusive for a later retry. Early blanks predated control checks. A successful control cannot rule out selective failures.

### Store and use the data

- Key records by district, block, lot and qualifier. Keep retrieval date, source URL, verification status, original field labels and raw values. Exclude owner and mailing details.
- Extract `Style`, `Condition`, `Quality`, `Livable Area`, `Year Built` and `Room Count` (`Bed` and `Bth`). Keep bathroom fixture lines separately. A reported bathroom count may include half baths. Preserve basement area, finished area, garage type and area, heating, cooling, pool and fireplace lines. Missing amenities are unknown. Garage square footage alone does not establish capacity.
- Preserve condition text such as `TYPICAL`, `UPDATED` and `FAIR`. Quality is a separate assessor code. Neither should be converted to a 1–5 condition score without a validated mapping. Check permits and renovation dates before applying current card details to an earlier sale.
- The audit used the first randomized address per district from the earlier MOD-IV sample (seed `20261224`). Of 564 addresses, 540 matched usable sales by district, block, lot and address, 23 came from other residential records and one from a non-Class 2 parcel in Audubon Park. The card check also used the qualifier. The district list reproduces the sales weighting. Repeating the exact parcel test requires the original sample file, `NJ_Card_Features.csv`, which is separate from this handover.
