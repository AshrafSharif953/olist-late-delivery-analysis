# Data dictionary | Power BI 2.0

The public project stores model definitions and grouped reference data. `Fact Orders` imports a separately prepared, local nine-column CSV. Model names below match the PBIP. DAX measures are listed in [DAX_REFERENCE.md](DAX_REFERENCE.md).

## Fact Orders | one eligible delivered order

| Column | Data type | Meaning and missing-value handling |
|---|---|---|
| `Order Key` | Text | Synthetic `OL` + six digits assigned after sorting raw order keys in the pinned processing run. Unique within this snapshot; not an Olist ID or a cross-release join key. Required. |
| `Purchase Date` | Date | Calendar day of the purchase timestamp; active foreign key to `Purchase Date[Date]`. The analysis window ends August 31, 2018. Required. |
| `Estimated Date` | Date | Calendar day of the recorded estimated delivery timestamp. Inclusive deadline proxy, not necessarily the original customer-facing promise. Required. |
| `Delivery Date` | Date | Calendar day of recorded customer delivery. May be after the last purchase cohort date. It is not the active report calendar. Required. |
| `Route Key` | Text | Hidden foreign key: seller origin state, `|`, then customer state, e.g. `SP|RJ`. Uses `Unassigned` as origin if no unique seller state. Required. |
| `Delivery Status` | Text | Hidden foreign key to status dimension. `Late` when delivery date is after estimated date; otherwise `On time`. These are derived timing categories, not raw Olist lifecycle statuses. Required. |
| `Delivery Days` | Whole number | Delivery calendar date minus purchase calendar date. Zero is possible; negative values are invalid. Not hours in transit. Required. |
| `Days vs Estimate` | Whole number | Delivery calendar date minus estimated date. Negative = early; zero = due date; positive = late. Required. |
| `Review Score` | Whole number, nullable | Latest selected answer's 1–5 score. Blank means no selected review. No review text is included; blank is not a zero. |

## Purchase Date | one calendar day

| Column | Data type | Meaning |
|---|---|---|
| `Date` | Date | Primary key. Continuous daily calendar, 2017-01-01 to 2018-08-31. |
| `Year` | Whole number | Calendar year of purchase, 2017 or 2018. |
| `Month Number` | Whole number | Hidden, 1–12; used for matched Jan–Aug period calculations. |
| `Month Start` | Date | First calendar day of the purchase month. Formats as `MMM yyyy`. |
| `Year Month` | Text | `YYYY-MM`, sorted by `Month Start`; used in slicers and grouped charts. |

## Route | one seller-to-customer state combination

| Column | Data type | Meaning |
|---|---|---|
| `Route Key` | Text | Hidden primary key; `Seller State|Customer State`. |
| `Route` | Text | Human-readable `Seller State → Customer State`; drillthrough field. |
| `Seller State` | Text | State of the seller or the shared state of multiple sellers. `Unassigned` for no single origin. It is not a verified warehouse or a carrier. |
| `Customer State` | Text | Customer state code from Olist's customer records. |
| `Assigned` | Boolean | Hidden flag; true for a route with a single seller state, false for `Unassigned`. |

## Delivery Status | one derived status category

| Column | Data type | Meaning |
|---|---|---|
| `Status` | Text | Primary key; `Late` or `On time` among records in the delivered cohort. Does not mean a cancelled or undelivered order was on time. |

## Review Sensitivity | two disconnected fixed comparisons

| Column | Data type | Meaning |
|---|---|---|
| `Timing` | Text | All answer timings, or answers recorded at or after delivery. Fixed historical scope. |
| `Gap pp` | Decimal | Hidden, standardized late minus on-time 1–2 star share, in percentage points. Not a percentage or an effect estimate. |
| `Review Count` | Whole number | Hidden, n retained in that fixed-mix sample. Counts answers after deduplication to one per reviewed order. |
| `Cells` | Whole number | Hidden number of overlapping delivery-day × purchase-quarter strata retained; 66 for these two rows. |
| `Display Order` | Whole number | Hidden sort key (1 or 2) for `Timing`. |

`pOrdersCsvPath` is the Power Query text parameter for the local fact CSV, not a model column. Dimensions filter `Fact Orders` one-way via their primary keys. There is no relationship from `Review Sensitivity`. See [cohort and calculations](METHODOLOGY.md).
