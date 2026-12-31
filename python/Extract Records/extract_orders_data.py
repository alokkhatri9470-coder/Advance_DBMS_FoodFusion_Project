import psycopg
import pandas as pd

from postgres_connection import get_postgres_connection

conn = get_postgres_connection()

query = """
SELECT
    order_id,
    customer_id,
    restaurant_id,
    total_amount,
    order_date,
    order_status
FROM orders;
"""

df = pd.read_sql(query, conn)

df.to_csv("orders.csv", index=False)

print("PostgreSQL data extracted successfully!")
print("Total records:", len(df))
print(df.head())

conn.close()