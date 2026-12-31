import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, sum, avg, round,
    date_format, to_timestamp, desc
)

spark = (
    SparkSession.builder
    .appName("FoodFusion Monthly Sales Analytics")
    .master("local[2]")
    .config("spark.driver.memory", "512m")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    # Load existing restaurant data
    df = spark.read.csv(
        "restaurant_orders.csv",
        header=True,
        inferSchema=True
    )

    print("\n========== SALES DATA ==========")
    print("Total records:", df.count())

    # Convert order date into timestamp
    df = df.withColumn(
        "order_date",
        to_timestamp(col("order_date"))
    )

    # Consider delivered orders only
    delivered = df.filter(
        col("order_status") == "delivered"
    )

    # Extract year and month
    delivered = delivered.withColumn(
        "sales_month",
        date_format(col("order_date"), "yyyy-MM")
    )

    # Monthly sales analysis
    monthly_sales = delivered.groupBy(
        "sales_month"
    ).agg(
        count("order_id").alias("total_orders"),
        round(sum("total_amount"), 2).alias("monthly_revenue"),
        round(avg("total_amount"), 2).alias("average_order_value")
    ).orderBy("sales_month")

    print("\n========== MONTHLY SALES ANALYTICS ==========")
    monthly_sales.show(100, truncate=False)

    # Highest revenue month
    print("\n========== HIGHEST REVENUE MONTH ==========")

    monthly_sales.orderBy(
        desc("monthly_revenue")
    ).show(1, truncate=False)

    # Overall sales summary
    print("\n========== OVERALL SALES SUMMARY ==========")

    delivered.select(
        count("order_id").alias("total_delivered_orders"),
        round(sum("total_amount"), 2).alias("total_revenue"),
        round(avg("total_amount"), 2).alias("average_order_value")
    ).show()

finally:
    spark.stop()