
import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, sum, avg, round, desc, when
)

# Initialize Spark
spark = (
    SparkSession.builder
    .appName("FoodFusion Restaurant Analytics")
    .master("local[2]")
    .config("spark.driver.memory", "512m")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    # Load restaurant data
    df = spark.read.csv(
        "restaurant_orders.csv",
        header=True,
        inferSchema=True
    )

    print("\n========== RESTAURANT DATA ==========")
    print("Total extracted records:", df.count())
    print("Unique restaurants:",
          df.select("restaurant_id").distinct().count())

    # Convert total_amount to numeric
    df = df.withColumn(
        "total_amount",
        col("total_amount").cast("double")
    )

    # Restaurant-wise overall performance
    print("\n========== RESTAURANT PERFORMANCE ==========")

    restaurant_performance = df.groupBy(
    "restaurant_id",
    "restaurant_name",
    "city"
    ).agg(
        count("order_id").alias("total_orders"),

        round(
            sum(
                when(
                    col("order_status") == "delivered",
                    col("total_amount")
                ).otherwise(0)
            ), 2
        ).alias("delivered_revenue")
    )

    restaurant_performance.orderBy(
        desc("delivered_revenue")
    ).show(25, truncate=False)

    # Delivered-order analytics
    delivered = df.filter(
        col("order_status") == "delivered"
    )

    print("\n========== TOP 10 RESTAURANTS BY REVENUE ==========")

    top_restaurants = delivered.groupBy(
        "restaurant_id",
        "restaurant_name",
        "city"
    ).agg(
        count("order_id").alias("delivered_orders"),
        round(sum("total_amount"), 2).alias("total_revenue"),
        round(avg("total_amount"), 2).alias("average_order_value")
    ).orderBy(
        desc("total_revenue")
    )

    top_restaurants.show(10, truncate=False)

    # Order status distribution
    print("\n========== ORDER STATUS DISTRIBUTION ==========")

    df.groupBy("order_status").count().show()

finally:
    spark.stop()