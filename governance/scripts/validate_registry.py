"""
Data Product Registry Validator
Vérifie que chaque produit déclaré dans registry.yml :
  1. A un fichier contract.yml qui existe
  2. Le contrat est valide (champs obligatoires présents)
  3. La table déclarée dans le registry correspond à celle du contrat
  4. Le contrat a un champ version

Usage:
  python governance/scripts/validate_registry.py
"""

import os
import sys
import yaml


REGISTRY_PATH = "governance/catalog/registry.yml"

REQUIRED_CONTRACT_FIELDS = ["name", "version", "domain", "owner", "output_port", "slo", "classification"]


def load_yaml(path):
    with open(path) as f:
        return yaml.safe_load(f)


def validate_product(product, base_dir):
    name         = product.get("name")
    contract_rel = product.get("contract")
    registry_table = product.get("output_table")

    errors   = []
    warnings = []

    # 1. Fichier contract existe
    contract_path = os.path.join(base_dir, contract_rel)
    if not os.path.exists(contract_path):
        errors.append(f"Contract file not found: {contract_path}")
        return errors, warnings

    # 2. Charger et valider le contrat
    try:
        contract = load_yaml(contract_path)
    except yaml.YAMLError as e:
        errors.append(f"Invalid YAML in contract: {e}")
        return errors, warnings

    dp = contract.get("data_product", {})

    # 3. Champs obligatoires
    for field in REQUIRED_CONTRACT_FIELDS:
        if field not in dp:
            errors.append(f"Missing required field '{field}' in contract")

    # 4. Table registry vs contrat
    contract_table = dp.get("output_port", {}).get("table")
    if contract_table and registry_table and contract_table != registry_table:
        errors.append(
            f"Table mismatch — registry: '{registry_table}', contract: '{contract_table}'"
        )

    # 5. Champ version
    version = dp.get("version")
    if not version:
        errors.append("Contract missing 'version' field")
    else:
        parts = version.split(".")
        if len(parts) != 3 or not all(p.isdigit() for p in parts):
            warnings.append(f"Version '{version}' does not follow semver (MAJOR.MINOR.PATCH)")

    # 6. Schema non vide
    schema = dp.get("output_port", {}).get("schema", [])
    if not schema:
        errors.append("Contract schema is empty")

    # 7. SLO completeness non vide
    completeness = dp.get("slo", {}).get("completeness", [])
    if not completeness:
        warnings.append("SLO completeness list is empty")

    return errors, warnings


def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    registry_path = os.path.join(base_dir, REGISTRY_PATH)

    if not os.path.exists(registry_path):
        print(f"[ERROR] Registry not found: {registry_path}")
        sys.exit(1)

    registry = load_yaml(registry_path)
    products = registry.get("data_product_registry", {}).get("products", [])

    if not products:
        print("[ERROR] No products found in registry")
        sys.exit(1)

    print(f"\n{'='*55}")
    print(f"  Registry Validation — {len(products)} product(s)")
    print(f"{'='*55}")

    total_errors   = 0
    total_warnings = 0

    for product in products:
        name   = product.get("name", "unknown")
        domain = product.get("domain", "unknown")

        errors, warnings = validate_product(product, base_dir)
        total_errors   += len(errors)
        total_warnings += len(warnings)

        status = "PASS" if not errors else "FAIL"
        print(f"\n  [{status}] {name} (domain: {domain})")

        for err in errors:
            print(f"    ✗ {err}")
        for warn in warnings:
            print(f"    ! {warn}")
        if not errors and not warnings:
            print(f"    ✓ All checks passed")

    print(f"\n{'='*55}")
    print(f"  {len(products)} product(s) — {total_errors} error(s), {total_warnings} warning(s)")
    print(f"{'='*55}\n")

    sys.exit(0 if total_errors == 0 else 1)


if __name__ == "__main__":
    main()
