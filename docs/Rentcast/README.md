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
