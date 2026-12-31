import pandas as pd
from postgres_connection import get_postgres_connection

conn = get_postgres_connection()

try:
    query = """
    SELECT
        da.assignment_id,
        da.order_id,
        da.partner_id,
        da.assignment_status,
        da.assigned_at,
        da.delivered_at,
        dp.full_name AS partner_name,
        r.city
    FROM public.delivery_assignments da
    JOIN public.orders o
        ON da.order_id = o.order_id
    JOIN public.delivery_partners dp
        ON da.partner_id = dp.partner_id
    JOIN public.restaurants r
        ON o.restaurant_id = r.restaurant_id;
    """

    df = pd.read_sql_query(query, conn)

    df.to_csv(
        "delivery_assignments.csv",
        index=False
    )

    print("Delivery data extracted successfully!")
    print("Total records:", len(df))
    print("\nDelivery status distribution:")
    print(df["assignment_status"].value_counts())

finally:
    conn.close()