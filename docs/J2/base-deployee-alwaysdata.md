# Déploiement sur AlwaysData

Site « Python WSGI » natif, sans Docker (`docker-compose.yml` reste l'environnement de développement).
L'application et la base (référentiel, faits précalculés, comptes) sont sur AlwaysData.
Au MVP, l'API Jimmy-Data n'est pas sur AlwaysData : elle reste sur le poste de l'équipe (ou une machine cloud) et ne sert qu'au précalcul. Le site ne l'appelle jamais ; seul le chargement s'en sert.

## Comment ça marche

Deux workflows GitHub Actions, dans `.github/workflows/` :

| Workflow | Quand | Ce qu'il fait |
|---|---|---|
| `ci.yml` | chaque push (hors `main`) et chaque pull request | PostgreSQL 16 vide → `scripts/migrer.py` (01 à 05) → rejeu sans effet → `pytest tests` |
| `deployer.yml` | chaque push sur `main` (pull request `dev` → `main` fusionnée), ou à la main (*Actions > Déployer sur AlwaysData > Run workflow*) | les mêmes tests, puis : migrations de la base AlwaysData, envoi du code par `rsync`, `pip install`, redémarrage du site par l'API AlwaysData, contrôle de `/api/health`, `/` et `/sources` |

Le résumé du run (page du workflow dans l'onglet Actions) sert de preuve de déploiement : commit, date,
migrations appliquées et code HTTP de chaque page.

### Migrations : `scripts/migrer.py`

`01_schema.sql` commence par `DROP SCHEMA flora CASCADE` : rejoué, il effacerait la base. `migrer.py` applique chaque
fichier `sql/0*.sql` une seule fois, dans l'ordre, et le note dans `public.flora_migration` (nom + empreinte SHA-256).

- Une nouvelle évolution du schéma = un nouveau fichier `sql/06_….sql`, jamais la modification d'un fichier déjà appliqué :
  le déploiement s'arrête (code 2) si un fichier appliqué a changé.
- `python scripts/migrer.py --verifier` montre l'état sans rien écrire.
- Base déjà créée à la main avant le CI/CD : `migrer.py` s'arrête (code 3) plutôt que d'effacer un schéma `flora` sans historique. Vérifier son contenu, puis `--marquer-tout` s'il est à jour.
- `sql/10_requetes_pages.sql` (requêtes des pages) et `sql/20_charger_faits.sql` (chargement psql) ne sont pas des migrations.

## Réglages, une seule fois

### Sur AlwaysData

1. Base : *Bases de données > PostgreSQL > Ajouter*. Noter hôte (`postgresql-<compte>.alwaysdata.net`), base, utilisateur, mot de passe.
2. Python : la version par défaut du compte (3.13 le 11/12/2026), la même que le CI.
3. SSH : *Accès distant > SSH*, activer la connexion par clé pour l'utilisateur du compte, et ajouter la clé publique de déploiement
   (générée par `ssh-keygen -t ed25519 -f flora_deploy -N ""` ; la clé privée va dans GitHub, jamais dans le dépôt).
4. Site (déjà créé : `sae301-climat.alwaysdata.net`, id 1081486) : *Web > Sites*, type Python WSGI :
   - application : `www/sae301-climat-cultures/wsgi.py:app` (`app` est un alias de `application`) ;
   - répertoire de travail : `www/sae301-climat-cultures/` ; virtualenv : `www/sae301-climat-cultures/venv/` ;
   - variables d'environnement : `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (ou `DATABASE_URL`).
     `SECRET_KEY` est facultative : à défaut, l'application tire une clé au premier démarrage dans
     `instance/secret_key` (droits 600, jamais dans Git, conservée d'un déploiement à l'autre).
     `FLORA_MAQUETTE` est facultative aussi : par défaut, le site affiche la maquette cliquable à la place de ses
     pages. Avec `FLORA_MAQUETTE=0`, il revient aux pages calculées depuis la base.
   Si le répertoire ou le virtualenv changent, renseigner les variables GitHub `ALWAYSDATA_DOSSIER` et `ALWAYSDATA_VENV`.
5. Jeton d'API : *Profil > Jetons d'API > Ajouter*.

### Sur GitHub

*Settings > Environments > New environment* : `alwaysdata`, puis :

| Type | Nom | Valeur |
|---|---|---|
| Variable | `ALWAYSDATA_COMPTE` | nom du compte AlwaysData |
| Variable | `ALWAYSDATA_SITE_ID` | identifiant du site (étape 4) |
| Variable | `ALWAYSDATA_URL` | `https://<compte>.alwaysdata.net` |
| Variable (facultative) | `ALWAYSDATA_DOSSIER`, `ALWAYSDATA_VENV` | par défaut `www/sae301-climat-cultures` et `venv` |
| Secret | `ALWAYSDATA_SSH_KEY` | contenu de la clé privée `flora_deploy` |
| Secret | `ALWAYSDATA_API_TOKEN` | jeton d'API (étape 5) |
| Secret | `DATABASE_URL` | `postgresql://<utilisateur>:<mot de passe>@postgresql-<compte>.alwaysdata.net:5432/<base>` |

Sans ces réglages, le déploiement s'arrête à la première étape en nommant ce qui manque.
Les migrations sont lancées depuis GitHub : la base AlwaysData doit accepter les connexions extérieures (c'est le cas par défaut).

## Données : communes et faits précalculés (workflow « Charger les données »)

Les séries (Jimmy-Data, ~180 Go) et le précalcul restent sur le poste de l'équipe ; seule une archive part sur
GitHub, et c'est GitHub qui charge la base avec le secret `DATABASE_URL` (personne ne saisit de mot de passe).

1. Sur le poste qui a le précalcul (`python -m jimmy_data.precalcul`, dépôt `jimmy-data`), extraire la zone :
   l'offre Free d'AlwaysData a 1 Go en tout (fichiers + base) ; la France complète fait 3,9 Go : au projet complet, elle
   reste dans Jimmy-Data et le site l'appelle par l'API ([`architecture.md`](DEV/1-Document-conception/architecture.md) §1).
   ```
   python Outils/extraire_zone.py --depts 75 77 78 91 92 93 94 95 32 --sortie <dossier>
   ```
   Le dossier contient `reference/OPEN_METEO/` (E2) et `precalcul/<table>/<modele>.csv`. Le compresser en `donnees.zip`
   (les deux dossiers à la racine de l'archive).
2. Publier une release dont le tag commence par `donnees-`, sur la branche `main`, avec `donnees.zip` en pièce jointe :
   ```
   gh release create donnees-<zone>-<date> donnees.zip --target main --draft --title "…"
   gh release edit donnees-<zone>-<date> --draft=false
   ```
   (brouillon d'abord : la publication déclenche le chargement, l'archive doit déjà être jointe).
3. Le workflow `charger-donnees.yml` lance `scripts/charger_donnees.py` : migrations, communes (E2), faits
   (`sql/20_charger_faits.sql`, rejouable). Le résumé du run donne la taille de la base et le nombre de verdicts.

Île-de-France + Gers (11/12/2026) : 1 724 communes, 257 points, 171 Mo en base.

## En cas de problème

- Revenir en arrière : *Actions > Déployer sur AlwaysData > Run workflow* en choisissant une branche ou un tag antérieur (par exemple `J2`)
  (le code est renvoyé tel quel ; une migration déjà appliquée n'est pas défaite).
- Logs du site : `~/admin/logs/` en SSH, ou *Web > Sites > Logs*.
