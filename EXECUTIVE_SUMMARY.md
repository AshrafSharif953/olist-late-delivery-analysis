# Executive summary | Olist delivery reliability

**Decision:** Start with the transit tail and route-level delivery scans, not shorter estimates. Use a recent comparable cohort to audit São Paulo → Rio de Janeiro first. Track delivery reliability and review timing separately. This is an independent, historical case study, not current Olist performance.

**Question:** Where did late deliveries cluster, and does the late-versus-on-time rating gap change when customers answer after recorded delivery?

| What the analysis found | Implication |
|---|---|
| **Promise versus transit:** Across six distance bands, the median actual-minus-promise gap was 9 to 14 days early. Of 6,531 late deliveries, 0.8% were classified as having a too-tight promise, while 97.0% were slower than typical transit for their distance. The median miss was 7 days; the 90th percentile was 22 days. | Audit the transit tail before changing estimates. These categories describe the observed data and do not establish cause. |
| **Black Friday capacity-stress signal:** The late rate was 16.6% versus a 6.3% baseline. Median actual delivery rose to 14 days from 10, while median promised time was 23 days versus 24. | The pattern is consistent with capacity pressure, but does not prove capacity caused the increase. |
| **6,531 of 96,203** eligible delivered orders arrived after the estimated calendar day (6.8%). The March 2018 purchase cohort was 1,328 of 7,003 late (19.0%). | Examine purchase cohorts rather than relying on one marketplace-wide average. |
| **8.5% of assigned orders, 17.6% of assigned late deliveries** were on São Paulo → Rio de Janeiro. Its 14.2% late rate was 7.4 percentage points above the 6.82% assigned-route baseline. | Start there if recent data confirms the pattern. São Paulo → São Paulo had more late orders but a 4.7% late rate. |
| **22.9 vs 2.8 percentage points:** Holding the same delivery-speed and purchase-quarter mix, the gap in 1–2 star reviews was 22.9 pp with all answer timings and 2.8 pp at or after delivery. | Compare feedback on a consistent timeline. The post-delivery subset is selected; this is not a causal estimate. |

**Recommended next moves:** Check checkout estimates, seller handoff and carrier scans for the priority route. Keep pre-delivery feedback visible to service recovery; use separately labeled post-delivery feedback for delivered-experience comparisons. See [Business recommendations](BUSINESS_RECOMMENDATIONS.md) for owners and checks.

**Source and scope:** Olist's [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0), orders purchased January 2017 through August 2018. Excludes orders not recorded as delivered. A seller's state is an origin proxy; no verified carrier attribution or savings estimate. [Full six-page report](Olist_Case_Study.pdf).
