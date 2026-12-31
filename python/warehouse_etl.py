import os
import sys

from dotenv import load_dotenv

load_dotenv()

# Ensure Spark uses the active Python interpreter
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    to_date,
    lit,
    broadcast
    
)

from postgres_connection import get_postgres_connection


# ==========================================
# 1. CONFIGURATION
# ==========================================

HOST = os.getenv("POSTGRES_HOST", "localhost")
PORT = os.getenv("POSTGRES_PORT", "5432")
DATABASE = os.getenv("POSTGRES_DB", "foodfusion")
USER = os.getenv("POSTGRES_USER", "postgres")
PASSWORD = os.getenv("POSTGRES_PASSWORD")

if not PASSWORD:
    raise ValueError("POSTGRES_PASSWORD is missing from .env")

JDBC_URL = f"jdbc:postgresql://{HOST}:{PORT}/{DATABASE}"

JDBC_PROPERTIES = {
    "user": USER,
    "password": PASSWORD,
    "driver": "org.postgresql.Driver",
    "fetchsize": "1000"
}

STAGING_TABLE = "warehouse.etl_fact_orders_stage"


# ==========================================
# 2. START SPARK
# ==========================================

spark = (
    SparkSession.builder
    .appName("FoodFusion Warehouse ETL")
    .master("local[2]")
    .config("spark.driver.memory", "512m")
    .config("spark.sql.shuffle.partitions", "2")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)

spark.sparkContext.setLogLevel("ERROR")

conn = None


try:

    print("\n========== FOODFUSION ETL STARTED ==========")

    # ==========================================
    # 3. CONNECT TO POSTGRESQL
    # ==========================================

    print("\n========== DATABASE CONNECTION ==========")

    conn = get_postgres_connection()

    if conn is None:
        raise RuntimeError("PostgreSQL connection failed.")

    print("Database connection established.")

    # ==========================================
    # 4. SYNCHRONIZE WAREHOUSE DIMENSIONS
    # ==========================================

    print("\n========== DIMENSION SYNCHRONIZATION ==========")

    # Keep existing surrogate keys. Insert new dimension members and
    # refresh descriptive attributes for existing natural keys.
    with conn.transaction():
        with conn.cursor() as cur:

            cur.execute("""
                INSERT INTO warehouse.dim_customer
                    (customer_id, customer_name, registration_date)
                SELECT
                    customer_id,
                    full_name,
                    created_at::date
                FROM public.customers
                ON CONFLICT (customer_id)
                DO UPDATE SET
                    customer_name = EXCLUDED.customer_name,
                    registration_date = EXCLUDED.registration_date;
            """)
            print("Customer dimension synchronized.")

            cur.execute("""
                INSERT INTO warehouse.dim_restaurant
                    (restaurant_id, restaurant_name, city, is_active)
                SELECT
                    restaurant_id,
                    restaurant_name,
                    city,
                    is_active
                FROM public.restaurants
                ON CONFLICT (restaurant_id)
                DO UPDATE SET
                    restaurant_name = EXCLUDED.restaurant_name,
                    city = EXCLUDED.city,
                    is_active = EXCLUDED.is_active;
            """)
            print("Restaurant dimension synchronized.")

            # date_key has no identity/default in this schema, so allocate
            # new keys after the current maximum while preserving old keys.
            cur.execute("LOCK TABLE warehouse.dim_date IN EXCLUSIVE MODE;")
            cur.execute("""
                WITH bounds AS (
                    SELECT
                        MIN(order_date::date) AS min_date,
                        MAX(order_date::date) AS max_date
                    FROM public.orders
                    WHERE order_date IS NOT NULL
                ),
                calendar_dates AS (
                    SELECT generated_date::date AS full_date
                    FROM bounds
                    CROSS JOIN LATERAL GENERATE_SERIES(
                        bounds.min_date,
                        bounds.max_date,
                        INTERVAL '1 day'
                    ) AS generated_date
                    WHERE bounds.min_date IS NOT NULL
                ),
                missing_dates AS (
                    SELECT c.full_date
                    FROM calendar_dates c
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM warehouse.dim_date d
                        WHERE d.full_date = c.full_date
                    )
                ),
                numbered_dates AS (
                    SELECT
                        full_date,
                        ROW_NUMBER() OVER (ORDER BY full_date) AS row_num
                    FROM missing_dates
                ),
                max_key AS (
                    SELECT COALESCE(MAX(date_key), 0) AS current_max
                    FROM warehouse.dim_date
                )
                INSERT INTO warehouse.dim_date (
                    date_key, full_date, day, month,
                    month_name, quarter, year
                )
                SELECT
                    (m.current_max + n.row_num)::integer,
                    n.full_date,
                    EXTRACT(DAY FROM n.full_date)::integer,
                    EXTRACT(MONTH FROM n.full_date)::integer,
                    TRIM(TO_CHAR(n.full_date, 'Month')),
                    EXTRACT(QUARTER FROM n.full_date)::integer,
                    EXTRACT(YEAR FROM n.full_date)::integer
                FROM numbered_dates n
                CROSS JOIN max_key m
                ORDER BY n.full_date;
            """)
            print("Date dimension synchronized.")

            cur.execute("""
                INSERT INTO warehouse.dim_order_status (order_status)
                SELECT DISTINCT order_status
                FROM public.orders
                WHERE order_status IS NOT NULL
                ON CONFLICT (order_status) DO NOTHING;
            """)
            print("Order-status dimension synchronized.")

    print("All warehouse dimensions synchronized successfully.")

    # ==========================================
    # 5. EXTRACT OPERATIONAL ORDERS
    # ==========================================

    print("\n========== DATA EXTRACTION ==========")

    orders_df = spark.read.jdbc(
        url=JDBC_URL,
        table="public.orders",
        properties=JDBC_PROPERTIES
    )

    orders_df = orders_df.select(
        "order_id",
        "customer_id",
        "restaurant_id",
        "order_date",
        "order_status",
        "total_amount"
    )

    orders_df = orders_df.withColumn(
        "order_date",
        to_date("order_date")
    )

    source_count = orders_df.count()

    print("Operational orders extracted:", source_count)

    # ==========================================
    # 6. EXTRACT WAREHOUSE DIMENSIONS
    # ==========================================

    print("\n========== DIMENSION EXTRACTION ==========")

    customer_dim = spark.read.jdbc(
        url=JDBC_URL,
        table="warehouse.dim_customer",
        properties=JDBC_PROPERTIES
    ).select(
        "customer_id",
        "customer_key"
    )

    restaurant_dim = spark.read.jdbc(
        url=JDBC_URL,
        table="warehouse.dim_restaurant",
        properties=JDBC_PROPERTIES
    ).select(
        "restaurant_id",
        "restaurant_key"
    )

    date_dim = spark.read.jdbc(
        url=JDBC_URL,
        table="warehouse.dim_date",
        properties=JDBC_PROPERTIES
    ).select(
        "full_date",
        "date_key"
    )

    status_dim = spark.read.jdbc(
        url=JDBC_URL,
        table="warehouse.dim_order_status",
        properties=JDBC_PROPERTIES
    ).select(
        "order_status",
        "status_key"
    )

    # ==========================================
    # 7. TRANSFORM AND MAP SURROGATE KEYS
    # ==========================================

    print("\n========== DATA TRANSFORMATION ==========")

    facts_df = (
        orders_df

        .join(
            broadcast(customer_dim),
            "customer_id",
            "left"
        )

        .join(
            broadcast(restaurant_dim),
            "restaurant_id",
            "left"
        )

        .join(
            broadcast(date_dim),
            orders_df.order_date == date_dim.full_date,
            "left"
        )

        .join(
            broadcast(status_dim),
            "order_status",
            "left"
        )

        .select(
            orders_df.order_id,
            customer_dim.customer_key,
            restaurant_dim.restaurant_key,
            date_dim.date_key,
            status_dim.status_key,

            orders_df.total_amount
                .cast("decimal(12,2)")
                .alias("total_amount")
        )

        .withColumn(
            "order_count",
            lit(1)
        )
    )

    # ==========================================
    # 8. DATA QUALITY VALIDATION
    # ==========================================

    print("\n========== DATA QUALITY VALIDATION ==========")

    invalid_count = facts_df.filter(
        col("customer_key").isNull()
        | col("restaurant_key").isNull()
        | col("date_key").isNull()
        | col("status_key").isNull()
        | col("total_amount").isNull()
        | (col("total_amount") < 0)
    ).count()

    if invalid_count > 0:

        raise RuntimeError(
            f"{invalid_count} records contain missing dimension keys, "
            "NULL amounts, or negative amounts. "
            "ETL loading cancelled."
        )

    print("Dimension key validation passed.")
    print("Amount validation passed.")

    transformed_count = facts_df.count()

    print("Transformed fact records:", transformed_count)

    if transformed_count != source_count:

        raise RuntimeError(
            "Source and transformed record counts do not match."
        )

    print("Source and transformed counts match.")

    # ==========================================
    # 9. CREATE STAGING TABLE
    # ==========================================

    print("\n========== STAGING TABLE ==========")

    with conn.cursor() as cur:

        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            warehouse.etl_fact_orders_stage (

                order_id INTEGER,
                customer_key INTEGER,
                restaurant_key INTEGER,
                date_key INTEGER,
                status_key INTEGER,
                total_amount NUMERIC,
                order_count INTEGER

            );
        """)

        cur.execute("""
            TRUNCATE TABLE
            warehouse.etl_fact_orders_stage;
        """)

    conn.commit()

    print("Staging table created/prepared.")
    print("Previous staging records cleared.")

    # ==========================================
    # 10. LOAD DATA INTO STAGING TABLE
    # ==========================================

    print("\n========== STAGING LOAD ==========")

    facts_df.write.jdbc(
        url=JDBC_URL,
        table=STAGING_TABLE,
        mode="append",
        properties={
            **JDBC_PROPERTIES,
            "batchsize": "1000"
        }
    )

    print("Spark staging load completed.")

    # ==========================================
    # 11. VALIDATE STAGING TABLE
    # ==========================================

    print("\n========== STAGING VALIDATION ==========")

    with conn.cursor() as cur:

        cur.execute("""
            SELECT COUNT(*)
            FROM warehouse.etl_fact_orders_stage;
        """)

        staging_count = cur.fetchone()[0]

        print("Staging records:", staging_count)

        if staging_count != source_count:

            raise RuntimeError(
                f"Staging count mismatch. "
                f"Expected: {source_count}, "
                f"Found: {staging_count}"
            )

        # Check duplicate order IDs

        cur.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT order_id
                FROM warehouse.etl_fact_orders_stage
                GROUP BY order_id
                HAVING COUNT(*) > 1
            ) duplicates;
        """)

        duplicate_count = cur.fetchone()[0]

        print("Duplicate order IDs:", duplicate_count)

        if duplicate_count > 0:

            raise RuntimeError(
                "Duplicate order IDs detected in staging table."
            )

        print("Staging validation passed.")

# IMPORTANT:
# Commit the implicit transaction created
# during staging validation.

        conn.commit()

        print("Staging validation committed successfully.")

    # ==========================================
    # 12. MERGE INTO FACT TABLE
    # ==========================================

    print("\n========== FACT TABLE LOAD ==========")

    with conn.transaction():

        with conn.cursor() as cur:

            cur.execute("""
                INSERT INTO warehouse.fact_orders (

                    order_id,
                    customer_key,
                    restaurant_key,
                    date_key,
                    status_key,
                    total_amount,
                    order_count

                )

                SELECT

                    order_id,
                    customer_key,
                    restaurant_key,
                    date_key,
                    status_key,
                    total_amount,
                    order_count

                FROM warehouse.etl_fact_orders_stage

                ON CONFLICT (order_id)

                DO UPDATE SET

                    customer_key = EXCLUDED.customer_key,
                    restaurant_key = EXCLUDED.restaurant_key,
                    date_key = EXCLUDED.date_key,
                    status_key = EXCLUDED.status_key,
                    total_amount = EXCLUDED.total_amount,
                    order_count = EXCLUDED.order_count;
            """)

            print("Fact table merge completed.")

    # ==========================================
    # 13. WAREHOUSE VERIFICATION
    # ==========================================

    print("\n========== WAREHOUSE VERIFICATION ==========")

    with conn.cursor() as cur:

        # Display dimension and fact counts

        for table in [
            "dim_customer",
            "dim_restaurant",
            "dim_date",
            "dim_order_status",
            "fact_orders",
            "etl_fact_orders_stage"
        ]:

            cur.execute(
                f"SELECT COUNT(*) FROM warehouse.{table};"
            )

            count = cur.fetchone()[0]

            print(f"{table}: {count:,} records")

        # Check missing fact records

        cur.execute("""
            SELECT COUNT(*)

            FROM public.orders o

            LEFT JOIN warehouse.fact_orders f
                ON o.order_id = f.order_id

            WHERE f.order_id IS NULL;
        """)

        missing = cur.fetchone()[0]

        print("Missing fact records:", missing)

        if missing != 0:

            raise RuntimeError(
                "Warehouse verification failed: "
                "Missing fact records detected."
            )

        # Check exact fact table count

        cur.execute("""
            SELECT COUNT(*)
            FROM warehouse.fact_orders;
        """)

        fact_count = cur.fetchone()[0]

        print("Total fact records:", fact_count)

        if fact_count != source_count:

            raise RuntimeError(
                f"Fact table count mismatch. "
                f"Expected: {source_count}, "
                f"Found: {fact_count}"
            )

    print("\nWarehouse verification passed.")

    # ==========================================
    # 14. ETL COMPLETION
    # ==========================================

    print("\n==========================================")
    print("FOODFUSION ETL COMPLETED SUCCESSFULLY")
    print("==========================================")

    print("Source orders:", source_count)
    print("Transformed records:", transformed_count)
    print("Staging records:", staging_count)
    print("Fact table records:", fact_count)
    print("Missing fact records:", missing)

finally:

    # ==========================================
    # 15. CLEANUP
    # ==========================================

    if conn:
        conn.close()

    spark.stop()

    print("\nSpark session stopped.")
    print("Database connection closed.")