-- =====================================================
-- FOODFUSION ADVANCED DBMS PROJECT
-- PostgreSQL Stored Procedures
-- Schema: public
-- Total Procedures: 3
-- =====================================================


-- 1. UPDATE ORDER STATUS
-- Updates the status of an existing order.

CREATE OR REPLACE PROCEDURE public.update_order_status(
    IN p_order_id integer,
    IN p_new_status character varying
)
LANGUAGE plpgsql
AS $procedure$
BEGIN
    UPDATE orders
    SET order_status = p_new_status
    WHERE order_id = p_order_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Order % does not exist', p_order_id;
    END IF;
END;
$procedure$;


-- 2. ASSIGN DELIVERY PARTNER
-- Checks order existence and partner availability
-- before assigning a delivery partner.

CREATE OR REPLACE PROCEDURE public.assign_delivery_partner(
    IN p_order_id integer,
    IN p_partner_id integer
)
LANGUAGE plpgsql
AS $procedure$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM orders
        WHERE order_id = p_order_id
    ) THEN
        RAISE EXCEPTION 'Order does not exist';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM delivery_partners
        WHERE partner_id = p_partner_id
          AND is_available = TRUE
    ) THEN
        RAISE EXCEPTION 'Delivery partner is unavailable';
    END IF;

    INSERT INTO delivery_assignments (
        order_id,
        partner_id,
        assignment_status,
        assigned_at
    )
    VALUES (
        p_order_id,
        p_partner_id,
        'assigned',
        CURRENT_TIMESTAMP
    );
END;
$procedure$;


-- 3. DEACTIVATE EXPIRED COUPONS
-- Deactivates coupons whose expiry date has passed.

CREATE OR REPLACE PROCEDURE public.deactivate_expired_coupons()
LANGUAGE plpgsql
AS $procedure$
BEGIN
    UPDATE coupons
    SET is_active = FALSE
    WHERE expiry_date < CURRENT_DATE
      AND is_active = TRUE;
END;
$procedure$;


-- =====================================================
-- END OF FOODFUSION STORED PROCEDURES
-- =====================================================