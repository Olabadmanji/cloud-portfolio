-- 1. Executive KPI Summary (Completed Orders)
SELECT
    COUNT(order_id) AS total_completed_orders,
    COUNT(DISTINCT customer_id) AS unique_customers,
    ROUND(SUM(total_amount), 2) AS total_revenue_gbp,
    ROUND(AVG(total_amount), 2) AS avg_order_value_gbp
FROM silver_orders
WHERE status = 'COMPLETED';

-- 2. Revenue & Order Volume by Category (Gold Layer)
SELECT
    category,
    SUM(total_orders) AS total_orders,
    SUM(total_units) AS total_units_sold,
    ROUND(SUM(total_revenue), 2) AS total_revenue_gbp,
    ROUND(AVG(avg_order_value), 2) AS avg_order_value_gbp
FROM gold_daily_revenue
GROUP BY category
ORDER BY total_revenue_gbp DESC;

-- 3. UK City Performance Leaderboard (Gold Layer)
SELECT
    city,
    total_orders,
    unique_customers,
    total_revenue AS total_revenue_gbp,
    avg_order_value AS avg_order_value_gbp
FROM gold_city_performance
ORDER BY total_revenue_gbp DESC;

-- 4. Order Status Breakdown (Silver Layer)
SELECT
    status,
    COUNT(*) AS order_count,
    ROUND(SUM(total_amount), 2) AS gross_value_gbp
FROM silver_orders
GROUP BY status
ORDER BY order_count DESC;