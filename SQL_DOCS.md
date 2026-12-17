# SQL documentation | KPI reconciliation

## Where SQL runs

`python -m src.analyze` validates and cleans the source in Python. It loads just five order-grain fields into a temporary SQLite database: `order_id`, `delay_days`, `seller_state`, `customer_state`, and `review_score`. The persistent [SQL file](sql/reconcile.sql) defines the checks below; no database service or credential is needed. This verifies the independent SQL arithmetic on the already-cleaned cohort, not the raw joins or timing standardization.

| Statement / expression | Business or QA question | Why this form |
|---|---|---|
| `CREATE VIEW reconciled_kpis AS SELECT … FROM orders` | Can we reproduce the core KPIs over the same order-level relation? | A read-only single-row view keeps the denominator stable across metrics. |
| `COUNT(*)`, `COUNT(DISTINCT order_id)` | Are there 96,203 delivered rows and exactly one row per order? | A difference catches duplicated order grain; `COUNT(DISTINCT …)` omits nulls, so it also flags a null key against total rows. |
| `SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END)` | How many orders arrived after the estimated day? | Explicit zero/one coding counts day zero as on time. The date difference is computed and checked in Python. Expected: 6,531. |
| `COUNT(seller_state)` | How many orders can be assigned to one seller state? | An ambiguous or missing origin is `NULL`, which `COUNT(column)` excludes. Expected: 95,696. |
| `SUM(CASE WHEN seller_state IS NOT NULL AND delay_days > 0 THEN 1 ELSE 0 END)` | How many late orders have an assigned route? | The numerator uses the same origin restriction as the route denominator. Expected: 6,528. |
| `COUNT(review_score)` | How many orders have a selected rating? | `NULL` means unrated, not 0 stars. Expected: 95,560. |
| `SUM(CASE WHEN review_score BETWEEN 1 AND 2 THEN 1 ELSE 0 END)` | How many of those had a low rating? | `BETWEEN` includes both scores; missing reviews do not count. Expected: 12,228. |
| `SELECT * FROM reconciled_kpis` in Python | Do all seven SQL metrics exactly match the Python outputs? | A fail-fast tuple check prevents silently producing outputs if a numerator or denominator diverges. |

## Dashboard vs. SQL responsibilities

Time/route filtering uses the published, pre-aggregated [monthly route cube](docs/monthly_routes.csv). The review timing comparison is computed in Python on overlapping duration-by-quarter cells. It is deliberately not recomputed from the dashboard aggregates or presented as a SQL result. See [README](README.md) for reproduction.
