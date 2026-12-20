-- функция расчёта стоимости абонемента со скидкой
CREATE OR REPLACE FUNCTION calc_subscription_price(type_id INT, discount_percent NUMERIC DEFAULT 0)
RETURNS NUMERIC AS $$
DECLARE
    base_price NUMERIC;
BEGIN
    SELECT price INTO base_price FROM subscription_type WHERE id = type_id;
    IF base_price IS NULL THEN
        RAISE EXCEPTION 'тип абонемента % не найден', type_id;
    END IF;
    RETURN round(base_price * (1 - discount_percent / 100), 2);
END;
$$ LANGUAGE plpgsql;

-- процедура продления абонемента
CREATE OR REPLACE PROCEDURE renew_subscription(sub_id INT, days INT)
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE subscription
    SET end_date = end_date + (days || ' days')::interval,
        status = 'active'
    WHERE id = sub_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'абонемент % не найден', sub_id;
    END IF;
END;
$$;

-- функция проверки активности пропуска
CREATE OR REPLACE FUNCTION is_pass_active(sub_id INT)
RETURNS BOOLEAN AS $$
DECLARE
    active BOOLEAN;
BEGIN
    SELECT is_active INTO active FROM pass WHERE subscription_id = sub_id;
    RETURN COALESCE(active, FALSE);
END;
$$ LANGUAGE plpgsql;