"""
Data Quality Checker
Usage: python governance/scripts/quality_check.py
"""

import os
import psycopg2


def connect():
    return psycopg2.connect(
        host=os.environ["DBT_HOST"],
        port=int(os.environ["DBT_PORT"]),
        user=os.environ["DBT_USER"],
        password=os.environ["DBT_PASSWORD"],
        dbname=os.environ["DBT_DBNAME"],
    )


def check_customers(cursor):
    cursor.execute("""
        SELECT
            COUNT(*)        AS total,
            COUNT(email)    AS email_ok,
            COUNT(country)  AS country_ok
        FROM dim_customers
    """)
    row = cursor.fetchone()
    total, email_ok, country_ok = row
    
    email_pct = email_ok / total * 100
    country_pct = country_ok / total * 100
    
    print("\n Quality Report - dim_customers")
    print(f" email completeness : {email_pct:.1f}% (threshold: 99%)")
    print(f" country completeness : {country_pct:.1f}% (threshold: 95%)")
    
    return email_pct >= 99 and country_pct >= 95


def check_transactions(cursor):
    # 1. Montants négatifs
    cursor.execute("SELECT COUNT(*) FROM fct_transactions WHERE amount < 0")
    negative_count = cursor.fetchone()[0]

    # 2. Complétude currency
    cursor.execute("SELECT COUNT(*), COUNT(currency) FROM fct_transactions")
    total, currency_ok = cursor.fetchone()
    currency_pct = currency_ok / total * 100

    print("\n  Quality Report — fct_transactions")
    print(f"  negative amounts : {negative_count}  (threshold: 0)")
    print(f"  currency completeness: {currency_pct:.1f}%  (threshold: 100%)")

    return negative_count == 0 and currency_pct == 100

    
def check_risk_scores(cursor):
    # 1. Scores hors limites
    cursor.execute("SELECT COUNT(*) FROM fct_risk_scores WHERE score < 0 OR score > 100")
    out_of_range = cursor.fetchone()[0]

    # 2. Cohérence score / risk_level
    cursor.execute("""
        SELECT COUNT(*) FROM fct_risk_scores
        WHERE score > 75 AND risk_level NOT IN ('high', 'critical')
    """)
    incoherent = cursor.fetchone()[0]

    print("\n  Quality Report — fct_risk_scores")
    print(f"  scores out of range (0-100) : {out_of_range}  (threshold: 0)")
    print(f"  incoherent score/risk_level : {incoherent}  (threshold: 0)")

    return out_of_range == 0 and incoherent == 0


if __name__ == "__main__":
    conn = connect()
    cursor = conn.cursor()
    
    check_customers(cursor)
    check_transactions(cursor)
    check_risk_scores(cursor)
    
    cursor.close()
    conn.close()