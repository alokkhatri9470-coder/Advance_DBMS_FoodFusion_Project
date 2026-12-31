-- ==========================================
-- FOODFUSION DATABASE
-- PostgreSQL Database Schema
-- ==========================================


-- 1. CUSTOMERS

CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    phone VARCHAR(20) UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 2. ADDRESSES

CREATE TABLE addresses (
    address_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    address_line TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    area VARCHAR(100),
    is_default BOOLEAN DEFAULT FALSE,

    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id)
        ON DELETE CASCADE
);


-- 3. RESTAURANTS

CREATE TABLE restaurants (
    restaurant_id SERIAL PRIMARY KEY,
    restaurant_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) UNIQUE,
    phone VARCHAR(20),
    address TEXT NOT NULL,
    city VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 4. CATEGORIES

CREATE TABLE categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(100) UNIQUE NOT NULL
);


-- 5. MENU ITEMS

CREATE TABLE menu_items (
    item_id SERIAL PRIMARY KEY,
    restaurant_id INT NOT NULL,
    category_id INT,
    item_name VARCHAR(150) NOT NULL,
    description TEXT,
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    is_available BOOLEAN DEFAULT TRUE,

    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(restaurant_id),

    FOREIGN KEY (category_id)
        REFERENCES categories(category_id)
);


-- 6. DELIVERY PARTNERS

CREATE TABLE delivery_partners (
    partner_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) UNIQUE NOT NULL,
    vehicle_type VARCHAR(50),
    is_available BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 7. COUPONS

CREATE TABLE coupons (
    coupon_id SERIAL PRIMARY KEY,
    coupon_code VARCHAR(50) UNIQUE NOT NULL,
    discount_type VARCHAR(20)
        CHECK (discount_type IN ('percentage', 'fixed')),
    discount_value NUMERIC(10,2) NOT NULL
        CHECK (discount_value > 0),
    expiry_date DATE,
    is_active BOOLEAN DEFAULT TRUE
);


-- 8. ORDERS

CREATE TABLE orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    restaurant_id INT NOT NULL,
    address_id INT NOT NULL,
    coupon_id INT,
    order_status VARCHAR(30) DEFAULT 'pending'
        CHECK (order_status IN (
            'pending',
            'confirmed',
            'preparing',
            'ready',
            'picked_up',
            'delivered',
            'cancelled'
        )),
    total_amount NUMERIC(10,2) NOT NULL
        CHECK (total_amount >= 0),
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),

    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(restaurant_id),

    FOREIGN KEY (address_id)
        REFERENCES addresses(address_id),

    FOREIGN KEY (coupon_id)
        REFERENCES coupons(coupon_id)
);


-- 9. ORDER ITEMS

CREATE TABLE order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL,
    item_id INT NOT NULL,
    item_name VARCHAR(150) NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10,2) NOT NULL
        CHECK (unit_price >= 0),

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
        ON DELETE CASCADE,

    FOREIGN KEY (item_id)
        REFERENCES menu_items(item_id)
);


-- 10. PAYMENTS

CREATE TABLE payments (
    payment_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL,
    payment_method VARCHAR(30)
        CHECK (payment_method IN (
            'cash',
            'card',
            'wallet'
        )),
    payment_status VARCHAR(30) DEFAULT 'pending'
        CHECK (payment_status IN (
            'pending',
            'completed',
            'failed',
            'refunded'
        )),
    amount NUMERIC(10,2) NOT NULL
        CHECK (amount >= 0),
    transaction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
);


-- 11. DELIVERY ASSIGNMENTS

CREATE TABLE delivery_assignments (
    assignment_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL,
    partner_id INT NOT NULL,
    assignment_status VARCHAR(30) DEFAULT 'assigned'
        CHECK (assignment_status IN (
            'assigned',
            'accepted',
            'picked_up',
            'delivered',
            'cancelled'
        )),
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    delivered_at TIMESTAMP,

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id),

    FOREIGN KEY (partner_id)
        REFERENCES delivery_partners(partner_id)
);


-- 12. REVIEWS

CREATE TABLE reviews (
    review_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL,
    restaurant_id INT NOT NULL,
    order_id INT UNIQUE NOT NULL,
    rating INT CHECK (rating BETWEEN 1 AND 5),
    review_text TEXT,
    review_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),

    FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(restaurant_id),

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
);


-- ==========================================
-- SCHEMA CREATION COMPLETED
-- ==========================================