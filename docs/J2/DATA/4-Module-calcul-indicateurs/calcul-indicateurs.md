# Calcul des indicateurs

Ce document explique comment Magensia calcule un verdict, et pourquoi. Les formats échangés sont dans [`contratInterface.md`](../../contratInterface.md). Le code est dans le dépôt `jimmy-data` : `jimmy_data/moteur.py`, `precalcul.py` et `bilan_hydrique.py`.

Les commentaires des migrations `sql/01_schema.sql` et `sql/02_donnees_reference.sql` citent `noteConception.md`, l'ancien nom de ce document. On ne les change pas : une migration appliquée ne doit plus bouger.

## 1. Principes

| # | Règle | Pourquoi |
|---|---|---|
| R1 | On agrège les résultats, jamais les entrées | Une « année moyenne » de températures lisse les gels et les canicules : plus aucun seuil ne se déclencherait |
| R2 | Le résultat par défaut porte sur 30 ans | C'est la durée qui sépare le signal climatique du hasard météo |
| R3 | On donne une fenêtre de semis, jamais une date seule | Le maximum d'une courbe estimée est bruité |
| R4 | On montre toujours la fourchette entre modèles | Pour Melun en 2049, les modèles donnent de 8 à 38 jours de gel |
| R5 | Chaque période se compare à une référence de même durée (1991-2020) | On montre une évolution, pas une valeur absolue |
| R6 | On calcule au point de grille et on affiche à la commune | Plusieurs communes partagent un point |
| R7 | Aucun paramètre en dur | Tout est dans `param_calcul`, le référentiel ou `profil_score` |
| R8 | On ne mélange jamais deux sources ni deux scénarios, et chaque résultat affiche les siens | Un scénario est une autre hypothèse d'émissions ; deux sources n'ont ni les mêmes modèles ni la même correction |

## 2. Vocabulaire

| Terme | Définition |
|---|---|
| Stade | Phase du cycle (levée, floraison, remplissage…), bornée par des codes BBCH |
| Degrés-jours | Chaleur accumulée. Le jour du semis n'en ajoute pas : on commence le lendemain. Un stade se termine quand il a accumulé ses `dj_passage` |
| Règle | Condition climatique d'un stade : un test sur chaque jour, puis une limite sur tout le stade. Familles : `FROID`, `CHALEUR`, `EAU`, `CYCLE` |
| Cycle | Une saison simulée : un semis, déroulé jusqu'à la récolte ou jusqu'à la mort de la culture |
| Campagne | Année du semis |
| Période | Campagnes consécutives : 30, 10 ou 5 ans, ou libre |
| Simulation | Une source × un modèle × un scénario (une ligne de `dim_modele`) |

## 3. Déroulé d'un cycle

1. On part d'une date de semis.
2. Chaque jour, on ajoute les degrés-jours du jour au stade en cours et on met à jour ses règles.
3. Quand le stade a ses `dj_passage`, on le clôt et on évalue ses règles.
4. Si une règle éliminatoire atteint le niveau LETAL, la culture meurt et le cycle s'arrête.
5. Sinon, on continue jusqu'à la maturité. Un cycle trop long n'est pas coupé : la règle `CYCLE_LONG` le pénalise. Au bout de `duree_limite_cycle` (365 jours), le cycle est `NON_BOUCLE`, avec un score de 0.

Les règles suivent les stades de la plante, jamais le calendrier. La vernalisation se compte de la levée à l'épi 1 cm, pas « de décembre à février ». Quand une source donne une période fixe, on retient la version attachée au stade. Le moteur reste ainsi juste quand les saisons se décalent.

Méthode des degrés-jours, choisie par culture selon la source de ses `dj_passage` :

| Méthode | Formule | Culture |
|---|---|---|
| `SIMPLE` | `max(0, t_moy − t_base)` | Tournesol |
| `PLAFOND` | `max(0, min(t_moy, t_plafond) − t_base)` | Blé (base 0, plafond 25 °C) |
| `MIN_MAX` | `max(0, (t_min + min(t_max, t_plafond)) / 2 − t_base)` | Maïs (base 6, plafond 30 °C) |

## 4. Règles et niveaux

Une règle a deux niveaux. Pour l'échaudage pendant le remplissage du blé :
- le jour : un jour est critique si `t_max > 25 °C` ;
- le stade : on compte les jours critiques et on compare à `seuil_stade = 4`.

Agrégats possibles :
- `nb_jours` ;
- `max_consecutifs` (plus longue suite de jours critiques) ;
- `cumul` ;
- `duree_cycle` ;
- `satisfaction_eau` (ETR / ETM du bilan hydrique FAO-56).

Le comparateur `ENTRE` compte les jours dans une plage, par exemple les jours vernalisants entre 3 et 10 °C. Le gel est inclusif : un jour gèle si `t_min ≤ seuil`.

Niveau d'une règle : on compare l'agrégat `A` à sa limite `S`. L'écart `e` est positif du mauvais côté. Pour un maximum toléré, `e = (A − S) / S`. Pour un minimum requis, `e = (S − A) / S`.

| Niveau | Écart (marges par défaut) |
|---|---|
| OK | `e < −10 %` |
| RISQUE | de −10 % à +25 % |
| CRITIQUE | de +25 % à +50 %, ou au-delà pour une règle non éliminatoire |
| LETAL | au-delà de +50 %, règle éliminatoire seulement : la culture meurt |

Avec 4 jours d'échaudage tolérés : 3 jours donnent OK, 4 ou 5 RISQUE, 6 CRITIQUE et 7 LETAL.

Une règle peut aussi avoir des marges absolues (`type_marge = ABSOLUE`), dans l'unité de l'agrégat. Pour « aucun jour toléré », on écrit `seuil_stade = 0,5` avec des marges absolues, jamais `S = 0`.

## 5. Score, fenêtre et verdict

Score d'un cycle :

```
score = 100 × Π sur les règles ( 1 − min(1, poids[culture, famille] × pénalité[niveau]) )
```

Les pénalités sont de 0 pour OK, 0,30 pour RISQUE et 0,70 pour CRITIQUE. Un LETAL met le cycle à 0. Le poids vient de `profil_score` et vaut 1 tant que la culture n'est pas calibrée. Avec des poids de 1, un RISQUE donne 70, un CRITIQUE 30 et deux RISQUE 49.

Pour un point, une culture, une période et une simulation, on simule un cycle par campagne et par date de semis. Les dates sont testées sur toute l'année, tous les 7 jours : le moteur trouve lui-même quand semer, même si les saisons se décalent. `semis_min` et `semis_max` décrivent la pratique d'aujourd'hui et sont affichés à côté, pour montrer le décalage.

Pour chaque date de semis :
- `score` est la moyenne des scores des cycles évaluables ;
- `proba_reussite` est la part des cycles où la culture n'est pas morte.

La fenêtre de semis est le plus long bloc de dates contiguës dont le score reste à 10 points ou moins du meilleur. À longueur égale, on garde le bloc du meilleur score, puis le plus précoce.

Verdict d'une simulation, lu sur le meilleur score :

| Condition | Verdict |
|---|---|
| Meilleur score ≥ 80 | `VIABLE` |
| De 50 à 80 | `A_RISQUE` |
| Sous 50 | `NON_VIABLE` (« non viable, même au meilleur moment ») |
| Moins de 70 % de cycles évaluables | `NON_EVALUABLE` |
| Complétude de la simulation sur la période sous 93 % (`horizon_vote_min`) | `NON_EVALUABLE` : elle ne vote pas |

Le verdict affiché est la médiane des simulations retenues d'une même source et d'un même scénario. À égalité, on prend le moins favorable. La vue `v_verdict_commune` le calcule. On affiche aussi l'accord (« 6 modèles sur 7 ») et la fourchette des scores.

## 6. Lecture par niveaux

Plus la période est courte, plus le hasard météo pèse. Le badge de fiabilité ne dépend que de la durée :

| Niveau | Calcul | Badge |
|---|---|---|
| 30 ans (par défaut) | Précalculé | Robuste |
| 10 ans | Précalculé | Indicatif |
| 5 ans (projet complet) | Précalculé | Fragile |
| Période libre (projet complet) | À la demande par l'API | Selon la durée : Robuste à 30 ans ou plus, Indicatif de 10 à 29, Fragile de 2 à 9 |
| 1 an et zoom dans une saison (projet complet) | À la demande, trace d'un cycle | Illustration : une année simulée n'est pas une prévision |

Le nombre de saisons simulées est toujours affiché, par exemple « 210 saisons simulées » pour 30 ans × 7 modèles.

La page montre une réponse, puis des couches que l'utilisateur ouvre s'il le veut :
1. La réponse : verdict sur 30 ans, fenêtre de semis, la phrase qui dit pourquoi (stade et stress les plus pesants), badges de verdict et de fiabilité.
2. Comprendre : déroulé stade par stade, évolution par rapport à 1991-2020, zoom sur 10 ans.
3. Explorer : modèles, scénarios et sources côte à côte, saison simulée jour par jour.

La source, le scénario et le nombre de modèles restent écrits en une ligne sous le verdict.

## 7. Données manquantes

On ne complète jamais une série.
- Un jour sans `t_min` ou sans `t_max`, ou avec `t_min > t_max`, est manquant pour toutes les variables. Il n'apporte aucun degré-jour.
- Si `t_moy` est absente ou sort de `[t_min ; t_max]`, on prend `(t_min + t_max) / 2` et on compte l'anomalie.
- Une règle est calculable si 93 % des jours de son stade ont ses variables, « avec réserve » de 86 à 92 %, et non évaluable en dessous. La règle la moins complète décide pour le stade.
- Un cycle est non évaluable si un de ses stades l'est avant la mort de la culture.

La table `completude` garde ces statuts. La page affiche la fiabilité au lieu de la cacher.

## 8. Paramètres (`param_calcul`)

| Clé | Valeur |
|---|---|
| `marge_rel_risque`, `marge_rel_critique`, `marge_rel_letal` | 0,10 · 0,25 · 0,50 |
| `penalite_risque`, `penalite_critique` | 0,30 · 0,70 |
| `pas_semis` | 7 jours |
| `tolerance_fenetre` | 10 points |
| `verdict_viable_min`, `verdict_risque_min` | 80 · 50 |
| `evaluable_min_pct` | 70 |
| `stade_calculable_min`, `stade_reserve_min` | 93 · 86 |
| `horizon_vote_min` | 93 |
| `duree_limite_cycle` | 365 jours |

Ces valeurs ne sont pas calibrées. La page Sources les présente comme provisoires.

## 9. Calibration et validation

Calibration du score, culture par culture :
1. On fait tourner le moteur sur le climat observé (SAFRAN, Météo-France, 1990-2025), campagne par campagne et département par département.
2. On prend les rendements départementaux (Schauberger et al. jusqu'en 2018, Agreste ensuite) et on retire leur tendance.
3. On cherche le réglage qui sépare le mieux les années de perte (rendement au moins 10 % sous la tendance) des autres, mesuré par l'AUC. On le valide en laissant de côté une année, puis un bloc de départements.
4. Le résultat va dans `profil_score`, avec la période et la zone de calibration.

Pour le blé, le calage n'est pas concluant : l'AUC va de 0,45 à 0,62, sans se distinguer du hasard. Le score du blé est donc présenté comme indicatif, et les seuils restent ceux de la littérature. Pour le maïs, l'AUC va de 0,73 à 0,79. Détail : dépôt `jimmy-data`, `docs/plan-calage-seuils-par-stade.md`.

Une partie des mauvaises années vient de causes que le moteur ne voit pas (maladies, excès d'eau, pratiques). La calibration vise donc l'ordre des années, pas les quintaux.

Contrôles :
- un blé à Melun sur 2011-2020 doit sortir `VIABLE` (c'est le cas : 7 modèles sur 7) ;
- les dates de stades seront comparées à Climadiag Agriculture, qui sert de témoin et jamais de source.

## 10. Sources climatiques

| | Open-Meteo | DRIAS-2020 | NEX-GDDP-CMIP6 |
|---|---|---|---|
| Producteur | Open-Meteo, à partir de CMIP6 HighResMIP | Météo-France, à partir d'Euro-Cordex | NASA, à partir de CMIP6 ScenarioMIP |
| Modèles | 7 | 12 couples global / régional | 32 utilisables |
| Scénarios | 1, proche du RCP 8.5 | RCP 2.6, 4.5, 8.5 | SSP2-4.5, SSP5-8.5 |
| Période | 1950-2050 | 1950-2100 | 1950-2100 |
| Grille | environ 10 km | 8 km (SAFRAN) | environ 25 km |
| Correction | Linéaire, mensuelle | ADAMONT, sur les observations SAFRAN | BCSD |
| Accès | API, quota d'appels | Commande sur le portail, NetCDF | Fichiers publics |

Deux modèles au nom proche dans deux sources ne sont pas le même modèle : ni la même version, ni la même simulation, ni la même correction. D'où R8. Chaque couple source × scénario a sa propre fourchette et son propre verdict. Si Open-Meteo et DRIAS donnent le même verdict, le résultat est solide. S'ils divergent, la page le montre.

Chaque source passe par un adaptateur qui sort le format E1 : le moteur ne sait pas d'où viennent les données.

## 11. Limites

| Limite | Ce qu'on en fait |
|---|---|
| Gel radiatif : le `t_min` d'une maille est mesuré à 2 m, pas au ras de la plante | Les seuils de gel retenus sont exprimés sous abri, à 2 m, comme les modèles |
| Une maille n'est pas une parcelle (bas-fonds, relief) | Distance au point affichée au-delà de 7 km |
| Sol : réserve utile moyenne de tous les sols de la maille, inconnue en Corse | Règle d'eau non évaluée sans réserve utile, et la page le dit |
| Eau : seuil sourcé seulement pour le tournesol | Blé et maïs : avertissement « Moins précis » |
| Variétés : un seul jeu de `dj_passage` par culture | Groupes de précocité prévus au projet complet |
| Irrigation inconnue | Mode « irrigué » prévu au projet complet, comme option d'adaptation |
