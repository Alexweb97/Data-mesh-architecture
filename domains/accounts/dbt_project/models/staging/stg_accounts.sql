SELECT
    account_id::uuid        AS account_id,
    customer_id::uuid       AS customer_id,
    account_type            AS account_type,
    balance::decimal        AS balance,
    currency                AS currency,
    status                  AS account_status,
    closed_at::timestamp    AS closed_at,
    opened_at::timestamp    AS opened_at
FROM {{source('raw', 'raw_accounts')}}