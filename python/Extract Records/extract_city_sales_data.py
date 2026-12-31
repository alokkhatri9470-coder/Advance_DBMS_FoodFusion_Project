import pandas as pd
from postgres_connection import get_postgres_connection

conn = get_postgres_connection()

try:
    query = """
        SELECT
            r.city,
            r.restaurant_id,
            r.restaurant_name,
            o.order_id,
            o.order_status,
            o.total_amount,
            o.order_date
        FROM public.restaurants r
        LEFT JOIN public.orders o
            ON r.restaurant_id = o.restaurant_id
        ORDER BY r.city, r.restaurant_id;
    """

    df = pd.read_sql_query(query, conn)

    df.to_csv("city_sales_data.csv", index=False)

    print("\nCity sales data extracted successfully!")
    print("Total extracted records:", len(df))
    print("Unique cities:", df["city"].nunique())
    print("\nRecords by city:")
    print(df.groupby("city").size())

finally:
    conn.close()