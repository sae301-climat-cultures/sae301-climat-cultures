# sae301-climat-cultures

## Base : chargement des données climatiques de référence

1. Schéma et données de référence : `sql/01_schema.sql`, `sql/02_donnees_reference.sql`, puis
   `sql/03_modeles_nex_drias.sql` (simulations NEX-GDDP et DRIAS importées par FLORA-Data).
2. Rattachement des communes (E2, produit par le dépôt `sae301-flora-data`) :
   ```
   pip install -r requirements-donnees.txt
   DATABASE_URL=postgresql://flora:…@127.0.0.1:5432/flora python scripts/importer_e2.py --reference F:/flora-data/reference
   ```
   `--verifier` contrôle les fichiers sans rien écrire. Rejouable, en une seule transaction.

Tests de la base (base de test uniquement, le schéma y est recréé) :
`DATABASE_URL_TEST=postgresql+psycopg://…/base_test pytest tests/test_requetes_sql.py tests/test_import_e2.py`
