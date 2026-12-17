# Late deliveries, before and after arrival

An independent data analysis case study using Olist's anonymized Brazilian e-commerce data. It is not commissioned by or affiliated with Olist. The analysis covers orders purchased January 2017 through August 2018; it does not describe Olist today.

## How this differs from a typical Olist analysis

- Most Olist write-ups stop at how late the orders were and which states or routes were slowest.
- This one answers the cause question. The seller's shipping limit and the carrier handoff are two recorded deadlines, so each late order is charged to the stage that missed its own date instead of to "delivery" as a whole.
- It tests the obvious explanation, that the promise is too tight, and the data reject it: 0.8% of late orders against 97.0% that moved slower than typical for their distance. It also splits the rating gap by when the customer answered, 22.9 points against 2.8, so the headline number is not read as the price of a late parcel.

| Start here | Review or build |
|---|---|
| [Interactive browser dashboard](https://ashrafsharif953.github.io/olist-late-delivery-analysis/) · [3:03 demo](https://ashrafsharif953.github.io/olist-late-delivery-analysis/demo.html) | [Power BI 2.0 native project](powerbi/v2/README.md) · [Windows setup guide](POWERBI_GUIDE.md) |
| [Executive brief PDF](powerbi/v2/EXECUTIVE_BRIEF.pdf) · [Full case report](Olist_Case_Study.pdf) | [Illustrative page designs](powerbi/v2/mockups/README.md) (not Desktop screenshots) |
| [Why orders were late](powerbi/v2/METHODOLOGY.md#cause-attribution) · [Promise or slow transit](powerbi/v2/METHODOLOGY.md#transit-drivers) | [Business recommendations](BUSINESS_RECOMMENDATIONS.md) · [SQL documentation](SQL_DOCS.md) | [Data dictionary](powerbi/v2/DATA_DICTIONARY.md) · [Methodology](powerbi/v2/METHODOLOGY.md) · [DAX reference](powerbi/v2/DAX_REFERENCE.md) · [Limitations](powerbi/v2/LIMITATIONS.md) |

The walkthrough video uses a synthetic voice (AI generated), not the author's.

**Verification:** 96,203 order rows, 3,847 monthly-route cells, 429 route cause cells, 13 filter scenarios and 94,461 distance-resolved orders reconciled offline. The [quality log](powerbi/v2/quality_report.json) lists nulls, flags and expected counts. The native project was opened in Power BI Desktop on 17 December 2026 and the figures matched: 96,203 delivered, 6,531 late and 6.8% with no filters; seller SP with customer RJ gives 8,111 delivered and 1,152 late.

**Business question:** Where should a marketplace operations team start auditing late deliveries, and how sensitive is the relationship between late arrival and low reviews to when customers answered?

**Main finding:** The promise is generally not too short. Across six distance bands, the median actual-minus-promise gap was 9 to 14 days early. Of 6,531 late deliveries, 0.8% were classified as a too-tight promise and 97.0% as slower-than-typical transit for their distance. The median late delivery missed its promise by 7 days; the 90th percentile missed by 22 days. In the Black Friday period, the late rate was 16.6% versus a 6.3% baseline. Median actual delivery rose from 10 to 14 days while the median promise changed from 24 to 23 days. This is a capacity-stress signal, not proof of cause. These are historical results, not current Olist performance.

![Late minus on-time low-rating rates. The gap on a fixed mix of timing cells is 22.9 percentage points with all answers and 2.8 using only answers at or after recorded delivery. The wider comparisons are 28.1 holding exact delivery days and quarter comparable and 53.2 unadjusted.](output/04_review_timing_sensitivity.png)

**Workflow:** Five fingerprinted source CSVs → validated keys, dates and joins → one-order Python cohort → SQLite KPI checks → timing and route diagnostics → operations recommendations.

## What the data says

| Finding | Result | Why it matters |
|---|---|---|
| Promise versus transit | Across six distance bands, the median actual-minus-promise gap was 9 to 14 days early. Of 6,531 late deliveries, 0.8% were classified as a too-tight promise and 97.0% as slow transit. The median miss was 7 days; the 90th percentile was 22 days. | The main issue is the long transit tail, not a generally short promise. Audit late deliveries before tightening estimates. |
| Black Friday capacity stress | The late rate was 16.6% versus a 6.3% baseline. Median actual delivery was 14 versus 10 days, while median promised time was 23 versus 24 days. | A sharp capacity-stress signal in this historical period, not proof that capacity caused the change. |
| Delivered-order reliability | 6,531 of 96,203 deliveries (6.8%) arrived after the estimated calendar date. March 2018's purchase cohort was 1,328/7,003 late (19.0%). | An overall average hides order-month variation. These are purchase cohorts, not delivery-month counts. |
| Route triage | São Paulo → São Paulo: 1,427/30,586 late (4.7%); São Paulo → Rio de Janeiro: 1,152/8,111 (14.2%). | The first route has the highest count, the second is a candidate for audit on both count and rate. Pick the KPI before ranking corridors. |
| Ratings depend on timing | Raw low ratings were 62.4% late vs 9.2% on time. Holding the same 66 speed-by-quarter cells and weights fixed: +22.9 pp using all answer timings vs +2.8 pp restricting to answers at or after recorded delivery. | Do not combine pre-delivery and post-delivery feedback into a single customer satisfaction KPI without showing both. |
| Due-date diagnostic | Within late orders answered before delivery, 4,427 answers came after the estimated day and 44 came by the end of it. No exact-days-by-quarter cell had ≥5 per group among late orders. | The timestamp pattern is worth reporting, but an adjusted before/after due-date comparison is unsupported. An on-time order cannot be awaiting recorded delivery after its estimated day ends. |

The review result is descriptive. Restricting by answer time selects a different set of customers. It does not show that late delivery has little effect or that the survey schedule caused the observed gap.

## What this analysis does not claim

- **No cause.** A late handoff or slow transit is a label on recorded timestamps, not a reason. The source has no carrier, warehouse or pricing field, so nothing here names a responsible party or a fix.
- **No forecast.** Every figure describes orders purchased between January 2017 and August 2018. It says nothing about current performance, and the Black Friday and March 2018 movements are one historical episode rather than a model.
- **No savings or return.** No cost is observed in this data. The [cost appendix](COST_SCENARIOS.md) is built from six declared assumptions and reports exposure, never avoided cost or return on investment.
- **No effect from changing the survey timing.** The 22.9 against 2.8 point contrast compares different sets of customers. It does not show what would happen if the invitation were sent earlier or later.

## What I would do next, and what data I would need

To identify whether a carrier or delivery stage drives the long tail: carrier IDs and timestamped pickup, hub, out-for-delivery and delivery scans for each order.  
To compare corridors without treating straight-line distance as a carrier lane: verified warehouse origins, road distance, carrier assignments and scan events by shipment.  
To test whether the pattern holds today: a current, complete order cohort with checkout promises and revisions, cancellations, undelivered orders and operational timestamps.  
To test the review relationship fairly: the invitation schedule, send and response timestamps, and response coverage for each order.

## Reproducing the headline numbers

One command from the five source CSVs, with no Power BI Desktop and no saved intermediate file:

```sh
python -m pip install -r requirements.txt
python -m src.verify_headline --data raw
```

```
Olist late-delivery case: headline numbers from the five source CSVs

  delivered orders                  96,203
  late orders                        6,531
  late rate                           6.8%
  assigned-route delivered          95,696
  assigned-route late                6,528
  assigned-route late rate           6.82%
  SP -> RJ delivered                 8,111
  SP -> RJ late                      1,152
  SP -> RJ late rate                 14.2%

All 9 values match the published case.
```

`src/verify_headline.py` reads the same five files through the same cohort rules as the rest of the analysis, checks the SHA-256 fingerprints in `data_manifest.json` first, and exits non-zero if a value differs. The assigned-route rows leave out the 507 orders with more than one seller state; SP → RJ is the corridor the audit shortlist starts with.

## Reproduce

**Just open the dashboard:** use the [browser version](https://ashrafsharif953.github.io/olist-late-delivery-analysis/), or serve `docs/` locally with `python -m http.server 8000 --directory docs` and open `http://localhost:8000`. No raw files are required to view the published dashboard. It filters aggregate counts by purchase month, seller state and customer state. The review comparison is a fixed historical panel.

**Rebuild from source:** these steps were tested with Python 3.10. First [download the publisher's dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), then extract the five CSVs listed below into `raw/`. No account-specific data or raw review text is needed. Run from the project directory:

```sh
python -m venv .venv
# macOS or Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.analyze
python -m src.figures
python -m src.report
python -m src.executive_brief
python -m src.build_dashboard
python -m src.build_powerbi_data --data raw --out raw/olist_powerbi_orders.csv
python -m src.powerbi_quality --fact raw/olist_powerbi_orders.csv
```

`data_manifest.json` pins SHA-256 fingerprints for each input. The pipeline stops if they differ; inspect any new release first. `--allow-source-changes` is for exploration, not for recreating this fixed-scope case. The report prose refers to the pinned snapshot.

| Input (`olist_<name>_dataset.csv`) | Rows | Grain and use |
|---|---:|---|
| `orders` | 99,441 | One order; status, purchase timestamp, recorded receipt and estimated calendar date. |
| `customers` | 99,441 | One customer-record key; join for destination state only. Do not mistake the key for a count of unique people. |
| `order_items` | 112,650 | One order/item sequence; join seller before collapsing states to one row per order. |
| `sellers` | 3,095 | One seller key; seller's state is used as an origin proxy, not a verified warehouse or carrier location. |
| `order_reviews` | 99,224 | One review row; score and answer timestamps. Use latest answered review per order, with deterministic tie handling. No free text. |

### Cohort and metrics

1. Use orders purchased from 2017-01-01 inclusive to 2018-09-01 exclusive. Exclude 349 outside the window, 2,881 not recorded as delivered, 8 missing a delivery date and none for reversed chronology. These are sequential exclusions. January 2017 to August 2018 is the contiguous monthly purchase window; 2016 and the September/October 2018 tails have sparse coverage.
2. `Late = actual delivery calendar date > estimated delivery calendar date`. The estimated day is inclusive. There are 1,291 orders delivered on the estimated day after midnight; a raw datetime comparison would incorrectly flag them as late. `Delivery days = actual delivery date - purchase date`, in calendar days, not literal hours in transit. All timestamps are compared as supplied, without inferring a time zone.
3. A corridor is order items' single seller state → customer state. Omit 507 multi-state-origin orders from the corridor analysis only (3 were late). More than one seller from the same state is allowed. Routes are sorted by `late_orders`, then `orders`, then route key. Monthly rates include all eligible orders.
4. Low rating means 1-2 out of 5. Select the latest recorded review answer per order. In the full source 547 orders had multiple reviews and 551 extra rows were not selected. Among eligible orders, 99.5% on-time and 97.7% late had a retained review (rounded). Review metrics use reviewed orders only; missing reviews are not ratings of zero.
5. Compare late and on-time within groups of equal calendar delivery days and purchase quarter, requiring ≥10 reviews per arm (main spec). Weight each group's within-cell rate by the same pooled cell sizes. The fixed-mix comparison keeps exactly the cells and pooled weights from the at-or-after-delivery subset for both calculations, so a switch in duration/quarter mix in those observed cells does not explain the contrast. Exact-days-only, geography, grace-day and earliest-answer checks are provided too. A grace day changes group membership and overlap, so the result is not directly interchangeable with the main estimate.
6. For the due-date check, “after estimated day” means at or after midnight starting the next calendar day. Olist says surveys may be requested on receipt or when the estimated date is due, but the exact invitation event, original customer-facing estimate and any changes are not observed in this analysis. Selection, product mix, seller, channel and recorded timestamp error can still matter.

### Outputs and quality checks

- `output/audit.csv`: sequential exclusions and order counts.
- `output/routes.csv`: counts, rates, order/late shares and a descriptive baseline comparison for each assigned seller-state/customer-state corridor.
- `output/monthly.csv`: monthly orders, late counts/rates and 95% Wilson reference intervals. The intervals assume independent Bernoulli orders; clusters or shared shocks can make them too narrow. They are not a forecast.
- `output/ratings.csv`, `rating_bands.csv`: counts, low ratings and rates split by late/on-time status, with the second file adding speed bands.
- `output/sensitivity.csv`: kept cells, n by arm, standardized rates and late-minus-on-time gaps. The reported n counts observations, not matched pairs.
- `output/review_timing.csv`: receipt timing × estimated day × lateness cross-tab. Structurally empty combinations are absent.
- `output/summary.json`: review coverage, data exceptions, route shares and fingerprints.
- Four numbered charts and `Olist_Case_Study.pdf`: findings, methods, recommendations and diagnostic appendix. `src/executive_brief.py` rebuilds `powerbi/v2/EXECUTIVE_BRIEF.pdf` from `output/` and the quality log, and stops if any figure moves.
- `powerbi/`: both native `.pbip` source bundles. The v2 model uses private/local order data and has five analysis pages plus a hidden drillthrough target. Opened in Power BI Desktop on 17 December 2026 with the figures matching.
- `docs/`: GitHub Pages dashboard, additive monthly-route CSV, video, captions and transcript. The plotting library is bundled under its own [MIT license](docs/PLOTLY-LICENSE.txt).
- `.github/workflows/tests.yml`: automated Python tests and a JavaScript syntax check on pushes and pull requests. Tests use the aggregate dashboard fixtures, so CI does not download raw Olist data.
- `src/analyze.py`: validates unique keys and foreign keys, validates merge cardinality, and reconciles the order, corridor and low-review counts separately in SQLite. Tests cover midnight boundaries, multi-seller origin logic, latest-review selection, key uniqueness and weighting.

## Route audit shortlist

Among corridors with at least 1,000 assigned deliveries, rank by observed late orders minus those implied by the 6.82% historical rate across all assigned corridors. The screen is for starting an audit, not for diagnosing causes. The last row illustrates a high-volume comparator.

| Corridor | Delivered | Late | Late rate | Share of assigned late orders | vs. 6.82% baseline |
|---|---:|---:|---:|---:|---:|
| São Paulo → Rio de Janeiro | 8,111 | 1,152 | 14.2% | 17.6% | +7.4 pp |
| São Paulo → Bahia | 2,300 | 297 | 12.9% | 4.5% | +6.1 pp |
| São Paulo → Espírito Santo | 1,457 | 180 | 12.4% | 2.8% | +5.5 pp |
| São Paulo → São Paulo (volume comparator) | 30,586 | 1,427 | 4.7% | 21.9% | −2.2 pp |

The first route held 8.5% of the 95,696 assigned deliveries and 17.6% of the 6,528 assigned late orders. At the overall assigned rate it would have had about 553 late deliveries versus 1,152 observed, a gap of about 599. This is a descriptive baseline comparison; it is not a forecast, a savings estimate or a count of preventable delays.

## How to act on this

Audit São Paulo-to-Rio de Janeiro handoff and carrier scans in a recent cohort before changing operations. Track how many orders miss the estimate and the percentage separately. Give early feedback to service recovery, and use consistently timed post-delivery feedback when comparing customer experience across delivery groups. No savings or return-on-investment figures are estimated here.

## Chart gallery

<details>
<summary>Open the three supporting figures</summary>

**Route burden and risk**

![Late counts and rates for high-volume routes](output/01_corridor_priorities.png)

**Monthly purchase cohorts**

![Late rates and delivered-order volumes by purchase month](output/02_monthly_reliability.png)

**Low ratings by calendar delivery duration**

![Low-rating share and observations by delivery duration, split by deadline status](output/03_rating_by_speed.png)

</details>

## See it live

The browser dashboard is the report itself, not a picture of it: [Delivery reliability explorer](https://ashrafsharif953.github.io/olist-late-delivery-analysis/). It filters 3,847 monthly-route cells by purchase month, seller state and customer state, and carries the cause split, the promise-versus-transit comparison and the review-timing panel. The [3:03 walkthrough](https://ashrafsharif953.github.io/olist-late-delivery-analysis/demo.html) has captions and a [transcript](docs/DEMO_TRANSCRIPT.md).

The native Power BI project is a PBIP source bundle. Power BI Desktop opens it directly; a browser cannot open a PBIP file, so the dashboard is the version anyone can view without installing anything.

## Run the Power BI report yourself

Power BI Desktop is free for Windows, and this takes about ten minutes.

1. Install [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop) from the Microsoft Store or the direct download. Use the current build, not the Report Server edition.
2. Download [Olist_Delivery_Intelligence_v2_PBIP.zip](powerbi/v2/Olist_Delivery_Intelligence_v2_PBIP.zip), use Extract All to a short path such as `C:\OlistPBIP`, and open `Olist_Delivery_Intelligence_v2.pbip`. Keep the `.Report` and `.SemanticModel` folders beside it, with their names unchanged.
3. Give the model data. Either build the order CSV from the pinned Kaggle files with `python -m src.build_powerbi_data --data raw --out raw/olist_powerbi_orders.csv`, or point it at any CSV carrying the nine columns in the [data dictionary](powerbi/v2/DATA_DICTIONARY.md). Then set `pOrdersCsvPath` under Transform data → Manage Parameters and refresh. The ZIP contains model source only, no order rows.
4. Check the numbers: 96,203 delivered, 6,531 late, 6.8% with no filters; seller SP with customer RJ gives 8,111 delivered and 1,152 late. On Route Performance, right-click the SP → RJ row, Drill through, Order Detail, then Back.
5. Optional, if you have a Power BI account: File → Publish → Publish to Power BI puts the report in your own workspace.

The per-page checklist with expected values is in the [v2 guide](powerbi/v2/README.md#windows-acceptance-checklist).

## Appendix: cost scenarios

The cost scenarios sit in an appendix because they are a framing tool, not an estimate. No input in them comes from Olist. They show which numbers a company would need in order to say what late orders cost it, which of those numbers its own systems already hold, and which of the three cost terms decides the answer. Exposure only, never savings or return on investment.

Assumptions, the reason for each value, and the data that would replace it: [COST_SCENARIOS.md](COST_SCENARIOS.md).

## Attribution and data license

Olist and collaborators, [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), via Kaggle. The source is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). This case changes the data through filtering, timestamp normalization, joining and aggregation. It includes no copy of the original raw dataset. For the source-derived report, figures and aggregate outputs, preserve attribution and observe the same noncommercial/share-alike terms. Do not assume Kaggle publication grants permission for commercial reuse. Get appropriate permission or choose a different dataset if the intended use falls outside the license.

See [LICENSE.md](LICENSE.md) for the source attribution, transformations and redistribution notes.
