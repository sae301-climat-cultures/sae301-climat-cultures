# Déploiement sur AlwaysData (décision D17 du 04/12/2026)

Site « Python WSGI » natif, sans Docker. Le fichier `docker-compose.yml` reste l'environnement de développement.

## Une fois

1. Base PostgreSQL : *Bases de données > PostgreSQL*. Noter l'hôte, la base et l'utilisateur.
2. Code, en SSH :
   ```
   git clone <dépôt Forgejo> ~/flora2050 && cd ~/flora2050 && git checkout dev
   python -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```
3. Site : *Web > Sites > Ajouter*.
   - Type : Python WSGI.
   - Application : `~/flora2050/wsgi.py`.
   - Répertoire de travail : `~/flora2050`.
   - Virtualenv : `~/flora2050/.venv`.
   - Variables d'environnement : `DATABASE_URL=postgresql://…`, `SECRET_KEY=…` (une longue valeur aléatoire), `FLASK_ENV=production`.
4. Schéma et référentiel :
   ```
   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql \
        -f sql/03_modeles_nex_drias.sql -f sql/04_referentiel_candidat.sql
   ```
5. Communes : `python scripts/importer_e2.py --reference <dossier reference> --sources OPEN_METEO`.

## Faits précalculés

Le calcul tourne sur un poste de l'équipe (`python -m flora_data.precalcul`, dépôt `sae301-flora-data`). Les CSV
sont ensuite chargés avec `python -m flora_data.outils.charger_faits`, puis `psql "$DATABASE_URL" -f charger.sql`.

La base est sur AlwaysData (décision E1 rectifiée le 10/12/2026) : faits précalculés et référentiel des seuils.
Seule l'API FLORA-Data reste en local. Le volume de la France (4,2 Go mesurés en local, C9) est à comparer au
quota réel de l'abonnement.

## Mise à jour

`git pull`, puis *Redémarrer* le site dans l'administration.
