SELECT
    risk_score_id::uuid AS risk_score_id,
    customer_id::uuid   AS customer_id,
    score::decimal      AS score,
    risk_level          AS risk_level,
    model_version       AS model_version,
    evaluated_at::timestamp     AS evaluated_at
FROM {{source('raw', 'raw_risk_scores')}}