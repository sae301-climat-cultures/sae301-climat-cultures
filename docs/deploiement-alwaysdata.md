# Déploiement sur AlwaysData (D17 du 04/12/2026, CI/CD du 11/12/2026)

Site « Python WSGI » natif, sans Docker (`docker-compose.yml` reste l'environnement de développement).
L'application et la base (référentiel, faits précalculés, comptes) sont sur AlwaysData (E1, rectifiée le 10/12/2026).
Seule l'API FLORA-Data reste en local.

## Comment ça marche

Deux workflows GitHub Actions, dans `.github/workflows/` :

| Workflow | Quand | Ce qu'il fait |
|---|---|---|
| `ci.yml` | chaque push (hors `dev`) et chaque pull request | PostgreSQL 16 **vide** → `scripts/migrer.py` (01 à 05) → rejeu sans effet → `pytest tests` |
| `deployer.yml` | chaque push sur `dev` (pull request fusionnée), ou à la main (*Actions > Déployer sur AlwaysData > Run workflow*) | les mêmes tests, puis : migrations de la base AlwaysData, envoi du code par `rsync`, `pip install`, redémarrage du site par l'API AlwaysData, contrôle de `/api/health`, `/` et `/sources` |

Le **résumé du run** (page du workflow dans l'onglet Actions) sert de preuve de déploiement : commit, date,
migrations appliquées et code HTTP de chaque page.

### Migrations : `scripts/migrer.py`

`01_schema.sql` commence par `DROP SCHEMA flora CASCADE` : rejoué, il effacerait la base. `migrer.py` applique chaque
fichier `sql/0*.sql` **une seule fois**, dans l'ordre, et le note dans `public.flora_migration` (nom + empreinte SHA-256).

- Une nouvelle évolution du schéma = un **nouveau fichier** `sql/06_….sql`, jamais la modification d'un fichier déjà appliqué :
  le déploiement s'arrête (code 2) si un fichier appliqué a changé.
- `python scripts/migrer.py --verifier` montre l'état sans rien écrire.
- Base déjà créée à la main avant le CI/CD : `python scripts/migrer.py --marquer-tout` une fois, pour ne rien rejouer.
- `sql/10_requetes_pages.sql` (requêtes des pages) et `sql/20_charger_faits.sql` (chargement psql) ne sont pas des migrations.

## Réglages, une seule fois

### Sur AlwaysData

1. **Base** : *Bases de données > PostgreSQL > Ajouter*. Noter hôte (`postgresql-<compte>.alwaysdata.net`), base, utilisateur, mot de passe.
2. **Python** : *Environnement > Python*, version **3.12** (celle du CI).
3. **SSH** : *Accès distant > SSH*, activer la connexion par clé pour l'utilisateur du compte, et ajouter la **clé publique** de déploiement
   (générée par `ssh-keygen -t ed25519 -f flora_deploy -N ""` ; la clé privée va dans GitHub, jamais dans le dépôt).
4. **Site** : *Web > Sites > Ajouter* :
   - type : Python WSGI ;
   - application : `/home/<compte>/flora2050/wsgi.py` ;
   - répertoire de travail : `/home/<compte>/flora2050` ;
   - virtualenv : `/home/<compte>/flora2050/.venv` ;
   - variables d'environnement : `DATABASE_URL=postgresql+psycopg://…`, `SECRET_KEY=` (longue valeur aléatoire), `FLASK_ENV=production`.
   Noter l'**identifiant du site** (dans l'URL de la page du site, ou `GET /v1/site/` de l'API).
5. **Jeton d'API** : *Profil > Jetons d'API > Ajouter*.

### Sur GitHub

*Settings > Environments > New environment* : `alwaysdata`, puis :

| Type | Nom | Valeur |
|---|---|---|
| Variable | `ALWAYSDATA_COMPTE` | nom du compte AlwaysData |
| Variable | `ALWAYSDATA_SITE_ID` | identifiant du site (étape 4) |
| Variable | `ALWAYSDATA_URL` | `https://<compte>.alwaysdata.net` |
| Secret | `ALWAYSDATA_SSH_KEY` | contenu de la clé **privée** `flora_deploy` |
| Secret | `ALWAYSDATA_API_TOKEN` | jeton d'API (étape 5) |
| Secret | `DATABASE_URL` | `postgresql://<utilisateur>:<mot de passe>@postgresql-<compte>.alwaysdata.net:5432/<base>` |

Sans ces réglages, le déploiement s'arrête à la première étape en nommant ce qui manque.
Les migrations sont lancées depuis GitHub : la base AlwaysData doit accepter les connexions extérieures (c'est le cas par défaut).

## Faits précalculés (hors CI/CD)

Le précalcul tourne sur un poste de l'équipe, car les séries (FLORA-Data, ~180 Go) restent en local :

```
python -m flora_data.precalcul                       # dépôt sae301-flora-data
python -m flora_data.outils.charger_faits --sql sql/20_charger_faits.sql --faits <export>/precalcul/OPEN_METEO/HIGHRESMIP --sortie charger.sql
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f charger.sql   # DATABASE_URL de la base AlwaysData
python scripts/importer_e2.py --reference <dossier reference> --sources OPEN_METEO
```

Le volume de la France (4,2 Go mesurés en local, C9) est à comparer au quota de l'abonnement : en cas de dépassement,
charger d'abord une région (par exemple le 77).

## En cas de problème

- **Revenir en arrière** : *Actions > Déployer sur AlwaysData > Run workflow* en choisissant une branche ou un tag antérieur (par exemple `J2`)
  (le code est renvoyé tel quel ; une migration déjà appliquée n'est pas défaite).
- **Logs du site** : `~/admin/logs/` en SSH, ou *Web > Sites > Logs*.
