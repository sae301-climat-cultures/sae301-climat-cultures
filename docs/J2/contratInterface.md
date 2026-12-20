# Contrat d'interface DEV ↔ DATA

Version 2.3 du 18/12/2026, tag Git `contrat-v2.3`.

Ce contrat dit ce que chaque partie livre à l'autre : le contenu, le format, les clés et les garanties. Il ne dit pas comment les résultats sont calculés : c'est le rôle de [`calcul-indicateurs.md`](DEV/1-Document-conception/calcul-indicateurs.md).

## 1. Parties et échanges

Trois parties :
- Jimmy-Data, notre API de données et de calcul (pôle DATA, dépôt `jimmy-data`). Elle télécharge les séries, les contrôle, fait tourner le moteur et sert les résultats.
- La base PostgreSQL du site (pôle DATA pour le schéma et le référentiel).
- L'application web Magensia (pôle DEV, dépôt `sae301-climat-cultures`).

| # | Producteur → consommateur | Contenu | Support |
|---|---|---|---|
| E1 | Jimmy-Data → moteur, application | Séries climatiques journalières | CSV ou JSON |
| E2 | Jimmy-Data → base | Points de grille et rattachement des communes | CSV ou JSON |
| E3 | Jimmy-Data → base | Bilan de complétude des séries | CSV ou JSON |
| E4 | DATA → application | Référentiel des cultures (stades, règles, sources) | Tables PostgreSQL |
| E5 | Jimmy-Data → base → application | Résultats précalculés (faits et vues) | CSV, puis tables et vues PostgreSQL |
| E6 | DATA → Jimmy-Data | Module de calcul | Paquet Python `jimmy_data` |
| E7 | Jimmy-Data → application | Routes HTTP qui servent E1 à E5 | HTTP, JSON ou CSV |

Comment les échanges circulent :
- MVP : le chargement récupère E2, E3 et E5 depuis Jimmy-Data, puis les écrit dans la base d'AlwaysData. Les pages lisent seulement la base. Elles n'appellent jamais Jimmy-Data.
- Projet complet : les pages demandent tout à Jimmy-Data (E7), précalculé compris. La base du site ne garde que les comptes et les favoris.

Dans les deux cas, le site n'appelle jamais Open-Meteo ni DRIAS en direct.

## 2. Règles du contrat et conventions

Règles du contrat :
- Une modification est validée par les deux pôles. Elle donne une nouvelle version, figée par un tag Git `contrat-vX.Y`.
- Version mineure (2.2 → 2.3) : on ajoute sans rien casser (nouvelle route, nouveau champ facultatif). Version majeure (2 → 3) : un champ change de sens, de type ou disparaît.
- Le schéma SQL de référence est `sql/01_schema.sql`. Si ce document et le script ne disent pas la même chose, le script fait foi et ce document est corrigé.
- Le contrat est vérifié en continu : `tests/test_echantillon_e1.py` lit le tableau du §3 et contrôle l'échantillon E1 à chaque PR. Côté Jimmy-Data, `/faits` est testé contre les fichiers du précalcul.

| Sujet | Règle |
|---|---|
| Encodage | UTF-8 sans BOM |
| CSV | En-tête obligatoire, séparateur `;`, décimale `.`, pas de séparateur de milliers |
| Valeur absente | Champ vide, lu comme NULL. Jamais `NULL`, `NA`, `-999` ni `0` |
| Dates | `AAAA-MM-JJ` dans les fichiers. Dans les tables de résultats, jour de l'année de 1 à 365 |
| Unités | °C, mm, jours, degrés-jours (°C·j). Jamais converties en route |
| Code commune | Code INSEE en texte sur 5 caractères, jamais un entier (zéros en tête, `2A`, `2B`) |
| Modèle | Code exact donné par la source, par exemple `MRI_AGCM3_2_S` |
| Point de grille | `P_{lat}_{lon}` avec les coordonnées renvoyées par la source : 2 décimales pour Open-Meteo (`P_48.50_2.70`), 3 pour NEX-GDDP et DRIAS (`P_48.375_2.625`). Un point appartient à une seule source |
| Simulation | Une source × un modèle × un scénario. Deux sources ou deux scénarios ne sont jamais mélangés dans un même résultat |

## 3. E1 · Séries climatiques

Un fichier par point × modèle × scénario, nommé `serie_{id_point}_{modele}_{scenario}.csv`. La série est continue sur toute la plage livrée.

| Champ | Type | Unité | Obligatoire |
|---|---|---|---|
| `id_point` | VARCHAR(20) | – | oui |
| `source` | VARCHAR(20) | – | oui, par exemple `OPEN_METEO` |
| `modele` | VARCHAR(60) | – | oui (les couples DRIAS dépassent 30 caractères) |
| `scenario` | VARCHAR(10) | – | oui, par exemple `HIGHRESMIP` ou `RCP85` |
| `date` | DATE | – | oui |
| `t_min` | NUMERIC(5,2) | °C | non |
| `t_max` | NUMERIC(5,2) | °C | non |
| `t_moy` | NUMERIC(5,2) | °C | non |
| `precip` | NUMERIC(6,2) | mm/jour | non |

```csv
id_point;source;modele;scenario;date;t_min;t_max;t_moy;precip
P_48.50_2.70;OPEN_METEO;MRI_AGCM3_2_S;HIGHRESMIP;2049-01-01;2.10;7.10;4.70;1.34
P_48.50_2.70;OPEN_METEO;MRI_AGCM3_2_S;HIGHRESMIP;2049-01-02;5.00;9.40;7.50;2.05
```

Plage livrée. Les semis sont testés sur toute l'année, et une campagne est l'année du semis. Pour des périodes qui vont de la campagne `a` à la campagne `b`, la série va du 1er janvier `a` au 31 décembre `b`, plus 400 jours si la source va jusque-là. 400 jours, c'est la plus longue durée de cycle autorisée : un semis du 31 décembre `b` a le temps d'aller jusqu'à la récolte. Un cycle qui n'a pas fini quand la série s'arrête est hors calcul : il ne compte ni comme réussite, ni comme échec, ni dans la complétude.

| Source | Plage livrée |
|---|---|
| Open-Meteo | du 1991-01-01 au 2050-12-31 (la source s'arrête en 2050 : les semis tardifs de 2050 sont hors calcul) |
| DRIAS, NEX-GDDP | du 1991-01-01 au 2052-02-04 |

Garanties de Jimmy-Data :
- toutes les sources sortent au même format, en °C et en mm/jour ; le champ `source` dit d'où vient la série ;
- une ligne par jour, sans doublon, triée par date ;
- les valeurs sont celles de la source, jamais corrigées : une anomalie est signalée dans E3, pas réparée.

Échantillon de référence : `docs/contrat/echantillon_E1/`, Melun (point `P_48.50_2.70`), année 2049, 4 modèles Open-Meteo. Il est produit par `scripts/export_echantillon.py`.

## 4. E2 · Points et communes

Un jeu de fichiers par source, car chaque source a sa grille : une commune a un point par source.

`point_grille.csv`

| Champ | Type | Description |
|---|---|---|
| `id_point` | VARCHAR(20) | Clé |
| `source` | VARCHAR(20) | `OPEN_METEO`, `NEX_GDDP` ou `DRIAS` |
| `lat_api`, `lon_api` | NUMERIC(7,4) | Coordonnées renvoyées par la source |
| `altitude_m` | NUMERIC(6,1) | Altitude renvoyée par la source, vide si absente |

`commune_point.csv`

| Champ | Type | Description |
|---|---|---|
| `code_insee` | VARCHAR(5) | Clé |
| `nom` | VARCHAR(100) | |
| `code_dept` | VARCHAR(3) | |
| `lat_centre`, `lon_centre` | NUMERIC(7,4) | Centre de la commune |
| `source` | VARCHAR(20) | Source du point |
| `id_point` | VARCHAR(20) | Point rattaché : celui que renvoie l'API pour Open-Meteo, sinon le point de grille le plus proche du centre |
| `distance_km` | NUMERIC(5,2) | Distance du centre au point |

Garanties : chaque `id_point` de `commune_point.csv` existe dans le `point_grille.csv` de la même source, et une commune a au plus une ligne par source.

## 5. E3 · Bilan de complétude

`bilan_completude.csv`, une ligne par point × modèle × scénario × période.

| Champ | Type | Définition |
|---|---|---|
| `id_point`, `source`, `modele`, `scenario`, `periode` | VARCHAR | Clé ; `periode` au format `2021-2050` |
| `n_attendues` | INTEGER | Jours de la période, années bissextiles comprises |
| `n_presentes` | INTEGER | Jours présents, sans doublon |
| `n_doublons`, `n_hors_plage` | INTEGER | Lignes écartées |
| `t_dates` | NUMERIC(5,1) | `n_presentes / n_attendues × 100` |
| `t_t_min`, `t_t_max`, `t_t_moy`, `t_precip` | NUMERIC(5,1) | Part des jours où la variable est renseignée, en % |
| `n_incoherences` | INTEGER | Jours où `t_min > t_max`, où `t_moy` sort de `[t_min ; t_max]`, où `precip < 0`, ou avec une valeur invraisemblable (température hors `[-60 ; 60]` °C, `precip > 500` mm) |
| `commentaire` | TEXT | Les 20 premières anomalies, par exemple `2049-08-15 (t_moy > t_max)`, et une note si le calendrier du modèle n'a pas de 29 février ou compte 360 jours |

Le bilan est le même pour toutes les sources (`jimmy_data/qualite.py`). Il est produit pour chaque période que la série couvre au moins un an. Les valeurs ne sont jamais corrigées.

## 6. E4 · Référentiel des cultures

Tables `dim_culture`, `dim_stade`, `regle_stade` et `profil_score`. L'application les lit pour la fiche culture et ne les écrit jamais.

| Garantie de DATA | Vérifiée par |
|---|---|
| Une ligne réelle a une source primaire, un lien et un relecteur | Contrainte `ck_*_tracabilite` |
| Une ligne de développement est marquée `est_test = true` et n'est jamais affichée comme sourcée | Colonne `est_test` |
| Les stades d'une culture sont numérotés de 1 à n, sans doublon | `UNIQUE (id_culture, ordre)` |
| `statut_source` vaut `VERIFIEE`, `UNIQUE`, `CONTRADICTOIRE` ou `NON_TROUVEE` | Contrainte CHECK |

| Table | Champs lus par la fiche culture |
|---|---|
| `dim_culture` | `nom`, `type_cycle`, `saison`, `type_varietal`, `t_base`, `t_plafond`, `methode_dj` (`SIMPLE`, `PLAFOND`, `MIN_MAX`), `semis_min`, `semis_max`, `duree_max_cycle`, traçabilité |
| `dim_stade` | `ordre`, `nom_stade`, `bbch_debut`, `bbch_fin`, `dj_passage`, traçabilité |
| `regle_stade` | `code`, `famille`, `variable`, `comparateur`, `seuil_jour`, `seuil_jour_2`, `agregat`, `seuil_stade`, `sens`, `eliminatoire`, `statut_source`, traçabilité |
| `profil_score` | `famille`, `poids`, `methode` (`DEFAUT` ou `CALIBRE`), période et zone de calibration |

Traçabilité : `source_ref`, `source_url`, `source_type`, `methode_obtention`, `verifie_par`, `date_verif`.

Règles de lecture d'une règle :
- `agregat` vaut `nb_jours`, `max_consecutifs`, `cumul`, `duree_cycle` ou `satisfaction_eau`. Les deux derniers n'ont ni variable, ni comparateur, ni seuil du jour.
- `satisfaction_eau` vaut ΣETR / ΣETM sur le stade, entre 0 et 1, avec `sens = min_requis`. Si la réserve utile du point est inconnue, la règle n'est pas évaluée et la page le signale.
- Le gel est inclusif : un jour gèle si `t_min ≤ seuil_jour`. Une journée à −2,0 °C compte pour un seuil de −2 °C. Pour la chaleur, le comparateur est celui de la source, écrit règle par règle.

## 7. E5 · Résultats

### 7.1 Tables de faits

Toutes les clés partent de `id_point`. On passe à la commune par `rattachement_commune` (commune × source → point) : un fait n'est lu qu'avec le point de la source de sa simulation.

| Table | Une ligne = | Sert à |
|---|---|---|
| `fact_indicateur` | point × culture × période × simulation | Carte, verdict, fenêtre de semis, stade bloquant |
| `fact_semis` | … × jour de semis | Courbe « score selon la date de semis » |
| `fact_stade` | … × stade | Déroulé phase par phase (garanti pour les périodes de 30 ans) |
| `completude` | … × règle | Avertissements « données insuffisantes » |
| `fact_resume_climat` | point × période × simulation | Jours de gel, jours chauds, cumul de pluie, en moyenne annuelle |

Une période est une ligne de `dim_horizon` (30, 10 ou 5 ans). Une simulation est une ligne de `dim_modele`.

| Champ | Valeurs | Comment l'afficher |
|---|---|---|
| `verdict` | `VIABLE`, `A_RISQUE`, `NON_VIABLE`, `NON_EVALUABLE` | Libellé, icône et couleur, jamais la couleur seule. `NON_VIABLE` se lit « non viable, même au meilleur moment » |
| `score_max`, `score` | 0 à 100 | Toujours avec la fourchette entre modèles |
| `proba_reussite_max` | 0 à 1 | « récolte dans N saisons simulées sur M » |
| `debut_fenetre_semis`, `fin_fenetre_semis` | Jour de l'année | Une période (« fin septembre à mi-octobre »), jamais une date seule |
| `debut_moyen`, `fin_moyen` (stade) | Jour de l'année | Une période, avec la mention « projection, pas prévision » |

Garanties de DATA :
- un verdict autre que `NON_EVALUABLE` a toujours son score, sa fenêtre et sa probabilité (contrainte CHECK) ;
- supprimer une ligne de `fact_indicateur` supprime son détail (`ON DELETE CASCADE`) ;
- un rechargement remplace entièrement les faits des simulations chargées : deux calculs ne sont jamais mélangés.

### 7.2 Vues de synthèse

| Vue | Colonnes garanties | Sert à |
|---|---|---|
| `v_verdict_commune` | `code_insee`, `id_culture`, `id_horizon`, `source_donnees`, `scenario`, `verdict`, `n_modeles`, `n_modeles_accord`, `score_min`, `score_max`, `fenetre_min_debut`, `fenetre_max_fin` | Carte et fiche commune |
| `v_verdict_departement` | `code_dept`, `id_culture`, `id_horizon`, `source_donnees`, `scenario`, `verdict`, `n_communes`, `part_communes` | Bilan du département |

Les vues ne comptent que les simulations retenues (`dim_modele.retenu`). Le verdict de synthèse est la médiane des modèles d'une même source et d'un même scénario ; à égalité, on prend le moins favorable. L'application ne recalcule jamais une synthèse : elle lit les vues, et affiche la source et le scénario à côté du verdict.

### 7.3 Badge de fiabilité

| Durée de la période | Badge |
|---|---|
| 30 ans ou plus | Robuste |
| 10 à 29 ans | Indicatif |
| 2 à 9 ans | Fragile |
| 1 an ou moins | Illustration |

Le nombre de saisons simulées (années × modèles) est affiché à côté.

## 8. E6 · Module de calcul

Paquet Python `jimmy_data` (`moteur.py`, `precalcul.py`, `bilan_hydrique.py`), sans dépendance à Flask, à PostgreSQL ni au réseau.

| Entrée ou sortie | Format |
|---|---|
| Série | Colonnes `date, t_min, t_max, t_moy, precip` de E1, une simulation en un point |
| Culture | Objet construit à partir de E4 |
| Paramètres | Table `param_calcul` |
| Profil | Poids par famille de `profil_score` (1 par défaut) |
| Période | Campagnes de début et de fin : 30, 10 ou 5 ans, ou libre |
| Résultat | Lignes de `fact_indicateur`, `fact_semis`, `fact_stade` et `completude` |
| Trace d'un cycle | Déroulé d'une saison simulée, en JSON (ci-dessous) |

```json
{
  "date_semis": "2045-10-14",
  "issue": "CRITIQUE",
  "stade_bloquant": null,
  "recolte": "2046-07-08",
  "stades": [
    {"nom": "Levée", "debut": "2045-10-15", "fin": "2045-10-27", "niveau": "OK", "regles": []},
    {"nom": "Remplissage", "debut": "2046-05-30", "fin": "2046-07-08", "niveau": "CRITIQUE",
     "regles": [{"code": "ECHAUDAGE", "test_jour": "t_max > 25", "agregat": "nb_jours",
                 "valeur_agregat": 6, "seuil_stade": 4, "ecart": 0.50,
                 "eliminatoire": true, "niveau": "CRITIQUE"}]}
  ],
  "avertissement": "Saison plausible simulée par un modèle : ce n'est pas une prévision pour 2046."
}
```

| Champ | Valeurs |
|---|---|
| `issue` | `OK`, `RISQUE`, `CRITIQUE`, `LETAL`, `NON_BOUCLE` (maturité non atteinte : score 0, compté comme un échec), `NON_EVALUABLE` |
| `niveau` | `OK`, `RISQUE`, `CRITIQUE`, `LETAL`, `NON_EVALUABLE` |
| `stade_bloquant` | Stade où la culture est morte, sinon `null` |
| `recolte` | Fin du cycle, `null` s'il n'est pas allé au bout |

Conventions de calcul :
- un cycle n'est pas coupé par `duree_max_cycle`, qui reste indicative. Il s'arrête à maturité, sur un `LETAL`, ou à `duree_limite_cycle` (`NON_BOUCLE`) ;
- un jour sans `t_min` ou sans `t_max`, ou avec `t_min > t_max`, est manquant pour toutes les variables ;
- si deux fenêtres de semis ont la même longueur, on garde celle du meilleur score, puis la plus précoce.

Garanties : mêmes entrées, mêmes sorties (aucun hasard). Une entrée hors format lève une erreur claire, sans résultat partiel.

## 9. E7 · API Jimmy-Data

| Route | Paramètres | Réponse | Utilisée par |
|---|---|---|---|
| `/sante` | | `{"statut": "ok", "simulations": n}` | Chargement, pages |
| `/simulations` | | Sources, modèles et scénarios disponibles | Chargement, pages |
| `/points` | `source` | E2 (points), JSON | Chargement |
| `/communes` | `source`, `departement` | E2 (rattachement), CSV ou JSON | Chargement ; pages au projet complet |
| `/bilans` | `source`, `modele`, `scenario`, `id_point`, `periode`, `format` | E3 | Chargement |
| `/faits/<table>` | `source`, `scenario`, `departement` ou `id_point`, et au choix `culture`, `modele`, `horizon` | Une table de E5 en CSV, avec l'en-tête `X-Lignes` | Chargement ; pages au projet complet |
| `/referentiel` | `culture` | E4 (culture, stades, règles et leurs sources), JSON | Pages au projet complet |
| `/v1/climate` | Les paramètres de l'API Climate d'Open-Meteo, plus `source` et `scenario` | La réponse d'Open-Meteo, plus `id_point`, `distance_km`, `source`, `scenario` | Préparation |
| `/series` | `source`, `modele`, `scenario`, `id_point`, `debut`, `fin`, `format` | E1, CSV ou JSON | Pages au projet complet |
| `/evaluation` | `source`, `scenario`, `id_point`, `culture`, `debut`, `fin` (campagnes entre 1991 et 2050) | Verdict et courbe de semis par modèle, en JSON (ci-dessous) | Pages au projet complet |
| `/cycle` | les mêmes, plus `modele` et `date_semis` | Trace d'un cycle (§8) | Pages au projet complet |

Réponse de `/evaluation` :

```json
{
  "id_point": "P_48.50_2.70", "culture": 1, "source": "OPEN_METEO", "scenario": "HIGHRESMIP",
  "debut": 2031, "fin": 2045, "fiabilite": "INDICATIF",
  "synthese": {"verdict": "VIABLE", "modeles_viables": 6, "modeles_evalues": 7},
  "modeles": [
    {"modele": "MRI_AGCM3_2_S", "verdict": "VIABLE", "meilleur_score": 92.0, "jour_semis_optimal": 288,
     "fenetre": [274, 302], "semis": [{"jour": 274, "score": 88.5, "proba_reussite": 0.93}]}
  ]
}
```

Les champs par modèle sont ceux de `fact_indicateur` et `fact_semis`. La synthèse suit la règle de `v_verdict_commune`, le badge celle du §7.3. Avec DRIAS, qui n'a qu'un modèle, `modeles_evalues` vaut 1.

Règles pour toutes les routes :
- une réponse porte sur une seule simulation, ou sur une seule source et un seul scénario ;
- `/faits` rend exactement les valeurs du précalcul, et annonce son nombre de lignes dans `X-Lignes` ;
- erreurs : 400 (paramètre refusé), 404 (point ou simulation inconnus), 429 (trop de requêtes), 501 (route pas encore écrite), avec le corps `{"erreur": "<message>"}` ;
- accès par une clé partagée, envoyée dans l'en-tête `X-Cle-API` ;
- disponibilité : au MVP, l'API n'est utile qu'au chargement, donc une panne ne touche pas le site. Au projet complet, l'application attend 3 secondes au plus, puis affiche un message à la place du résultat. La limite de débit est réglée par `JIMMY_DATA_DEBIT` (120 requêtes par minute par défaut).

## 10. Qui corrige quoi

| Problème | Qui corrige |
|---|---|
| Série hors format (séparateur, unités, dates, doublons) | Jimmy-Data (DATA) |
| Série incomplète ou incohérente | Jimmy-Data la signale dans E3 ; DATA décide si elle est exploitable |
| Valeur du référentiel fausse ou mal sourcée | DATA |
| Résultat incohérent avec le référentiel | DATA |
| Chargement qui accepte une réponse hors contrat | DEV |
| Affichage non conforme au tableau du §7.1 | DEV |

## Historique

| Version | Date | Changements |
|---|---|---|
| 2.3 | 18/12/2026 | API Jimmy-Data (E7) ; DRIAS dans le MVP ; projet complet servi entièrement par l'API ; semis testés toute l'année et nouvelle plage livrée ; producteurs corrigés (E1 à E3 viennent de Jimmy-Data) ; règles du contrat (§2) |
| 2.2 | 11/12/2026 | Agrégat `satisfaction_eau` et `sens = min_requis` ; gel inclusif ; échantillon E1 testé en CI |
| 1 | 04/12/2026 | `NON_BOUCLE`, jours manquants, égalité de fenêtres, `fact_resume_climat` |
