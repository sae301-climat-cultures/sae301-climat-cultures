# Contrat d'interface DEV ↔ DATA

> SAÉ 3.01 « Climat & Cultures » · FLORA2050 · Groupe FA2
> Ce document fixe **ce que chaque pôle livre à l'autre** : contenu, format, clés, garanties. Il ne décrit pas la méthode de calcul (voir `noteConception.md`).
> Toute modification est validée par les deux pôles et donne une nouvelle version, figée par un tag Git.
>
> **Version 2.2 du 11/12/2026** · tag Git `contrat-v2.2` · échantillon de référence : `docs/contrat/echantillon_E1/`

| Version | Date | Changements | Tag |
|---|---|---|---|
| 2.3 (proposée) | 16/12/2026 | Nouvel échange **E7** : l'API Jimmy-Data (§8 bis). Au MVP, E2, E3 et les résultats précalculés passent par elle (route `/faits`) ; la réponse de `/evaluation` est fixée pour le projet complet. DRIAS (RCP 4.5, RCP 8.5) entre dans le MVP, à côté d'Open-Meteo, sans mélange. **Plage livrée** (§3) : les semis sont testés toute l'année, une période prend les semis du 1er janvier `a` au 31 décembre `b`, et un cycle qui ne finit pas avant la fin de la série ne compte pas (17/12). À valider par les deux pôles, puis tag `contrat-v2.3` | — |
| **2.2** | 11/12/2026 | Agrégat `satisfaction_eau` et `sens = min_requis` (proposés le 04/12, §6) ; **gel inclusif** : un jour gèle si `t_min ≤ seuil` (§6) ; **échantillon E1 de référence** et test automatique (§3) ; exemples corrigés avec le vrai point de Melun (`P_48.50_2.70`) | `contrat-v2.2` |
| figée | 04/12/2026 | `NON_BOUCLE`, jours manquants, égalité de fenêtres, `fact_resume_climat`, rechargement par simulation | `contrat-v1` |
| proposition v2 | 20/11/2026 | Première rédaction commune DEV / DATA | — |

---

## 1. Parties et échanges

| # | De → vers | Quoi | Support |
|---|---|---|---|
| E1 | DEV → DATA | Séries climatiques journalières | CSV |
| E2 | DEV → DATA | Points de grille et rattachement des communes | CSV |
| E3 | DEV → DATA | Bilan de complétude des séries | CSV |
| E4 | DATA → DEV | Référentiel phénologique (cultures, stades, règles) | Tables PostgreSQL |
| E5 | DATA → DEV | Résultats (faits et vues de restitution) | Tables et vues PostgreSQL |
| E6 | DATA → DEV | Module de calcul | Paquet Python `jimmy_data.calcul` (aujourd'hui `jimmy_data.moteur` et `jimmy_data.precalcul`) |
| E7 (v2.3) | DATA → DEV | API Jimmy-Data : communes, bilans, résultats précalculés ; au projet complet, séries et calcul à la demande | HTTP, JSON ou CSV (§8 bis) |

**Transport (v2.3).** Les formats E1 à E3 et ceux des faits ne changent pas. Au MVP, ils ne circulent plus en fichiers déposés à la main : la commande de chargement du site les demande à l'API Jimmy-Data (§8 bis). Le site n'appelle jamais Open-Meteo ni DRIAS, et ses pages n'appellent jamais l'API au MVP.

Le schéma SQL de référence est `sql/01_schema.sql`. En cas de désaccord entre ce document et le script, **le script fait foi** et ce document est corrigé.

## 2. Conventions communes

| Sujet | Règle |
|---|---|
| Encodage | UTF-8 sans BOM |
| CSV | En-tête obligatoire, séparateur `;`, décimale `.`, pas de séparateur de milliers |
| Valeur absente | Champ **vide** (lu comme NULL par `COPY ... CSV`). Jamais `NULL`, `NA`, `-999` ni `0` |
| Dates | `AAAA-MM-JJ` dans les fichiers. Dans les tables de résultats, jour de l'année `1`-`365` (calendrier de 365 jours) |
| Unités | °C, mm, jours, degrés-jours (°C·j). Toujours celles de ce document, jamais converties en route |
| Code commune | Code INSEE, `VARCHAR(5)`, jamais un entier (zéros en tête, `2A`, `2B`) |
| Modèle | Code exact de la source de données, par exemple `MRI_AGCM3_2_S` |
| Identifiant de point | `P_{lat}_{lon}`, coordonnées **renvoyées par la source**, avec autant de décimales que la grille l'exige : 2 pour Open-Meteo (`P_48.50_2.70`), 3 pour NEX-GDDP et DRIAS (`P_48.375_2.625`). Un point appartient à une seule source |

## 3. E1 · Séries climatiques (DEV → DATA)

Fichier `serie_{id_point}_{modele}_{scenario}.csv`, un fichier par point × modèle × scénario, série **continue** sur toute la plage demandée.

| Champ | Type | Unité | Obligatoire |
|---|---|---|---|
| `id_point` | VARCHAR(20) | – | oui |
| `source` | VARCHAR(20) | – | oui, par exemple `OPEN_METEO` |
| `modele` | VARCHAR(60) | – | oui (les couples DRIAS GCM_RCM dépassent 30 caractères) |
| `scenario` | VARCHAR(10) | – | oui, par exemple `HIGHRESMIP` ou `SSP585` |
| `date` | DATE | – | oui |
| `t_min` | NUMERIC(5,2) | °C | non (vide si absente) |
| `t_max` | NUMERIC(5,2) | °C | non |
| `t_moy` | NUMERIC(5,2) | °C | non |
| `precip` | NUMERIC(6,2) | mm/jour | non |

```csv
id_point;source;modele;scenario;date;t_min;t_max;t_moy;precip
P_48.50_2.70;OPEN_METEO;MRI_AGCM3_2_S;HIGHRESMIP;2049-01-01;2.10;7.10;4.70;1.34
P_48.50_2.70;OPEN_METEO;MRI_AGCM3_2_S;HIGHRESMIP;2049-01-02;5.00;9.40;7.50;2.05
P_48.50_2.70;OPEN_METEO;MRI_AGCM3_2_S;HIGHRESMIP;2049-01-03;5.30;8.80;6.90;7.40
```

Les trois premières lignes de l'échantillon de référence. Une valeur absente s'écrit `…;2049-01-03;;5.90;…` (champ vide, §2).

**Échantillon de référence (v2.2).** `docs/contrat/echantillon_E1/` : Melun (77288, point `P_48.50_2.70` du fichier E2), 2049,
4 modèles Open-Meteo, un fichier par modèle. Produit par `scripts/export_echantillon.py` à partir de la série du J1.
`tests/test_echantillon_e1.py` lit les colonnes de ce paragraphe 3, vérifie chaque fichier (en-tête, séparateur,
nombres, une ligne par jour, série continue) et y calcule des jours de gel comme le ferait DATA : si l'échantillon
et le contrat divergent, la CI échoue.

**Plage livrée (v2.3).** Les semis sont testés sur toute l'année, et une campagne est l'année du semis (`noteConception.md` §5.3). Si la plus ancienne période commence à la campagne `a` et la plus récente finit à la campagne `b`, la série couvre du `a-01-01` au `b-12-31`, **prolongée de 400 jours** (la plus longue durée de cycle permise, `duree_max_cycle ≤ 400`) quand la source va jusque-là. Un cycle qui n'a pas fini quand la série s'arrête est **hors calcul** : il ne compte ni comme réussite ni comme échec, et il n'entre pas dans la complétude. Avec les périodes actuelles : du 1991-01-01 au 2050-12-31 pour Open-Meteo, qui s'arrête là (les semis tardifs de 2050 sont donc hors calcul), et du 1991-01-01 au 2052-02-04 pour DRIAS et NEX-GDDP, qui vont jusqu'en 2100. *Avant la v2.3 : du `a-1-07-01` au `b-12-31`, le 1er juillet de l'année précédente couvrant les semis d'automne.*

**Toutes les sources au même format.** Que la donnée vienne d'Open-Meteo, de DRIAS ou de NEX-GDDP, DEV la convertit en °C et en mm/jour, au format ci-dessus. Le champ `source` dit d'où elle vient.

**Garanties de DEV :**
- une ligne par jour, sans doublon, triée par date ;
- les valeurs sont **celles de la source, jamais corrigées** : DEV signale les anomalies dans E3, il ne les répare pas ;
- les coordonnées de `id_point` sont celles **renvoyées** par la source.

## 4. E2 · Points et communes (DEV → DATA)

Un jeu de fichiers **par source**, car chaque source a sa propre grille : une commune a un point par source (`reference/<SOURCE>/` dans Jimmy-Data).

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
| `id_point` | VARCHAR(20) | Point rattaché : celui que renvoie l'API (Open-Meteo), sinon le point de la grille le plus proche du centre |
| `distance_km` | NUMERIC(5,2) | Distance centre → point |

**Garanties :** chaque `id_point` de `commune_point.csv` existe dans le `point_grille.csv` de la même source ; une commune a au plus une ligne par source.

## 5. E3 · Bilan de complétude (DEV → DATA)

`bilan_completude.csv`, une ligne par point × modèle × scénario × horizon.

| Champ | Type | Définition |
|---|---|---|
| `id_point`, `source`, `modele`, `scenario`, `periode` | VARCHAR | Clé, `periode` au format `2021-2050` |
| `n_attendues` | INTEGER | Nombre de jours de la plage de l'horizon (années bissextiles comprises) |
| `n_presentes` | INTEGER | Jours présents, sans doublon, dans la plage |
| `n_doublons`, `n_hors_plage` | INTEGER | Lignes écartées |
| `t_dates` | NUMERIC(5,1) | `n_presentes / n_attendues × 100` |
| `t_t_min`, `t_t_max`, `t_t_moy`, `t_precip` | NUMERIC(5,1) | Jours où la variable est renseignée `/ n_attendues × 100` |
| `n_incoherences` | INTEGER | Jours où `t_moy` sort de `[t_min ; t_max]`, ou `t_min > t_max`, ou `precip < 0`, ou une valeur invraisemblable : température hors `[-60 ; 60]` °C, `precip > 500` mm (presque toujours une erreur d'unité) |
| `commentaire` | TEXT | Détail des anomalies (20 premières), par exemple `2049-08-15 (t_moy > t_max)`, précédé d'une note si le calendrier du modèle n'a pas de 29 février ou compte 360 jours : ces jours manquent par construction |

Le bilan est le **même pour toutes les sources** (`jimmy_data/qualite.py` dans Jimmy-Data). Il est produit pour chaque horizon de `dim_horizon` que la série couvre au moins un an, et servi aussi par `GET /bilans`. Les valeurs ne sont jamais corrigées.

## 6. E4 · Référentiel phénologique (DATA → DEV)

Tables `dim_culture`, `dim_stade`, `regle_stade` et `profil_score` du schéma. DEV les lit pour la fiche culture et **ne les écrit jamais**.

| Garantie de DATA | Vérifiée par |
|---|---|
| Une ligne réelle a une source primaire, un lien et un relecteur | Contrainte `ck_*_tracabilite` |
| Les lignes de développement sont marquées `est_test = true`, et DEV ne les affiche jamais comme sourcées | Colonne `est_test` |
| Les stades d'une culture sont numérotés `1..n` sans doublon | Contrainte `UNIQUE (id_culture, ordre)` |
| `statut_source` vaut `VERIFIEE`, `UNIQUE`, `CONTRADICTOIRE` ou `NON_TROUVEE` | Contrainte CHECK |

Champs affichés par la fiche culture :

| Table | Champs |
|---|---|
| `dim_culture` | `nom`, `type_cycle`, `saison`, `type_varietal`, `t_base`, `t_plafond`, `methode_dj` (`SIMPLE`, `PLAFOND`, `MIN_MAX`), `semis_min`, `semis_max`, `duree_max_cycle`, traçabilité |
| `dim_stade` | `ordre`, `nom_stade`, `bbch_debut`, `bbch_fin`, `dj_passage`, traçabilité |
| `regle_stade` | `code`, `famille`, `variable`, `comparateur`, `seuil_jour`, `seuil_jour_2`, `agregat`, `seuil_stade`, `sens`, `eliminatoire`, `statut_source`, traçabilité (les marges `type_marge`, `m_risque`, `m_critique`, `m_letal` sont lues par le module de calcul, pas par la fiche) |
| `profil_score` | `famille`, `poids`, `methode` (`DEFAUT` ou `CALIBRE`), période et zone de calibration |

Traçabilité = `source_ref`, `source_url`, `source_type`, `methode_obtention`, `verifie_par`, `date_verif`.

**Agrégat d'eau (proposé le 04/12/2026, validé en v2.2)** :
- `agregat` admet une cinquième valeur, **`satisfaction_eau`**. Elle vaut ΣETR / ΣETM du stade, entre 0 et 1, calculé par le bilan hydrique FAO-56 du module de calcul. Comme `duree_cycle`, elle n'a ni `variable`, ni `comparateur`, ni `seuil_jour` : contrainte `ck_regle_agregat` du schéma, déjà en place sur `dev` (décision E2).
- Une telle règle utilise `sens = min_requis`. C'est la première règle réelle à le faire.
- Si la réserve utile du point est inconnue, la règle n'est pas évaluée : aucune ligne `completude` pour elle. Les autres règles du cycle le sont. La page le signale (requête `precision_commune`).

**Journée exactement au seuil (décision du 11/12/2026, v2.2).** Le test du jour est **inclusif pour le gel** :
un jour gèle si `t_min ≤ seuil_jour`, comparateur `<=` dans `regle_stade`. Une journée à −2,0 °C pour un seuil
de −2 °C compte comme jour de gel. Raisons : on retient la lecture la plus prudente (règle de l'amorçage), et les
sources donnent le seuil comme la température **à partir de laquelle** le dégât apparaît. Les valeurs sont comparées
en millièmes entiers (un −2,0 issu d'un calcul flottant compte aussi) ; une valeur manquante ne compte jamais.
Vérifié par `jimmy_data/tests/test_seuil_jour.py` (dépôt data) : journée pile au seuil, juste au-dessus, juste
en dessous, valeur manquante, année sans gel, et toutes les règles `FROID` du référentiel en `<=`.
Pour la chaleur, le comparateur reste celui de la source, écrit règle par règle (`>` en général, `>=` pour
`CHALEUR_FLORAISON` du maïs, seuil 36 °C d'ARVALIS).

## 7. E5 · Résultats (DATA → DEV)

### 7.1 Tables de faits

Toutes les clés partent de `id_point`. On passe à la commune par `rattachement_commune` (`code_insee`, `source_donnees`, `id_point`) : une commune a **un point par source**, et un fait n'est lu qu'avec le point de la source de sa simulation. `dim_commune` ne porte plus de point.

| Table | Grain (clé primaire) | Usage dans l'application |
|---|---|---|
| `fact_indicateur` | point × culture × période × simulation | Carte, verdict, fenêtre de semis, stade bloquant |
| `fact_semis` | + jour de semis | Courbe « score selon la date de semis » |
| `fact_stade` | + stade | Déroulé phase par phase |
| `completude` | point × culture × période × simulation × règle | Avertissements « données insuffisantes » |
| `fact_resume_climat` | point × période × simulation | Résumé climatique (story 3.3) : jours de gel, jours chauds, cumul de pluie, en moyenne annuelle |

Une **période** est une ligne de `dim_horizon` (colonne `id_horizon`) : 30, 10 ou 5 ans, avec son `type_periode` et son rôle (référence ou horizon). Une **simulation** est une ligne de `dim_modele` : source × modèle × scénario. `fact_stade` n'est garantie que pour les périodes de 30 ans. Pour les autres, le détail par stade passe par le module de calcul (E6). Le détail des colonnes est dans `sql/01_schema.sql`. Valeurs que DEV doit savoir interpréter :

| Champ | Valeurs | Affichage attendu |
|---|---|---|
| `verdict` | `VIABLE`, `A_RISQUE`, `NON_VIABLE`, `NON_EVALUABLE` | Libellé + couleur + icône, jamais la couleur seule. `NON_VIABLE` : « non viable, même au meilleur moment » |
| `score_max`, `score` | 0 à 100 | Toujours avec la fourchette entre modèles, jamais seul |
| `proba_reussite_max` | 0 à 1 | « récolte dans N saisons simulées sur M » |
| `debut_fenetre_semis`, `fin_fenetre_semis` | Jour de l'année | Période (« fin septembre à mi-octobre »), jamais une date seule |
| `date_semis_max` | Jour de l'année | **Jamais affichée seule** |
| `debut_moyen`, `fin_moyen` (stade) | Jour de l'année | Période de l'année, avec la mention « projection, pas prévision » |

**Garanties de DATA :**
- `verdict <> 'NON_EVALUABLE'` ⇒ `score_max`, la fenêtre, `date_semis_max` et `proba_reussite_max` sont renseignés (contrainte CHECK) ;
- supprimer une ligne de `fact_indicateur` supprime son détail (`ON DELETE CASCADE`) ;
- un rechargement (`sql/20_charger_faits.sql`) remplace entièrement les faits des simulations chargées. Il n'y a jamais de mélange de deux calculs.

### 7.2 Vues de restitution

| Vue | Colonnes garanties | Usage |
|---|---|---|
| `v_verdict_commune` | `code_insee`, `id_culture`, `id_horizon`, `source_donnees`, `scenario`, `verdict`, `n_modeles`, `n_modeles_accord`, `score_min`, `score_max`, `fenetre_min_debut`, `fenetre_max_fin` | Carte et détail commune |
| `v_verdict_departement` | `code_dept`, `id_culture`, `id_horizon`, `source_donnees`, `scenario`, `verdict`, `n_communes`, `part_communes` | Bilan départemental |

Les vues ne portent que sur les simulations `dim_modele.retenu = true`, et lisent chaque commune par le point de **la source du modèle** (`rattachement_commune`). DEV ne recalcule jamais une synthèse entre modèles : il lit les vues. Une synthèse porte toujours sur **une source et un scénario** : DEV affiche les deux à côté du verdict, et ne présente jamais côte à côte deux scénarios sans les nommer.

### 7.3 Badge de fiabilité

DEV affiche toujours un badge de fiabilité calculé à partir de la durée de la période :

| Durée | Badge |
|---|---|
| ≥ 30 ans | Robuste |
| 10 à 29 ans | Indicatif |
| 2 à 9 ans | Fragile |
| 1 an ou moins (saison simulée, mois, semaine, jour) | Illustration |

Le nombre de saisons simulées (années × simulations) est affiché à côté du badge.

## 8. E6 · Module de calcul (DATA → DEV)

Paquet Python `jimmy_data.calcul`, sans dépendance à Flask, à PostgreSQL ou au réseau.

```python
def simuler_cycle(serie: pd.DataFrame, culture: Culture, date_semis: date,
                  params: Params) -> TraceCycle: ...

def evaluer(serie: pd.DataFrame, culture: Culture, annee_debut: int, annee_fin: int,
            params: Params, profil: Profil) -> Evaluation: ...
```

| Entrée / sortie | Format |
|---|---|
| `serie` | DataFrame aux colonnes `date, t_min, t_max, t_moy, precip` de E1, pour **une** simulation en **un** point |
| `culture` | Objet construit à partir de E4 (culture, stades, règles) |
| `params` | Contenu de la table `param_calcul` |
| `profil` | Poids par famille de `profil_score` (1 par défaut) |
| `annee_debut`, `annee_fin` | Campagnes de la période : standard (30, 10, 5 ans) ou libre, choisie par l'utilisateur |
| `Evaluation` | Lignes prêtes à insérer dans `fact_indicateur`, `fact_semis`, `fact_stade` et `completude`. Pour une période libre, mêmes champs, renvoyés en JSON par le service de calcul sans être stockés. |
| `TraceCycle` | Déroulé d'une saison simulée, sérialisable en JSON (ci-dessous) |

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
| `issue` | `OK`, `RISQUE`, `CRITIQUE`, `LETAL`, `NON_BOUCLE` (maturité non atteinte avant `duree_limite_cycle` : score 0, compté comme un échec), `NON_EVALUABLE` |
| `niveau` | `OK`, `RISQUE`, `CRITIQUE`, `LETAL`, `NON_EVALUABLE` |
| `stade_bloquant` | Nom du stade où le cycle est mort, `null` sinon |
| `recolte` | Date de fin de cycle, `null` si le cycle n'est pas allé au bout |

**Conventions figées le 04/12/2026** (`points-ouverts.md` §1 bis) :
- un cycle n'est jamais coupé par `duree_max_cycle`, qui reste indicative. Il s'arrête à maturité, sur un `LETAL`, ou à `duree_limite_cycle` (`NON_BOUCLE`). Un cycle long est pénalisé par la règle `CYCLE_LONG` (agrégat `duree_cycle`) ;
- un jour sans `t_min` ou sans `t_max`, ou avec `t_min > t_max`, est manquant pour toutes les variables. `t_moy` ne remplace jamais un minimum ou un maximum ;
- si deux fenêtres de semis ont la même longueur, on retient celle du meilleur score, puis la plus précoce ;
- (v2.2) le gel est inclusif : `t_min ≤ seuil_jour` (§6).

**Garanties :** mêmes entrées ⇒ mêmes sorties (aucun aléa) ; une entrée hors format lève une erreur explicite, sans résultat partiel.

## 8 bis. E7 · API Jimmy-Data (DATA → DEV, v2.3 proposée)

| Route | Paramètres | Réponse | Niveau |
|---|---|---|---|
| `/points` | `source` | E2 (§4), JSON | MVP |
| `/communes` | `source`, `departement` | E2 (§4), rattachement commune → point, CSV ou JSON | MVP |
| `/v1/climate` | paramètres de l'API Climate d'Open-Meteo, plus `source` et `scenario` | réponse de l'API Climate d'Open-Meteo, plus `id_point`, `distance_km`, `source`, `scenario` | MVP |
| `/bilans` | `source`, `modele`, `scenario`, `id_point`?, `periode`?, `format` | E3 (§5) | MVP |
| `/faits/<table>` | `source`, `scenario`, `departement` ou `id_point`, `culture`?, `modele`?, `horizon`? | Résultats précalculés d'une table de faits, CSV tel qu'écrit par le précalcul (colonnes de `export/precalcul`), en-tête `X-Lignes` | MVP |
| `/series` | `source`, `modele`, `scenario`, `id_point`, `debut`, `fin` (dates), `format` | E1 (§3), CSV ou JSON | MVP (préparation) ; pages au projet complet |
| `/evaluation` | `source`, `scenario`, `id_point`, `culture`, `debut`, `fin` (années de campagne, `1991 ≤ debut ≤ fin ≤ 2050`) | JSON ci-dessous | Projet complet |
| `/cycle` | idem + `modele`, `date_semis` | `TraceCycle` (§8) | Projet complet |

**Règles de `/faits/<table>`** : une seule simulation (source × scénario, tous ses modèles) par réponse, jamais deux sources ; mêmes valeurs que le précalcul (même moteur, mêmes paramètres) ; nombre de lignes annoncé dans l'en-tête `X-Lignes`, vérifié au chargement.

Réponse de `/evaluation` (projet complet) :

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

- Les champs par modèle sont ceux de `fact_indicateur` et `fact_semis` (§7.1), calculés par `evaluer()` (§8) et jamais stockés.
- La synthèse suit la règle de `v_verdict_commune` ; le badge suit §7.3. Avec DRIAS (un seul modèle), `modeles_evalues` vaut 1.

**Pour toutes les routes** : erreurs 400 (paramètre invalide), 404 (point ou simulation inconnus), 429 (débit dépassé), 501 (fonction absente), avec le corps `{"erreur": "<message>"}` ; clé partagée dans un en-tête HTTP ; mêmes paramètres et même référentiel ⇒ même réponse.

## 9. Responsabilités en cas d'écart

| Problème | Qui corrige |
|---|---|
| CSV hors format (séparateur, unités, dates, doublons) | DEV |
| Série incomplète ou incohérente | DEV la signale dans E3, DATA décide de son exploitabilité |
| Valeur de référentiel fausse ou mal sourcée | DATA |
| Fait incohérent avec le référentiel | DATA |
| Affichage d'un fait non conforme au tableau du §7.1 | DEV |
