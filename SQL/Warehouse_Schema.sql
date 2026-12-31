-- 1. CUSTOMER DIMENSION

CREATE TABLE warehouse.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id INTEGER UNIQUE NOT NULL,
    customer_name VARCHAR(100),
    registration_date TIMESTAMP
);


-- 2. RESTAURANT DIMENSION

CREATE TABLE warehouse.dim_restaurant (
    restaurant_key SERIAL PRIMARY KEY,
    restaurant_id INTEGER UNIQUE NOT NULL,
    restaurant_name VARCHAR(150),
    city VARCHAR(100),
    is_active BOOLEAN
);


-- 3. DATE DIMENSION

CREATE TABLE warehouse.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE UNIQUE NOT NULL,
    day INTEGER,
    month INTEGER,
    month_name VARCHAR(20),
    quarter INTEGER,
    year INTEGER
);


-- 4. ORDER STATUS DIMENSION

CREATE TABLE warehouse.dim_order_status (
    status_key SERIAL PRIMARY KEY,
    order_status VARCHAR(50) UNIQUE NOT NULL
);


-- 5. FACT ORDERS

CREATE TABLE warehouse.fact_orders (
    order_id INTEGER PRIMARY KEY,

    customer_key INTEGER REFERENCES warehouse.dim_customer(customer_key),

    restaurant_key INTEGER REFERENCES warehouse.dim_restaurant(restaurant_key),

    date_key INTEGER REFERENCES warehouse.dim_date(date_key),

    status_key INTEGER REFERENCES warehouse.dim_order_status(status_key),

    total_amount NUMERIC(12,2),

    order_count INTEGER DEFAULT 1
);