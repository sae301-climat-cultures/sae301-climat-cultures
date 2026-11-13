# FLORA2050 — Climat & Cultures

SAÉ 3.01 · BUT Informatique · IUT de Créteil-Vitry · Groupe FA2

Application web qui dit à un non-expert si une culture restera viable dans sa commune d'ici 2050, **quand la semer** et **pourquoi** : le cycle de la plante est simulé stade par stade sur des projections climatiques (Open-Meteo, CMIP6), et chaque verdict s'explique phase par phase, avec la fourchette entre modèles.

## Où trouver quoi

| Dossier | Contenu |
|---|---|
| `docs/J1/` | Rendu du jalon J1, tel que rendu (tag `J1`) |
| `docs/conception/` | Contrat d'interface, note de conception (moteur, lecture multi-échelle, scoring, sources), architecture, client API |
| `docs/data/` | Dictionnaire des données (`dictionnaire_donnees.xlsx`) |
| `backlog/` | Backlog priorisé (`backlog.md`) et sa source (`backlog.csv`, une issue GitHub par ligne) |
| `sql/` | Création du schéma en étoile et données de référence (PostgreSQL) |
| `tests/` | Tests (contraintes SQL, puis moteur et client API) |
| `scripts/` | Création des issues GitHub à partir du backlog |

## Base de données

```bash
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql
# Sur une base de test uniquement :
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_contraintes.sql
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_vues.sql
```

## Secrets

Aucun identifiant dans le dépôt : copier `.env.example` en `.env` (ignoré par Git).

## Données

Projections climatiques : [Open-Meteo](https://open-meteo.com/) (CC BY 4.0). Projection ≠ prévision.
