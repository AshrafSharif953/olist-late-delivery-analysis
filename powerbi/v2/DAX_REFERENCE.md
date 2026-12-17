# DAX reference | Power BI 2.0

All formulas below are copied verbatim from the versioned v2 TMDL model, in model order. The output calculations and filter expectations were replayed in SQLite; DAX execution itself still needs the Windows Desktop check. Percent rates are formatted as percentages, and deltas with `pp` are percentage points.

## Fact Orders

### Delivered Orders

Delivered cohort only, one row per order.

```dax
Delivered Orders = COALESCE(COUNTROWS('Fact Orders'), 0)
```

Format: `#,0`.

### Late Orders

Records after the estimated calendar date.

```dax
Late Orders = CALCULATE([Delivered Orders], KEEPFILTERS('Delivery Status'[Status] = "Late"))
```

Format: `#,0`.

### Late Rate

Weighted late rate from counts, not the average of route percentages.

```dax
Late Rate = DIVIDE([Late Orders], [Delivered Orders])
```

Format: `0.0%`.

### Assigned Delivered Orders

Only orders with one assignable seller state.

```dax
Assigned Delivered Orders = CALCULATE([Delivered Orders], KEEPFILTERS('Route'[Assigned] = TRUE()))
```

Format: `#,0`.

### Assigned Late Orders

Only late orders with one assignable seller state.

```dax
Assigned Late Orders = CALCULATE([Late Orders], KEEPFILTERS('Route'[Assigned] = TRUE()))
```

Format: `#,0`.

### Assigned Late Rate

Late rate for assigned routes.

```dax
Assigned Late Rate = DIVIDE([Assigned Late Orders], [Assigned Delivered Orders])
```

Format: `0.0%`.

### Late Share of Selected Assigned Routes

Route share among selected assigned late orders; excludes unassigned routes.

```dax
Late Share of Selected Assigned Routes = DIVIDE([Assigned Late Orders], CALCULATE([Assigned Late Orders], ALLSELECTED('Route'[Route])))
```

Format: `0.0%`.

### Route Delivered Orders

Order count for assigned and nonempty routes, otherwise blank.

```dax
Route Delivered Orders = IF([Assigned Delivered Orders] > 0, [Assigned Delivered Orders])
```

Format: `#,0`.

### Route Late Orders

Late count for assigned and nonempty routes, otherwise blank.

```dax
Route Late Orders = IF([Assigned Delivered Orders] > 0, [Assigned Late Orders])
```

Format: `#,0`.

### Route Late Share

Share of late orders for assigned and nonempty routes, otherwise blank.

```dax
Route Late Share = IF([Assigned Delivered Orders] > 0, [Late Share of Selected Assigned Routes])
```

Format: `0.0%`.

### State Late Rate (250+)

Minimum 250 delivered orders in the current selection for the state-rate ranking.

```dax
State Late Rate (250+) = IF([Delivered Orders] >= 250, [Late Rate])
```

Format: `0.0%`.

### Jan-Aug 2017 Late Rate

Fixed Jan-Aug 2017 purchase period; ignores date slicer by design, respects other filters.

```dax
Jan-Aug 2017 Late Rate = CALCULATE([Late Rate], FILTER(ALL('Purchase Date'), 'Purchase Date'[Year] = 2017 && 'Purchase Date'[Month Number] <= 8))
```

Format: `0.0%`.

### Jan-Aug 2018 Late Rate

Fixed Jan-Aug 2018 purchase period; ignores date slicer by design, respects other filters.

```dax
Jan-Aug 2018 Late Rate = CALCULATE([Late Rate], FILTER(ALL('Purchase Date'), 'Purchase Date'[Year] = 2018 && 'Purchase Date'[Month Number] <= 8))
```

Format: `0.0%`.

### Matched Period Change (pp)

2018 minus 2017 in percentage points, Jan through August only.

```dax
Matched Period Change (pp) = VAR A = [Jan-Aug 2017 Late Rate] VAR B = [Jan-Aug 2018 Late Rate] RETURN IF(NOT ISBLANK(A) && NOT ISBLANK(B), 100 * (B - A))
```

Format: `0.0 "pp"`.

### Previous Month Late Rate

Prior calendar month; blank when more than one month is selected or prior data is unavailable.

```dax
Previous Month Late Rate = VAR CurrentStart = MAX('Purchase Date'[Month Start]) VAR PriorStart = EOMONTH(CurrentStart, -2) + 1 VAR PriorEnd = EOMONTH(CurrentStart, -1) RETURN IF(HASONEVALUE('Purchase Date'[Year Month]), CALCULATE([Late Rate], FILTER(ALL('Purchase Date'), 'Purchase Date'[Date] >= PriorStart && 'Purchase Date'[Date] <= PriorEnd)))
```

Format: `0.0%`.

### Monthly Change (pp)

Change in late rate vs. prior purchase month, percentage points.

```dax
Monthly Change (pp) = VAR Prior = [Previous Month Late Rate] RETURN IF(NOT ISBLANK(Prior) && NOT ISBLANK([Late Rate]), 100 * ([Late Rate] - Prior))
```

Format: `0.0 "pp"`.

### Handoff Late Orders

Delivered orders whose carrier handoff missed the item shipping deadline.

```dax
Handoff Late Orders = CALCULATE([Delivered Orders], KEEPFILTERS('Fact Orders'[Handoff Delay Days] > 0))
```

Format: `#,0`.

### Handoff Late Share

Share of delivered orders handed to the carrier after the item shipping deadline.

```dax
Handoff Late Share = DIVIDE([Handoff Late Orders], [Delivered Orders])
```

Format: `0.0%`.

### Seller-Attributable Late Orders

Late orders whose lateness is consistent with the seller handoff alone or with both stages.

```dax
Seller-Attributable Late Orders = CALCULATE([Late Orders], KEEPFILTERS('Fact Orders'[Delay Cause] IN {"Seller handoff only", "Both"}))
```

Format: `#,0`.

### Transit-Attributable Late Orders

Late orders where recorded transit also exceeded the window left by an on-time handoff.

```dax
Transit-Attributable Late Orders = CALCULATE([Late Orders], KEEPFILTERS('Fact Orders'[Delay Cause] IN {"Transit only", "Both"}))
```

Format: `#,0`.

### Seller-Attributable Late Rate

Seller-attributable late orders divided by delivered orders in context.

```dax
Seller-Attributable Late Rate = DIVIDE([Seller-Attributable Late Orders], [Delivered Orders])
```

Format: `0.0%`.

### Transit-Attributable Late Rate

Transit-attributable late orders divided by delivered orders in context.

```dax
Transit-Attributable Late Rate = DIVIDE([Transit-Attributable Late Orders], [Delivered Orders])
```

Format: `0.0%`.

### Seller Share of Late

Share of late orders in context that involve a missed seller handoff deadline.

```dax
Seller Share of Late = DIVIDE([Seller-Attributable Late Orders], [Late Orders])
```

Format: `0.0%`.

### Transit Share of Late

Share of late orders in context where transit also exceeded the remaining window.

```dax
Transit Share of Late = DIVIDE([Transit-Attributable Late Orders], [Late Orders])
```

Format: `0.0%`.

## Review Sensitivity

### Fixed-mix Gap (pp)

Late minus on-time low rating rate; full historical sample, not causal.

```dax
Fixed-mix Gap (pp) = SELECTEDVALUE('Review Sensitivity'[Gap pp])
```

Format: `0.0 "pp"`.

### Review Sample Size

Reviews retained in that comparison group.

```dax
Review Sample Size = SELECTEDVALUE('Review Sensitivity'[Review Count])
```

Format: `#,0`.

### Comparison Cells

66 overlapping delivery-speed and purchase-quarter cells.

```dax
Comparison Cells = MAX('Review Sensitivity'[Cells])
```

Format: `#,0`.
