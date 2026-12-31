
import os
import sys
from getpass import getpass

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession


# Start Spark
spark = SparkSession.builder \
    .appName("FoodFusion JDBC Test") \
    .master("local[2]") \
    .config("spark.driver.memory", "512m") \
    .config("spark.ui.enabled", "false") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")

# PostgreSQL configuration
url = "jdbc:postgresql://localhost:5432/foodfusion"

properties = {
    "user": "postgres",
    "password": getpass("Enter PostgreSQL password: "),
    "driver": "org.postgresql.Driver"
}

# Read orders directly from PostgreSQL
df = spark.read.jdbc(
    url=url,
    table="public.orders",
    properties=properties
)

print("\nPostgreSQL JDBC connection successful!")

print("Total orders:", df.count())

df.show(5)

spark.stop()
