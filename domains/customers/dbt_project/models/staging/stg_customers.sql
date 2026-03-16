SELECT
    customer_id::uuid        AS customer_id,
    full_name       AS full_name,
    email           AS email,
    country         AS country,
    account_status  AS account_status,
    created_at::timestamp   AS created_at,
    updated_at::timestamp   AS updated_at
FROM {{source('raw', 'raw_customers')}}