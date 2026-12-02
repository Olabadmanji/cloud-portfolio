import sys
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql.functions import (
    col,
    trim,
    initcap,
    upper,
    round as spark_round,
    to_date,
    count,
    countDistinct,
    sum as spark_sum,
    avg,
)

args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET_NAME"])
bucket = args["BUCKET_NAME"]

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args["JOB_NAME"], args)

bronze_path = f"s3://{bucket}/bronze/orders/"
silver_path = f"s3://{bucket}/silver/silver_orders/"
gold_daily_path = f"s3://{bucket}/gold/gold_daily_revenue/"
gold_city_path = f"s3://{bucket}/gold/gold_city_performance/"

# 1. Read Bronze (Raw NDJSON across Firehose YYYY/MM/DD/HH subfolders)
raw_df = spark.read.option("recursiveFileLookup", "true").json(bronze_path)
raw_count = raw_df.count()

# 2. Clean & Validate -> Silver Layer
valid_df = raw_df.filter(
    col("order_id").isNotNull()
    & col("customer_id").isNotNull()
    & (col("unit_price") > 0)
    & (col("quantity") > 0)
)
valid_count = valid_df.count()
invalid_dropped = raw_count - valid_count

dedup_df = valid_df.dropDuplicates(["order_id"])
silver_count = dedup_df.count()
duplicates_removed = valid_count - silver_count

silver_df = (
    dedup_df.withColumn("category", initcap(trim(col("category"))))
    .withColumn("city", initcap(trim(col("city"))))
    .withColumn("status", upper(trim(col("status"))))
    .withColumn("payment_method", upper(trim(col("payment_method"))))
    .withColumn("total_amount", spark_round(col("quantity") * col("unit_price"), 2))
    .withColumn("order_date", to_date(col("order_timestamp")))
)

silver_df.write.mode("overwrite").partitionBy("order_date").parquet(silver_path)

# 3. Aggregate -> Gold Layer (Completed orders only for revenue KPIs)
completed_df = silver_df.filter(col("status") == "COMPLETED")

gold_daily_df = (
    completed_df.groupBy("order_date", "category")
    .agg(
        spark_round(spark_sum("total_amount"), 2).alias("total_revenue"),
        count("order_id").alias("total_orders"),
        spark_sum("quantity").alias("total_units"),
        spark_round(avg("total_amount"), 2).alias("avg_order_value"),
    )
    .orderBy("order_date", "category")
)
gold_daily_df.write.mode("overwrite").parquet(gold_daily_path)

gold_city_df = (
    completed_df.groupBy("city")
    .agg(
        spark_round(spark_sum("total_amount"), 2).alias("total_revenue"),
        count("order_id").alias("total_orders"),
        countDistinct("customer_id").alias("unique_customers"),
        spark_round(avg("total_amount"), 2).alias("avg_order_value"),
    )
    .orderBy(col("total_revenue").desc())
)
gold_city_df.write.mode("overwrite").parquet(gold_city_path)

print("========== DATA QUALITY & ETL SUMMARY ==========")
print(f"Raw Bronze records read   : {raw_count}")
print(f"Invalid records dropped   : {invalid_dropped}")
print(f"Duplicate orders removed  : {duplicates_removed}")
print(f"Clean Silver records saved: {silver_count}")
print(f"Gold daily rows written   : {gold_daily_df.count()}")
print(f"Gold city rows written    : {gold_city_df.count()}")
print("================================================")

job.commit()