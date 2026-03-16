SELECT
    account_id,
    customer_id,
    account_type,
    balance,
    currency,
    account_status AS status,
    opened_at,
    closed_at
FROM {{ref('stg_accounts')}}