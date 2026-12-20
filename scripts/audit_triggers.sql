-- функция записи изменений в журнал аудита
-- функция записи изменений в журнал аудита
CREATE OR REPLACE FUNCTION audit_trigger_func() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log(table_name, operation, user_name, changed_at, old_values, new_values)
        VALUES (TG_TABLE_NAME, 'INSERT', current_user, now(), NULL, row_to_json(NEW)::text);
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log(table_name, operation, user_name, changed_at, old_values, new_values)
        VALUES (TG_TABLE_NAME, 'UPDATE', current_user, now(), row_to_json(OLD)::text, row_to_json(NEW)::text);
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log(table_name, operation, user_name, changed_at, old_values, new_values)
        VALUES (TG_TABLE_NAME, 'DELETE', current_user, now(), row_to_json(OLD)::text, NULL);
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- триггеры на ключевые таблицы
DROP TRIGGER IF EXISTS audit_client ON client;
CREATE TRIGGER audit_client
    AFTER INSERT OR UPDATE OR DELETE ON client
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_func();

DROP TRIGGER IF EXISTS audit_subscription ON subscription;
CREATE TRIGGER audit_subscription
    AFTER INSERT OR UPDATE OR DELETE ON subscription
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_func();

DROP TRIGGER IF EXISTS audit_training ON training;
CREATE TRIGGER audit_training
    AFTER INSERT OR UPDATE OR DELETE ON training
    FOR EACH ROW EXECUTE FUNCTION audit_trigger_func();