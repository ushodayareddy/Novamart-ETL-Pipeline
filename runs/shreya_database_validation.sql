
-- =========================================================
-- NOVAMART ETL PIPELINE
-- Individual SQL Validation - Shreya Thapa
-- Day 04 | 24 December 2026
-- =========================================================

USE NovaMart_ETL_DB;

-- 1. DATABASE VERIFICATION
-- Verify all six tables exist
SHOW TABLES;

-- Verify record counts in each table
SELECT 'customers' AS table_name, COUNT(*) AS total_records FROM customers
UNION ALL
SELECT 'products', COUNT(*) FROM products
UNION ALL
SELECT 'stores', COUNT(*) FROM stores
UNION ALL
SELECT 'sales', COUNT(*) FROM sales
UNION ALL
SELECT 'etl_run_log', COUNT(*) FROM etl_run_log
UNION ALL
SELECT 'rejected_records', COUNT(*) FROM rejected_records;


-- 2. RECONCILIATION QUERIES
-- Compare source, valid, rejected, inserted, skipped and updated rows

SELECT
    run_id,
    batch,
    source_rows,
    valid_rows,
    rejected_rows,
    inserted,
    skipped,
    updated,
    (source_rows - valid_rows - rejected_rows) AS source_difference,
    (valid_rows - inserted - skipped - updated) AS pending_rows,
    status
FROM etl_run_log
ORDER BY started;

-- Compare actual sales and rejected records against run logs
SELECT
    l.run_id,
    l.batch,
    l.inserted AS logged_inserted,
    (SELECT COUNT(*)
     FROM sales s
     WHERE s.run_id = l.run_id) AS actual_sales_rows,
    l.rejected_rows AS logged_rejected,
    (SELECT COUNT(*)
     FROM rejected_records r
     WHERE r.run_id = l.run_id) AS actual_rejected_rows
FROM etl_run_log l
ORDER BY l.started;


-- 3. DUPLICATE DETECTION
-- Find duplicate order IDs
SELECT
    order_id,
    COUNT(*) AS duplicate_count
FROM sales
GROUP BY order_id
HAVING COUNT(*) > 1;

-- Check duplicate customer IDs
SELECT customer_id, COUNT(*) AS copies
FROM customers
GROUP BY customer_id
HAVING COUNT(*) > 1;

-- Check duplicate product IDs
SELECT product_id, COUNT(*) AS copies
FROM products
GROUP BY product_id
HAVING COUNT(*) > 1;


-- 4. SALES ANALYSIS

-- Total orders and revenue by ETL run
SELECT
    run_id,
    COUNT(*) AS orders_loaded,
    SUM(net_sales) AS total_revenue
FROM sales
GROUP BY run_id
ORDER BY total_revenue DESC;

-- Daily sales revenue
SELECT
    order_date,
    COUNT(*) AS total_orders,
    SUM(net_sales) AS daily_revenue
FROM sales
GROUP BY order_date
ORDER BY order_date;

-- Sales by store and region
SELECT
    st.store_name,
    st.region,
    COUNT(s.order_id) AS total_orders,
    SUM(s.net_sales) AS total_revenue
FROM sales s
JOIN stores st ON s.store_id = st.store_id
GROUP BY st.store_name, st.region
ORDER BY total_revenue DESC;

-- Sales by product category
SELECT
    p.category,
    COUNT(s.order_id) AS total_orders,
    SUM(s.net_sales) AS category_revenue
FROM sales s
JOIN products p ON s.product_id = p.product_id
GROUP BY p.category
ORDER BY category_revenue DESC;

-- Top 5 products by revenue
SELECT
    p.product_name,
    SUM(s.quantity) AS units_sold,
    SUM(s.net_sales) AS total_revenue
FROM sales s
JOIN products p ON s.product_id = p.product_id
GROUP BY p.product_id, p.product_name
ORDER BY total_revenue DESC
LIMIT 5;


-- 5. REFERENTIAL INTEGRITY AND DATA VALIDATION

-- Find sales with missing customer, product or store references
SELECT s.order_id
FROM sales s
LEFT JOIN customers c ON s.customer_id = c.customer_id
LEFT JOIN products p ON s.product_id = p.product_id
LEFT JOIN stores st ON s.store_id = st.store_id
WHERE c.customer_id IS NULL
   OR p.product_id IS NULL
   OR st.store_id IS NULL;

-- Find invalid sales calculations
SELECT
    order_id,
    quantity,
    unit_price,
    discount,
    gross_amount,
    net_sales
FROM sales
WHERE quantity <= 0
   OR unit_price <= 0
   OR discount < 0
   OR net_sales < 0
   OR ROUND(quantity * unit_price, 2) <> ROUND(gross_amount, 2)
   OR ROUND(gross_amount - discount, 2) <> ROUND(net_sales, 2);

-- Rejected records grouped by reason
SELECT
    rejection_reason,
    COUNT(*) AS rejected_count
FROM rejected_records
GROUP BY rejection_reason
ORDER BY rejected_count DESC;

-- ETL runs grouped by status
SELECT
    status,
    COUNT(*) AS total_runs
FROM etl_run_log
GROUP BY status;


-- 6. CORRECTED RUN ID QUERY
-- MySQL Workbench does not support the :run placeholder.
-- Using the actual successful clean-batch run ID.

SET @run_id = (
    SELECT run_id
    FROM etl_run_log
    WHERE status = 'success'
      AND inserted > 0
    ORDER BY started DESC
    LIMIT 1
);

SELECT
    run_id,
    COUNT(*) AS orders_loaded,
    SUM(net_sales) AS revenue
FROM sales
WHERE run_id = @run_id
GROUP BY run_id;

-- =========================================================
-- END OF SHREYA'S DATABASE VALIDATION QUERIES
-- =========================================================
