-- =====================================================
-- FOODFUSION ADVANCED DBMS PROJECT
-- PostgreSQL Functions and Trigger Functions
-- Schema: public
-- =====================================================


-- =====================================================
-- SECTION 1: BUSINESS FUNCTIONS
-- =====================================================

-- 1. Calculate Customer Spending

CREATE OR REPLACE FUNCTION public.get_customer_spending(p_customer_id integer)
RETURNS numeric
LANGUAGE plpgsql
AS $function$
DECLARE
    total_spending NUMERIC;
BEGIN
    SELECT COALESCE(SUM(total_amount), 0)
    INTO total_spending
    FROM orders
    WHERE customer_id = p_customer_id;

    RETURN total_spending;
END;
$function$;


-- 2. Calculate Restaurant Revenue

CREATE OR REPLACE FUNCTION public.get_restaurant_revenue(p_restaurant_id integer)
RETURNS numeric
LANGUAGE plpgsql
AS $function$
DECLARE
    total_revenue NUMERIC;
BEGIN
    SELECT COALESCE(SUM(total_amount), 0)
    INTO total_revenue
    FROM orders
    WHERE restaurant_id = p_restaurant_id;

    RETURN total_revenue;
END;
$function$;


-- 3. Get Completed Orders for a Customer

CREATE OR REPLACE FUNCTION public.get_completed_orders(p_customer_id integer)
RETURNS integer
LANGUAGE plpgsql
AS $function$
DECLARE
    v_count INT;
BEGIN
    SELECT COUNT(*)
    INTO v_count
    FROM orders
    WHERE customer_id = p_customer_id
      AND order_status = 'delivered';

    RETURN v_count;
END;
$function$;


-- 4. Calculate Average Order Value

CREATE OR REPLACE FUNCTION public.get_average_order_value(p_restaurant_id integer)
RETURNS numeric
LANGUAGE plpgsql
AS $function$
DECLARE
    v_average NUMERIC;
BEGIN
    SELECT COALESCE(AVG(total_amount), 0)
    INTO v_average
    FROM orders
    WHERE restaurant_id = p_restaurant_id;

    RETURN ROUND(v_average, 2);
END;
$function$;


-- 5. Count Restaurant Orders

CREATE OR REPLACE FUNCTION public.get_restaurant_order_count(p_restaurant_id integer)
RETURNS integer
LANGUAGE plpgsql
AS $function$
DECLARE
    v_count INT;
BEGIN
    SELECT COUNT(*)
    INTO v_count
    FROM orders
    WHERE restaurant_id = p_restaurant_id;

    RETURN v_count;
END;
$function$;


-- 6. Calculate Individual Order Total

CREATE OR REPLACE FUNCTION public.calculate_order_total(p_order_id integer)
RETURNS numeric
LANGUAGE plpgsql
AS $function$
DECLARE
    v_total NUMERIC;
BEGIN
    SELECT COALESCE(SUM(quantity * unit_price), 0)
    INTO v_total
    FROM order_items
    WHERE order_id = p_order_id;

    RETURN v_total;
END;
$function$;


-- 7. Validate Coupon and Calculate Discount

CREATE OR REPLACE FUNCTION public.validate_coupon(
    p_coupon_id integer,
    p_order_subtotal numeric
)
RETURNS numeric
LANGUAGE plpgsql
AS $function$
DECLARE
    v_coupon coupons%ROWTYPE;
    v_discount NUMERIC;
BEGIN
    SELECT *
    INTO v_coupon
    FROM coupons
    WHERE coupon_id = p_coupon_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Coupon does not exist';
    END IF;

    IF v_coupon.is_active = FALSE THEN
        RAISE EXCEPTION 'Coupon is inactive';
    END IF;

    IF v_coupon.expiry_date < CURRENT_DATE THEN
        RAISE EXCEPTION 'Coupon has expired';
    END IF;

    IF p_order_subtotal <= 0 THEN
        RAISE EXCEPTION 'Order subtotal must be greater than zero';
    END IF;

    IF v_coupon.discount_type = 'percentage' THEN
        v_discount :=
            p_order_subtotal * v_coupon.discount_value / 100;
    ELSE
        v_discount := v_coupon.discount_value;
    END IF;

    IF v_discount > p_order_subtotal THEN
        v_discount := p_order_subtotal;
    END IF;

    RETURN v_discount;
END;
$function$;


-- =====================================================
-- SECTION 2: TRIGGER FUNCTIONS
-- =====================================================

-- 8. Record Order Status Changes

CREATE OR REPLACE FUNCTION public.record_order_status_change()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    IF OLD.order_status IS DISTINCT FROM NEW.order_status THEN

        INSERT INTO order_status_history (
            order_id,
            old_status,
            new_status
        )
        VALUES (
            OLD.order_id,
            OLD.order_status,
            NEW.order_status
        );

    END IF;

    RETURN NEW;
END;
$function$;


-- 9. Validate Completed Payments

CREATE OR REPLACE FUNCTION public.validate_completed_payment()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
DECLARE
    order_total NUMERIC;
BEGIN
    IF NEW.payment_status = 'completed' THEN

        SELECT total_amount
        INTO order_total
        FROM orders
        WHERE order_id = NEW.order_id;

        IF NEW.amount <> order_total THEN
            RAISE EXCEPTION
                'Payment amount (%) must equal order total (%)',
                NEW.amount, order_total;
        END IF;

    END IF;

    RETURN NEW;
END;
$function$;


-- 10. Update Delivery Partner Availability

CREATE OR REPLACE FUNCTION public.update_partner_availability()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    IF TG_OP IN ('INSERT', 'UPDATE') THEN

        UPDATE delivery_partners
        SET is_available = NOT EXISTS (
            SELECT 1
            FROM delivery_assignments
            WHERE partner_id = NEW.partner_id
              AND assignment_status IN (
                  'assigned',
                  'accepted',
                  'picked_up'
              )
        )
        WHERE partner_id = NEW.partner_id;

    END IF;

    IF TG_OP = 'DELETE'
       OR (
           TG_OP = 'UPDATE'
           AND OLD.partner_id IS DISTINCT FROM NEW.partner_id
       ) THEN

        UPDATE delivery_partners
        SET is_available = NOT EXISTS (
            SELECT 1
            FROM delivery_assignments
            WHERE partner_id = OLD.partner_id
              AND assignment_status IN (
                  'assigned',
                  'accepted',
                  'picked_up'
              )
        )
        WHERE partner_id = OLD.partner_id;

    END IF;

    IF TG_OP = 'DELETE' THEN
        RETURN OLD;
    END IF;

    RETURN NEW;
END;
$function$;


-- 11. Validate Order Status Transitions

CREATE OR REPLACE FUNCTION public.validate_order_status_transition()
RETURNS trigger
LANGUAGE plpgsql
AS $function$
BEGIN
    IF OLD.order_status = NEW.order_status THEN
        RETURN NEW;
    END IF;

    IF NOT (
        (OLD.order_status = 'pending'
            AND NEW.order_status IN ('confirmed', 'cancelled'))

        OR (OLD.order_status = 'confirmed'
            AND NEW.order_status IN ('preparing', 'cancelled'))

        OR (OLD.order_status = 'preparing'
            AND NEW.order_status IN ('ready', 'cancelled'))

        OR (OLD.order_status = 'ready'
            AND NEW.order_status IN ('picked_up', 'cancelled'))

        OR (OLD.order_status = 'picked_up'
            AND NEW.order_status = 'delivered')
    ) THEN

        RAISE EXCEPTION
            'Invalid order status transition: % -> %',
            OLD.order_status, NEW.order_status;

    END IF;

    RETURN NEW;
END;
$function$;


-- =====================================================
-- END OF FOODFUSION FUNCTIONS
-- Total: 11 functions
-- =====================================================