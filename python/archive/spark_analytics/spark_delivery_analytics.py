import os
import sys

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    count,
    avg,
    min,
    max,
    round,
    col,
    unix_timestamp
)

# Create Spark session
spark = (
    SparkSession.builder
    .appName("FoodFusion Delivery Analytics")
    .master("local[2]")
    .config("spark.driver.memory", "512m")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    # Read CSV
    df = spark.read.csv(
        "delivery_assignments.csv",
        header=True,
        inferSchema=True
    )

    print("\n========== DELIVERY DATA ==========")
    print("Total records:", df.count())

    # Calculate delivery duration
    df = df.withColumn(
        "delivery_minutes",
        (
            unix_timestamp("delivered_at")
            - unix_timestamp("assigned_at")
        ) / 60
    )

    # Overall delivery analytics
    print("\n========== SPARK DELIVERY ANALYTICS ==========")

    df.filter(
        col("assignment_status") == "delivered"
    ).agg(
        count("*").alias("total_deliveries"),
        round(avg("delivery_minutes"), 2).alias("average_minutes"),
        round(min("delivery_minutes"), 2).alias("minimum_minutes"),
        round(max("delivery_minutes"), 2).alias("maximum_minutes")
    ).show()

    # Delivery status distribution
    print("\n========== DELIVERY STATUS ==========")

    df.groupBy("assignment_status") \
        .count() \
        .show()
    
    # ======================================
    # DELIVERY PARTNER PERFORMANCE
    # ======================================

    print("\n========== PARTNER PERFORMANCE ==========")

    df.filter(
        col("assignment_status") == "delivered"
    ).groupBy(
        "partner_id", "partner_name"
    ).agg(
        count("*").alias("total_deliveries"),
        round(avg("delivery_minutes"), 2).alias("average_minutes")
    ).orderBy(
        col("average_minutes").asc()
    ).show(60, truncate=False)


    # ======================================
    #    CITY-WISE DELIVERY PERFORMANCE
    # ======================================

    print("\n========== CITY-WISE PERFORMANCE ==========")

    df.filter(
        col("assignment_status") == "delivered"
    ).groupBy(
        "city"
    ).agg(
       count("*").alias("total_deliveries"),
       round(avg("delivery_minutes"), 2).alias("average_minutes"),
        round(min("delivery_minutes"), 2).alias("fastest_delivery"),
        round(max("delivery_minutes"), 2).alias("slowest_delivery")
    ).orderBy(
        col("average_minutes").asc()
    ).show(truncate=False)
    

finally:
    spark.stop()