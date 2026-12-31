-- =====================================================
-- FOODFUSION ADVANCED DBMS PROJECT
-- PostgreSQL Trigger Definitions
-- Schema: public
-- Total Triggers: 4
-- =====================================================


-- 1. ORDER STATUS CHANGE TRIGGER
-- Executes after an order status is updated.
-- Records old and new status in order_status_history.

CREATE TRIGGER trg_order_status_change
AFTER UPDATE OF order_status ON orders
FOR EACH ROW
EXECUTE FUNCTION public.record_order_status_change();


-- 2. DELIVERY PARTNER AVAILABILITY TRIGGER
-- Executes after INSERT, UPDATE or DELETE
-- on delivery_assignments.
-- Recalculates delivery partner availability.

CREATE TRIGGER trg_update_partner_availability
AFTER INSERT OR DELETE OR UPDATE ON delivery_assignments
FOR EACH ROW
EXECUTE FUNCTION public.update_partner_availability();


-- 3. COMPLETED PAYMENT VALIDATION TRIGGER
-- Executes before INSERT or relevant UPDATE
-- on the payments table.
-- Validates completed payment amounts.

CREATE TRIGGER trg_validate_completed_payment
BEFORE INSERT OR UPDATE OF payment_status, amount, order_id ON payments
FOR EACH ROW
EXECUTE FUNCTION public.validate_completed_payment();


-- 4. ORDER STATUS TRANSITION VALIDATION TRIGGER
-- Executes before an order status is updated.
-- Prevents invalid order status transitions.

CREATE TRIGGER trg_validate_order_status_transition
BEFORE UPDATE OF order_status ON orders
FOR EACH ROW
EXECUTE FUNCTION public.validate_order_status_transition();


-- =====================================================
-- END OF FOODFUSION TRIGGER DEFINITIONS
-- =====================================================