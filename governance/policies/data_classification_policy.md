# Data Classification Policy — Finmesh

## Objectif

Définir les niveaux de classification des données et les règles associées pour chaque Data Product du projet Finmesh.

---

## Niveaux de classification

### `internal`

**Définition :** Données accessibles à tous les domaines internes du projet.

**Règles :**
- Accessible à tous les rôles (`role_customers`, `role_accounts`, `role_transactions`, `role_risk`)
- Pas d'audit obligatoire sur chaque accès
- Peut être utilisé dans des rapports et dashboards internes

**Exemples dans Finmesh :**
- `account_type`, `currency`, `transaction_type`

---

### `confidential`

**Définition :** Données sensibles contenant des informations personnelles (PII) ou financières critiques.

**Règles :**
- Accès restreint — chaque domaine ne peut lire que les colonnes dont il a besoin (least privilege)
- Audit obligatoire — chaque accès doit être tracé dans `audit_log`
- Les consommateurs doivent passer par la vue auditée (`v_customers_audited`), jamais par la table directement
- Row Level Security activé — les domaines consommateurs ne voient que les données `active`
- Interdit de copier ces données hors du domaine propriétaire sans approbation

**Exemples dans Finmesh :**
- `full_name`, `email` → domaine `customers`
- `balance`, `account_status` → domaine `accounts`
- `score`, `risk_level` → domaine `risk`

---

## Matrice d'accès par domaine

| Domaine consommateur | `dim_customers` | `dim_accounts` | `fct_transactions` | `fct_risk_scores` |
|---|---|---|---|---|
| `role_customers` | Toutes colonnes | — | — | — |
| `role_accounts` | `customer_id` uniquement | Toutes colonnes | — | — |
| `role_transactions` | `customer_id` uniquement | — | Toutes colonnes | — |
| `role_risk` | `customer_id`, `account_status` | — | — | Toutes colonnes |

---

## Responsabilités

- **Domain Owner** : responsable de la classification de ses données dans le `contract.yml`
- **Data Platform** : responsable de l'application technique des règles (RLS, RBAC, audit)
- **Tout contributeur** : doit respecter la classification lors de l'écriture de requêtes ou de modèles dbt
