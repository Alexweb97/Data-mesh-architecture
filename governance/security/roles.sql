-- ============================================================
-- FINMESH - Role-Based Access Control
-- Run with: psql -h localhost -p 5433 -U datamesh -d finmesh -f governance/security/roles.sql
-- ============================================================

-- ------------------------------------------------------------
-- 1. Create one role per domain
-- ------------------------------------------------------------
DO $$ BEGIN
  CREATE ROLE role_customers;
  EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE ROLE role_accounts;
  EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE ROLE role_transactions;
  EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
  CREATE ROLE role_risk;
  EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ------------------------------------------------------------
-- 2. Grant minimal permissions per role (least privilege)
-- ------------------------------------------------------------

-- customers owns its own tables
GRANT SELECT ON dim_customers TO role_customers;

-- accounts can read dim_customers (customer_id only) and owns dim_accounts
GRANT SELECT (customer_id) ON dim_customers TO role_accounts;
GRANT SELECT ON dim_accounts TO role_accounts;

-- transactions can read dim_customers (customer_id only) and owns fct_transactions
GRANT SELECT (customer_id) ON dim_customers TO role_transactions;
GRANT SELECT ON fct_transactions TO role_transactions;

-- risk can read customer_id + account_status only (no PII)
GRANT SELECT (customer_id, account_status) ON dim_customers TO role_risk;
GRANT SELECT ON fct_risk_scores TO role_risk;

-- ------------------------------------------------------------
-- 3. Enable Row Level Security on sensitive tables
-- ------------------------------------------------------------
ALTER TABLE dim_customers ENABLE ROW LEVEL SECURITY;

-- Only role_customers can see all rows
CREATE POLICY customers_owner_policy ON dim_customers
  TO role_customers
  USING (true);

-- Other roles only see non-confidential rows (account_status = 'active')
CREATE POLICY customers_consumer_policy ON dim_customers
  TO role_accounts, role_transactions, role_risk
  USING (account_status = 'active');
