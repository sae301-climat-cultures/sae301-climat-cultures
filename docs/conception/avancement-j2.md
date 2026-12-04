# Avancement du J2 : état au 04/12/2026 (soir)

Ce document dit **ce qui est fait, où, et comment le vérifier**. Les décisions et les questions encore ouvertes sont dans [`points-ouverts.md`](points-ouverts.md) (§1 bis, §1 ter, §1 quater). Ici, on ne répète pas les décisions : on montre où elles sont appliquées.

## 1. Où vit quoi

| Quoi | Dépôt | Branche | Dernier commit |
|---|---|---|---|
| Conception (contrat figé `contrat-v1`, note, points ouverts, RGPD, ce document) | `sae301-climat-cultures` | `feature/j2-conception` | voir `git log` |
| Application : schéma SQL, imports E2, 5 pages, `wsgi.py` | `sae301-climat-cultures` | `dev` | `d377065` |
| Application : comptes et favoris, blé resourcé, eau, avertissement « Moins précis » | `sae301-climat-cultures` | `feature/j2-comptes` (**pas encore fusionnée dans `dev`**) | `c6b008e` |
| Moteur, précalcul, référentiel, bilan hydrique | `sae301-flora-data` | `feat/pipeline-donnees-reelles` | `c18bc9f` |

Tout est poussé sur **Forgejo** (remote `forgejo`). Rien n'est poussé sur le GitHub `origin`.

## 2. Ce qui est fait

### 2.1 Moteur et précalcul (dépôt data)

- **Moteur phénologique** (`flora_data/moteur.py`) :
  - vectorisé, il simule tous les semis d'une série d'un coup ;
  - identique à l'oracle T20 (`ca5e2a4`) ;
  - issues : OK / RISQUE / CRITIQUE / LETAL / NON_BOUCLE / NON_EVALUABLE ;
  - score = 100 × Π(1 − poids × pénalité).
- **Agrégats** :
  - `nb_jours`, `max_consecutifs`, `cumul` ;
  - `duree_cycle` (règle `CYCLE_LONG`, décision A5) ;
  - **`satisfaction_eau`** (nouveau, `c18bc9f`) : ETR/ETM par stade, calculé par le bilan hydrique FAO-56 de `flora_data/bilan_hydrique.py`. Si la réserve utile du point est inconnue, la règle n'est pas évaluée et le reste du cycle l'est.
- **Précalcul France** (`flora_data/precalcul.py`) :
  - couverture : 7 modèles Open-Meteo HighResMIP, 6 399 points, 6 périodes, semis tous les 7 jours ;
  - durée : environ 2 min par modèle sur la machine de dev (14 min au total le 04/12, 0 erreur) ;
  - sortie : CSV à clés naturelles dans `F:/flora-data/export/precalcul/OPEN_METEO/HIGHRESMIP/` ;
  - réserve utile lue dans `reference/sol/reserve_utile_point_<SOURCE>.csv`.
- **Chargement** :
  - `flora_data.outils.charger_faits` produit un script psql à partir de `sql/20_charger_faits.sql` (tables de transit, ANALYZE, contrôle des comptes, `REFRESH` de `mv_verdict_commune`) ;
  - France entière : environ 30 min, base de 4,2 Go.

### 2.2 Référentiel candidat (dépôt data → `sql/04_referentiel_candidat.sql`)

Généré par `python -m flora_data.outils.preparer_referentiel --donnees F:/flora-data`. Il contient 16 règles, toutes `est_test = true`.

| Culture | Stades | Règles | Nouveau le 04/12 |
|---|---|---|---|
| Blé tendre d'hiver | 3 : semis → épi 1 cm (950 dj), → épiaison (670), → maturité physiologique (780) | GEL, GEL_LETAL, GEL_MONTAISON, GEL_FLORAISON, ECHAUDAGE, CYCLE_LONG (P90 286 j) | **Resourcé sans AgriClim** (B5, `331bd62`). Sources : ARVALIS 2022 (épi 1 cm 650-1250), INRAE Clermont UMR 1095 (épiaison 1620), ARVALIS (maturité = épiaison + 780). Le stade 2 nœuds est fusionné, faute de source primaire. |
| Maïs grain | 4 | GEL, CHALEUR_FLORAISON, ARRET_REMPLISSAGE, GEL_AUTOMNE (−2, éliminatoire), CYCLE_LONG (203 j) | — |
| Tournesol | 3 | GEL, GEL_FLORAISON, CHALEUR, **EAU_VEGETATIVE**, CYCLE_LONG (167 j) | **Règle d'eau** (E2). Seuil : ETR/ETM ≥ 0,7 de la levée à la floraison (Terres Inovia, via Terre-net, 24/06/2026). En dessous : RISQUE (pénalité 0,30, l'ordre de perte cité à 50 %), jamais CRITIQUE. |

Hypothèses du bilan hydrique, écrites dans la règle :
- ETo de Hargreaves, faute de rayonnement, de vent et d'humidité dans les données ;
- réservoir plein au semis ;
- Kc constant par stade : 0,35 / 0,72 / 0,82, d'après le tableau 12 de FAO-56 ;
- p = 0,45 (tableau 22) ;
- pluie entièrement utile.

Contrôle (modèle CMCC) : à Auch et à Melun (RU ≈ 115 mm), le ratio ne descend jamais sous 0,77, ni en 1991-2020 ni en 2031-2050. La règle pèse surtout sur les sols superficiels, comme sur les cartes de Terres Inovia.

### 2.3 Application (`feature/j2-comptes`)

- **5 pages** (D18) : accueil et recherche, département (carte), commune, culture, sources. Elles lisent `mv_verdict_commune`. Temps de réponse : fiche commune 0,2 à 0,3 s, carte de département 0,5 s.
- **Avertissement « Moins précis »** (E2) : requête `precision_culture`, gabarit `main/_precision.html`.
  - Si une culture n'a aucune règle d'eau, de gel ou de chaleur, les pages commune et culture disent ce qui n'est pas pris en compte. Aujourd'hui : l'eau, pour le blé et le maïs.
  - Pour le tournesol, la page dit que l'eau est évaluée par un bilan simplifié.
- **Comptes et favoris** (D19, E4), selon [`rgpd.md`](rgpd.md) :
  - tables `sql/05_comptes.sql` : `utilisateur`, `vue_partagee`, `favori`, `reinitialisation`, `echec_connexion` (empreinte SHA-256 de l'e-mail, ni adresse ni IP en clair) ;
  - code : `app/comptes.py`, gabarits `app/templates/compte/`, page `/confidentialite` ;
  - sécurité :
    - mot de passe en argon2id, avec la longueur recommandée par la CNIL ;
    - même message d'erreur pour un e-mail inconnu ou un mauvais mot de passe ;
    - au 6e échec, la connexion est refusée avant même de vérifier le mot de passe, avec une attente qui double ;
    - jeton de réinitialisation haché, valable 1 h, à usage unique ;
    - CSRF sur chaque formulaire ;
    - cookie de session HttpOnly et SameSite=Lax (Secure en production).
  - droits : export JSON, changement d'e-mail et de mot de passe, suppression immédiate (cascade : les vues partagées restent) ;
  - purge des comptes inactifs depuis 2 ans : `flask --app "app:create_app()" comptes-inactifs`.
  - **Pas branché** : l'envoi d'e-mail (le lien de réinitialisation est remis à `ENVOI_LIEN`, ou journalisé en mode debug), et l'e-mail de prévenance 30 jours avant la purge.

## 3. Comment vérifier

| Quoi | Commande | Résultat au 04/12 |
|---|---|---|
| Tests du dépôt data | `cd sae301-flora-data && .venv/Scripts/python.exe -m pytest -q flora_data/tests` | 289 passés, 1 ignoré |
| Tests de l'application (pages, requêtes, **10 tests RGPD §10**) | `python scripts/tester_avec_pgserver.py` (branche `feature/j2-comptes`, venv avec `pgserver`) : PostgreSQL jetable, aucune base existante touchée | 44 passés |
| SQL (schéma, contraintes, vues) sur PostgreSQL jetable | `FLORA_BRANCHE=feature/j2-comptes python F:/sae301/tester_sql.py` | TOUT PASSE |
| Base locale France | `F:\sae301\.venv-sql\Scripts\python.exe F:\sae301\base_locale.py creer` (avec `FLORA_APP` = dossier de la branche) | rechargement en cours le 04/12 au soir |
| Pages en local | `flask --app "app:create_app()" run --port 8100` avec `DATABASE_URL` = sortie de `base_locale.py url` | — |

Contrôle métier R8 (avant le blé resourcé) : blé à Melun sur 2011-2020 → VIABLE, 7 modèles sur 7. **À refaire** sur la nouvelle base.

## 4. Ce qui reste

| N° | Sujet | Qui décide | État |
|---|---|---|---|
| E5 | Tournesol NON_VIABLE dans le Gers à cause de la règle CHALEUR (t_moy > 28 : sourcé, mais limite de l'optimum ; tolérance de 2 j et marges calculées). Options : plafonner la règle à RISQUE (recommandé), baisser le poids de CHALEUR, ou trouver une tolérance publiée. | Lord | à trancher |
| — | Fusion de `feature/j2-comptes` dans `dev` | Lord | prête, tests verts |
| — | Relire les sources nouvelles du 04/12 (blé resourcé, règle d'eau du tournesol) puis remplir `verifie_par` | Lord | à faire (Claude ne remplit jamais `verifie_par`) |
| — | Seuils d'eau du blé et du maïs | DATA | aucun seuil trouvé ; la page le signale |
| — | Envoi d'e-mail (réinitialisation, prévenance de purge) | — | non branché |
| E1 | Déploiement : base France en local (serveur sur place), plus tard | — | reporté |
| — | Refaire R8 et regarder la carte France sur la nouvelle base | — | après rechargement |
