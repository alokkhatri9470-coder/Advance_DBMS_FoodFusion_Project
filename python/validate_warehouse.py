import psycopg
from getpass import getpass

# ==========================================
# 1. CONNECT TO DATABASE
# ==========================================

password = getpass("Enter PostgreSQL password: ")

conn = psycopg.connect(
    host="localhost",
    port=5432,
    dbname="foodfusion",
    user="postgres",
    password=password
)

cur = conn.cursor()

print("\n========== FOODFUSION DATA VALIDATION ==========")


# ==========================================
# 2. RECORD COUNT VALIDATION
# ==========================================

print("\n========== RECORD COUNT VALIDATION ==========")

checks = [
    ("Customers", "public.customers", "warehouse.dim_customer"),
    ("Restaurants", "public.restaurants", "warehouse.dim_restaurant"),
    ("Orders", "public.orders", "warehouse.fact_orders")
]

for name, source, warehouse in checks:

    cur.execute(f"SELECT COUNT(*) FROM {source}")
    source_count = cur.fetchone()[0]

    cur.execute(f"SELECT COUNT(*) FROM {warehouse}")
    warehouse_count = cur.fetchone()[0]

    status = "PASS" if source_count == warehouse_count else "FAIL"

    print(
        f"{name}: Source={source_count}, "
        f"Warehouse={warehouse_count} --> {status}"
    )


# ==========================================
# 3. REVENUE VALIDATION
# ==========================================

print("\n========== REVENUE VALIDATION ==========")

cur.execute("""
    SELECT COALESCE(SUM(total_amount), 0)
    FROM public.orders;
""")

source_revenue = cur.fetchone()[0]

cur.execute("""
    SELECT COALESCE(SUM(total_amount), 0)
    FROM warehouse.fact_orders;
""")

warehouse_revenue = cur.fetchone()[0]

revenue_status = (
    "PASS" if source_revenue == warehouse_revenue else "FAIL"
)

print("Source Revenue:", source_revenue)
print("Warehouse Revenue:", warehouse_revenue)
print("Revenue Consistency:", revenue_status)


# ==========================================
# 4. DUPLICATE FACT VALIDATION
# ==========================================

print("\n========== DUPLICATE VALIDATION ==========")

cur.execute("""
    SELECT COUNT(*)
    FROM (
        SELECT order_id
        FROM warehouse.fact_orders
        GROUP BY order_id
        HAVING COUNT(*) > 1
    ) duplicates;
""")

duplicate_count = cur.fetchone()[0]

print("Duplicate Orders:", duplicate_count)
print("Status:", "PASS" if duplicate_count == 0 else "FAIL")


# ==========================================
# 5. MISSING CUSTOMER REFERENCES
# ==========================================

print("\n========== CUSTOMER REFERENCE VALIDATION ==========")

cur.execute("""
    SELECT COUNT(*)
    FROM warehouse.fact_orders f
    LEFT JOIN warehouse.dim_customer c
        ON f.customer_key = c.customer_key
    WHERE c.customer_key IS NULL;
""")

missing_customers = cur.fetchone()[0]

print("Missing Customer References:", missing_customers)
print(
    "Status:",
    "PASS" if missing_customers == 0 else "FAIL"
)


# ==========================================
# 6. MISSING RESTAURANT REFERENCES
# ==========================================

print("\n========== RESTAURANT REFERENCE VALIDATION ==========")

cur.execute("""
    SELECT COUNT(*)
    FROM warehouse.fact_orders f
    LEFT JOIN warehouse.dim_restaurant r
        ON f.restaurant_key = r.restaurant_key
    WHERE r.restaurant_key IS NULL;
""")

missing_restaurants = cur.fetchone()[0]

print("Missing Restaurant References:", missing_restaurants)
print(
    "Status:",
    "PASS" if missing_restaurants == 0 else "FAIL"
)


# ==========================================
# 7. ORDER STATUS VALIDATION
# ==========================================

print("\n========== ORDER STATUS VALIDATION ==========")

cur.execute("""
    SELECT COUNT(*)
    FROM public.orders o
    LEFT JOIN warehouse.dim_order_status s
        ON o.order_status = s.order_status
    WHERE s.status_key IS NULL;
""")

missing_statuses = cur.fetchone()[0]

print("Missing Order Statuses:", missing_statuses)
print(
    "Status:",
    "PASS" if missing_statuses == 0 else "FAIL"
)


# ==========================================
# 8. DATE DIMENSION VALIDATION
# ==========================================

print("\n========== DATE VALIDATION ==========")

cur.execute("""
    SELECT COUNT(*)
    FROM public.orders o
    LEFT JOIN warehouse.dim_date d
        ON o.order_date::date = d.full_date
    WHERE d.date_key IS NULL;
""")

missing_dates = cur.fetchone()[0]

print("Missing Order Dates:", missing_dates)
print(
    "Status:",
    "PASS" if missing_dates == 0 else "FAIL"
)


# ==========================================
# 9. FINAL SUMMARY
# ==========================================

failed_checks = sum([
    source_count != warehouse_count
    for name, source, warehouse in checks
]) + sum([
    revenue_status == "FAIL",
    duplicate_count != 0,
    missing_customers != 0,
    missing_restaurants != 0,
    missing_statuses != 0,
    missing_dates != 0
])

print("\n========== FINAL VALIDATION SUMMARY ==========")

if failed_checks == 0:
    print("ALL VALIDATION CHECKS PASSED!")
else:
    print("VALIDATION FAILED!")
    print("Failed checks:", failed_checks)

cur.close()
conn.close()

print("\nDatabase connection closed.")