# finmesh

Implémentation d'une architecture **Data Mesh** appliquée au domaine financier.
Construit sur **dbt + PostgreSQL** avec une couche complète de gouvernance et sécurité.

---

## Objectifs

- Implémenter une architecture Data Mesh (domaines, data products, output ports)
- Maîtriser les conventions de modélisation dimensionnelle (Kimball : `fct_` / `dim_`)
- Construire des contrats de données versionnés avec détection de breaking changes
- Implémenter la sécurité en profondeur (RBAC, RLS, audit trail)
- Automatiser la gouvernance (validation, qualité, monitoring SLO)

---

## Architecture

```
finmesh/
├── domains/                    # 4 domaines métier indépendants
│   ├── customers/              # Profils clients
│   ├── accounts/               # Comptes financiers
│   ├── transactions/           # Transactions (ledger immuable)
│   └── risk/                   # Scores de risque
│       ├── data_product/
│       │   └── contract.yml    # Contrat de données versionné
│       └── dbt_project/
│           ├── models/
│           │   ├── staging/    # Nettoyage et cast des données brutes
│           │   └── marts/      # Modèles finaux (dim_* / fct_*)
│           └── seeds/          # Données de test CSV
├── governance/
│   ├── catalog/
│   │   └── registry.yml        # Catalogue centralisé des data products
│   ├── scripts/
│   │   ├── validate_contract.py    # Validation schéma vs base de données
│   │   ├── validate_registry.py    # Validation catalogue vs contrats
│   │   ├── check_breaking_changes.py  # Détection breaking changes semver
│   │   ├── quality_check.py        # Contrôles qualité métier
│   │   └── slo_monitor.py          # Monitoring SLO (freshness, completeness)
│   ├── security/
│   │   ├── roles.sql           # RBAC + Row Level Security
│   │   └── audit.sql           # Audit trail des accès
│   └── policies/
│       └── data_classification_policy.md
├── platform/
│   ├── infrastructure/
│   │   ├── init.sql            # Initialisation PostgreSQL
│   │   └── healthcheck.sh
│   └── shared_utils/           # Templates réutilisables
├── docs/
│   └── governance_security.md  # Documentation complète governance
├── docker-compose.yml          # PostgreSQL local
├── profiles.yml                # Connexion dbt (via env_var)
├── Makefile                    # Commandes automatisées
└── .env.example                # Template variables d'environnement
```

---

## Domaines et Data Products

| Domaine | Data Product | Table | Owner |
|---|---|---|---|
| customers | customer-directory | `dim_customers` | team-users |
| accounts | accounts-directory | `dim_accounts` | team-finance |
| transactions | transaction-directory | `fct_transactions` | team-transaction |
| risk | risk_directory | `fct_risk_scores` | team-risk |

### Conventions de nommage

- **`dim_`** (dimension) : entité descriptive, mise à jour périodique (clients, comptes)
- **`fct_`** (fact) : événement immuable ou mesure (transactions, scores)

---

## Prérequis

- Docker & Docker Compose v2
- Python 3.11+ avec [uv](https://docs.astral.sh/uv/)
- dbt-postgres

```bash
uv venv .venv
source .venv/bin/activate
uv pip install dbt-postgres pyyaml psycopg2-binary
```

---

## Installation

**1. Cloner le dépôt**

```bash
git clone <url-du-repo>
cd finmesh
```

**2. Configurer les variables d'environnement**

```bash
cp .env.example .env
# Éditer .env avec vos valeurs
```

**3. Démarrer PostgreSQL**

```bash
make up
```

**4. Charger les données et lancer les modèles dbt**

```bash
make all
```

---

## Commandes disponibles

| Commande | Description |
|---|---|
| `make up` | Démarrer PostgreSQL (Docker) |
| `make down` | Arrêter PostgreSQL |
| `make seed` | Charger les données de test (CSV → PostgreSQL) |
| `make run` | Exécuter les modèles dbt (staging + marts) |
| `make test` | Lancer les tests dbt |
| `make all` | seed + run + test |
| `make security` | Appliquer RBAC + Row Level Security |
| `make audit` | Créer l'audit trail |
| `make validate` | Valider les contrats vs schéma en base |
| `make validate-registry` | Valider le catalogue vs contrats |
| `make quality` | Contrôles qualité métier |
| `make slo` | Monitoring SLO (freshness + completeness) |
| `make diff-contract OLD=<v1.yml> NEW=<v2.yml>` | Détecter les breaking changes |
| `make docs` | Générer et servir la documentation dbt (port 8081) |
| `make healthcheck` | Vérifier l'état de PostgreSQL |

---

## Gouvernance

### Contrats de données

Chaque data product publie un contrat versionné en **semver** (`MAJOR.MINOR.PATCH`) :

```yaml
data_product:
  name: customer-directory
  version: "1.0.0"
  domain: customers
  owner: team-users

  changelog:
    - version: "1.0.0"
      date: "2026-03-16"
      type: initial
      changes:
        - "Version initiale du contrat"

  output_port:
    table: dim_customers
    schema:
      - name: customer_id
        type: uuid
        nullable: false
        description: "Unique customer identifier"

  slo:
    freshness: "daily"
    availability: "99.5%"
    completeness: [customer_id, email, country]

  classification: confidential
  tags: [customers, pii]
```

**Règles semver :**
- `MAJOR` : breaking change (colonne supprimée, type modifié)
- `MINOR` : ajout de colonne
- `PATCH` : correction de description, SLO, metadata

### Sécurité

**RBAC** — 4 rôles PostgreSQL avec permissions minimales :
- `role_customers` : accès complet à `dim_customers`
- `role_accounts` : accès à `dim_accounts` + `customer_id` de `dim_customers`
- `role_transactions` : accès à `fct_transactions` + `customer_id` de `dim_customers`
- `role_risk` : accès à `fct_risk_scores` + colonnes non-sensibles de `dim_customers`

**Row Level Security** — `dim_customers` : seul `role_customers` voit tous les statuts. Les autres rôles ne voient que les comptes `active`.

**Audit Trail** — Chaque accès à `dim_customers` via la vue `v_customers_audited` est enregistré dans `audit_log` avec : timestamp, table, action, utilisateur, requête.

---

## Lineage

La documentation dbt inclut le graphe de lineage complet :

```
raw_customers    → stg_customers    → dim_customers
raw_accounts     → stg_accounts     → dim_accounts
raw_transactions → stg_transactions → fct_transactions
raw_risk_scores  → stg_risk_scores  → fct_risk_scores
```

Pour visualiser :

```bash
make docs
# Ouvrir http://localhost:8081
```

---

## Stack technique

| Composant | Rôle |
|---|---|
| PostgreSQL 15 | Base de données |
| dbt-postgres | Transformation et tests |
| Docker Compose | Infrastructure locale |
| Python + pyyaml + psycopg2 | Scripts de gouvernance |
| uv | Gestion de l'environnement Python |
