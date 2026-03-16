# Gouvernance & Sécurité — Finmesh

Documentation des pratiques de gouvernance et sécurité mises en place dans ce projet.

---

## 1. Secrets Management

**Objectif :** Ne jamais stocker de mots de passe ou credentials en clair dans le code.

**Ce qui a été fait :**
- Création d'un fichier `.env` à la racine contenant les variables d'environnement (`DBT_HOST`, `DBT_PORT`, `DBT_USER`, `DBT_PASSWORD`, `DBT_DBNAME`)
- Modification de `profiles.yml` pour utiliser `{{ env_var('...') }}` au lieu de valeurs en dur
- Ajout de `.env` dans `.gitignore` — ce fichier ne sera jamais versionné
- Création de `.env.example` comme template pour les nouveaux développeurs
- Chargement automatique des variables via `include .env` + `export` dans le Makefile

**Commande :** `make all` charge automatiquement les variables.

**Fichiers concernés :**
- `profiles.yml`
- `.env` (non versionné)
- `.env.example`
- `Makefile`

---

## 2. Role-Based Access Control (RBAC)

**Objectif :** Chaque domaine ne peut accéder qu'aux données dont il a besoin (principe du moindre privilège).

**Ce qui a été fait :**
- Création d'un rôle PostgreSQL par domaine : `role_customers`, `role_accounts`, `role_transactions`, `role_risk`
- Permissions minimales par rôle — exemple : `role_risk` ne peut lire que `customer_id` et `account_status` de `dim_customers`, pas le `full_name` ni l'`email`
- Activation du Row Level Security (RLS) sur `dim_customers`
- Policy RLS : `role_customers` voit toutes les lignes, les autres domaines ne voient que les clients `active`

**Commande :** `make security`

**Fichier concerné :** `governance/security/roles.sql`

---

## 3. Audit Trail

**Objectif :** Tracer qui accède à quelles données, quand, et depuis où.

**Ce qui a été fait :**
- Création d'une table `audit_log` qui stocke : `event_time`, `table_name`, `action`, `user_name`, `query`
- Création d'une fonction `log_audit_event()` qui insère une entrée dans `audit_log`
- Création d'une vue `v_customers_audited` — chaque `SELECT` sur cette vue appelle automatiquement `log_audit_event()` et trace l'accès
- Les consommateurs de `dim_customers` doivent utiliser la vue, jamais la table directement

**Commande :** `make audit`

**Vérification :**
```sql
SELECT * FROM audit_log;
```

**Fichier concerné :** `governance/security/audit.sql`

---

## 4. Data Contract Enforcement

**Objectif :** Vérifier automatiquement que les tables en base respectent ce qui est déclaré dans les `contract.yml`.

**Ce qui a été fait :**
- Création d'un script Python `validate_contract.py` qui lit un `contract.yml` et vérifie :
  - Chaque colonne déclarée existe en base avec le bon type
  - Les colonnes `completeness` ne contiennent pas de valeurs nulles
- Le script retourne un exit code 1 en cas d'échec — compatible CI/CD

**Commande :** `make validate`

**Fichier concerné :** `governance/scripts/validate_contract.py`

---

## 5. Versionning des Contrats / Breaking Changes

**Objectif :** Détecter automatiquement les changements incompatibles entre deux versions d'un contrat.

**Types de changements :**
- **Breaking** : colonne supprimée, type changé, nullable `true → false`
- **Non-breaking** : colonne ajoutée, description modifiée, nullable `false → true`

**Ce qui a été fait :**
- Création d'un script Python `check_breaking_changes.py` qui compare deux versions d'un contrat
- Rapport détaillé avec classification breaking / non-breaking
- Exit code 1 si breaking change détecté — bloque un déploiement en CI/CD

**Commande :** `make diff-contract OLD=<old.yml> NEW=<new.yml>`

**Fichier concerné :** `governance/scripts/check_breaking_changes.py`

---

## 6. Data Quality

**Objectif :** Vérifier des règles métier au-delà des tests structurels dbt.

**Ce qui a été fait :**
- Création d'un script Python `quality_check.py` avec des vérifications métier par table :
  - `dim_customers` : complétude `email` (≥ 99%) et `country` (≥ 95%)
  - `fct_transactions` : pas de montants négatifs, complétude `currency` (= 100%)
  - `fct_risk_scores` : scores entre 0 et 100, cohérence `score` / `risk_level`

**Commande :** `make quality`

**Fichier concerné :** `governance/scripts/quality_check.py`

---

## Récapitulatif des commandes

| Commande | Action |
|---|---|
| `make up` | Démarre PostgreSQL (Docker) |
| `make all` | Seed + Run + Test (dbt) |
| `make security` | Applique les rôles et policies RLS |
| `make audit` | Crée la table d'audit et la vue auditée |
| `make validate` | Vérifie les contrats contre la base |
| `make diff-contract OLD=x NEW=y` | Détecte les breaking changes entre deux contrats |
| `make quality` | Lance les vérifications de qualité métier |
| `make down` | Arrête PostgreSQL |
