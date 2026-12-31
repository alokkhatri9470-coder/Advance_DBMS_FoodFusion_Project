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
    .appName("FoodFusion Customer Analytics")
    .master("local[2]")
    .config("spark.driver.memory", "512m")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

try:
    # Load customer data
    df = spark.read.csv(
        "customer_orders.csv",
        header=True,
        inferSchema=True
    )

    print("\n========== CUSTOMER DATA ==========")
    print("Total extracted records:", df.count())
    print("Unique customers:", df.select("customer_id").distinct().count())

    # Select completed purchases only
    delivered = df.filter(
        col("order_status") == "delivered"
    )

    # Customer spending analysis
    customer_spending = delivered.groupBy(
        "customer_id", "full_name"
    ).agg(
        count("order_id").alias("total_orders"),
        round(sum("total_amount"), 2).alias("total_spending"),
        round(avg("total_amount"), 2).alias("average_order_value")
    )

    print("\n========== CUSTOMER BEHAVIOR ANALYTICS ==========")

    print("Customers with completed orders:",
          customer_spending.count())

    print("Total completed orders:", delivered.count())

    print("Total customer spending:",
          delivered.agg(round(sum("total_amount"), 2)).first()[0])

    print("\n========== TOP 10 CUSTOMERS ==========")

    customer_spending.orderBy(
        desc("total_spending")
    ).show(10, truncate=False)

    # Customer order status distribution
    print("\n========== ORDER STATUS DISTRIBUTION ==========")

    df.groupBy("order_status").count().show()

finally:
    spark.stop()