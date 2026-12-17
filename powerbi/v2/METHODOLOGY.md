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

## Quality checks and scope

Run `python -m src.powerbi_quality --fact raw/olist_powerbi_orders.csv`. The validator checks required cells, duplicate/synthetic order keys, date parsing and order, expected state keys, score bounds, flags and day-count formulas. It writes aggregate QC only. On the pinned extract, zero critical exceptions remained. Review score is blank in 643 orders; 507 origins are unassigned. Delivery duration beyond 90 days is flagged, not deleted: 77 records; maximum 210 days. More than 30 days after estimate: 344 records. Thresholds are review flags, not assumptions that long deliveries are impossible. See [quality results](quality_report.json).

Independently regroup the local order rows in SQLite and match all 3,847 published month × seller × customer cells. The same replay checks ten filter scenarios, including all orders, date, route, date + route, matched periods, status, unassigned and empty intersection. This is an offline verification of source counts/rates and expected filter outcomes, not a DAX or Power BI Desktop run. The [Windows test checklist](README.md#windows-acceptance-checklist) covers actual refresh and drillthrough.
