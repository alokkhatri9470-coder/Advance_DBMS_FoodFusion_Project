import random
import uuid

from decimal import Decimal
from collections import defaultdict

from postgres_connection import get_postgres_connection

random.seed(42)

# ==========================================
# CONFIGURATION
# ==========================================

TARGET_RESTAURANTS = 100
TARGET_MENU_ITEMS = 1500

EXPECTED_RESTAURANTS = 25
EXPECTED_MENU_ITEMS = 375

ITEMS_PER_RESTAURANT = 15

conn = get_postgres_connection()
cursor = conn.cursor()

# ==========================================
# RESTAURANT DATA
# ==========================================

prefixes = [
    "Golden", "Urban", "Royal", "Spicy", "Fresh",
    "Delight", "Flame", "Tasty", "Grand", "Magic",
    "Happy", "Classic", "Premium", "Fusion", "Royalty"
]

suffixes = [
    "Kitchen", "Bites", "Grill", "Cafe", "Restaurant",
    "Express", "Corner", "House", "Hub", "Table",
    "Palace", "Lounge", "Point", "Spot", "Diner"
]

city_addresses = {
    "Karachi": [
        "Saddar", "Clifton", "Gulshan-e-Iqbal",
        "DHA", "PECHS"
    ],
    "Lahore": [
        "Gulberg", "Johar Town", "DHA",
        "Model Town", "Bahria Town"
    ],
    "Islamabad": [
        "F-6", "F-7", "F-10",
        "I-8", "G-11"
    ]
}

# ==========================================
# MENU ITEM DATA
# ==========================================

menu_catalog = {
    "Pakistani": [
        "Chicken Biryani", "Beef Biryani",
        "Chicken Karahi", "Mutton Karahi",
        "Chicken Pulao", "Nihari",
        "Haleem", "Chicken Handi",
        "Beef Qorma", "Daal Chawal",
        "Aloo Keema", "Chicken Korma"
    ],

    "Fast Food": [
        "Zinger Burger", "Beef Burger",
        "Chicken Sandwich", "Club Sandwich",
        "Chicken Wrap", "Loaded Fries",
        "Chicken Nuggets", "Crispy Burger",
        "Cheese Burger", "Chicken Strips",
        "Double Burger", "BBQ Burger"
    ],

    "Chinese": [
        "Chicken Chow Mein", "Chicken Manchurian",
        "Egg Fried Rice", "Chicken Shashlik",
        "Beef Chilli Dry", "Vegetable Noodles",
        "Chicken Fried Rice", "Kung Pao Chicken",
        "Szechuan Chicken", "Hot and Sour Soup",
        "Chicken Spring Rolls", "Sweet and Sour Chicken"
    ],

    "BBQ": [
        "Chicken Tikka", "Malai Boti",
        "Seekh Kebab", "Beef Bihari Boti",
        "Chicken Reshmi Kebab", "Mutton Chops",
        "Chicken Boti", "Beef Seekh Kebab",
        "Afghani Tikka", "BBQ Platter",
        "Chicken Wings", "Chapli Kebab"
    ],

    "Desserts": [
        "Chocolate Cake", "Cheesecake",
        "Brownie", "Gulab Jamun",
        "Kheer", "Rasmalai",
        "Chocolate Lava Cake", "Ice Cream",
        "Fruit Trifle", "Caramel Pudding",
        "Red Velvet Cake", "Kunafa"
    ],

    "Beverages": [
        "Fresh Lime", "Mango Shake",
        "Cold Coffee", "Mint Margarita",
        "Peach Juice", "Strawberry Shake",
        "Chocolate Shake", "Lemonade",
        "Orange Juice", "Iced Tea",
        "Soft Drink", "Water Bottle"
    ],

    "Pizza": [
        "Chicken Tikka Pizza", "Fajita Pizza",
        "Pepperoni Pizza", "BBQ Pizza",
        "Cheese Lover Pizza", "Vegetable Pizza",
        "Malai Boti Pizza", "Creamy Pizza",
        "Supreme Pizza", "Peri Peri Pizza",
        "Mexican Pizza", "Neapolitan Pizza"
    ],

    "Seafood": [
        "Grilled Fish", "Fish and Chips",
        "Prawn Tempura", "Garlic Prawns",
        "Fried Fish", "Seafood Platter",
        "Grilled Salmon", "Fish Tikka",
        "Prawn Curry", "Crab Masala",
        "Lemon Butter Fish", "Fish Fingers"
    ],

    "Continental": [
        "Chicken Steak", "Beef Steak",
        "Alfredo Pasta", "Lasagna",
        "Grilled Chicken", "Chicken Parmesan",
        "Creamy Mushroom Pasta", "Baked Pasta",
        "Chicken Fajitas", "Stuffed Chicken",
        "Roasted Chicken", "Spaghetti Bolognese"
    ],

    "Breakfast": [
        "Halwa Puri", "Omelette",
        "Paratha", "French Toast",
        "Pancakes", "Egg Sandwich",
        "Chicken Paratha", "Aloo Paratha",
        "Cheese Omelette", "Breakfast Platter",
        "Waffles", "Chana Puri"
    ]
}

price_ranges = {
    "Pakistani": (250, 1500),
    "Fast Food": (250, 1200),
    "Chinese": (400, 1800),
    "BBQ": (400, 2200),
    "Desserts": (150, 900),
    "Beverages": (100, 600),
    "Pizza": (700, 2500),
    "Seafood": (700, 3000),
    "Continental": (500, 2500),
    "Breakfast": (150, 1000)
}

# ==========================================
# MAIN GENERATION
# ==========================================

try:

    # STEP 1: VERIFY EXISTING COUNTS

    cursor.execute("SELECT COUNT(*) FROM restaurants")
    current_restaurants = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM menu_items")
    current_items = cursor.fetchone()[0]

    if current_restaurants != EXPECTED_RESTAURANTS:
        raise Exception("Unexpected restaurant count.")

    if current_items != EXPECTED_MENU_ITEMS:
        raise Exception("Unexpected menu item count.")

    # STEP 2: VERIFY SEQUENCES

    cursor.execute("""
        SELECT last_value, is_called
        FROM restaurants_restaurant_id_seq
    """)

    restaurant_seq, restaurant_called = cursor.fetchone()

    cursor.execute("""
        SELECT last_value, is_called
        FROM menu_items_item_id_seq
    """)

    menu_seq, menu_called = cursor.fetchone()

    cursor.execute("""
        SELECT MAX(restaurant_id) FROM restaurants
    """)

    max_restaurant_id = cursor.fetchone()[0]

    cursor.execute("""
        SELECT MAX(item_id) FROM menu_items
    """)

    max_item_id = cursor.fetchone()[0]

    if (
        restaurant_seq < max_restaurant_id
        or (
            restaurant_seq == max_restaurant_id
            and not restaurant_called
        )
    ):
        raise Exception("Restaurant sequence is behind.")

    if (
        menu_seq < max_item_id
        or (
            menu_seq == max_item_id
            and not menu_called
        )
    ):
        raise Exception("Menu item sequence is behind.")

    # STEP 3: LOAD EXISTING RESTAURANT NAMES

    cursor.execute("""
        SELECT restaurant_name
        FROM restaurants
    """)

    existing_names = {
        row[0].lower() for row in cursor.fetchall()
    }

    # STEP 4: LOAD ACTIVE CITY DISTRIBUTION

    cursor.execute("""
        SELECT city, COUNT(*)
        FROM restaurants
        WHERE is_active = TRUE
        GROUP BY city
    """)

    city_distribution = dict(cursor.fetchall())

    cities = list(city_distribution.keys())

    # STEP 5: LOAD CATEGORIES

    cursor.execute("""
        SELECT category_id, category_name
        FROM categories
    """)

    category_map = {
        name: category_id
        for category_id, name in cursor.fetchall()
    }

    if set(category_map) != set(menu_catalog):
        raise Exception("Category mismatch detected.")

    # STEP 6: GENERATE RESTAURANTS

    restaurant_records = []

    new_restaurant_ids = []

    new_restaurant_count = (
        TARGET_RESTAURANTS - current_restaurants
    )

    for i in range(new_restaurant_count):

        city = random.choices(
            cities,
            weights=[
                city_distribution[c]
                for c in cities
            ],
            k=1
        )[0]

        while True:

            name = (
                random.choice(prefixes)
                + " "
                + random.choice(suffixes)
                + f" {i + 1}"
            )

            if name.lower() not in existing_names:
                existing_names.add(name.lower())
                break

        area = random.choice(city_addresses[city])

        address = (
            f"Shop {random.randint(1, 999)}, "
            f"{area}, {city}"
        )

        email = (
            f"restaurant_{uuid.uuid4().hex}"
            "@foodfusion.test"
        )

        cursor.execute("""
            INSERT INTO restaurants (
                restaurant_name,
                email,
                address,
                city,
                is_active
            )
            VALUES (%s, %s, %s, %s, TRUE)
            RETURNING restaurant_id
        """, (
            name,
            email,
            address,
            city
        ))

        restaurant_id = cursor.fetchone()[0]

        new_restaurant_ids.append(
            (restaurant_id, city)
        )

    print("New restaurants:", len(new_restaurant_ids))

    # STEP 7: GENERATE MENU ITEMS

    menu_records = []

    for restaurant_id, city in new_restaurant_ids:

        for _ in range(ITEMS_PER_RESTAURANT):

            category_name = random.choice(
                list(menu_catalog.keys())
            )

            item_name = random.choice(
                menu_catalog[category_name]
            )

            category_id = category_map[category_name]

            low, high = price_ranges[category_name]

            price = Decimal(
                random.randrange(low, high + 1)
            ).quantize(Decimal("0.01"))

            description = (
                f"Freshly prepared {item_name.lower()} "
                f"available in {city}."
            )

            menu_records.append((
                restaurant_id,
                category_id,
                item_name,
                description,
                price,
                True
            ))

    cursor.executemany("""
        INSERT INTO menu_items (
            restaurant_id,
            category_id,
            item_name,
            description,
            price,
            is_available
        )
        VALUES (%s, %s, %s, %s, %s, %s)
    """, menu_records)

    print("New menu items:", len(menu_records))

    # STEP 8: VALIDATE

    cursor.execute("SELECT COUNT(*) FROM restaurants")

    final_restaurants = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM menu_items")

    final_items = cursor.fetchone()[0]

    if final_restaurants != TARGET_RESTAURANTS:
        raise Exception("Restaurant count validation failed.")

    if final_items != TARGET_MENU_ITEMS:
        raise Exception("Menu item count validation failed.")

    cursor.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT r.restaurant_id
            FROM restaurants r
            LEFT JOIN menu_items m
                ON r.restaurant_id = m.restaurant_id
            GROUP BY r.restaurant_id
            HAVING COUNT(m.item_id) < 15
        ) x
    """)

    restaurants_without_minimum_items = cursor.fetchone()[0]

    if restaurants_without_minimum_items > 0:
        raise Exception("Menu item validation failed.")

    conn.commit()

    print("\n========== GENERATION COMPLETE ==========")

    print("Total restaurants:", final_restaurants)
    print("Total menu items:", final_items)

except Exception as e:

    conn.rollback()

    print("\nERROR:", e)
    print("Transaction rolled back.")

finally:

    cursor.close()
    conn.close()