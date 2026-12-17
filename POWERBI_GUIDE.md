# Rebuild the dashboard in Power BI Desktop (Windows)

**Option A: Open the new order-level native project.** Start with [Olist Delivery Intelligence 2.0](powerbi/v2/README.md). It has five visible pages, a route-to-order detail target, and a star schema that imports a separately prepared 96,203-row order-grain CSV. It is built against Microsoft's official PBIP/PBIR and TMDL schemas, and it was opened in Power BI Desktop on 17 December 2026 with the figures matching: 96,203 delivered, 6,531 late and 6.8% with no filters; seller SP with customer RJ gives 8,111 delivered and 1,152 late. The public archive does not contain order rows; the v2 guide shows how to produce the CSV and set the local path.

**Option B: Use the first aggregate PBIP.** The [original aggregate project](powerbi/README.md) stays available with its embedded aggregate snapshot and one page. It is not the order-level dashboard.

**Option C: Rebuild manually from CSV.** The steps below give the aggregate dashboard model and are a fallback/reference for Windows Power BI Desktop. The [browser dashboard](https://ashrafsharif953.github.io/olist-late-delivery-analysis/) is available separately.

## Model and source

Download [`docs/monthly_routes.csv`](docs/monthly_routes.csv) and optionally [`output/sensitivity.csv`](output/sensitivity.csv). Use **Get Data → Text/CSV** in Power BI Desktop. Name the primary table `Monthly Routes`.

Each row is a purchase month, seller state, customer state group. `orders` and `late_orders` are additive counts, not IDs. `Unassigned` means no single seller origin state for these orders. In Power Query, keep the two states and `month` as Text and the counts as Whole Number. Add `Month Start` with the custom M expression `Date.FromText([month] & "-01", [Format="yyyy-MM-dd", Culture="en-US"])`, type Date. Check that locale parsing produces January 1, 2017 through August 1, 2018.

**Star model:** Reference the fact query three times in Power Query. Keep only `Month Start` as `Purchase Month`, `seller_state` as `Seller State`, and `customer_state` as `Customer State`, then remove duplicates in each dimension. Keep the column names. In Model view, create one-to-many active relationships from each dimension's unique key to its matching fact column. Use single-direction filtering from dimension to fact. Use the dimension fields in slicers. The two state dimensions represent different roles; do not link them to each other. Keep optional `Review Sensitivity` disconnected because it describes the whole cohort and cannot be filtered by routes.

## Measures

Create these one at a time under **Modeling → New measure**. Name and display formats are intentional.

```dax
Delivered Orders = COALESCE(SUM('Monthly Routes'[orders]), 0)

Late Orders = COALESCE(SUM('Monthly Routes'[late_orders]), 0)

Late Rate = DIVIDE([Late Orders], [Delivered Orders])

Assigned Delivered Orders =
CALCULATE([Delivered Orders], KEEPFILTERS('Seller State'[seller_state] <> "Unassigned"))

Assigned Late Orders =
CALCULATE([Late Orders], KEEPFILTERS('Seller State'[seller_state] <> "Unassigned"))

Assigned Late Rate = DIVIDE([Assigned Late Orders], [Assigned Delivered Orders])

Late Share of Selected Assigned Routes =
VAR SelectedRun =
    CALCULATE(
        [Assigned Late Orders],
        ALLSELECTED('Seller State'[seller_state]),
        ALLSELECTED('Customer State'[customer_state])
    )
RETURN DIVIDE([Assigned Late Orders], SelectedRun)
```

Format rates/shares as Percentage with one decimal. Do not average the route rates. The dynamic share is evaluated in the filter context of the table and its slicers. For a whole-cohort benchmark use `REMOVEFILTERS('Seller State')` and `REMOVEFILTERS('Customer State')` instead of `ALLSELECTED` in the denominator, with the purchase period still applied.

## Build the report

1. Add three cards: **Delivered Orders**, **Late Orders**, **Late Rate**. Add slicers for purchase month and the two states. Use the `Month Start` field directly, not the automatic date hierarchy.
2. Create a line chart by `Month Start` with **Late Rate** as the value and order counts in the tooltip. Do not plot a zero rate for a zero-order cell.
3. Add a route matrix: seller state, then customer state, with delivered, late, rate and assigned-late share. Exclude `Unassigned` on that visual only. Sort by late count, and put any minimum-volume threshold in the visual title or subtitle.
4. Optional review panel: load `output/sensitivity.csv` as a disconnected `Review Sensitivity` table. Select the rows `All review timings on post-delivery support` and `Only reviews answered after delivery`; show `gap_pp`, `retained` and `cells`. Format `gap_pp` as a number labeled percentage points, not Percentage. Leave the visual unaffected by route slicers.
5. Validate before saving: no filters = 96,203 delivered and 6,531 late (6.8%). With `Unassigned` removed = 95,696 delivered and 6,528 late. Seller SP, customer RJ, full date range = 8,111 delivered and 1,152 late (14.2%). The disconnected review values stay 22.9 pp and 2.8 pp.
6. Save on your Windows laptop as `Olist_Delivery_Reliability.pbix`. A Power BI Service account is not required to create and save the local file. Do not use public embed for other data without permission.

Official references: [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop) · [connect to data](https://learn.microsoft.com/en-us/power-bi/connect-data/desktop-connect-to-data) · [DAX basics](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-quickstart-learn-dax-basics). More accuracy notes are in the [full report](Olist_Case_Study.pdf).
