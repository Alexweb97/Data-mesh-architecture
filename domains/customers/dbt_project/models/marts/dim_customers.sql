SELECT
    customer_id,
    full_name,
    email,
    country,
    account_status,
    created_at,
    updated_at
FROM {{ref('stg_customers')}}