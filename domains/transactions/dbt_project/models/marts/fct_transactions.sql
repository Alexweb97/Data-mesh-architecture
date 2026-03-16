SELECT
    transaction_id,
    account_id,
    customer_id,
    amount,
    currency,
    transaction_type,
    created_at
FROM {{ref('stg_transactions')}}