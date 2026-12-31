import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, sum, avg, round, desc
)

spark = (
    SparkSession.builder
    .appName("FoodFusion City Sales Analytics")
    .master("local[2]")
    .config("spark.driver.memory", "512m")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    # Load city sales data
    df = spark.read.csv(
        "city_sales_data.csv",
        header=True,
        inferSchema=True
    )

    print("\n========== CITY SALES DATA ==========")
    print("Total records:", df.count())
    print("Unique cities:", df.select("city").distinct().count())

    # Convert amount to numeric
    df = df.withColumn(
        "total_amount",
        col("total_amount").cast("double")
    )

    # Keep delivered orders only
    delivered = df.filter(
        col("order_status") == "delivered"
    )

    # City-wise sales analytics
    city_performance = delivered.groupBy(
        "city"
    ).agg(
        count("order_id").alias("delivered_orders"),
        round(sum("total_amount"), 2).alias("total_revenue"),
        round(avg("total_amount"), 2).alias("average_order_value"),
        count("restaurant_id").alias("restaurant_order_records")
    ).orderBy(
        desc("total_revenue")
    )

    print("\n========== CITY-WISE SALES PERFORMANCE ==========")
    city_performance.show(truncate=False)

    # Number of distinct restaurants per city
    print("\n========== RESTAURANTS PER CITY ==========")

    df.select(
        "city", "restaurant_id"
    ).distinct().groupBy(
        "city"
    ).agg(
        count("restaurant_id").alias("total_restaurants")
    ).show()

    # Overall summary
    print("\n========== OVERALL SALES SUMMARY ==========")

    delivered.select(
        count("order_id").alias("total_delivered_orders"),
        round(sum("total_amount"), 2).alias("total_revenue")
    ).show()

finally:
    spark.stop()