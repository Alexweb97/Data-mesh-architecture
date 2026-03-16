DROP FUNCTION IF EXISTS log_audit_event(TEXT, TEXT, TEXT);
DROP VIEW IF EXISTS v_customers_audited;


CREATE TABLE IF NOT EXISTS audit_log(
    id          SERIAL PRIMARY KEY,
    event_time  TIMESTAMP DEFAULT now(),
    table_name  TEXT,
    action      TEXT,
    user_name   TEXT DEFAULT current_user,
    query       TEXT
);

-- -------------------------------------------
-- Function to log access events
-- -------------------------------------------
CREATE OR REPLACE FUNCTION log_audit_event(p_table TEXT, p_action TEXT, p_query TEXT)
RETURNS TEXT AS $$
BEGIN
    INSERT INTO audit_log (table_name, action, user_name, query)
    VALUES (p_table, p_action, current_user, p_query);
    RETURN 'logged';
END;
$$ LANGUAGE plpgsql;

-- -------------------------------------------------------
-- Audited view for dim_customers
-- Consumers use this view instead of the table directly
-----------------------------------------------------------
CREATE OR REPLACE VIEW v_customers_audited AS
SELECT
    customer_id,
    full_name,
    email,
    country,
    account_status,
    created_at,
    updated_at,
    log_audit_event('dim_customers', 'SELECT', 'access via v_customers_audited')
FROM dim_customers;