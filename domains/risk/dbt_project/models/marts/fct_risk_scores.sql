SELECT
    risk_score_id,
    customer_id,
    score,
    risk_level,
    model_version,
    evaluated_at
FROM {{ref('stg_risk_scores')}}