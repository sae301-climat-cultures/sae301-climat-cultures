# Avancement du J2 : état au 04/12/2026 (soir), relu le 09/12/2026

Relecture du 09/12 : commits, branches et compteurs de tests remis à jour ; aucun changement de code depuis le 04/12 sur Forgejo.

Ce document dit **ce qui est fait, où, et comment le vérifier**. Les décisions et les questions encore ouvertes sont dans [`points-ouverts.md`](points-ouverts.md) (§1 bis, §1 ter, §1 quater). Ici, on ne répète pas les décisions : on montre où elles sont appliquées.

## 1. Où vit quoi

| Quoi | Dépôt | Branche | Dernier commit |
|---|---|---|---|
| Conception (contrat figé `contrat-v1`, note, points ouverts, RGPD, ce document) | `sae301-climat-cultures` | `feature/j2-conception`, **fusionnée dans `dev`** | `a90360e` (dernier merge) |
| Application : schéma SQL, imports E2, 5 pages, `wsgi.py`, Docker | `sae301-climat-cultures` | `dev` (`feature/j2-schema-sql`, `feature/j2-import-e2`, `feature/j2-pages`, `feature/docker`, `chore/retrait-client-openmeteo` fusionnées, D20) | `a90360e` |
| Application : comptes et favoris, blé resourcé, eau, avertissement « Moins précis », chaleur du tournesol plafonnée | `sae301-climat-cultures` | `feature/j2-comptes`, **fusionnée dans `dev`** (décision du 04/12 au soir) | `696aaf1` (merge) |
| Moteur, précalcul, référentiel, bilan hydrique | `jimmy-data` | `feat/pipeline-donnees-reelles`, **fusionnée dans `main`** le 09/12 | `075b911` |

Tout est poussé sur **Forgejo** (remote `forgejo`). Rien n'est poussé sur le GitHub `origin`, resté au 20/11. Seule branche de l'application non fusionnée dans `dev` : `feature/j2-backlog`.

## 2. Ce qui est fait

### 2.1 Moteur et précalcul (dépôt data)

- **Moteur phénologique** (`jimmy_data/moteur.py`) :
  - vectorisé, il simule tous les semis d'une série d'un coup ;
  - identique à l'oracle T20 (`c2c0a08`) ;
  - issues : OK / RISQUE / CRITIQUE / LETAL / NON_BOUCLE / NON_EVALUABLE ;
  - score = 100 × Π(1 − poids × pénalité).
- **Agrégats** :
  - `nb_jours`, `max_consecutifs`, `cumul` ;
  - `duree_cycle` (règle `CYCLE_LONG`, décision A5) ;
  - **`satisfaction_eau`** (nouveau, `32fee71`) : ETR/ETM par stade, calculé par le bilan hydrique FAO-56 de `jimmy_data/bilan_hydrique.py`. Si la réserve utile du point est inconnue, la règle n'est pas évaluée et le reste du cycle l'est.
- **Précalcul France** (`jimmy_data/precalcul.py`) :
  - couverture : 7 modèles Open-Meteo HighResMIP, 6 399 points, 6 périodes, semis tous les 7 jours ;
  - durée : environ 2 min par modèle sur la machine de dev (14 min au total le 04/12, 0 erreur) ;
  - sortie : CSV à clés naturelles dans `F:/jimmy-data/export/precalcul/OPEN_METEO/HIGHRESMIP/` ;
  - réserve utile lue dans `reference/sol/reserve_utile_point_<SOURCE>.csv`.
- **Chargement** :
  - `jimmy_data.outils.charger_faits` produit un script psql à partir de `sql/20_charger_faits.sql` (tables de transit, ANALYZE, contrôle des comptes, `REFRESH` de `mv_verdict_commune`) ;
  - France entière : environ 30 min, base de 4,2 Go.

### 2.2 Référentiel candidat (dépôt data → `sql/04_referentiel_candidat.sql`)

Généré par `python -m jimmy_data.outils.preparer_referentiel --donnees F:/jimmy-data`. Il contient 16 règles, toutes `est_test = true`.

| Culture | Stades | Règles | Nouveau le 04/12 |
|---|---|---|---|
| Blé tendre d'hiver | 3 : semis → épi 1 cm (950 dj), → épiaison (670), → maturité physiologique (780) | GEL, GEL_LETAL, GEL_MONTAISON, GEL_FLORAISON, ECHAUDAGE, CYCLE_LONG (P90 286 j) | **Resourcé sans AgriClim** (B5, `0d639c8`). Sources : ARVALIS 2022 (épi 1 cm 650-1250), INRAE Clermont UMR 1095 (épiaison 1620), ARVALIS (maturité = épiaison + 780). Le stade 2 nœuds est fusionné, faute de source primaire. |
| Maïs grain | 4 | GEL, CHALEUR_FLORAISON, ARRET_REMPLISSAGE, GEL_AUTOMNE (−2, éliminatoire), CYCLE_LONG (203 j) | — |
| Tournesol | 3 | GEL, GEL_FLORAISON, CHALEUR (**plafonnée à RISQUE**, E5), **EAU_VEGETATIVE**, CYCLE_LONG (167 j) | **Règle d'eau** (E2). Seuil : ETR/ETM ≥ 0,7 de la levée à la floraison (Terres Inovia, via Terre-net, 24/06/2026). En dessous : RISQUE (pénalité 0,30, l'ordre de perte cité à 50 %), jamais CRITIQUE. |

Hypothèses du bilan hydrique, écrites dans la règle :
- ETo de Hargreaves, faute de rayonnement, de vent et d'humidité dans les données ;
- réservoir plein au semis ;
- Kc constant par stade : 0,35 / 0,72 / 0,82, d'après le tableau 12 de FAO-56 ;
- p = 0,45 (tableau 22) ;
- pluie entièrement utile.

Contrôle (modèle CMCC) : à Auch et à Melun (RU ≈ 115 mm), le ratio ne descend jamais sous 0,77, ni en 1991-2020 ni en 2031-2050. La règle pèse surtout sur les sols superficiels, comme sur les cartes de Terres Inovia.

### 2.3 Application (`dev`, après fusion de `feature/j2-comptes`)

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

### 2.4 Fin de soirée du 04/12 (après la fusion)

| Quoi | Où | Vérifié par |
|---|---|---|
| **A7 appliqué comme le contrat le fige** : un jour sans `t_min` ou sans `t_max` est manquant pour toutes les variables. Le moteur et l'oracle gardaient `t_moy` et la pluie. Attendus T05 et T06 recalculés à la main (Floraison 22 jours dont 20 présents, récolte +2 jours ; T06 : 20 sur 24). | data `41e2d72` | 294 tests. **Aucun effet sur la France** : 0 jour concerné sur 9,26 millions tirés au sort, donc pas de recalcul. |
| A8 (deux fenêtres de même longueur) couvert par des tests | data `8758922` | 3 tests |
| **C7** : la fiche commune signale une réserve utile inconnue (règle d'eau non évaluée : 131 points sur 6 399, surtout en Corse) et la distance au point de grille au-delà de 7 km | app `454bfc6` | test + base France : Ajaccio prévient, Auch et Gap non |
| Confidentialité : hébergement local (E1, **rectifiée le 10/12** : AlwaysData, seule l'API Jimmy-Data en local) ; `rgpd.md` §11 (mise en œuvre), longueur du mot de passe citée (CNIL) | app `30d3ce7`, conception | lien CNIL testé |
| Contrat : **v2.2 validée et taguée le 11/12** (agrégat `satisfaction_eau`, `sens = min_requis`, gel inclusif ≤, échantillon E1 de référence) | `contratInterface.md`, tag `contrat-v2.2` | `tests/test_echantillon_e1.py` |
| **T23** : document de conception assemblé, `docConception_sae301_FA2.md`, généré par `scripts/assembler_conception.py` | conception | sommaire et 11 liens internes réécrits ; PDF possible avec Calibre (tableaux vérifiés par extraction du texte) |
| `points-ouverts.md` : statuts à jour (A7, A8, C7, C9, R8, T01, T17, T20, T21, T23) | conception | — |

## 3. Comment vérifier

| Quoi | Commande | Résultat |
|---|---|---|
| Tests du dépôt data | `cd jimmy-data && .venv/Scripts/python.exe -m pytest -q jimmy_data/tests` | **294 passés, 1 ignoré** (rejoué le 09/12 sur `075b911`) |
| Tests de l'application (pages, requêtes, **10 tests RGPD §10**) | `python scripts/tester_avec_pgserver.py` (branche `dev`, venv avec `pgserver`) : PostgreSQL jetable, aucune base existante touchée | 44 passés le 04/12 (pas rejoué le 09/12) |
| SQL (schéma, contraintes, vues) sur PostgreSQL jetable | `FLORA_BRANCHE=dev python F:/sae301/tester_sql.py` | TOUT PASSE le 04/12 |
| Base locale France | `F:\sae301\.venv-sql\Scripts\python.exe F:\sae301\base_locale.py creer` (avec `FLORA_APP` = dossier de la branche) | rechargée le 04/12 vers 18 h 30 depuis `dev` : 3,9 Go, `fact_stade` 17,5 M lignes |
| Pages en local | `flask --app "app:create_app()" run --port 8100` avec `DATABASE_URL` = sortie de `base_locale.py url` | — |

Contrôles sur la nouvelle base (04/12 au soir : blé resourcé, eau, chaleur plafonnée) :

| Commune | Culture | 1991-2020 | 2011-2020 | 2021-2050 |
|---|---|---|---|---|
| Melun (77) | Blé | VIABLE 7/7 | VIABLE 7/7 (**R8 OK**) | VIABLE 7/7 |
| Melun (77) | Maïs | A_RISQUE 4/7 | VIABLE 4/7 | VIABLE 6/7 |
| Melun (77) | Tournesol | VIABLE 7/7 | VIABLE 7/7 | VIABLE 7/7 |
| Auch (32) | Blé | VIABLE 7/7 | VIABLE 7/7 | VIABLE 7/7 |
| Auch (32) | Maïs | A_RISQUE 4/7 | A_RISQUE 4/7 | A_RISQUE 2/7 |
| Auch (32) | Tournesol | VIABLE 5/7 | VIABLE 5/7 | **A_RISQUE 5/7** (était NON_VIABLE avant E5) |

France 2021-2050 (communes) :

| Culture | VIABLE | A_RISQUE | NON_VIABLE |
|---|---|---|---|
| Blé | 28 351 | 5 196 | 1 199 |
| Maïs | 19 812 | 12 224 | 2 710 |
| Tournesol | 26 466 | 7 056 | 1 224 |

Les NON_VIABLE restants sont en montagne : Savoie, Hautes-Alpes, Haute-Savoie, Isère, Alpes-de-Haute-Provence (blé) ; Haute-Loire, Puy-de-Dôme, Cantal, Savoie, Doubs (maïs) ; Savoie, Hautes-Alpes, Isère, Hautes-Pyrénées (tournesol).

Parcours réel sur la base France (script hors dépôt) :
- aucun cookie après une visite sans compte ;
- fiche commune en 0,1 s, carte du Gers en 0,5 s ;
- inscription, ajout d'un favori, export JSON, puis suppression du compte : tout fonctionne.

Bug trouvé ainsi et corrigé sur `dev` (`b397d83`) : l'encadré « Moins précis » s'affichait pour toutes les cultures, parce que la macro et la variable portaient le même nom. Un test vérifie maintenant aussi le cas contraire.

## 4. Ce qui reste

| N° | Sujet | Qui décide | État |
|---|---|---|---|
| E5 | Règle CHALEUR du tournesol plafonnée à RISQUE (décidé le 04/12 au soir) | — | **fait** : Auch passe à A_RISQUE en 2021-2050 |
| — | Fusion de `feature/j2-comptes` dans `dev` | Lord | **faite** (`696aaf1`, poussée sur Forgejo) |
| — | Relire les sources nouvelles du 04/12 (blé resourcé, règle d'eau du tournesol) puis remplir `verifie_par` | Lord | **fait** : relues par Lord le 04/12 (data `9566ef1`, app `dev`, base locale mise à jour) |
| — | Refaire R8 et regarder la carte France sur la nouvelle base | — | **fait** (voir §3) |
| — | Contrat v2.2 (ex-v1.1 proposée le 04/12, plus gel inclusif et échantillon E1), tag `contrat-v2.2` | DEV + DATA | **fait** le 11/12/2026 |
| E1 | Hébergement : application et base (précalcul, seuils) sur AlwaysData ; seule l'API Jimmy-Data en local (rectifié le 10/12) | — | **fait** le 11/12/2026 : en ligne avec l'Île-de-France et le Gers, 171 Mo |
| E6 | Périmètre : MVP = blé dans le 77, Open-Meteo et DRIAS, tout le site sur AlwaysData (base compacte), Jimmy-Data pour le précalcul seulement ; carte à la forme de la France, seul le 77 calculé ; projet complet = France et 10 cultures, base et API dans le cloud ([`architecture.md` §0](architecture.md)). À faire : ~~route `/faits` et clé d'accès~~ (faites le 16/12, dépôt `jimmy-data`), précalcul DRIAS, client de chargement, choix de la source dans le site, données « 77, blé » | Lord | **décidé** le 16/12/2026, à valider en équipe |
| — | Seuils d'eau du blé et du maïs | DATA | aucun seuil trouvé ; la page le signale |
| — | Envoi d'e-mail (réinitialisation, prévenance de purge) | — | non branché |
| — | Fusion de `feat/pipeline-donnees-reelles` dans `main` (dépôt data) | Lord | **faite** le 09/12 (`00817b9`, poussée sur Forgejo) |
| T22, T25 | Maquettes Figma ; relecture croisée du document de conception assemblé | équipe | **fait** : maquettes HTML (PR #101) ; Figma, tous les écrans faits (AG7, 17/12/2026) ; relecture croisée le 11/12/2026 |
| — | Branche `feature/j2-backlog` (backlog de l'équipe, scripts d'issues GitHub) non fusionnée dans `dev` | équipe | pas touchée |
| — | Pousser `dev` sur le GitHub de l'équipe (D20 : seulement sur demande) | Lord | pas demandé |
