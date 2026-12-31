import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    sum,
    avg,
    count,
    month,
    year
)

# 1. Start Spark
spark = SparkSession.builder \
    .appName("FoodFusion Analytics") \
    .master("local[2]") \
    .config("spark.driver.memory", "512m") \
    .config("spark.ui.enabled", "false") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

# 2. Read PostgreSQL extracted data
df = spark.read.csv(
    "orders.csv",
    header=True,
    inferSchema=True
)

print("\n========== ORIGINAL DATA ==========")
df.show(5)

# 3. Data cleaning
df = df.dropDuplicates(["order_id"])
df = df.dropna(subset=["order_id", "total_amount"])

print("\n========== CLEANED DATA ==========")
print("Total records:", df.count())

# 4. Total revenue
print("\n========== TOTAL REVENUE ==========")

df.select(
    sum("total_amount").alias("total_revenue")
).show()

# 5. Revenue by restaurant
print("\n========== RESTAURANT REVENUE ==========")

df.groupBy("restaurant_id") \
    .agg(
        sum("total_amount").alias("total_revenue"),
        count("order_id").alias("total_orders"),
        avg("total_amount").alias("average_order_value")
    ) \
    .orderBy(col("total_revenue").desc()) \
    .show(10)

# 6. Monthly revenue
print("\n========== MONTHLY REVENUE ==========")

df.groupBy(
    year("order_date").alias("year"),
    month("order_date").alias("month")
).agg(
    sum("total_amount").alias("monthly_revenue")
).orderBy("year", "month").show()

# 7. Order status analysis
print("\n========== ORDER STATUS ANALYSIS ==========")

df.groupBy("order_status") \
    .agg(count("order_id").alias("total_orders")) \
    .show()

# 8. Stop Spark
spark.stop()