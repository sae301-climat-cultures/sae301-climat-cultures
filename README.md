# Magensia : Climat & Cultures

SAÉ 3.01 · BUT Informatique · IUT de Créteil-Vitry · Groupe FA2

Application web qui dit à un non-expert si une culture restera viable dans sa commune d'ici 2050, quand la semer et pourquoi : le cycle de la plante est simulé stade par stade sur des projections climatiques (Open-Meteo, CMIP6), et chaque verdict s'explique phase par phase, avec la fourchette entre modèles.

## Où trouver quoi

| Dossier | Contenu |
|---|---|
| `docs/J1/` | Rendu du jalon J1, tel que rendu (tag `J1`) |
| `docs/J2/` | Rendu de conception, tel que rendu (tag `J2`). Seule la copie du code de l'application, `DEV/En-plus/code-application/`, n'est pas reprise : c'est ce dépôt |
| `docs/conception/` | Document de conception ([`docConception.md`](docs/conception/docConception.md)), qui renvoie aux documents détaillés : architecture, modèle de données, calcul des indicateurs, contrat d'interface, client API, maquettes, RGPD, plan de tests, sources |
| `docs/suivi/` | Journal des décisions, état d'avancement, limites connues |
| `docs/contrat/` | Échantillon E1 au format du contrat |
| `docs/data/` | Dictionnaire des données (`dictionnaire_donnees.xlsx`) et seuils de toutes les cultures avec leurs sources (`seuils-toutes-cultures/`) |
| `backlog/` | Backlog priorisé (`backlog.md`) et sa source (`backlog.csv`, une issue GitHub par ligne) |
| `sql/` | Création du schéma en étoile et données de référence (PostgreSQL) |
| `tests/` | Tests (contraintes SQL, puis moteur et client API) |
| `scripts/` | `migrer.py` (schéma), `importer_e2.py` (communes), `charger_donnees.py` (chargement des faits), `export_echantillon.py` (échantillon E1), `tester_avec_pgserver.py` (tests sur un PostgreSQL jetable) |
| `.github/workflows/` | CI (tests sur base vide) et déploiement continu sur AlwaysData |

## Base de données

1. Schéma et données de référence : `DATABASE_URL=… python scripts/migrer.py` applique une seule fois, dans l'ordre,
   `sql/01_schema.sql`, `02_donnees_reference.sql`, `03_modeles_nex_drias.sql` (simulations NEX-GDDP et DRIAS),
   `04_referentiel_candidat.sql` (référentiel produit par `jimmy-data`) et `05_comptes.sql`.
2. Rattachement des communes (E2, produit par le dépôt `jimmy-data`) :
   ```
   pip install -r requirements-donnees.txt
   DATABASE_URL=postgresql://flora:…@127.0.0.1:5432/flora python scripts/importer_e2.py --reference <Jimmy-Data>/reference
   ```
   `--verifier` contrôle les fichiers sans rien écrire. Rejouable, en une seule transaction.
3. Faits précalculés : `python -m jimmy_data.precalcul`, puis `python -m jimmy_data.outils.charger_faits`
   (dépôt `jimmy-data`), qui assemble un script psql autour de `sql/20_charger_faits.sql`.

```bash
# Sur une base de test uniquement :
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_contraintes.sql
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_vues.sql
```

Tests de l'import (base de test uniquement) :
`DATABASE_URL_TEST=postgresql+psycopg://…/base_test pytest tests/test_requetes_sql.py tests/test_import_e2.py`

## Lancer, tester, déployer

- En local : `flask --app "app:create_app()" run --port 8100` (variables lues dans `.env`).
- Tests : `python scripts/tester_avec_pgserver.py` (PostgreSQL jetable), ou `DATABASE_URL_TEST=… pytest tests`.
- Déploiement : automatique sur AlwaysData à chaque fusion dans `main` (`dev` : tests seulement), voir [`docs/deploiement-alwaysdata.md`](docs/deploiement-alwaysdata.md).

## Secrets

Aucun identifiant dans le dépôt : copier `.env.example` en `.env` (ignoré par Git).

## Données

Projections climatiques : [Open-Meteo](https://open-meteo.com/) (CC BY 4.0) et DRIAS (Météo-France, CERFACS, IPSL, Licence Ouverte). Une projection n'est pas une prévision.
