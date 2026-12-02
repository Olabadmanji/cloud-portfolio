# AWS E-Commerce Data Lake & Analytics Pipeline

## Project Overview

This project implements an end-to-end, serverless streaming data lake and business intelligence pipeline using the **Medallion Architecture (Bronze, Silver, Gold)** on AWS.

When simulated e-commerce order events are streamed via Python (`boto3`) into Amazon Kinesis Data Streams, Amazon Data Firehose buffers and delivers the raw NDJSON payloads into an Amazon S3 Bronze layer. An AWS Glue PySpark ETL job then validates, deduplicates, and transforms the raw data into partitioned Parquet tables across Silver and Gold layers, which are automatically cataloged by an AWS Glue Crawler for serverless SQL querying in Amazon Athena and executive visualization in Amazon QuickSight.

## Architecture Topology

![Data Lake Architecture Map](architecture-map.png)

- **Region:** `eu-west-2` (London)
- **Technologies:** Python (`boto3`), Amazon Kinesis Data Streams, Amazon Data Firehose, Amazon S3, AWS Glue (PySpark 4.0 & Data Catalog), Amazon Athena, Amazon QuickSight, AWS IAM

---

## Pipeline Objectives & Measured Results

| Metric | Target | Implemented Result | How It Is Achieved |
| :--- | :--- | :--- | :--- |
| **Streaming Ingestion Reliability** | **100% Delivery** | **500 / 500 (0 Failed)** | Python `boto3` producer streams batches into `ecommerce-orders-stream` with Firehose S3 delivery |
| **Data Quality Enforcement** | **Zero Corrupt Records in Silver** | **437 Clean Records** | PySpark ETL drops 23 null `customer_id`, 18 invalid `unit_price`, and 22 duplicate `order_id` rows, and standardizes 60 messy-casing rows |
| **Automated Schema Discovery** | **< 1 Minute** | **37 Seconds** | `ecommerce-datalake-crawler` auto-registers 3 Parquet tables (`silver_orders`, `gold_daily_revenue`, `gold_city_performance`) |
| **Query & Storage Optimization** | **Columnar Compression** | **Snappy Parquet** | Raw Bronze NDJSON is converted to date-partitioned Snappy Parquet in Silver/Gold to minimize Athena data scanned |
| **Idle Analytics Compute Cost** | **$0.00** | **Confirmed** | Firehose, Glue, Athena, and S3 scale to zero with no idle compute charges; Kinesis and QuickSight torn down post-verification |

---

## Medallion Data Quality Audit

To simulate real-world ingestion defects, `scripts/producer.py` injected controlled anomalies into a 500-record stream. The `ecommerce-medallion-etl` Glue job audited and reconciled every record:

| Stage / Data Profile | Record Count | Pipeline Action |
| :--- | :--- | :--- |
| **Total Streamed to Kinesis** | **500** | Ingested into `ecommerce-orders-stream` (0 failed) |
| Clean Records | 377 | Passed validation directly |
| Messy Casing | 60 | Standardized to consistent casing |
| Null `customer_id` | 23 | Dropped during Silver validation |
| Invalid `unit_price` | 18 | Dropped during Silver validation |
| Duplicate `order_id` | 22 | Deduplicated by `order_id` |
| **Final Silver Layer Output** | **437** | Written as partitioned Snappy Parquet to `silver/silver_orders/` |

---

## Deployment & Verification Evidence

### 1. Real-Time Ingestion (Kinesis → Firehose → S3 Bronze)
Confirmed 500 incoming order events in `ecommerce-orders-stream` and verified raw NDJSON file delivery inside `s3://ecommerce-datalake-buck/bronze/orders/`.

![Kinesis Incoming Records](kinesis%20incoming%20records.jpg)
![S3 Bronze Raw File](s3%20bronze%20raw%20file.jpg)

### 2. Serverless PySpark ETL & Data Quality Audit (AWS Glue)
Executed the `ecommerce-medallion-etl` PySpark job to enforce data quality rules, log the exact reconciliation counts, and output Silver and Gold Parquet tables.

![AWS Glue Job Run Succeeded](aws%20glue%20job%20run%20succeeded.jpg)
![Glue Data Quality and ETL](glue%20data%20q%20and%20etl.jpg)

### 3. Automated Metadata Governance (Glue Data Catalog)
Ran `ecommerce-datalake-crawler` (completed in 37 seconds) to register `silver_orders`, `gold_daily_revenue`, and `gold_city_performance` under `ecommerce_datalake_db`.

![Glue Data Catalog](Glue%20Data%20Catalog.jpg)

### 4. Serverless SQL Analytics (Amazon Athena)
Queried the Gold-layer Parquet tables directly in S3 using `sql/athena_queries.sql` to analyze revenue by product category and UK city performance.

![Athena Query 2 - Category Revenue](athena%20query%202%20result.jpg)
![Athena Query 3 - UK City Performance](athena%20query%203%20result.jpg)

### 5. Executive BI Dashboard (Amazon QuickSight)
Published the `E-Commerce Data Lake Analytics` dashboard connected to Athena, displaying **£49,055.58** in total revenue across **272** completed orders over a 14-day window (Nov 17 – Dec 1, 2026), led by Electronics (~£20K+).

![QuickSight Gold Daily Revenue Dashboard](QuickSight%20gold%20daily%20revenue.jpg)

---

## Repository Structure

```text
aws-datalake-analytics-pipeline/
├── scripts/
│   ├── producer.py               # Kinesis event generator with controlled defect injection
│   └── etl_medallion.py          # AWS Glue PySpark ETL (Bronze → Silver → Gold)
├── sql/
│   └── athena_queries.sql        # Executive KPI, Category, City, and Order Status SQL queries
├── architecture-map.png          # High-level AWS architecture diagram
└── README.md
```

---

## Cost Optimization & Teardown

- **Pay-Per-Use Design:** Firehose, Glue, Athena, and S3 incur zero idle compute costs.
- **Full Teardown:** After capturing verification evidence, the Kinesis Data Stream, Firehose delivery stream, Glue job/crawler, S3 bucket, and QuickSight trial account were deleted to prevent ongoing charges.

---

## Author

**Olabanji Badru**  
AWS Certified Solutions Architect – Associate (`SAA-C03`)  
[GitHub Portfolio](https://github.com/Olabadmanji)