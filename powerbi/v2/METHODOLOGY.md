# Methodology | From source rows to decisions

## Cohort

Use the original five fingerprinted Olist tables: orders, customers, items, sellers and reviews. Study orders purchased **2017-01-01 through 2018-08-31**, the complete contiguous purchase-month range. Keep only orders recorded as delivered with actual and estimated delivery dates and valid chronology at the metric grain. From 99,441 source orders: remove 349 out of window, 2,881 not marked delivered within the window, 8 missing dates, and zero reversed at the metric grain. Final cohort: 96,203. This measures purchase cohorts, not delivery-month totals or undelivered outcomes.

Resolve item-to-seller states before joining to the order grain. When all seller items point to one state, assign that origin. Multiple origin states remain in overall/destination metrics but are not given an assigned route. Use the latest review answer per order; never treat missing review as a low rating. The local PBIP grain file replaces original IDs with synthetic keys and contains no names or free-text reviews.

## KPI rules

- **Estimated calendar day is inclusive.** `Days vs Estimate = recorded delivery date − recorded estimated date`. Positive means late. An order delivered any time on its due calendar date is on time. Using raw timestamps instead would wrongly flag 1,291 on-day deliveries after midnight in the pinned cohort.
- **Late rate** divides eligible late deliveries by eligible delivered orders in the selected context; never take the mean of route percentages. Zero deliveries yields a blank rate, not 0.0%. `Delivery Days` is actual calendar date minus purchase date, not carrier transit hours.
- **Assigned-route rate** excludes no-single-origin orders from numerator and denominator. Express each assigned route's late contribution as a share of assigned late deliveries within the chosen period and route slicers. Separate route count and rate; the historic 6.82% assigned-rate comparison is for triage, not a target or preventable count.
- **Geographic comparison** ranks state rates only if at least 250 orders remain in the current selection; show the denominator when interpreting a rank. A seller state is a location proxy, not a confirmed dispatch hub.
- **Time alignment** uses purchase date. The matched period cards hold Jan–Aug 2017 and Jan–Aug 2018 fixed, so the date slicer intentionally does not change those cards; route filters still matter. A monthly comparison uses the prior calendar month only when the current context is a single month with a comparator.
- **Review timing** compares late versus on-time 1–2 star shares on overlapping exact delivery-day × purchase-quarter cells. Both fixed-mix estimates use the same 66 post-delivery-support cells and weights. Filtering only answers at or after recorded delivery selects a different sample. This panel is fixed and does not respond to route, date or status filters.

## Cause attribution

Late orders are split by the stage that missed its own deadline, using `order_delivered_carrier_date` from the orders table and `shipping_limit_date` from the order items table.

1. **Order-level deadline.** Take the earliest item shipping deadline in the order. 333 of 96,203 orders have items with different deadlines; using the latest deadline instead leaves the seller-attributable count unchanged at 1,457 in this snapshot.
2. **Calendar-day comparison.** A handoff is late when the carrier date's calendar day is after the deadline's calendar day. The report uses calendar days throughout so the rule matches the delivery metric.
3. **Labels.** `On time` = delivered on or before the estimated day. `Transit only` = late with a compliant handoff. `Seller handoff only` = late, handoff after the deadline, and the recorded transit still fit the window the deadline left (`estimated − deadline`). `Both` = late, handoff after the deadline, and transit also exceeded that window. `Unknown` = no carrier date.
4. **Overlap.** The seller and transit labels overlap in the `Both` case, so 22.3% seller-attributable and 87.4% transit-attributable do not add to 100%.
5. **What the labels mean.** This is a counterfactual reading of recorded timestamps, not a causal model. A missed handoff that the estimate's slack absorbed is not counted as late. Carrier time, warehouse time and seller packing time are not separable in this source.

## Cost sensitivity

This is an appendix calculation, kept out of the findings because it is a framing tool rather than a result. It exists to show which inputs a company would need before anyone can say what late orders cost, and it is only useful once those inputs are replaced with the operator's own numbers.

`cost_sensitivity.csv` applies six declared inputs to four observed late populations under low, mid and high cases. Every input is an **illustrative assumption**, never an Olist figure: contact cost per late order (R$0.75 / 1.50 / 3.00), share contacted (50% / 75% / 100%), make-good share (1% / 3% / 6%), make-good cost (R$25 / 35 / 45), incremental churn (2% / 5% / 9%) and lost contribution per churned customer (R$40 / 60 / 80). The model reports cost exposure only. It does not estimate savings, avoided cost, return on investment or the effect of any intervention, and the mid case is not a forecast.

The reason for each value, the real data that would replace it, and which of the three terms dominates the total are in [the cost scenario appendix](../../COST_SCENARIOS.md).

## Transit drivers

`src/transit_drivers.py` uses two more pinned inputs, `olist_geolocation_dataset.csv` and `olist_products_dataset.csv`, both fingerprinted in `data_manifest.json`.

1. **Distance.** Mean latitude and longitude per zip prefix from the geolocation table, then a haversine distance between the customer and the single seller on the order. 94,461 orders (98.2% of the cohort) have one seller and a resolvable distance; orders with several sellers are excluded from distance work only.
2. **Weight and volume.** Summed product weight and summed length × height × width per order from the products table.
3. **Seller volume.** Orders per seller in the cohort, joined to the order.
4. **Promise versus transit.** `promised_days = estimated − purchase` and `actual_days = delivered − purchase`, both calendar days. Each order is compared with the median `actual_days` of its distance band. A late order is "promise too tight" when its promise was shorter than that typical delivery and it still arrived at typical speed; "slow transit" when it arrived slower than typical; "both" when both hold.
5. **Controlled comparisons.** Late rate by promised window, parcel weight and seller volume is reweighted to the overall distance-band mix, so a difference is not just a difference in geography. Black Friday week is 20 November to 3 December 2017.

Result: the promise is generous (median 15 to 33 days by band against a median delivery of 5 to 18) and only 0.8% of late orders are explained by a promise tighter than typical transit. 97.0% of late orders were slower than typical for their distance, with a median of 7 days past the promise. Late rate rises with distance and weight and barely moves with seller volume; Black Friday and March 2018 move the rate sharply while the promise stays put.

## Quality checks and scope

Run `python -m src.powerbi_quality --fact raw/olist_powerbi_orders.csv`. The validator checks required cells, duplicate/synthetic order keys, date parsing and order, expected state keys, score bounds, flags and day-count formulas. It writes aggregate QC only. On the pinned extract, zero critical exceptions remained. Review score is blank in 643 orders; 507 origins are unassigned. Delivery duration beyond 90 days is flagged, not deleted: 77 records; maximum 210 days. More than 30 days after estimate: 344 records. Thresholds are review flags, not assumptions that long deliveries are impossible. See [quality results](quality_report.json).

Independently regroup the local order rows in SQLite and match all 3,847 published month × seller × customer cells. The same replay checks ten filter scenarios, including all orders, date, route, date + route, matched periods, status, unassigned and empty intersection. This is an offline verification of source counts/rates and expected filter outcomes, not a DAX or Power BI Desktop run. The [Windows test checklist](README.md#windows-acceptance-checklist) covers actual refresh and drillthrough.
