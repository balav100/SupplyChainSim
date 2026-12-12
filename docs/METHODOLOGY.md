# Methodology

Forecast daily demand using a histogram gradient boosting regressor with preceding day, week, fortnight and four-week lags, trailing means and a cyclic weekday pair. Validate on the last 28 dates with a fixed earlier fit and observed earlier lags. Refit the simulation forecast on all available history and roll it forward recursively. Resample winsorized validation residuals with a fixed seed, sharing the resulting 60 demand paths among policies.

Each day receives scheduled orders, serves demand with available stock, then places orders toward a four-day forecast stock target. Only orders that can arrive within the horizon are scheduled. The outage prevents new orders in the primary lane's risk group. Supplied spend is tracked in integer cents and availability as integer units. The same inventory and lane validation applies to every policy and trial. Recommend the policy with minimum mean shortage, breaking ties by mean spend.

The supplier topology is a shared-risk graph with one inventory destination. Real effects of correlated supplier outages, commercial lead times and replacement procurement would need additional data.
