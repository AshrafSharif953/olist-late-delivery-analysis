# Limitations and release status

| Area | What the project does not establish | What would close the gap |
|---|---|---|
| Windows runtime | No desktop import/refresh, DAX evaluation, slicer interaction, drillthrough/Back or actual report visuals were run here. The project uses official PBIP/PBIR/TMDL schemas and passed schema/model checks. | Open the native project in current Power BI Desktop on Windows, set the local CSV parameter, refresh, and run the [acceptance checklist](README.md#windows-acceptance-checklist). |
| Source coverage | These are delivered orders in a historical 2017–2018 extract. The analysis omits cancellations, undelivered orders and current marketplace performance. | Refresh with current, complete operational data and report incomplete cohorts separately. |
| Deadline and routing | Estimated date is a recorded proxy. Seller state is not verified warehouse, carrier or handoff; 507 multi-origin orders do not have one assignable route. | Collect original checkout promise/revisions and timestamped seller/carrier events before assigning root cause. |
| Ratings | The fixed-mix result is descriptive. The post-delivery subgroup is selected and the published data does not prove who was invited precisely when. Missing reviews are not failures. | Use a consistent invitation schedule and compare response coverage and timestamps before testing effects. |
| Outliers and rates | Long delivery times are flagged but retained. Small groups can give unstable rates; thresholds and the marketplace benchmark are descriptive screens. | Review source timestamps, volumes, product mix and shared disruptions with first-party data. |
| Privacy and reuse | Local rows have synthetic keys and calendar dates, not original identifiers or free text. Row-level data is not published in this repo. Data derived from Olist is subject to CC BY-NC-SA 4.0; do not assume commercial reuse is allowed. | Keep the starter file local and get the appropriate rights for other uses. See [license and attribution](../../LICENSE.md). |
| Presentation | The gallery contains labeled illustrative layout mockups made from the report design and verified aggregates. They are not Power BI screenshots or runtime evidence. | Capture actual screenshots only after the Windows acceptance check passes. |

No claimed savings, ROI, carrier attribution, or causal effect on reviews. The browser dashboard is a separate interactive implementation and is not evidence that the PBIP opened in Windows.
