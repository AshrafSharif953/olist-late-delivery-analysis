# Olist Delivery Intelligence 2.0 | Native Power BI Project

**Built against Microsoft's official PBIP, enhanced PBIR and TMDL schemas, and opened in Power BI Desktop on 17 December 2026: 96,203 delivered, 6,531 late and 6.8% with no filters, and seller SP with customer RJ giving 8,111 delivered and 1,152 late.** This is native project source, not a `.pbix` or `.pbit` export. The [original aggregate edition](../README.md) is preserved separately; the browser dashboard is unchanged.

**[Executive brief PDF](EXECUTIVE_BRIEF.pdf)** (its validation page predates the 17 December 2026 Desktop check) · **[Illustrative layout gallery](mockups/README.md)** · **[Download PBIP source ZIP](Olist_Delivery_Intelligence_v2_PBIP.zip)**

| Technical documentation | What it covers |
|---|---|
| [Data dictionary](DATA_DICTIONARY.md) | Every fact and dimension column, its grain, type and null meaning |
| [Methodology](METHODOLOGY.md) | Scope, calendar-day rules, denominator choices and verification |
| [DAX reference](DAX_REFERENCE.md) | All 19 formulas, exactly as in the TMDL |
| [Limitations](LIMITATIONS.md) | Data, comparability, deployment and license boundaries |
| [Quality log](quality_report.json) | Missing values, outliers, invalid checks and 13 filter scenarios |

![Executive Overview illustrative mockup, not a Power BI screenshot](mockups/01-executive-overview.png)

## Open it on Windows

1. Download the [complete project ZIP](Olist_Delivery_Intelligence_v2_PBIP.zip). Use **Extract All**. Keep the `.pbip`, `.Report` and `.SemanticModel` siblings intact. Stay on a short local Windows path and use current [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop), not the Report Server edition.
2. The public ZIP contains no order-level CSV. Use the separate data file supplied privately, if available, or generate `olist_powerbi_orders.csv` locally with the commands below. Do not commit this CSV to a public repository.
3. Open `Olist_Delivery_Intelligence_v2.pbip`. If the starter CSV is not at `C:\OlistPBIP\olist_powerbi_orders.csv`, use **Transform data → Manage Parameters**, set `pOrdersCsvPath` to the full path of your CSV, and close/apply. If a refresh prompt appears first, set the path before retrying. Choose the local file path only; this report does not require a service account or web data credentials.
4. Refresh. Default results should be **96,203 delivered**, **6,531 late**, **6.8%**. With seller SP and customer RJ for all months, expect **8,111 delivered**, **1,152 late**, **14.2%**. Jan–Aug comparison uses matching calendar coverage: 769/21,997 (3.5%) in 2017 vs 4,078/52,777 (7.7%) in 2018, +4.2 percentage points. Those three matched-period cards intentionally ignore the date slicer.
5. On **Route Performance**, right-click an SP → RJ route row or bar and select **Drill through → Order Detail**. Confirm the context and try Back. The table shows calendar dates, timing status and selected review score for synthetic order keys. Drillthrough and rendering are designed into the files; the 17 December 2026 Desktop check covered the totals, not this interaction.
6. **Save As** `.pbix` for a single report file. [File → Export → Power BI template](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-templates) makes a genuine `.pbit`; it will still require access to an order CSV when refreshed.

### Generate the order CSV instead

From a clone of the repository with Python 3.10, place the five original pinned Olist CSVs in `raw/` as in the [repository instructions](../../README.md#reproduce). Run:

```sh
python -m pip install -r requirements.txt
python -m src.build_powerbi_data --data raw --out raw/olist_powerbi_orders.csv
```

The generator checks the manifest and order-grain totals. It emits synthetic keys and does not copy original order, customer or seller IDs, free-text reviews, names, street addresses or city-level detail. It writes local rows with dates, route, delivered status, calendar-day metrics and the selected star rating. No order rows are embedded in the public TMDL or in the public source ZIP.

### Why orders were late

A late order is split by the stage that missed its own deadline. **22.3%** of late orders involve a carrier handoff after the earliest item shipping deadline and **87.4%** involve transit beyond the window that deadline left; the two labels overlap. On Sao Paulo to Rio de Janeiro the seller share is 15.4%. The rule is in [methodology](METHODOLOGY.md#cause-attribution) and the outputs are `delay_causes.csv` and `handoff_lateness.csv`.

`cost_sensitivity.csv` applies declared low, mid and high assumptions to the observed late counts: a mid case of R$ 33,827 across all 6,531 late orders. This is a framing tool rather than an estimate: every input is an illustrative assumption, not an Olist figure, and the model reports exposure only, never savings or ROI. The reason for each value and the real data that would replace it are in the [cost scenario appendix](../../COST_SCENARIOS.md). See [limitations](LIMITATIONS.md).

### Promise or slow transit?

`src/transit_drivers.py` adds distance (zip-prefix haversine), parcel weight and volume, seller volume and the promised-versus-actual window. The promise is generous and stretches with distance, and only 0.8% of late orders are explained by a promise tighter than typical transit; 97.0% were slower than typical for their distance, with a median of 7 days past the promise. Black Friday week runs 16.6% late against 6.3% with the promise unchanged. Outputs: `transit_bands.csv`, `transit_causes.csv`, `promise_effect.csv`, `weight_effect.csv`, `seller_size_effect.csv`, `seasonality.csv`, `route_promise.csv`. These drivers are analysed in Python and the dashboard, not in this PBIP model.

### Windows acceptance checklist

1. Refresh from the local CSV. Check default totals: 96,203 delivered, 6,531 late and 6.8%.
2. In Executive Overview, choose seller **SP** and customer **RJ**: 8,111 delivered, 1,152 late, 14.2%. Add **2018-03**: 588 delivered, 248 late, 42.2%. Clear the route; March alone is 7,003 delivered, 1,328 late, 19.0%. The fixed Jan–Aug cards should not change with the date selection alone.
3. On Delay Causes with no filters, check 1.5% seller-attributable late rate, 5.9% transit-attributable late rate, 5.7% handed off after the deadline and 22.3% seller share of late orders. For SP → RJ the seller share should fall to 15.4%.
4. Under March route validation, reset the filters before changing page. On Route Performance, right-click the SP → RJ data row and verify **Drill through → Order Detail**. Confirm the route context is retained and the Back button returns. On Order Detail (or via the Filters pane if adding `Delivery Status[Status]`), compare on-time and late status results as appropriate.
5. Confirm a valid empty intersection displays zero counts and a blank late rate. With Jan 2017, seller RR and customer SP, the overlay expects no rows. Validate page layouts, the 250-order rule, period comparisons and browser-independent screenshots before presentation.

To replay the underlying counts offline, run `python -m src.powerbi_quality --fact raw/olist_powerbi_orders.csv`. It verifies all 3,847 grouped cells, 429 route cause cells and 13 scenarios against the published outputs. This does not run the Power BI engine or test visual interactions.

## What's in the report

| Page | What it answers |
|---|---|
| Executive Overview | What are delivered volume, late count and late rate? How do matched Jan–Aug periods compare? |
| Geographic Analysis | Which seller or customer states show high observed late rates? Bars require at least 250 delivered orders in the selection. |
| Time Analysis | How did monthly reliability move, and how did it compare to the previous purchase month? |
| Route Performance | Which assigned routes rank by late count, rate and contribution? Right-click a route for order drillthrough. |
| Insights & Recommendations | Which audit and feedback actions do the numbers support, and what do the historical data not establish? |
| Order Detail (hidden navigation target) | Which individual synthetic order records are in the selected route and filter context? |

The star schema has **Fact Orders** at one row per eligible delivered order; active many-to-one relationships to **Purchase Date**, **Route** and **Delivery Status**; and a disconnected **Review Sensitivity** table for the fixed 66-cell diagnostic. Fact dates use purchase date for the active calendar, not delivery date. Unassigned origins stay in full-cohort KPIs and are excluded from assigned route measures. The report has 19 DAX measures. The v1 aggregate model is preserved separately rather than duplicating it inside v2.

**Checked:** Microsoft's Power BI report-authoring CLI validates the packaged PBIP/PBIR with 0 errors/0 warnings; Microsoft Analysis Services TOM round-trips the TMDL; all five M partitions and the file parameter parse with Microsoft's Power Query parser. The extracted fact file reconciles to 96,203 rows and the published results. **Checked in Power BI Desktop, 17 December 2026:** the project opened and the figures matched this page, 96,203 delivered, 6,531 late and 6.8% with no filters, and 8,111 delivered with 1,152 late for seller SP and customer RJ. Nothing beyond those figures is claimed about that session. The [acceptance checklist](#windows-acceptance-checklist) below is an optional reader aid for re-running the checks. Newer Power BI versions may upgrade the theme or PBIR schema on save, and card or chart formatting may need small adjustments.

Source: [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0. See [data license and credit](../../LICENSE.md). January 2017 through August 2018 historical delivered orders; independent portfolio work, not present-day Olist performance. [Microsoft PBIP reference](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) · [Drillthrough reference](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-drillthrough).
