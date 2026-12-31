import pandas as pd
from postgres_connection import get_postgres_connection

conn = get_postgres_connection()

try:
    query = """
        SELECT
            c.customer_id,
            c.full_name,
            c.created_at,
            o.order_id,
            o.order_status,
            o.total_amount,
            o.order_date
        FROM public.customers c
        LEFT JOIN public.orders o
            ON c.customer_id = o.customer_id
        ORDER BY c.customer_id;
    """

    df = pd.read_sql_query(query, conn)

    df.to_csv(
        "customer_orders.csv",
        index=False
    )

    print("\nCustomer data extracted successfully!")
    print("Total records:", len(df))
    print("Unique customers:", df["customer_id"].nunique())

    print("\nCustomer order status distribution:")
    print(df["order_status"].value_counts(dropna=False))

finally:
    conn.close()