# Why some estimates have large errors

How we test: we take a home that actually sold, hide its sale price, estimate it from the other sales in the same town and property type, and compare the estimate with the real price. Each sold home is one test. A town and property type has a "large error" when its median error is above 20%.

| Cause | What it means | Example |
|---|---|---|
| **1. Property condition** | Two homes have similar size and age, but one needs repairs and the other is renovated, so their prices are far apart. We have no condition data. | Camden City, `1338 DECATUR ST`: sold for $75,000 in May 2025 and again for $155,000 in September 2025 |
| **2. Shore location** | Prices vary widely with distance to the water and with views. The app does not account for this yet. | Harvey Cedars, `7 W 77TH ST`: sold for $4.72M, app estimate $2.63M |
| **3. Too few comps** | In at least half of the town's tests, only 1 or 2 comparable sales (comps) were found, so one poor match can throw off the estimate. | Hammonton, `407 N EGG HARBOR RD`: sold for $150,000, app estimate about $230,000, based on 1 comp |
| **4. Missing data** | Living area or unit count is blank for much of the town in the state data, so we cannot find comps or cannot tell how many units a home has. | Paterson: 99% of usable sales have no living area |

Causes 1 to 3 are assigned by rule: shore towns go to cause 2, towns with too few comps go to cause 3, and the rest go to cause 1. Condition is therefore inferred by elimination, not measured directly.

## Towns affected

72 towns, each listed under one main cause. The county is in parentheses. Status is as of December 31, 2026.

**Note:** For causes 1 to 3, usually only one property type in a town has the problem, not the whole town. For example, in Woodbridge only two-family homes have a large error. Cause 4 affects the whole town.

| Cause | Offline | Still online |
|---|---|---|
| **1. Property condition** (18 towns) | Bridgeton City (Cumberland), Camden City (Camden), East Orange City\* (Essex), Gloucester City (Camden), Hillside Twp (Union), Irvington Twp (Essex), Millville City (Cumberland), Mt Holly Twp (Burlington), Pennsauken Twp (Camden), Salem City (Salem), Trenton City (Mercer) | Bordentown City (Burlington), City of Orange Twp (Essex), Fairfield Twp (Cumberland), Franklin Boro (Sussex), Hamilton Twp (Mercer), Laurel Springs Boro (Camden), Maplewood Twp (Essex) |
| **2. Shore location** (17 towns) | Atlantic City (Atlantic), Harvey Cedars Boro (Ocean), Manasquan Boro (Monmouth), Pt Pleasant Beach Boro (Ocean), Ship Bottom Boro (Ocean), Ventnor City (Atlantic) | Belmar Boro (Monmouth), Cape May City (Cape May), Cape May Point Boro (Cape May), Highlands Boro (Monmouth), Island Heights Boro (Ocean), Little Egg Harbor Twp (Ocean), Long Beach Twp (Ocean), Sea Isle City (Cape May), Spring Lake Heights Boro (Monmouth), Stone Harbor Boro (Cape May), Wildwood City (Cape May) |
| **3. Too few comps** (28 towns) | Clementon Boro (Camden), Commercial Twp (Cumberland), Dennis Twp (Cape May), Eagleswood Twp (Ocean), Fort Lee Boro (Bergen), Lawnside Boro (Camden), Merchantville Boro (Camden), Penns Grove Boro (Salem) | Audubon Boro (Camden), Bethlehem Twp (Hunterdon), Beverly City (Burlington), Caldwell Boro (Essex), Elmwood Park Boro (Bergen), Elsinboro Twp (Salem), Florence Twp (Burlington), Hammonton Town (Atlantic), Millburn Twp (Essex), Moorestown Twp (Burlington), New Brunswick City (Middlesex), Palisades Park Boro (Bergen), Rahway City (Union), Roselle Boro (Union), Roselle Park Boro (Union), Sandyston Twp (Sussex), Shrewsbury Boro (Monmouth), South Orange Village Twp (Essex), Woodbridge Twp (Middlesex), Woodlynne Boro (Camden) |
| **4. Missing data** (9 towns) | Delran Twp (Burlington), Paterson City (Passaic), Plainfield City (Union), South Plainfield Boro (Middlesex), Upper Twp (Cape May) | Downe Twp (Cumberland), Lower Alloways Creek Twp (Salem), Park Ridge Boro (Bergen), Upper Saddle River Boro (Bergen) |

\* East Orange: single-family and two-family homes are offline; three-family homes are still online.

Causes 1 to 3 list only towns with at least 5 tests for that property type. With fewer tests, the error figure is too unreliable to assign a cause.
