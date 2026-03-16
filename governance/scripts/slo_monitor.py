"""
SLO Monitor
Vérifie que chaque data product respecte ses SLOs déclarés dans le contrat :
  - freshness  : dernière mise à jour < seuil (daily = 24h)
  - completeness : colonnes clés sans NULL

Usage:
  python governance/scripts/slo_monitor.py
"""

import os
import sys
import yaml
import psycopg2
from datetime import datetime, timedelta, timezone


CONTRACTS = [
    "domains/customers/data_product/contract.yml",
    "domains/accounts/data_product/contract.yml",
    "domains/transactions/data_product/contract.yml",
    "domains/risk/data_product/contract.yml",
]

FRESHNESS_COLUMN = {
    "dim_customers":  "updated_at",
    "dim_accounts":   "opened_at",
    "fct_transactions": "created_at",
    "fct_risk_scores":  "evaluated_at",
}

FRESHNESS_THRESHOLDS = {
    "daily":  timedelta(hours=24),
    "hourly": timedelta(hours=1),
}


def get_connection():
    return psycopg2.connect(
        host=os.environ["DBT_HOST"],
        port=int(os.environ.get("DBT_PORT", 5432)),
        user=os.environ["DBT_USER"],
        password=os.environ["DBT_PASSWORD"],
        dbname=os.environ["DBT_DBNAME"],
    )


def check_freshness(cursor, table, freshness_slo):
    ts_col = FRESHNESS_COLUMN.get(table)
    if not ts_col:
        return None, f"No timestamp column configured for '{table}'"

    threshold = FRESHNESS_THRESHOLDS.get(freshness_slo)
    if not threshold:
        return None, f"Unknown freshness SLO: '{freshness_slo}'"

    cursor.execute(f"SELECT MAX({ts_col}) FROM {table}")
    row = cursor.fetchone()
    last_update = row[0] if row else None

    if last_update is None:
        return False, "Table is empty — no data"

    # Rendre last_update timezone-aware si nécessaire
    if last_update.tzinfo is None:
        last_update = last_update.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    age = now - last_update

    if age > threshold:
        return False, f"Last update {age} ago (threshold: {threshold}, last: {last_update.strftime('%Y-%m-%d %H:%M')} UTC)"
    return True, f"Last update {age} ago (OK)"


def check_completeness(cursor, table, columns):
    results = []
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    total = cursor.fetchone()[0]

    if total == 0:
        return [(col, False, "Table is empty") for col in columns]

    for col in columns:
        cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} IS NULL")
        null_count = cursor.fetchone()[0]
        pct = ((total - null_count) / total) * 100
        ok = null_count == 0
        msg = f"{pct:.1f}% complete ({null_count} nulls / {total} rows)"
        results.append((col, ok, msg))

    return results


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    try:
        conn = get_connection()
        cursor = conn.cursor()
    except Exception as e:
        print(f"[ERROR] Cannot connect to database: {e}")
        sys.exit(1)

    print(f"\n{'='*55}")
    print(f"  SLO Monitor — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC")
    print(f"{'='*55}")

    total_violations = 0

    for contract_rel in CONTRACTS:
        contract_path = os.path.join(base_dir, contract_rel)
        with open(contract_path) as f:
            contract = yaml.safe_load(f)

        dp    = contract["data_product"]
        name  = dp["name"]
        table = dp["output_port"]["table"]
        slo   = dp.get("slo", {})

        print(f"\n  [{name}] — {table}")

        # Freshness
        freshness_slo = slo.get("freshness")
        if freshness_slo:
            ok, msg = check_freshness(cursor, table, freshness_slo)
            if ok is None:
                print(f"    ~ freshness : SKIP ({msg})")
            elif ok:
                print(f"    ✓ freshness : {msg}")
            else:
                print(f"    ✗ freshness : VIOLATION — {msg}")
                total_violations += 1

        # Completeness
        completeness_cols = slo.get("completeness", [])
        if completeness_cols:
            results = check_completeness(cursor, table, completeness_cols)
            for col, ok, msg in results:
                if ok:
                    print(f"    ✓ completeness [{col}] : {msg}")
                else:
                    print(f"    ✗ completeness [{col}] : VIOLATION — {msg}")
                    total_violations += 1

    cursor.close()
    conn.close()

    print(f"\n{'='*55}")
    if total_violations == 0:
        print(f"  All SLOs OK — 0 violation(s)")
    else:
        print(f"  {total_violations} SLO violation(s) detected")
    print(f"{'='*55}\n")

    sys.exit(0 if total_violations == 0 else 1)


if __name__ == "__main__":
    main()
