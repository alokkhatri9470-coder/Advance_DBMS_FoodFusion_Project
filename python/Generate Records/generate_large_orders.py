import random
from datetime import datetime, timedelta
from decimal import Decimal

from postgres_connection import get_postgres_connection


# =====================================================
# CONFIGURATION
# =====================================================

TARGET_ORDERS = 101000
BATCH_SIZE = 1000
RUN_NAME = "foodfusion_100k_v1"

random.seed(42)


# =====================================================
# BULK INSERT HELPER
# =====================================================

def bulk_insert(cursor, table, columns, rows):

    if not rows:
        return

    placeholders = ", ".join(["%s"] * len(columns))

    sql = f"""
        INSERT INTO {table} ({", ".join(columns)})
        VALUES ({placeholders})
    """

    cursor.executemany(sql, rows)


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def choose_payment_method():

    return random.choice([
        "cash",
        "card",
        "wallet"
    ])


def generate_order_status():

    statuses = [
        "delivered",
        "cancelled",
        "pending",
        "confirmed",
        "preparing",
        "ready",
        "picked_up"
    ]

    weights = [
        84.8,
        7.0,
        3.0,
        2.0,
        1.5,
        1.5,
        0.2
    ]

    return random.choices(
        statuses,
        weights=weights,
        k=1
    )[0]


def generate_order_date(customer_created_at):

    now = datetime.now()

    start_date = now - timedelta(days=365)

    if customer_created_at and customer_created_at > start_date:
        start_date = customer_created_at

    if start_date > now:
        start_date = now

    difference = int(
        (now - start_date).total_seconds()
    )

    if difference <= 0:
        return now

    return start_date + timedelta(
        seconds=random.randint(0, difference)
    )


# =====================================================
# LOAD REFERENCE DATA
# =====================================================

def load_reference_data(cursor):

    print("\nLoading reference data...")

    # -----------------------------------------------
    # CUSTOMERS AND DEFAULT ADDRESSES
    # -----------------------------------------------

    cursor.execute("""
        SELECT
            c.customer_id,
            c.created_at,
            a.address_id,
            a.city
        FROM customers c
        JOIN addresses a
            ON c.customer_id = a.customer_id
        WHERE a.is_default = TRUE
    """)

    customer_rows = cursor.fetchall()

    customers_by_city = {}

    for customer_id, created_at, address_id, city in customer_rows:

        city_key = city.strip().lower()

        customers_by_city.setdefault(
            city_key, []
        ).append({

            "customer_id": customer_id,
            "created_at": created_at,
            "address_id": address_id

        })

    # -----------------------------------------------
    # ACTIVE RESTAURANTS
    # -----------------------------------------------

    cursor.execute("""
        SELECT
            restaurant_id,
            city
        FROM restaurants
        WHERE is_active = TRUE
    """)

    restaurant_rows = cursor.fetchall()

    restaurants_by_city = {}

    for restaurant_id, city in restaurant_rows:

        city_key = city.strip().lower()

        restaurants_by_city.setdefault(
            city_key, []
        ).append(restaurant_id)

    # -----------------------------------------------
    # AVAILABLE MENU ITEMS
    # -----------------------------------------------

    cursor.execute("""
        SELECT
            item_id,
            restaurant_id,
            item_name,
            price
        FROM menu_items
        WHERE is_available = TRUE
    """)

    menu_rows = cursor.fetchall()

    menu_by_restaurant = {}

    for item_id, restaurant_id, item_name, price in menu_rows:

        menu_by_restaurant.setdefault(
            restaurant_id, []
        ).append({

            "item_id": item_id,
            "item_name": item_name,
            "price": Decimal(str(price))

        })

    # -----------------------------------------------
    # AVAILABLE DELIVERY PARTNERS
    # -----------------------------------------------

    cursor.execute("""
        SELECT partner_id
        FROM delivery_partners
        WHERE is_available = TRUE
    """)

    available_partners = [
        row[0] for row in cursor.fetchall()
    ]

    # -----------------------------------------------
    # VALIDATION
    # -----------------------------------------------

    valid_cities = (
        set(customers_by_city.keys())
        & set(restaurants_by_city.keys())
    )

    if not valid_cities:
        raise RuntimeError(
            "No matching customer and restaurant cities."
        )

    if not menu_by_restaurant:
        raise RuntimeError(
            "No available menu items found."
        )

    print(
        "Customers loaded:",
        sum(len(v) for v in customers_by_city.values())
    )

    print(
        "Restaurants loaded:",
        sum(len(v) for v in restaurants_by_city.values())
    )

    print(
        "Menu items loaded:",
        sum(len(v) for v in menu_by_restaurant.values())
    )

    print(
        "Available delivery partners:",
        len(available_partners)
    )

    return (
        customers_by_city,
        restaurants_by_city,
        menu_by_restaurant,
        available_partners,
        valid_cities
    )


# =====================================================
# GENERATE ONE ORDER
# =====================================================

def generate_one_order(
    customers_by_city,
    restaurants_by_city,
    menu_by_restaurant,
    valid_cities
):

    city = random.choice(list(valid_cities))

    customer = random.choice(
        customers_by_city[city]
    )

    restaurant_id = random.choice(
        restaurants_by_city[city]
    )

    menu = menu_by_restaurant.get(
        restaurant_id, []
    )

    if not menu:
        raise RuntimeError(
            f"No available menu items for restaurant {restaurant_id}"
        )

    selected_items = random.sample(
        menu,
        random.randint(2, min(5, len(menu)))
    )

    order_items = []

    total_amount = Decimal("0.00")

    for item in selected_items:

        quantity = random.randint(1, 3)

        price = item["price"]

        order_items.append({

            "item_id": item["item_id"],
            "item_name": item["item_name"],
            "quantity": quantity,
            "unit_price": price,
            "restaurant_id": restaurant_id

        })

        total_amount += price * quantity

    total_amount = total_amount.quantize(
        Decimal("0.01")
    )

    order_status = generate_order_status()

    order_date = generate_order_date(
        customer["created_at"]
    )

    return {

        "customer_id": customer["customer_id"],
        "address_id": customer["address_id"],
        "restaurant_id": restaurant_id,
        "total_amount": total_amount,
        "order_status": order_status,
        "order_date": order_date,
        "items": order_items

    }


# =====================================================
# GENERATE PAYMENTS
# =====================================================

def generate_payments(order_id, order):

    status = order["order_status"]

    total = order["total_amount"]

    order_date = order["order_date"]

    payments = []

    # -----------------------------------------------
    # DELIVERED ORDERS
    # -----------------------------------------------

    if status == "delivered":

        failed_attempts = random.choices(
            [0, 1, 2],
            weights=[75, 20, 5],
            k=1
        )[0]

        # Failed payment attempts
        for i in range(failed_attempts):

            payments.append((

                order_id,
                choose_payment_method(),
                "failed",
                total,
                order_date + timedelta(minutes=i + 1)

            ))

        # Exactly one completed payment
        payments.append((

            order_id,
            choose_payment_method(),
            "completed",
            total,
            order_date + timedelta(minutes=failed_attempts + 2)

        ))

    # -----------------------------------------------
    # CANCELLED ORDERS
    # -----------------------------------------------

    elif status == "cancelled":

        if random.random() < 0.70:

            payments.append((

                order_id,
                choose_payment_method(),
                "failed",
                total,
                order_date + timedelta(minutes=5)

            ))

    # -----------------------------------------------
    # PICKED-UP ORDERS
    # -----------------------------------------------

    elif status == "picked_up":

        payments.append((

            order_id,
            choose_payment_method(),
            "pending",
            total,
            order_date + timedelta(minutes=5)

        ))

    # -----------------------------------------------
    # OTHER ORDER STATUSES
    # -----------------------------------------------

    else:

        if random.random() < 0.80:

            payments.append((

                order_id,
                choose_payment_method(),
                "pending",
                total,
                order_date + timedelta(minutes=5)

            ))

    return payments


# =====================================================
# GENERATE DELIVERY ASSIGNMENT
# =====================================================

def generate_delivery_assignment(
    order_id,
    order,
    available_partners
):

    status = order["order_status"]

    if status not in ("delivered", "picked_up"):
        return None

    if not available_partners:
        raise RuntimeError(
            "No available delivery partners remain."
        )

    partner_id = random.choice(
        available_partners
    )

    assigned_at = (
        order["order_date"]
        + timedelta(minutes=random.randint(5, 15))
    )

    if status == "delivered":

        assignment_status = "delivered"

        delivered_at = (
            order["order_date"]
            + timedelta(minutes=random.randint(25, 60))
        )

    else:

        assignment_status = "picked_up"

        delivered_at = None

        # Picked-up partner becomes unavailable
        # because of the database trigger.
        available_partners.remove(partner_id)

    return (

        order_id,
        partner_id,
        assignment_status,
        assigned_at,
        delivered_at

    )


# =====================================================
# INSERT ONE BATCH
# =====================================================

def insert_batch(
    conn,
    batch_number,
    batch_size,
    customers_by_city,
    restaurants_by_city,
    menu_by_restaurant,
    available_partners,
    valid_cities
):

    with conn.cursor() as cursor:

        generated_orders = []

        # -------------------------------------------
        # GENERATE ORDER DATA
        # -------------------------------------------

        for _ in range(batch_size):

            order = generate_one_order(
                customers_by_city,
                restaurants_by_city,
                menu_by_restaurant,
                valid_cities
            )

            generated_orders.append(order)

        # -------------------------------------------
        # GENERATE UNIQUE ORDER IDS
        # -------------------------------------------

        cursor.execute("""
            SELECT nextval(
                'public.orders_order_id_seq'
            )
            FROM generate_series(1, %s)
        """, (batch_size,))

        order_ids = [
            row[0] for row in cursor.fetchall()
        ]

        if len(order_ids) != batch_size:
            raise RuntimeError(
                "Could not generate all order IDs."
            )

        # -------------------------------------------
        # PREPARE ORDER RECORDS
        # -------------------------------------------

        order_rows = []

        for order_id, order in zip(
            order_ids, generated_orders
        ):

            order_rows.append((

                order_id,
                order["customer_id"],
                order["restaurant_id"],
                order["address_id"],
                None,
                order["order_status"],
                order["total_amount"],
                order["order_date"]

            ))

        # -------------------------------------------
        # INSERT ORDERS
        # -------------------------------------------

        bulk_insert(
            cursor,
            "orders",
            [
                "order_id",
                "customer_id",
                "restaurant_id",
                "address_id",
                "coupon_id",
                "order_status",
                "total_amount",
                "order_date"
            ],
            order_rows
        )

        # -------------------------------------------
        # PREPARE RELATED RECORDS
        # -------------------------------------------

        item_rows = []

        payment_rows = []

        assignment_rows = []

        history_rows = []

        for order_id, order in zip(
            order_ids, generated_orders
        ):

            # Order items
            for item in order["items"]:

                item_rows.append((

                    order_id,
                    item["item_id"],
                    item["item_name"],
                    item["quantity"],
                    item["unit_price"],
                    item["restaurant_id"]

                ))

            # Initial order history
            history_rows.append((

                order_id,
                None,
                order["order_status"]

            ))

            # Payments
            payment_rows.extend(
                generate_payments(order_id, order)
            )

            # Delivery assignments
            assignment = generate_delivery_assignment(
                order_id,
                order,
                available_partners
            )

            if assignment:
                assignment_rows.append(assignment)

        # -------------------------------------------
        # INSERT ORDER ITEMS
        # -------------------------------------------

        bulk_insert(
            cursor,
            "order_items",
            [
                "order_id",
                "item_id",
                "item_name",
                "quantity",
                "unit_price",
                "restaurant_id"
            ],
            item_rows
        )

        # -------------------------------------------
        # INSERT PAYMENTS
        # -------------------------------------------

        bulk_insert(
            cursor,
            "payments",
            [
                "order_id",
                "payment_method",
                "payment_status",
                "amount",
                "transaction_date"
            ],
            payment_rows
        )

        # -------------------------------------------
        # INSERT DELIVERY ASSIGNMENTS
        # -------------------------------------------

        bulk_insert(
            cursor,
            "delivery_assignments",
            [
                "order_id",
                "partner_id",
                "assignment_status",
                "assigned_at",
                "delivered_at"
            ],
            assignment_rows
        )

        # -------------------------------------------
        # INSERT INITIAL STATUS HISTORY
        # -------------------------------------------

        bulk_insert(
            cursor,
            "order_status_history",
            [
                "order_id",
                "old_status",
                "new_status"
            ],
            history_rows
        )

        # -------------------------------------------
        # RECORD BATCH PROGRESS
        # -------------------------------------------

        cursor.execute("""
            INSERT INTO foodfusion_generation_batches (
                run_name,
                batch_number,
                orders_inserted
            )
            VALUES (%s, %s, %s)
        """, (
            RUN_NAME,
            batch_number,
            batch_size
        ))


# =====================================================
# MAIN GENERATOR
# =====================================================

def generate_large_orders():

    conn = get_postgres_connection()

    if conn is None:
        raise RuntimeError(
            "PostgreSQL connection failed."
        )

    lock_acquired = False

    try:

        # Prevent simultaneous executions
        with conn.cursor() as cursor:

            cursor.execute(
                "SELECT pg_advisory_lock(hashtext(%s))",
                (RUN_NAME,)
            )

            lock_acquired = True

            # Create progress tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS
                foodfusion_generation_batches (

                    run_name VARCHAR(100) NOT NULL,
                    batch_number INTEGER NOT NULL,
                    orders_inserted INTEGER NOT NULL,
                    completed_at TIMESTAMP
                        DEFAULT CURRENT_TIMESTAMP,

                    PRIMARY KEY (
                        run_name,
                        batch_number
                    )
                )
            """)

        conn.commit()

        # -------------------------------------------
        # CHECK CURRENT ORDER COUNT
        # -------------------------------------------

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT COUNT(*)
                FROM orders
            """)

            current_orders = cursor.fetchone()[0]

        remaining = TARGET_ORDERS - current_orders

        print("\n================================")
        print("FOODFUSION LARGE DATA GENERATOR")
        print("================================")

        print("Current orders:", current_orders)
        print("Target orders:", TARGET_ORDERS)
        print("Orders to generate:", max(remaining, 0))

        if remaining <= 0:

            print("\nTarget already reached.")
            return

        # -------------------------------------------
        # LOAD REFERENCE DATA
        # -------------------------------------------

        with conn.cursor() as cursor:

            (
                customers_by_city,
                restaurants_by_city,
                menu_by_restaurant,
                available_partners,
                valid_cities

            ) = load_reference_data(cursor)

        # -------------------------------------------
        # FIND NEXT BATCH NUMBER
        # -------------------------------------------

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT COALESCE(
                    MAX(batch_number), 0
                )
                FROM foodfusion_generation_batches
                WHERE run_name = %s
            """, (RUN_NAME,))

            batch_number = (
                cursor.fetchone()[0] + 1
            )

        total_generated = 0

        # ===========================================
        # BATCH PROCESSING
        # ===========================================

        while total_generated < remaining:

            current_batch_size = min(
                BATCH_SIZE,
                remaining - total_generated
            )

            print(
                f"\nGenerating batch {batch_number} "
                f"({current_batch_size} orders)..."
            )

            try:

                insert_batch(
                    conn,
                    batch_number,
                    current_batch_size,
                    customers_by_city,
                    restaurants_by_city,
                    menu_by_restaurant,
                    available_partners,
                    valid_cities
                )

                # Commit orders and related records together
                conn.commit()

                total_generated += current_batch_size

                print("Batch completed successfully.")

                print(
                    "Orders inserted:",
                    current_batch_size
                )

                print(
                    "Total generated:",
                    total_generated
                )

                batch_number += 1

            except Exception:

                conn.rollback()

                print("\nERROR: Batch failed.")

                print(
                    "Batch number:",
                    batch_number
                )

                print("Transaction rolled back.")

                raise

        # -------------------------------------------
        # FINAL COUNTS
        # -------------------------------------------

        print("\n================================")
        print("GENERATION COMPLETED")
        print("================================")

        with conn.cursor() as cursor:

            tables = [
                "customers",
                "addresses",
                "restaurants",
                "menu_items",
                "delivery_partners",
                "orders",
                "order_items",
                "payments",
                "delivery_assignments",
                "order_status_history"
            ]

            for table in tables:

                cursor.execute(
                    f"SELECT COUNT(*) FROM {table}"
                )

                count = cursor.fetchone()[0]

                print(f"{table}: {count}")

    finally:

        if lock_acquired:

            try:

                with conn.cursor() as cursor:

                    cursor.execute(
                        "SELECT pg_advisory_unlock(hashtext(%s))",
                        (RUN_NAME,)
                    )

            except Exception:
                pass

        conn.close()


# =====================================================
# EXECUTION
# =====================================================

if __name__ == "__main__":

    generate_large_orders()