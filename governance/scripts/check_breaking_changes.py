"""
Data Contract Breaking Change Detector
Compares two versions of a contract and reports breaking vs non-breaking changes.

Usage:
  python governance/scripts/check_breaking_changes.py <old_contract.yml> <new_contract.yml>
"""

import sys
import yaml


def load_contract(path):
    with open(path) as f:
        return yaml.safe_load(f)


def extract_columns(contract):
    dp = contract.get("data_product", {})
    columns = dp.get("output_port", {}).get("schema", [])
    return {col["name"]: col for col in columns}


def check_breaking_changes(old_path, new_path):
    old_contract = load_contract(old_path)
    new_contract = load_contract(new_path)

    old_dp = old_contract.get("data_product", {})
    new_dp = new_contract.get("data_product", {})

    old_name = old_dp.get("name", old_path)
    new_name = new_dp.get("name", new_path)

    old_cols = extract_columns(old_contract)
    new_cols = extract_columns(new_contract)

    breaking     = []
    non_breaking = []

    # 1. Removed columns — always breaking
    for col_name in old_cols:
        if col_name not in new_cols:
            breaking.append(f"Column '{col_name}' was REMOVED")

    # 2. Added columns — non-breaking
    for col_name in new_cols:
        if col_name not in old_cols:
            non_breaking.append(f"Column '{col_name}' was ADDED")

    # 3. Changed columns
    for col_name in old_cols:
        if col_name not in new_cols:
            continue

        old_col = old_cols[col_name]
        new_col = new_cols[col_name]

        # Type change — breaking
        if old_col.get("type") != new_col.get("type"):
            breaking.append(
                f"Column '{col_name}' type changed: "
                f"{old_col.get('type')} → {new_col.get('type')}"
            )

        # nullable: true → false — breaking (consumers may have nulls)
        old_nullable = old_col.get("nullable", True)
        new_nullable = new_col.get("nullable", True)
        if old_nullable is True and new_nullable is False:
            breaking.append(
                f"Column '{col_name}' nullable changed: true → false"
            )

        # nullable: false → true — non-breaking
        if old_nullable is False and new_nullable is True:
            non_breaking.append(
                f"Column '{col_name}' nullable changed: false → true"
            )

        # Description change — non-breaking
        if old_col.get("description") != new_col.get("description"):
            non_breaking.append(f"Column '{col_name}' description updated")

    # 4. Print report
    print(f"\n{'='*55}")
    print(f"  Breaking Change Report")
    print(f"  Old: {old_name}")
    print(f"  New: {new_name}")
    print(f"{'='*55}")

    if breaking:
        print(f"\n  [BREAKING CHANGES] — consumers will be impacted:")
        for msg in breaking:
            print(f"    ✗ {msg}")
    else:
        print(f"\n  No breaking changes detected.")

    if non_breaking:
        print(f"\n  [NON-BREAKING CHANGES] — safe to deploy:")
        for msg in non_breaking:
            print(f"    + {msg}")

    total = len(breaking) + len(non_breaking)
    print(f"\n  {total} change(s): {len(breaking)} breaking, {len(non_breaking)} non-breaking\n")

    return len(breaking) == 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python check_breaking_changes.py <old.yml> <new.yml>")
        sys.exit(1)

    safe = check_breaking_changes(sys.argv[1], sys.argv[2])
    sys.exit(0 if safe else 1)
