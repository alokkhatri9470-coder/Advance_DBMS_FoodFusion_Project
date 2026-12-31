import random

from datetime import datetime, timedelta

from postgres_connection import get_postgres_connection

random.seed(42)

# ==========================================
# CONFIGURATION
# ==========================================

TARGET_PARTNERS = 510
EXPECTED_PARTNERS = 502

conn = get_postgres_connection()
cursor = conn.cursor()

first_names = [
    "Ali", "Ahmed", "Usman", "Hamza", "Bilal",
    "Hassan", "Adeel", "Faisal", "Salman",
    "Kamran", "Danish", "Zubair", "Saad",
    "Omar", "Farhan", "Imran", "Asad",
    "Noman", "Talha", "Shahzaib"
]

last_names = [
    "Khan", "Ahmed", "Malik", "Shah", "Raza",
    "Hussain", "Siddiqui", "Sheikh", "Butt",
    "Qureshi", "Abbasi", "Chaudhry","Baloch","Rajar","junejo","Bhutto"
]

vehicle_types = [
    "Motorcycle",
    "Bicycle",
    "Car"
]

vehicle_weights = [60, 20, 20]

# ==========================================
# MAIN GENERATION
# ==========================================

try:

    # STEP 1: CHECK EXISTING RECORDS

    cursor.execute("""
        SELECT COUNT(*)
        FROM delivery_partners
    """)

    current_count = cursor.fetchone()[0]

    if current_count != EXPECTED_PARTNERS:
        raise Exception(
            f"Expected 60 partners, found {current_count}. "
            "Aborting."
        )

    # STEP 2: CHECK SEQUENCE

    cursor.execute("""
        SELECT last_value, is_called
        FROM delivery_partners_partner_id_seq
    """)

    sequence_value, is_called = cursor.fetchone()

    cursor.execute("""
        SELECT MAX(partner_id)
        FROM delivery_partners
    """)

    max_partner_id = cursor.fetchone()[0]

    if (
        sequence_value < max_partner_id
        or (
            sequence_value == max_partner_id
            and not is_called
        )
    ):
        raise Exception(
            "Delivery partner sequence is not synchronized."
        )

    # STEP 3: LOAD EXISTING PHONE NUMBERS

    cursor.execute("""
        SELECT phone
        FROM delivery_partners
    """)

    existing_phones = {
        row[0] for row in cursor.fetchall()
    }

    # STEP 4: GENERATE PARTNERS

    new_partner_count = (
        TARGET_PARTNERS - current_count
    )

    partner_records = []

    for _ in range(new_partner_count):

        full_name = (
            random.choice(first_names)
            + " "
            + random.choice(last_names)
        )

        # Generate unique phone numbers.

        while True:

            phone = "03" + str(
                random.randint(100000000, 999999999)
            )

            if phone not in existing_phones:

                existing_phones.add(phone)
                break

        vehicle_type = random.choices(
            vehicle_types,
            weights=vehicle_weights,
            k=1
        )[0]

        created_at = datetime.now() - timedelta(
            days=random.randint(0, 365)
        )

        is_available = random.choices(
            [True, False],
            weights=[80, 20],
            k=1
        )[0]

        partner_records.append((
            full_name,
            phone,
            vehicle_type,
            is_available,
            created_at
        ))

    # STEP 5: BATCH INSERT

    cursor.executemany("""
        INSERT INTO delivery_partners (
            full_name,
            phone,
            vehicle_type,
            is_available,
            created_at
        )
        VALUES (%s, %s, %s, %s, %s)
    """, partner_records)

    print(
        "New delivery partners inserted:",
        len(partner_records)
    )

    # STEP 6: VALIDATE

    cursor.execute("""
        SELECT COUNT(*)
        FROM delivery_partners
    """)

    final_count = cursor.fetchone()[0]

    if final_count != TARGET_PARTNERS:
        raise Exception(
            "Partner count validation failed."
        )

    cursor.execute("""
        SELECT COUNT(DISTINCT phone)
        FROM delivery_partners
    """)

    unique_phones = cursor.fetchone()[0]

    if unique_phones != TARGET_PARTNERS:
        raise Exception(
            "Phone uniqueness validation failed."
        )

    # STEP 7: COMMIT

    conn.commit()

    print("\n========== GENERATION COMPLETE ==========")
    print("Total delivery partners:", final_count)
    print("Unique phone numbers:", unique_phones)

except Exception as e:

    conn.rollback()

    print("\nERROR:", e)
    print("Transaction rolled back.")

finally:

    cursor.close()
    conn.close()