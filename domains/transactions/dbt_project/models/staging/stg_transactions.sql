SELECT
    transaction_id::uuid    AS transaction_id,
    account_id::uuid        AS account_id,
    customer_id::uuid       AS customer_id,
    amount::decimal         AS amount,
    currency                AS currency,
    transaction_type        AS transaction_type,
    created_at::timestamp   AS created_at
FROM {{source('raw', 'raw_transactions')}}