# RentCast property records for Edgewater, NJ

[07020output.md](./07020output.md) contains the original JSON response body from a December 22, 2026 search of ZIP code `07020`. It contains **149 property records** with distinct RentCast IDs. Select **Raw** on GitHub to view or download the JSON. The file has a Markdown extension and can be read directly by a JSON parser.

## Original request

The request used RentCast's [Property Records endpoint](https://developers.rentcast.io/reference/property-records). Set `RENTCAST_API_KEY` in your local environment before running this example. The command saves the headers and the new response separately so the original sample stays intact.

```bash
curl --request GET \
  --url 'https://api.rentcast.io/v1/properties?zipCode=07020&saleDateRange=447%3A813&limit=500&includeTotalCount=true' \
  --header "X-Api-Key: ${RENTCAST_API_KEY:?Set RENTCAST_API_KEY first}" \
  --header 'accept: application/json' \
  --dump-header 07020-headers.txt \
  --output 07020-response.json
```

| Parameter | What it did |
| --- | --- |
| `zipCode=07020` | Selected Edgewater, New Jersey. No property type filter was applied. |
| `saleDateRange=447%3A813` | Selected properties last sold 447 through 813 days before the request. The encoded separator `%3A` means `:`. |
| `limit=500` | Requested up to 500 properties. Omitting `offset` started at the first record. |
| `includeTotalCount=true` | Requested the total in the `X-Total-Count` HTTP header. The original pasted response contains only the body. |

The first page returned fewer than 500 records, so no second page was needed. For larger result sets, keep the filters fixed and increase `offset` by 500 per page. See [RentCast pagination](https://developers.rentcast.io/reference/pagination).

## Date window for the 2026 appeal analysis

The intended window was **October 1, 2024 through September 30, 2025**. Using December 22, 2026 as the reference date, the original inclusive range extended one day beyond each end. All 149 returned `lastSaleDate` values fell inside the intended window.

For a new pull, recalculate the [relative day range](https://developers.rentcast.io/reference/search-queries#using-numeric-range-parameters) from the run date. The lower bound is days since September 30, 2025 and the upper bound is days since October 1, 2024. On December 22, 2026 those bounds were `448:812`.

RentCast filters on the latest sale of each property. A property resold after the cutoff may be absent even if it also sold during the target year. Within this sample, the [sale history](https://developers.rentcast.io/reference/property-data-schema) contains 152 entries in the intended window across the 149 records.

## RentCast and SR1A address overlap

For October 1, 2024 through September 30, 2025, **36 addresses appeared in both sources**. That covers 73.5% of the 49 project sales and 24.2% of the 149 RentCast records.

| Address match | Count | Share of combined addresses |
| --- | ---: | ---: |
| RentCast only | 113 | 69.8% |
| SR1A only | 13 | 8.0% |
| Both sources | 36 | 22.2% |
| **Total** | **162** | **100.0%** |

Here, SR1A means the [project’s filtered comparable sales for Edgewater Borough](../data/m0213.json) (municipality 0213), used as a proxy for ZIP 07020. A RentCast-only address can still appear in the original state files.

We standardized street suffixes and kept unit numbers. Of the 36 matches, 33 matched directly and 3 required the condo unit code from the parcel record. The comparison retained all 149 RentCast IDs, including four possible duplicates.

### Overlap and gaps by quarter

**81 of the 113 RentCast-only records (71.7%)** fell in October–December 2024 or July–September 2025. The project had no Edgewater comps with deed dates in those two quarters.

| Measure | Oct–Dec 2024 | Jan–Mar 2025 | Apr–Jun 2025 | Jul–Sep 2025 | Full year |
| --- | ---: | ---: | ---: | ---: | ---: |
| **RentCast total** | **35** | **36** | **31** | **47** | **149** |
| Matches by RentCast sale date | 0 | 16 | 19 | 1 | 36 |
| RentCast only | 35 | 20 | 12 | 46 | 113 |
| Share of all RentCast-only records | 31.0% | 17.7% | 10.6% | 40.7% | 100.0% |
| **Project SR1A total** | **0** | **25** | **24** | **0** | **49** |
| Matches by SR1A deed date | 0 | 20 | 16 | 0 | 36 |
| SR1A only | 0 | 5 | 8 | 0 | 13 |

The two matched rows count the same 36 addresses. We matched addresses across the full year, then grouped them by RentCast’s `lastSaleDate` and by the SR1A deed date separately. Five matches landed in different quarters. For example, one April deed matched a property whose latest RentCast sale was in July.

## RentCast field coverage

Square footage and year built each appear on 145 of 149 records (97.3%). RentCast reports architectural style for 132 (88.6%) and the number of garage spaces for 6 (4.0%).

**Present** counts records that contain the key. **Populated** counts nonempty values, including zero and `false`. **Coverage** divides populated records by 149. **Missing** includes absent keys, nulls and empty values. A blank feature does not establish that the property lacks it.

Each property counts once per field. For `[YYYY]` and `[YYYY-MM-DD]`, any qualifying year or event counts. The last four columns give populated counts for condos (83), single-family homes (SF, 57), multifamily homes (MF, 6) and townhouses (TH, 3).

| Field | Present | Populated | Coverage | Missing | Condo | SF | MF | TH |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `id` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `formattedAddress` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `addressLine1` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `addressLine2` | 149 | 53 | 35.6% | 96 | 40 | 8 | 4 | 1 |
| `city` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `state` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `stateFips` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `zipCode` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `county` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `countyFips` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `latitude` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `longitude` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `propertyType` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `bedrooms` | 109 | 109 | 73.2% | 40 | 60 | 40 | 6 | 3 |
| `bathrooms` | 110 | 110 | 73.8% | 39 | 61 | 40 | 6 | 3 |
| `squareFootage` | 145 | 145 | 97.3% | 4 | 83 | 57 | 3 | 2 |
| `lotSize` | 85 | 85 | 57.0% | 64 | 52 | 28 | 3 | 2 |
| `yearBuilt` | 145 | 145 | 97.3% | 4 | 83 | 57 | 3 | 2 |
| `assessorID` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `legalDescription` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `subdivision` | 109 | 109 | 73.2% | 40 | 66 | 41 | 1 | 1 |
| `zoning` | 5 | 5 | 3.4% | 144 | 4 | 1 | 0 | 0 |
| `lastSaleDate` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `lastSalePrice` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `hoa` | 12 | 12 | 8.1% | 137 | 6 | 5 | 0 | 1 |
| `hoa.fee` | 12 | 12 | 8.1% | 137 | 6 | 5 | 0 | 1 |
| `features` | 142 | 142 | 95.3% | 7 | 82 | 55 | 3 | 2 |
| `features.architectureType` | 132 | 132 | 88.6% | 17 | 82 | 47 | 2 | 1 |
| `features.cooling` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.coolingType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.exteriorType` | 26 | 26 | 17.4% | 123 | 7 | 17 | 1 | 1 |
| `features.fireplace` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.fireplaceType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.floorCount` | 19 | 19 | 12.8% | 130 | 5 | 12 | 1 | 1 |
| `features.foundationType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.garage` | 7 | 7 | 4.7% | 142 | 1 | 5 | 1 | 0 |
| `features.garageSpaces` | 6 | 6 | 4.0% | 143 | 1 | 4 | 1 | 0 |
| `features.garageType` | 7 | 7 | 4.7% | 142 | 1 | 5 | 1 | 0 |
| `features.heating` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.heatingType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.pool` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.poolType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.roofType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.roomCount` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `features.unitCount` | 111 | 111 | 74.5% | 38 | 76 | 31 | 2 | 2 |
| `features.viewType` | 0 | 0 | 0.0% | 149 | 0 | 0 | 0 | 0 |
| `taxAssessments` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `taxAssessments[YYYY]` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `taxAssessments[YYYY].year` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `taxAssessments[YYYY].value` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `taxAssessments[YYYY].land` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `taxAssessments[YYYY].improvements` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `propertyTaxes` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `propertyTaxes[YYYY]` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `propertyTaxes[YYYY].year` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `propertyTaxes[YYYY].total` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `history` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `history[YYYY-MM-DD]` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `history[YYYY-MM-DD].event` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `history[YYYY-MM-DD].date` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `history[YYYY-MM-DD].price` | 149 | 149 | 100.0% | 0 | 83 | 57 | 6 | 3 |
| `owner` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `owner.names` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
| `owner.type` | 133 | 133 | 89.3% | 16 | 78 | 50 | 3 | 2 |
| `owner.mailingAddress` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.id` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.formattedAddress` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.addressLine1` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.addressLine2` | 130 | 42 | 28.2% | 107 | 33 | 7 | 2 | 0 |
| `owner.mailingAddress.city` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.state` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.stateFips` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `owner.mailingAddress.zipCode` | 130 | 130 | 87.2% | 19 | 75 | 50 | 3 | 2 |
| `ownerOccupied` | 144 | 144 | 96.6% | 5 | 82 | 57 | 3 | 2 |
