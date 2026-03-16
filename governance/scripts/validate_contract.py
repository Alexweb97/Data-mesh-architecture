"""
Data Contract Validator
Usage: python governance/scripts/validate_contract.py <path_to_contract.yml>
"""

import sys
import os
import yaml
import psycopg2

# PostgreSQL type mapping from contract types to postgres types
TYPE_MAP = {
    "uuid":      ["uuid"],
    "string":    ["character varying", "text", "varchar"],
    "decimal":   ["numeric", "decimal", "double precision", "real"],
    "integer":   ["integer", "bigint", "smallint"],
    "timestamp": ["timestamp without time zone", "timestamp with time zone"],
    "boolean":   ["boolean"],
}


def load_contract(path):
    with open(path) as f:
        return yaml.safe_load(f)


def connect():
    return psycopg2.connect(
        host=os.environ["DBT_HOST"],
        port=int(os.environ["DBT_PORT"]),
        user=os.environ["DBT_USER"],
        password=os.environ["DBT_PASSWORD"],
        dbname=os.environ["DBT_DBNAME"],
    )


def get_table_columns(cursor, table_name):
    cursor.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
    """, (table_name,))
    return {row[0]: row[1] for row in cursor.fetchall()}


def check_nulls(cursor, table_name, column):
    cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE {column} IS NULL")
    return cursor.fetchone()[0]


def validate(contract_path):
    contract     = load_contract(contract_path)
    dp           = contract.get("data_product", {})
    product_name = dp.get("name", contract_path)
    table_name   = dp.get("output_port", {}).get("table")
    columns      = dp.get("output_port", {}).get("schema", [])
    completeness = dp.get("slo", {}).get("completeness", [])

    print(f"\n{'='*55}")
    print(f"  Contract: {product_name}")
    print(f"  Table   : {table_name}")
    print(f"{'='*55}")

    conn   = connect()
    cursor = conn.cursor()
    db_columns = get_table_columns(cursor, table_name)

    passed = 0
    failed = 0

    # 1. Check each column exists with the right type
    for col in columns:
        name      = col["name"]
        expected  = col["type"]
        if name not in db_columns:
            print(f"  [FAIL] Column '{name}' not found in table")
            failed += 1
        else:
            actual        = db_columns[name]
            allowed_types = TYPE_MAP.get(expected, [expected])
            if actual in allowed_types:
                print(f"  [PASS] {name} ({actual})")
                passed += 1
            else:
                print(f"  [FAIL] {name} — expected {expected}, got {actual}")
                failed += 1

    # 2. Check completeness (no nulls)
    print("\n  Completeness checks:")
    for col in completeness:
        null_count = check_nulls(cursor, table_name, col)
        if null_count == 0:
            print(f"  [PASS] {col} — no nulls")
            passed += 1
        else:
            print(f"  [FAIL] {col} — {null_count} null(s) found")
            failed += 1

    cursor.close()
    conn.close()

    print(f"\n  Result: {passed} passed, {failed} failed")
    return failed == 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validate_contract.py <contract.yml>")
        sys.exit(1)

    success = validate(sys.argv[1])
    sys.exit(0 if success else 1)
