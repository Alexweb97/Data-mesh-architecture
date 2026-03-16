include .env
export

.PHONY: up down seed run test all security audit validate validate-registry diff-contract quality slo docs healthcheck

up:
	docker compose up -d

down:
	docker compose down

seed:
	dbt seed --project-dir domains/customers/dbt_project --profiles-dir .
	dbt seed --project-dir domains/accounts/dbt_project --profiles-dir .
	dbt seed --project-dir domains/transactions/dbt_project --profiles-dir .
	dbt seed --project-dir domains/risk/dbt_project --profiles-dir .

run:
	dbt run --project-dir domains/customers/dbt_project --profiles-dir .
	dbt run --project-dir domains/accounts/dbt_project --profiles-dir .
	dbt run --project-dir domains/transactions/dbt_project --profiles-dir .
	dbt run --project-dir domains/risk/dbt_project --profiles-dir .

test:
	dbt test --project-dir domains/customers/dbt_project --profiles-dir .
	dbt test --project-dir domains/accounts/dbt_project --profiles-dir .
	dbt test --project-dir domains/transactions/dbt_project --profiles-dir .
	dbt test --project-dir domains/risk/dbt_project --profiles-dir .

security:
	docker exec -i finmesh_postgres psql -U $(DBT_USER) -d $(DBT_DBNAME) < governance/security/roles.sql

audit:
	docker exec -i finmesh_postgres psql -U $(DBT_USER) -d $(DBT_DBNAME) < governance/security/audit.sql

validate:
	python governance/scripts/validate_contract.py domains/customers/data_product/contract.yml
	python governance/scripts/validate_contract.py domains/accounts/data_product/contract.yml
	python governance/scripts/validate_contract.py domains/transactions/data_product/contract.yml
	python governance/scripts/validate_contract.py domains/risk/data_product/contract.yml

validate-registry:
	python governance/scripts/validate_registry.py

diff-contract:
	@if [ -z "$(OLD)" ] || [ -z "$(NEW)" ]; then \
		echo "Usage: make diff-contract OLD=<old.yml> NEW=<new.yml>"; \
		exit 1; \
	fi
	python governance/scripts/check_breaking_changes.py $(OLD) $(NEW)

quality:
	python governance/scripts/quality_check.py

slo:
	python governance/scripts/slo_monitor.py

docs:
	dbt docs generate --project-dir domains/customers/dbt_project --profiles-dir .
	dbt docs serve --project-dir domains/customers/dbt_project --profiles-dir . --port 8081


healthcheck:
	bash platform/infrastructure/healthcheck.sh

all: seed run test
