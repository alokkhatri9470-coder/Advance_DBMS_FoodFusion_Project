import random
import uuid
import hashlib

from datetime import datetime, timedelta
from collections import defaultdict

from postgres_connection import get_postgres_connection

random.seed(42)

# ==========================================
# CONFIGURATION
# ==========================================

TARGET_CUSTOMERS = 11000
TARGET_ADDRESSES = 15000

EXPECTED_CUSTOMERS = 10000
EXPECTED_ADDRESSES = 13000

conn = get_postgres_connection()
cursor = conn.cursor()

try:

    # ==========================================
    # STEP 1: VERIFY EXISTING RECORD COUNTS
    # ==========================================

    cursor.execute("SELECT COUNT(*) FROM customers")
    current_customers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM addresses")
    current_addresses = cursor.fetchone()[0]

    if current_customers != EXPECTED_CUSTOMERS:
        raise Exception("Unexpected customer count. Aborting.")

    if current_addresses != EXPECTED_ADDRESSES:
        raise Exception("Unexpected address count. Aborting.")

    # ==========================================
    # STEP 2: VERIFY DEFAULT ADDRESSES
    # ==========================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM customers c
        WHERE (
            SELECT COUNT(*)
            FROM addresses a
            WHERE a.customer_id = c.customer_id
              AND a.is_default = TRUE
        ) <> 1
    """)

    invalid_defaults = cursor.fetchone()[0]

    if invalid_defaults > 0:
        raise Exception(
            "Some existing customers do not have exactly "
            "one default address."
        )

    # ==========================================
    # STEP 3: LOAD CITY DISTRIBUTION
    # ==========================================

    cursor.execute("""
        SELECT city, COUNT(*)
        FROM addresses
        GROUP BY city
    """)

    city_weights = dict(cursor.fetchall())

    cursor.execute("""
        SELECT DISTINCT city
        FROM restaurants
        WHERE is_active = TRUE
    """)

    active_cities = {
        row[0] for row in cursor.fetchall()
    }

    for city in city_weights:

        if city not in active_cities:
            raise Exception(
                f"No active restaurant in city: {city}"
            )

    cities = list(city_weights.keys())

    weights = list(city_weights.values())

    # ==========================================
    # STEP 4: LOAD EXISTING PHONE NUMBERS
    # ==========================================

    cursor.execute("""
        SELECT phone
        FROM customers
        WHERE phone IS NOT NULL
    """)

    existing_phones = {
        row[0] for row in cursor.fetchall()
    }

    # ==========================================
    # STEP 5: DATA GENERATION FUNCTIONS
    # ==========================================

    first_names = [
        "Ali", "Ahmed", "Usman", "Hamza", "Bilal",
        "Hassan", "Ayesha", "Fatima", "Zainab",
        "Mariam", "Sara", "Hira", "Omar", "Saad",
        "Danish", "Zubair", "Kashif", "Muneeb"
    ]

    last_names = [
        "Khan", "Ahmed", "Malik", "Shah", "Raza",
        "Hussain", "Siddiqui", "Sheikh", "Butt",
        "Qureshi", "Abbasi", "Chaudhry"
    ]

    areas = {
        "Karachi": [
            "Saddar", "Gulshan-e-Iqbal", "Clifton",
            "DHA", "North Nazimabad", "PECHS"
        ],

        "Lahore": [
            "Bahria Town", "DHA", "Johar Town",
            "Model Town", "Gulberg"
        ],

        "Islamabad": [
            "F-6", "F-7", "F-8", "F-10",
            "I-8", "G-9", "G-10"
        ]
    }

    def generate_phone():

        while True:

            phone = "03" + str(
                random.randint(100000000, 999999999)
            )

            if phone not in existing_phones:

                existing_phones.add(phone)

                return phone

    def generate_name():

        return (
            random.choice(first_names)
            + " "
            + random.choice(last_names)
        )

    def generate_city():

        return random.choices(
            cities,
            weights=weights,
            k=1
        )[0]

    def generate_address(customer_id, is_default):

        city = generate_city()

        area = random.choice(areas[city])

        address_line = (
            f"House {random.randint(1, 999)}, "
            f"Street {random.randint(1, 50)}"
        )

        return (
            customer_id,
            address_line,
            city,
            area,
            is_default
        )

    # ==========================================
    # STEP 6: GENERATE CUSTOMERS
    # ==========================================

    new_customer_count = (
        TARGET_CUSTOMERS - current_customers
    )

    customer_records = []

    for _ in range(new_customer_count):

        name = generate_name()

        email = (
            f"customer_{uuid.uuid4().hex}"
            "@foodfusion.test"
        )

        phone = generate_phone()

        password_hash = hashlib.sha256(
            str(uuid.uuid4()).encode()
        ).hexdigest()

        created_at = datetime.now() - timedelta(
            days=random.randint(0, 365)
        )

        customer_records.append((
            name,
            email,
            phone,
            password_hash,
            created_at
        ))

    cursor.executemany("""
        INSERT INTO customers (
            full_name,
            email,
            phone,
            password_hash,
            created_at
        )
        VALUES (%s, %s, %s, %s, %s)
    """, customer_records)

    print("New customers inserted:", len(customer_records))

    # ==========================================
    # STEP 7: RETRIEVE NEW CUSTOMER IDS
    # ==========================================

    generated_emails = [
        record[1] for record in customer_records
    ]

    cursor.execute("""
        SELECT customer_id, email
        FROM customers
        WHERE email = ANY(%s)
    """, (generated_emails,))

    customer_ids = [
        row[0] for row in cursor.fetchall()
    ]

    if len(customer_ids) != new_customer_count:
        raise Exception("Customer ID verification failed.")

    # ==========================================
    # STEP 8: GENERATE ADDRESSES
    # ==========================================

    address_records = []

    # One default address per new customer.

    for customer_id in customer_ids:

        address_records.append(
            generate_address(customer_id, True)
        )

    # Additional non-default addresses.

    extra_addresses = (
        TARGET_ADDRESSES - current_addresses
        - new_customer_count
    )

    for _ in range(extra_addresses):

        customer_id = random.choice(customer_ids)

        address_records.append(
            generate_address(customer_id, False)
        )

    cursor.executemany("""
        INSERT INTO addresses (
            customer_id,
            address_line,
            city,
            area,
            is_default
        )
        VALUES (%s, %s, %s, %s, %s)
    """, address_records)

    print("New addresses inserted:", len(address_records))

    # ==========================================
    # STEP 9: VALIDATE RESULTS
    # ==========================================

    cursor.execute("SELECT COUNT(*) FROM customers")
    final_customers = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM addresses")
    final_addresses = cursor.fetchone()[0]

    if final_customers != TARGET_CUSTOMERS:
        raise Exception("Customer count validation failed.")

    if final_addresses != TARGET_ADDRESSES:
        raise Exception("Address count validation failed.")

    cursor.execute("""
        SELECT COUNT(*)
        FROM customers c
        WHERE (
            SELECT COUNT(*)
            FROM addresses a
            WHERE a.customer_id = c.customer_id
              AND a.is_default = TRUE
        ) <> 1
    """)

    invalid_defaults = cursor.fetchone()[0]

    if invalid_defaults != 0:
        raise Exception("Default address validation failed.")

    # ==========================================
    # STEP 10: COMMIT
    # ==========================================

    conn.commit()

    print("\n========== GENERATION SUCCESSFUL ==========")

    print("Total customers:", final_customers)
    print("Total addresses:", final_addresses)

    print("Default address validation: PASSED")

except Exception as e:

    conn.rollback()

    print("\nERROR:", e)
    print("Transaction rolled back.")

finally:

    cursor.close()
    conn.close()