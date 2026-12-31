import pandas as pd
from postgres_connection import get_postgres_connection

conn = get_postgres_connection()

try:
    query = """
        SELECT
            r.restaurant_id,
            r.restaurant_name,
            r.city,
            r.is_active,
            o.order_id,
            o.order_status,
            o.total_amount,
            o.order_date
        FROM public.restaurants r
        LEFT JOIN public.orders o
            ON r.restaurant_id = o.restaurant_id
        ORDER BY r.restaurant_id;
    """

    df = pd.read_sql_query(query, conn)

    df.to_csv(
        "restaurant_orders.csv",
        index=False
    )

    print("\nRestaurant data extracted successfully!")
    print("Total extracted records:", len(df))
    print("Unique restaurants:", df["restaurant_id"].nunique())

    print("\nOrder status distribution:")
    print(df["order_status"].value_counts(dropna=False))

finally:
    conn.close()