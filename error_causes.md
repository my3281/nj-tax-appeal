# Why some estimates have large errors

How we test: we take a home that actually sold, hide its sale price, estimate it from the other sales in the same town and property type, and compare the estimate with the real price. Each sold home is one test. A town and property type has a "large error" when its median error is above 20%.

| Cause | What it means | Example |
|---|---|---|
| **1. Property condition** | Two homes have similar size and age, but one needs repairs and the other is renovated, so their prices are far apart. We have no condition data. | Camden City, `1338 DECATUR ST`: sold for $75,000 in May 2025 and again for $155,000 in September 2025 |
| **2. Shore location** | Prices vary widely with distance to the water and with views. The app does not account for this yet. | Harvey Cedars, `7 W 77TH ST`: sold for $4.72M, app estimate $2.63M |
| **3. Too few comps** | In at least half of the town's tests, only 1 or 2 comparable sales (comps) were found, so one poor match can throw off the estimate. | Hammonton, `407 N EGG HARBOR RD`: sold for $150,000, app estimate about $230,000, based on 1 comp |
| **4. Missing data** | Living area or unit count is blank for much of the town in the state data, so we cannot find comps or cannot tell how many units a home has. | Paterson: 99% of usable sales have no living area |

Causes 1 to 3 are assigned by rule: shore towns go to cause 2, towns with too few comps go to cause 3, and the rest go to cause 1. Condition is therefore inferred by elimination, not measured directly.
