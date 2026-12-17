# Points ouverts avant le gel du J2

> SAÉ 3.01 · FLORA2050 · groupe FA2 · J2 · mis à jour le 03/12/2026 après audit indépendant
> Tout ce qui reste à trancher, vérifier ou écrire, **en un seul endroit**. Un point = une ligne = un seul statut.
> **Périmètre et hébergement : décision E6 (§1 sexies)**, décrite aux deux niveaux, MVP et projet complet, dans [`architecture.md` §0](architecture.md).
> Une décision prise est reportée dans `contratInterface.md`, `noteConception.md` ou le SQL, puis la ligne passe à ✅.

**Légende** : ✅ décidé ou fait · 🟢 proposition prête, à valider · 🟠 décision à prendre, avec recommandation · 🔴 bloque la suite.
**Principe de travail** : tout se développe en local ; on teste, on échoue, on explore ; **on ne pousse que ce qui est finalisé**.

## 1. Décisions prises

| # | Décision | Où c'est écrit |
|---|---|---|
| **C1** | Contrat modifié validé (rattachement commune par source, points à 3 décimales, `modele` à 60 caractères) | `contratInterface.md` ; à figer au tag J2 (T26) |
| **C2** | **Deux badges** : verdict (Viable / À risque / Pas viable) et fiabilité (Robuste / Indicatif / Fragile / Illustration). La fiabilité ne dépend que de la durée de la période ; les accords entre modèles et sources s'affichent dans une phrase au survol | note §2.3, contrat §7.3 |
| **C4** | Le moteur vit dans `jimmy-data` ; le jeu de tests T20 y est (`jimmy_data/tests/jeu_test_moteur/`) | `jimmy-data` |
| **C5** | Tout ce qui peut aller sur AlwaysData y va (application, faits précalculés). Le reste reste en local : modèles et séries, moteur, précalcul, API Jimmy-Data. ~~Budget : large sur 2 Go.~~ **Budget remplacé par E6 (14/12/2026)** : 1 Go en tout pour le MVP, 171 Mo utilisés par la base ; phase complète : base dans le cloud | ce document |
| **D2** | Une simulation dont la complétude sur un horizon est sous `horizon_vote_min` (93 %) ne vote pas pour cet horizon (`NON_EVALUABLE`) | note §5.3 et §7, `02_donnees_reference.sql` |
| **D5** | ~~Open-Meteo seul au MVP~~ **Modifiée par E6 (16/12/2026) : DRIAS entre dans le MVP**, à côté d'Open-Meteo, et ses deux simulations passeront à `retenu = true` ; NEX reste en exploration (projet complet) | `03_modeles_nex_drias.sql` |
| **A4** | Marges absolues : `e = A − S` (ou `S − A`) dans l'unité de l'agrégat ; OK si `e < −m_risque`, RISQUE si `e ≤ m_critique`, CRITIQUE si `e ≤ m_letal` ou règle non éliminatoire, LETAL au-delà. Avec `m = marge relative × S`, mêmes niveaux que le relatif (testé). Pas de `S = 0` : on écrit `0,5` | note §5.1, `01_schema.sql` (`seuil_stade > 0`) |
| **R4** | `methode_dj` **par culture** (`dim_culture`) : `SIMPLE`, `PLAFOND` (température moyenne plafonnée : blé) ou `MIN_MAX` (maïs) | note §4, contrat §6, `01_schema.sql` |
| **R5** | Pour le blé : seuils de la littérature, score présenté comme **indicatif**. Le calage sur rendements est **non concluant** (voir R5 ci-dessous) | `plan-calage-seuils-par-stade.md` §15 |
| **A11** | Un jour sans la température nécessaire (absent ou `t_min > t_max`) n'apporte aucun degré-jour ; `t_min > t_max` rend les trois températures du jour manquantes | note §6, tests T10 et T11 |

## 1 bis. Décisions du 04/12/2026 (Lord)

Numérotation de la liste du 04/12 (A = moteur, B = référentiel, C = périmètre, D = livraison). Remplace les statuts ci-dessous
quand ils diffèrent.

| # | Décision |
|---|---|
| A5 | **Plus de coupure arbitraire par `duree_max_cycle`.** Le cycle continue tant que rien ne le tue : il finit à maturité ou sur un `LETAL`. Un cycle trop long est pénalisé (perte de rendement), il n'est pas tué. Spécification détaillée à valider : voir la note du 04/12 dans `noteConception.md` (à écrire). |
| A7 | Open-Meteo ne présente jamais `t_moy` sans `t_min` et `t_max` (0 cas sur 6,1 millions de jours tirés au sort, 7 modèles, 1991-2050) : un jour sans `t_min` ou sans `t_max` est **manquant pour tout**, comme A11. `t_moy` n'est jamais utilisée seule pour remplacer un minimum ou un maximum. |
| A8 | Deux fenêtres de semis de même longueur : celle du meilleur score, puis la plus précoce. |
| T01 | Contrat figé avec A5, A7, A8, puis tag. |
| B5 | Blé gardé dans le MVP : référentiel à **resourcer** sans AgriClim (ARVALIS 2022 et 2023, INRAE Clermont, fichiers STICS des variétés ARVALIS). |
| B6 | Gel du tournesol : trouver les vraies valeurs par stade. |
| B7 | Colza hors MVP. |
| B8 | **Règles d'eau dans le MVP** : bilan hydrique (pluie, ETP, réserve utile des sols), seuils à sourcer. |
| B9 | `profil_score` : lignes `DEFAUT` à poids 1 insérées explicitement. |
| B10 | `param_calcul` gardé, affiché « provisoire » (R9). |
| C11 | **Précalcul France entière** dès maintenant ; ~~si AlwaysData ne suffit pas, base sur serveur local~~. **Modifiée par E6 (14/12/2026)** : seule la zone du MVP est publiée ; la France ira dans une base dans le cloud, lue par le site d'AlwaysData. |
| C12 | Périodes décennales et trentenaires (6) ; quinquennales plus tard. |
| C13 | Open-Meteo, 7 modèles, HighResMIP nommé en clair (D5, D6 confirmés). **Complétée par E6 (16/12/2026)** : DRIAS (RCP 4.5, RCP 8.5) en plus, jamais mélangé. |
| C14 | Table `fact_resume_climat` (C3) ajoutée. |
| C15 | Open-Meteo : une série par point, limite affichée (C6). |
| D16 | Moteur et précalcul en local dans `jimmy-data`, export CSV, chargement par `\copy`. |
| D17 | AlwaysData : site « Python WSGI » natif (C8). |
| D18 | Pages du MVP : accueil et recherche, carte du département, fiche commune (couches 1 et 2), fiche culture avec sources, sources et licences. |
| D19 | Comptes et favoris selon `rgpd.md` §9, après les pages ; faits partagés (option (a) de l'énoncé) à justifier dans la note. |
| D20 | Fusion dans `dev` dans l'ordre prévu, poussée sur Forgejo. GitHub de l'équipe seulement sur demande. |

## 1 quater. Décisions du 04/12/2026 au soir (Lord)

État détaillé de ce qui est fait, où, et comment le vérifier : [`avancement-j2.md`](avancement-j2.md).

| N° | Décision | Où c'est fait |
|----|----------|---------------|
| E1 | ~~Hébergement : la base France (4,2 Go) reste en local, pas sur AlwaysData.~~ **Rectifiée le 10/12/2026** : application et base (précalcul, seuils) sur AlwaysData ; seule l'API Jimmy-Data reste en local. | — |
| E2 | Eau : on branche une règle **là où un seuil est sourcé** ; ailleurs la page prévient que le verdict est moins précis et dit ce qui manque. Tournesol : ETR/ETM > 70 % en phase végétative sans conséquence (Terres Inovia). Blé et maïs : aucun seuil, avertissement « Moins précis ». | data `32fee71`, app `feature/j2-comptes` |
| E3 | Blé resourcé sans AgriClim (B5) : 3 stades, épi 1 cm 950, épiaison 1620, maturité épiaison + 780 ; stade 2 nœuds fusionné (pas de source primaire). | data `0d639c8` |
| E4 | Comptes et favoris (D19) faits selon `rgpd.md` ; les 10 tests du §10 passent sur PostgreSQL. Envoi d'e-mail non branché. **Fusion de `feature/j2-comptes` dans `dev` demandée le 04/12 au soir.** | app `dev` |
| E5 | **Tranché le 04/12 au soir : la règle CHALEUR du tournesol est plafonnée à RISQUE** (jamais CRITIQUE ; marges absolues : OK jusqu'à S − 10 %, RISQUE au-delà). Contexte : tournesol NON_VIABLE dans le Gers. Le 28 °C est sourcé mais décrit comme la limite haute de l'optimum, pas un seuil de dégâts ; la tolérance de 2 jours et les marges relatives sont calculées, non sourcées. | data `f9798a9`, app `dev` ; recalculé et rechargé : Auch passe à A_RISQUE en 2021-2050 |

## 1 quinquies. Rectification du 10/12/2026 (Lord)

**E1 rectifiée le 10/12/2026 (Lord)** : l'application et la base PostgreSQL (faits précalculés, référentiel des seuils) sont sur **AlwaysData**. Ce qui reste en local, c'est **uniquement l'API Jimmy-Data** (séries climatiques accumulées, moteur et calcul du précalcul), pour les données qu'on ne trouve pas en ligne.

## 1 sexies. Décision des 14 au 16/12/2026 (Lord) : périmètre et hébergement

| N° | Décision | Où c'est écrit |
|---|---|---|
| **E6** | **MVP** : le blé dans le 77 (507 communes) ; Open-Meteo et DRIAS (RCP 4.5, RCP 8.5), jamais mélangés ; tout le site sur AlwaysData avec une base compacte, sans aucune série ; la carte garde la forme de la France, seul le 77 y a des résultats ; l'API Jimmy-Data (ex-FLORA-Data) reste sur le poste de l'équipe ou une machine cloud, pour le précalcul, et n'est appelée que par la commande de chargement. **Projet complet** : la France métropolitaine et les 10 cultures du référentiel, toutes les sources et tous leurs modèles (Open-Meteo, DRIAS, NEX-GDDP) ; base et API dans le cloud, site toujours sur AlwaysData ; pages qui appellent l'API (période libre, saison simulée). Décidée du 14 au 16/12/2026. Modifie C5, C9, C11, D5 et C13. | [`architecture.md` §0](architecture.md), `clientApi.md` |

## 1 ter. Ce qui est fait au 04/12/2026 (fin de journée)

| Décision | Fait | Où |
|---|---|---|
| A5 | Le cycle n'est plus coupé à `duree_max_cycle` (gardée à titre indicatif). Il tourne jusqu'à `duree_limite_cycle` = 365 jours (`param_calcul`), une simple garde technique. S'il n'a pas fini, son issue est `NON_BOUCLE`, avec un score de 0. Règle `CYCLE_LONG` par culture (famille `CYCLE`, agrégat `duree_cycle`, non éliminatoire). Le seuil est le P90 de la durée semis-maturité des cycles **qui survivent**, sur 1991-2020, avec les règles du référentiel. Valeurs : blé 308 j, maïs 203 j, tournesol 167 j. Marges absolues : 10 % et 25 % de ce seuil. Pénalité de rendement, jamais une mort. | `jimmy_data/moteur.py`, `preparer_referentiel.py` ; `01_schema.sql` (`ck_regle_agregat`) |
| A5 (suite) | Gel d'automne : le maïs semé tard meurt avant maturité. Règle `MAIS_GRAIN` stade 4 `GEL_AUTOMNE` `t_min <= -2`, éliminatoire. Sources : Purdue (Nielsen), « 28ºF (-2.2ºC) » ; Iowa State, 07/10/2019, « 28°F or less for a couple hours will result in whole plant death ». Liens testés le 04/12. Sans elle, le P90 du maïs valait 304 jours, en comptant des cycles impossibles. | idem |
| B6 | Tournesol : `GEL_FLORAISON` `t_min <= -1` au stade 3, d'après NDSU 2021, chapitre 13 (« 30°F or less » à la pollinisation). Les cotylédons tolèrent -3,3 °C. La règle levée-floraison garde -1. **À relire.** | idem |
| B9 | `profil_score` : 4 familles à poids 1, méthode `DEFAUT`, pour chaque culture. | `04_referentiel_candidat.sql` |
| C14 | `fact_resume_climat` : jours de gel (`t_min < 0`), jours chauds (`t_max > 25`), cumul de pluie, en moyenne annuelle. | `01_schema.sql` |
| C11, C12, D16 | Le précalcul couvre la France : 7 modèles, 6 périodes, semis tous les 7 jours, environ 0,12 s par série sur un cœur. Il produit des CSV à clés naturelles. Le script `sql/20_charger_faits.sql` les charge : tables de transit, contrôle du nombre de lignes, rechargement possible. Chargement testé sur PostgreSQL jetable avec 40 points, deux fois de suite. | `jimmy_data/precalcul.py`, `outils/charger_faits.py` |

**Mesures sur la base locale (France entière, 04/12/2026)**

Chargement : schéma, E2 (6 399 points, 34 746 communes), puis tous les faits, en 30 minutes. Taille de la base : **4,2 Go**.

| Table | Lignes | Taille |
|---|---|---|
| `fact_stade` | 19,9 M | 2,9 Go |
| `fact_semis` | 5,4 M | 685 Mo |
| `completude` | 4,2 M | 484 Mo |
| `fact_indicateur` | 806 000 | 127 Mo |

C'est trop gros pour un compte AlwaysData gratuit : la France ira dans une base dans le cloud (décision E6 du 14/12/2026).
Autre piste : ne garder `fact_stade` que pour les deux périodes de 30 ans, seules garanties par le contrat (§7.1), soit environ 1 Go de moins.

Pages :
- Avant correction, une fiche commune prenait 12 s et une carte de département plus de 100 s. La vue `v_verdict_commune` était recalculée pour toute la France.
- Après la réécriture de la vue et l'ajout de la copie matérialisée `mv_verdict_commune` (12 s de rafraîchissement), une fiche commune répond en 0,2 à 0,3 s et une carte en 0,5 s.

Contrôle R8 : blé à Melun sur 2011-2020 → **VIABLE, 7 modèles sur 7**, meilleur score de 85 à 100.

**À relire (DATA)** : le tournesol sort `NON_VIABLE` à Auch (Gers, grande région de tournesol). Sur 2021-2050, la règle `CHALEUR` (t_moy > 28, SUNFLO) bloque dans 77 % des cas. Le seuil ou sa tolérance par stade est sans doute trop sévère. Il faut le comparer aux surfaces réelles avant de le garder.

**Pages du MVP (D18)** : les 5 pages sont faites (branche `feature/j2-pages`, fusionnée dans `dev`), avec l'entrée WSGI `wsgi.py` et `docs/deploiement-alwaysdata.md`. Le déploiement n'est pas fait.

**Ce qui reste ouvert après ces travaux :**
- ~~B5 : le blé n'est pas encore resourcé.~~ Fait le 04/12 au soir (E3).
- B8 : règles d'eau. Ce qui est sourcé :
  - FAO-56 donne Kc, p, Zr, Ky et Hargreaves (éq. 52) ;
  - la réserve utile vient d'un raster (`AWCr_mm_0_200.tif`) ;
  - Terres Inovia (24/06/2026) : au-delà de 70 % des besoins en eau couverts (ETR/ETM) en phase végétative, aucune conséquence sur la production du tournesol.

  Il manque des seuils français de déficit, par stade, pour le blé et le maïs.
- T01 : figer le contrat (A5 → `NON_BOUCLE`, A7, A8), puis tag.

## 2. Contrat, architecture, hébergement

| # | Question | Réponse ou proposition | Qui | Statut |
|---|---|---|---|---|
| **C3** | Où stocker le résumé climatique (story 3.3) : aucune table ne le prévoit | Table `fact_resume_climat (id_point, id_horizon, id_modele, jours_gel, jours_chaleur, precip_cumul)`, remplie par le précalcul | DEV + DATA | 🟢 |
| **C6** | Open-Meteo : pour 2 625 points sur 6 399, deux communes du même point diffèrent de plus de 0,5 °C (jusqu'à 8,8 °C), car la maille dépend de l'altitude demandée | MVP : une série par point, affichée comme limite connue (le 77 a peu de relief) | DEV + DATA | 🟠 |
| **C7** | 450 communes à plus de 7 km de leur point ; 360 communes de Corse sans réserve utile | **Fait le 04/12** (app `454bfc6`) : la fiche commune affiche la distance au-delà de 7 km et prévient quand la règle d'eau n'a pas pu être évaluée (131 points sur 6 399) | DATA | ✅ |
| **C8** | Serveur WSGI : `requirements.txt` contient gunicorn, le J1 prévoyait uWSGI | AlwaysData, site « Python WSGI » natif (D17) ; à vérifier au déploiement | DEV | 🟠 |
| **C9** | Volumes en base | Mesurés : 3,9 Go pour la France (§1 ter et `avancement-j2.md`) ; l'offre gratuite fait 1 Go, donc le MVP se limite au 77 ; la France ira dans le cloud (décision E6) | DEV | ✅ |

## 3. Données climatiques, licences, sources

Chiffres vérifiés : 7 modèles Open-Meteo × 6 399 points = 44 793 séries ; 90,5 % de complétude d'EC_Earth3P_HR sur 2041-2050, 81,9 % sur 2046-2050.

| # | Question | Réponse ou proposition | Qui | Statut |
|---|---|---|---|---|
| **D1** | FGOALS_f3_H : 3 688 jours incohérents (0,19 %), dont 588 avec `t_min > t_max` | On le garde. Les jours incohérents sont traités comme manquants (note §6, tests T10) | DATA | 🟢 |
| **D3** | NEX EC-Earth3 : +1,34 °C de `t_moy` et +1,74 °C de `t_max` par rapport à DRIAS sur 1991-2020 (77) | On le garde ; on ne compare qu'au sein d'une même source (R8) | DATA | 🟢 |
| **D4** | **Licences et mentions** | **Revu le 10/12/2026** (`sources-licences.md`, page Sources). Vérifié : Open-Meteo (lien à côté des données, fait dans le pied de page et la fiche commune), SAFRAN (Licence Ouverte 2.0), Agreste (Licence Ouverte), NEX (CC0 depuis 09/2022), STICS (logiciel CeCILL-C), DRIAS (04/12). **Corrigé** : les contours utilisés (jeu data.gouv.fr « Contours administratifs ») sont sous **ODbL**, pas sous Licence Ouverte. Reste : licence de la réserve utile (entrepôt bloqué aux robots, à lire dans un navigateur), fichiers de paramètres STICS, geo.api.gouv.fr, et décision ODbL si la table de réserve utile par commune est diffusée | DEV + DATA | 🟠 |
| **D6** | Scénario par défaut : la note vise la TRACC ; Open-Meteo n'a qu'un scénario (HighResMIP, proche du RCP 8.5) | Défaut = Open-Meteo / HighResMIP, nommé en clair à côté du verdict (R8). TRACC avec NEX ou DRIAS après le MVP | DATA | 🟠 |
| **D7** | Fin de plage Open-Meteo | **Vérifié le 04/12 sur les séries** : 6 modèles jusqu'au 31/12/2050 ; EC_Earth3P_HR s'arrête au 01/01/2050, comme le dit la documentation (d'où sa complétude de 90,5 % sur 2041-2050, décision D2) | DATA | ✅ |

## 4. Référentiel et calage (DATA)

| # | Question | Réponse ou proposition | Qui | Statut |
|---|---|---|---|---|
| **R1** | Référentiel relu par une personne | **Relu par Lord** : maïs et tournesol (03-04/12), règles du blé (03-04/12), puis le 04/12 au soir le blé resourcé (culture et 3 stades : INRAE Clermont, ARVALIS épi 1 cm, ARVALIS maturité ; primaire) et la règle d'eau du tournesol (Terres Inovia via Terre-net ; secondaire). GEL_FLORAISON du tournesol relu par Lord le 04/12 au soir (NDSU, primaire). Restent sans relecteur (vérifié dans `regles_candidates.csv`) : GEL du tournesol au stade 2 (source principale STICS ; NDSU seulement cité en note), GEL_AUTOMNE du maïs (Purdue, Iowa State), et les 3 règles CYCLE_LONG (calculées, sans source). `est_test` reste à `true` partout : le passer à `false` est une décision d'équipe | DATA | 🟠 |
| **R2** | `seuil_stade` « calculé, non sourcé » sur les 11 règles | Méthode du calage du maïs (`plan-calage-seuils-par-stade.md` §6-§7). Pour le blé, voir R5 | DATA | 🟠 |
| **R3** | Valeurs à corriger (`verification-referentiel-cultures.md` §1) : maïs 36 °C à la floraison, blé -4 °C seulement à partir de l'épi 1 cm (la page ARVALIS donne « -4 à -5 °C » sans préciser « sous abri »), colza, tournesol | Blé et maïs corrigés dans `04_referentiel_candidat.sql` ; colza absent ; tournesol à trancher par stade ; la mention « sous abri » reste à vérifier | DATA | 🟠 |
| **R5** | Calage du blé (1991-2025, 71 départements, 2 485 couples département × année) | **Non concluant** : AUC de 0,45 à 0,62 en laissant une année de côté (0,53 à 0,73 en laissant un bloc de départements), les 18 intervalles à 95 % contiennent 0,5 ; maïs, même méthode : 0,73 à 0,79. Deux corrections après audit : fichier Schauberger **RAW** au lieu de `FILTERED` (qui avait retiré les pires années, 2016 en tête) et tendance sans l'année évaluée. Le gel de montaison ressort faiblement mais surtout avant 2006 (rapport de chances 2,7 puis 1,2), la chaleur pas du tout. On garde les seuils de la littérature, score indicatif | DATA | ✅ |
| **R6** | Les 8 choix de calage (§9 du plan de calage) | Seuil du jour central au MVP ; période 1990-2025 ; score indicatif ; semis fixe, à écrire dans les limites. **Poids eau ≥ chaleur : recalculé le 04/12 avec Schauberger RAW** (`explorer_calage_mais_eau`, résultats dans `reference/calage/`). Maïs, 1990-2025, version centrée sur l'année, régression logistique : l'eau prédit les pertes mieux que la chaleur, gain d'AUC +0,111 [+0,059 ; +0,164] en laissant une année de côté et +0,124 [+0,068 ; +0,176] en laissant un bloc de départements. Avant RAW : +0,114 et +0,120. **L'hypothèse tient pour le maïs.** Limite : le test de contrôle (l'eau devrait peser plus sur le non irrigué que sur l'irrigué) n'est pas net, avec +0,045 [−0,010 ; +0,104] contre +0,071 [−0,042 ; +0,184] et des intervalles qui se chevauchent (16 ans d'Agreste). Rien à en tirer pour le blé (R5). Aucun poids changé : `profil_score` reste à 1 partout (B9) | DATA | 🟢 |
| **R7** | Dates de stades jamais comparées à Climadiag | À faire quand le moteur tourne ; Climadiag est un témoin, jamais une source | DATA | 🟠 |
| **R8** | Contrôle : « un blé en Seine-et-Marne sur 2011-2020 doit sortir `VIABLE` » | **OK** : Melun VIABLE 7/7 (base France du 04/12 soir) | DATA | ✅ |
| **R9** | Poids et marges par défaut de `param_calcul` (0,30 / 0,70 ; 10/25/50 % ; 93 %) non calibrés | **Affichés comme provisoires** sur la page Sources (app `dev`, 04/12) ; calibration toujours à faire (T19) | DATA | 🟢 |

## 5. Moteur : trous de la spécification

Trouvés en écrivant les résultats attendus de T20. Chaque convention est **appliquée par les tests** ; si DATA en choisit une autre, on change les attendus, pas le principe. Détail dans le README du jeu de tests.

| # | Trou | Convention retenue | Test | Statut |
|---|---|---|---|---|
| **A1** | Le jour du semis accumule-t-il des degrés-jours ? | Non : le premier jour compté est le lendemain (exemple `TraceCycle` du contrat corrigé) | tous | 🟢 |
| **A2** | Surplus de degrés-jours à la clôture d'un stade | Perdu, pas de report | évité par construction | 🟢 |
| **A3** | Bornes des niveaux | -10 % et +25 % inclus dans RISQUE, +50 % inclus dans CRITIQUE | `niveaux` | 🟢 |
| **A5** | Cycle non bouclé : le contrat n'a pas de valeur d'`issue` | Valeur `NON_BOUCLE` (score 0, compté comme échec dans `proba_reussite`), appliquée par le moteur et l'oracle ; reste à l'écrire dans le contrat (T01) | T08 | 🟢 |
| **A6** | Valeurs manquantes | Pas d'extrapolation ; `AVEC_RESERVE` est un avertissement | T05, T06 | 🟢 |
| **A7** | Jour sans `t_min` ou sans `t_max` | Manquant pour **toutes** les variables (contrat §8) ; `t_moy` jamais utilisée seule. Le moteur ne l'appliquait pas : corrigé le 04/12 (data, avec oracle et attendus T05/T06). Aucun jour concerné dans Open-Meteo (0 sur 9,26 M) | `test_a7_*`, T05, T06 | ✅ |
| **A8** | Fenêtre de semis : deux blocs de même longueur | Celui du meilleur score, sinon le premier ; la longueur prime | `test_a8_*` (data `8758922`) | ✅ |
| **A9** | Anomalies de `t_moy` | Comptées sur les jours du cycle seulement | T07 | 🟢 |
| **A10** | Cycles d'automne (semis N-1, campagne N) | Couvert par T12 (blé fictif en `PLAFOND`, cycle à cheval sur le 31/12) | T12 | ✅ |
| **A11** | Jour absent ou `t_min > t_max` | Aucun degré-jour ; voir §1 | T10, T11 | ✅ |

**Limites connues du jeu de tests** : les résultats attendus sont écrits à la main mais par le même auteur que l'oracle ; ils ne couvrent ni `MIN_MAX` dans un cycle complet, ni `max_consecutifs`, ni plusieurs règles dans un même stade, ni la fonction `evaluer()` (moyenne, `proba_reussite`). Un autre membre doit écrire au moins trois attendus indépendants.

## 6. Clôture du J2

| Tâche | État | Reste à faire |
|---|---|---|
| **T01** Figer le contrat | ✅ | Tag `contrat-v1` (04/12), puis **`contrat-v2.2`** (11/12) : agrégat `satisfaction_eau`, sens `min_requis`, gel inclusif (≤), échantillon E1 de référence testé en CI |
| **T10 / T11** Référentiel relu | 🔴 | R1 |
| **T17** Base | 🟠 | Base sur **AlwaysData** (E1 rectifiée le 10/12) : faits précalculés et seuils. France chargée et vérifiée en local (3,9 Go). Seule l'API Jimmy-Data reste en local |
| **T18** Requêtes SQL | ✅ | `sql/10_requetes_pages.sql` |
| **T19** Scoring et calibration | 🟠 | R5 (non concluant), R6 |
| **T20** Jeu de tests du moteur | ✅ | Jeu T20 + moteur vectorisé ; A1 à A11 tous couverts (A7, A8 ajoutés le 04/12) |
| **T21** RGPD | 🟠 | Comptes faits et testés (`rgpd.md` §11) ; mot de passe selon la CNIL ; tableau à côté de la carte. Manquent : responsable de traitement, journaux d'AlwaysData, envoi d'e-mail |
| **T22 / T30** Maquettes | ✅ | Écrans en HTML (PR #101) et dans Figma, tous les écrans faits (17/12/2026) |
| **T23** Document de conception | 🟠 | Assemblé (`docConception_sae301_FA2.md`, par `scripts/assembler_conception.py` : architecture, note, contrat, RGPD, sources ; annexes client API, avancement, points ouverts). PDF possible avec Calibre. Reste : relecture d'équipe (T25), maquettes (T22) |
| **T24** Journal IA | 🔴 | Chacun le sien, gabarit de l'énoncé §7.2 |
| **T25** Relecture croisée | 🔴 | Après T23 |
| **T26** Tag `J2` | 🔴 | En dernier |

**Ménage et organisation**
- Plusieurs branches de travail ne sont pas poussées (règle : seul le finalisé l'est) ; avant le tag J2, tout doit être fusionné dans `dev`, dans l'ordre `j2-conception` → `j2-schema-sql` → `docker` → `chore/retrait-client-openmeteo`, la branche `feature/j2-import-e2` s'y ajoutant.
- `F:\sae301\PrepaJ2\SAE301-FLORA2050` est une copie **périmée** (20/11) : à archiver.
- Dans `jimmy-data`, le venv local n'a pas `rasterio` : 2 tests (`test_reserve_utile_*`) échouent hors Docker.
- Reste du J1 : vérification manuelle des seuils du blé, tag `jalon-1`.
