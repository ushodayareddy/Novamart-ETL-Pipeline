CREATE DATABASE IF NOT EXISTS NovaMart_ETL_DB;
USE NovaMart_ETL_DB;
CREATE TABLE IF NOT EXISTS customers(customer_id VARCHAR(40) PRIMARY KEY, customer_name VARCHAR(100), email VARCHAR(120), city VARCHAR(80), registration_date DATE);
CREATE TABLE IF NOT EXISTS products(product_id VARCHAR(40) PRIMARY KEY, product_name VARCHAR(100), category VARCHAR(80), standard_price DECIMAL(14,2), active_flag INT);
CREATE TABLE IF NOT EXISTS stores(store_id VARCHAR(40) PRIMARY KEY, store_name VARCHAR(100), city VARCHAR(80), region VARCHAR(80));
CREATE TABLE IF NOT EXISTS etl_run_log(run_id VARCHAR(40) PRIMARY KEY,batch VARCHAR(100),started VARCHAR(40),ended VARCHAR(40),seconds REAL,status VARCHAR(30),source_rows INT,valid_rows INT,rejected_rows INT,inserted INT,skipped INT,updated INT,error TEXT);
CREATE TABLE IF NOT EXISTS sales(order_id VARCHAR(40) PRIMARY KEY, order_date DATE NOT NULL,customer_id VARCHAR(40) NOT NULL,product_id VARCHAR(40) NOT NULL,store_id VARCHAR(40) NOT NULL,quantity INT CHECK(quantity>0),unit_price DECIMAL(14,2) CHECK(unit_price>0),discount DECIMAL(14,2) CHECK(discount>=0),gross_amount DECIMAL(14,2),net_sales DECIMAL(14,2) CHECK(net_sales>=0),run_id VARCHAR(40),FOREIGN KEY(customer_id) REFERENCES customers(customer_id),FOREIGN KEY(product_id) REFERENCES products(product_id),FOREIGN KEY(store_id) REFERENCES stores(store_id),FOREIGN KEY(run_id) REFERENCES etl_run_log(run_id));
CREATE TABLE IF NOT EXISTS rejected_records(run_id VARCHAR(40),order_id VARCHAR(40),rejection_reason TEXT,raw_row TEXT,FOREIGN KEY(run_id) REFERENCES etl_run_log(run_id));
