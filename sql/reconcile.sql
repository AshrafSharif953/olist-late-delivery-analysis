-- Independent KPI checks over the Python pipeline's in-memory order-grain data.
-- delay_days is already normalized to calendar dates; NULL review is unrated.
CREATE VIEW reconciled_kpis AS
SELECT
    COUNT(*) AS total_orders,
    COUNT(DISTINCT order_id) AS distinct_orders,
    SUM(CASE WHEN delay_days > 0 THEN 1 ELSE 0 END) AS total_late,
    COUNT(seller_state) AS route_assigned_orders,
    SUM(CASE WHEN seller_state IS NOT NULL AND delay_days > 0 THEN 1 ELSE 0 END) AS route_assigned_late,
    COUNT(review_score) AS total_reviewed,
    SUM(CASE WHEN review_score BETWEEN 1 AND 2 THEN 1 ELSE 0 END) AS total_low_ratings
FROM orders;
