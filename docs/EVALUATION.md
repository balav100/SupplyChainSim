# Evaluation

The default item was `85123A`. Validation included 28 later days. Histogram boosting MAE was 121.0 units per day. The weekly seasonal-naive comparator measured 161.6 units per day.

| Policy | Mean fill | Mean shortage | 90th percentile shortage | Mean spend |
| --- | ---: | ---: | ---: | ---: |
| Primary only | 38.3% | 4,191.57 | 4,918 | 2,444.42 |
| Lowest unit cost | 50.0% | 3,402.83 | 4,172 | 4,599.42 |
| Fastest recovery | 48.0% | 3,541.47 | 4,289 | 4,599.35 |
| Diversified reserve | 50.0% | 3,406.53 | 4,173 | 4,599.61 |

Every trial used a synthetic supplier network and spend cap of 4,600 cost units. Demand scenarios were derived from the measured sales history and resampled errors. The numerical intervals describe these assumed scenarios and do not estimate realized procurement outcomes.

The automated suite checks inventory conservation, lane capacity, outage behavior, spend feasibility, absence of order lookahead, API input validation and real sample execution. Browser checks cover the sample and imported scenario, policy detail, export and responsive layout. Public performance is pending hosting.
