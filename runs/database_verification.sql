USE NovaMart_ETL_DB;

-- 1. Total loaded sales
SELECT COUNT(*) AS total_sales
FROM sales;

-- 2. Check duplicate order IDs
SELECT order_id, COUNT(*) AS duplicate_count
FROM sales
GROUP BY order_id
HAVING COUNT(*) > 1;

-- 3. Total rejected records
SELECT COUNT(*) AS total_rejected
FROM rejected_records;

-- 4. ETL execution history
SELECT run_id, batch, status, source_rows,
       valid_rows, rejected_rows, inserted, skipped
FROM etl_run_log
ORDER BY started;
