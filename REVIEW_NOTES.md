# Project review notes

ChatGPT was used to critique the design and review two versions of the visual evidence, not as the source of the numbers. Metrics were computed from Olist's source CSVs and checked in Python and SQLite.

| Stage | Feedback | Response |
|---|---|---|
| Design | Pick Olist for a decision-focused question on delivery reliability and customer feedback. Check the one-order grain, review duplicates and date assumptions. | Prioritized route count versus rate; validated joins, normalized dates and ran adjusted and sensitivity analyses. |
| Draft review (8.4/10, subjective) | Lead with review timing. Fix the clipped chart, show group n, and show monthly cohort size and statistical context. | Promoted the fixed-mix comparison, fixed the clipped title, added rate/count distinction and show all denominators, plus Wilson reference intervals with an independence caveat. |
| Due-date test | Split pre-delivery answers by whether the estimated day had ended. | Added a table with subgroup counts and rates. The on-time group after the estimated day is structurally absent, and even the late-only groups lack adequate overlap. No adjusted difference is reported. |
| Recheck (9.1/10, subjective) | Main blockers fixed. Put fixed-mix estimates first in the graphic, state the numerical March interval and include the due-date diagnostic table. | Chart now opens with the paired fixed-mix estimates; the report states the March interval and has a dedicated appendix table. |

| Final hiring-manager review | Quantify route priority, show the standardized rate denominators beside the headline estimate, and make the decision trail visible. | Added a route audit shortlist and baseline deltas, explicit arm rates on fixed mix, a short workflow, a linked chart gallery, and updated LinkedIn copy. Left causality, true carrier/warehouse attribution and present-day performance unresolved. |

These are AI review opinions. They are not certifications and should not be represented as endorsements or independent evidence.
