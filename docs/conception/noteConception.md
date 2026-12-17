# Note de conception — moteur phénologique, lecture multi-échelle et scoring

> SAÉ 3.01 « Climat & Cultures » · FLORA2050 · Groupe FA2 · J2
> Deux niveaux (`architecture.md` §0). **MVP** : le blé dans le 77 ; Open-Meteo (7 modèles, HighResMIP) et DRIAS (1 modèle, RCP 4.5 et RCP 8.5), jamais mélangés ; 30 et 10 ans précalculés. **Projet complet** : la France et les 10 cultures du référentiel ; 5 ans, période libre, saison simulée jour par jour ; toutes les sources et tous leurs modèles (Open-Meteo, DRIAS, NEX-GDDP). Au MVP, seulement les sources dont ses fonctionnalités ont besoin. Les tableaux marquent ce qui relève du projet complet.
> Ce document explique **comment** les résultats sont calculés et **pourquoi**. Les formats échangés entre pôles sont dans `contratInterface.md`. Le découpage technique est dans `architecture.md`.

---

## 1. Principes

| # | Règle | Pourquoi |
|---|---|---|
| R1 | On agrège les **résultats**, jamais les **entrées** | Une « année moyenne » de températures lisse les gels et les canicules : aucun seuil ne se déclencherait plus. |
| R2 | Le résultat affiché par défaut porte sur **30 ans** | C'est la durée qui sépare le signal climatique du hasard météo (§2). |
| R3 | On donne une **fenêtre** de semis, jamais une date seule | Le maximum d'une courbe estimée est bruité. |
| R4 | On montre toujours la **fourchette entre modèles** | Les modèles divergent fortement sur les extrêmes (8 à 38 jours de gel selon le modèle pour Melun 2049, J1). |
| R5 (principe de conception) | Chaque période est comparée à une **référence de même durée** | On montre une évolution, pas une valeur absolue. |
| R6 | On calcule au **point de grille** et on restitue à la **commune** | Plusieurs communes partagent un point. |
| R7 | Aucun paramètre en dur | Tout est dans `param_calcul`, le référentiel ou `profil_score`. |
| R8 (principe de conception) | On ne mélange jamais deux **sources** ni deux **scénarios** dans une même fourchette, et chaque résultat affiche sa source et son scénario | Un scénario est une hypothèse d'émissions différente ; deux sources n'ont ni les mêmes modèles ni la même correction (§8). |

## 2. Lecture multi-échelle : 30 ans d'abord, puis zoom

### 2.1 Pourquoi 30 ans

Le climat d'une période mélange deux choses :
- **le signal** : le réchauffement, lent et régulier ;
- **la variabilité naturelle** : le hasard du temps qu'il fait, qui peut aligner plusieurs hivers doux ou plusieurs étés pourris sans lien avec le réchauffement.

Plus la période est courte, plus le hasard pèse. Pour la température annuelle, il domine les projections jusqu'à environ 15 ans, et plus longtemps encore pour la pluie, qui est plus chaotique. C'est pourquoi les études d'adaptation travaillent sur 30 ans, et c'est le niveau que l'application affiche en premier.

### 2.2 Les niveaux

| Niveau | Ce que c'est | Calcul | Badge affiché |
|---|---|---|---|
| **30 ans** (par défaut) | Statistique sur 30 campagnes × n modèles | Précalculé | **Robuste**. C'est le résultat de référence. |
| 10 ans | Statistique sur 10 campagnes × n modèles | Précalculé | **Indicatif**. Le hasard pèse. |
| 5 ans (projet complet) | Statistique sur 5 campagnes × n modèles | À précalculer (décision C12) | **Fragile**. À lire comme une tendance, pas comme un résultat. |
| Période libre `[a ; b]` (projet complet) | Même statistique, sur des années choisies par l'utilisateur | À la demande, par le service de calcul | Badge selon la durée (règle ci-dessous) |
| 1 an (projet complet) | **Une saison simulée** par modèle, pas une statistique | À la demande (trace d'un cycle) | **Illustration**. Une année simulée n'est pas une prévision de cette année-là. |
| Mois, semaine, jour (projet complet) | **Zoom dans une saison simulée** : stade en cours, jours critiques, températures | À la demande (trace d'un cycle) | **Illustration** |

**Règle du badge**, la même pour les périodes standard et libres :
- 30 ans ou plus : Robuste ;
- 10 à 29 ans : Indicatif ;
- 2 à 9 ans : Fragile ;
- 1 an ou moins : Illustration.

On affiche aussi toujours le nombre de **saisons simulées** (années × modèles). Par exemple, « 210 saisons simulées » pour 30 ans × 7 modèles.

Au-dessus d'un an, on agrège des cycles. Sous l'année, on n'agrège plus rien : on **regarde à l'intérieur** d'une saison simulée. C'est pourquoi le mois, la semaine et le jour sont des zooms, pas des niveaux statistiques.

### 2.3 Ne pas perdre l'utilisateur : une réponse, puis des couches

Sources, scénarios, modèles, périodes, stades, règles : tout montrer d'un coup ferait fuir un non-expert. On présente donc **une seule réponse**, et le reste en couches que l'utilisateur ouvre s'il le souhaite.

| Couche | Public | Ce qu'on montre | Ce qu'on cache |
|---|---|---|---|
| **1. La réponse** (page résultat, par défaut) | Tout le monde | Le verdict sur 30 ans, la fenêtre de semis, **une phrase** qui dit pourquoi (le stade et le stress qui pèsent le plus) et **deux badges** : le **verdict** (Viable / À risque / Pas viable) et la **fiabilité** (Robuste / Indicatif / Fragile / Illustration) | Les sources, scénarios et modèles, résumés dans l'infobulle du badge de fiabilité |
| **2. Comprendre** (déplier) | Producteur, élu curieux | Le déroulé phase par phase, l'évolution par rapport à 1991-2020, le zoom sur 10 ans, 5 ans ou une période libre | La comparaison détaillée des simulations |
| **3. Explorer** (page dédiée) | Scientifique, étudiant | Les modèles, les scénarios et les sources côte à côte, la saison simulée jour par jour | Rien |

**Réglages par défaut**, toujours visibles en une ligne discrète (« Source : … · Scénario : … · 7 modèles · 1991-2020 → 2021-2050 ») et modifiables dans la couche 3 :
- **une source de référence** : Open-Meteo par défaut au MVP, avec ses 7 modèles. DRIAS, corrigé sur les observations françaises, est proposé à côté dès le MVP, pour ses deux scénarios ; il n'a qu'un modèle, donc pas de fourchette entre modèles ;
- **un scénario de référence** : à aligner sur la Trajectoire de réchauffement de référence pour l'adaptation (TRACC), qui sert de référence officielle d'adaptation en France. C'est aussi celle de Climadiag.

**Deux badges, deux questions différentes** (décision du 03/12/2026) :
- le **badge de verdict** répond à « ma culture tiendra-t-elle ? » : `Viable`, `À risque` ou `Pas viable` (`VIABLE`, `A_RISQUE`, `NON_VIABLE`). C'est le gros badge, celui qu'on voit en premier ;
- le **badge de fiabilité** répond à « puis-je me fier à ce verdict ? » : `Robuste`, `Indicatif`, `Fragile` ou `Illustration`, selon la durée de la période (règle du §2.2). Il reste visible à côté du verdict.

**Pourquoi ce verdict ?** Si l'utilisateur veut comprendre, il déplie (couche 2) et voit les **indicateurs** (les règles par stade et leur niveau), les **périodes**, les **scores** et le **stade bloquant**. Il peut aussi **agir sur le résultat** avec ce que le modèle sait faire varier : la **date de semis** (la fenêtre de semis), la **culture** et sa précocité, la **période**, la **source** et le **scénario**. Il ne peut pas changer le climat.

Au survol du badge de fiabilité, une phrase indique les accords, par exemple : « 6 modèles sur 7 donnent ce verdict ; DRIAS donne le même ; sur 30 ans ». Les accords entre modèles et entre sources **informent** : ils ne changent pas le niveau du badge, qui ne dépend que de la durée. L'utilisateur voit ainsi que le résultat a été vérifié de plusieurs façons, **sans voir 15 vues**.

**On ne montre jamais 15 indicateurs.** La couche 1 cite uniquement le stade et la règle qui bloquent le plus. Les autres règles ne sont visibles qu'en dépliant le stade concerné, dans la couche 2.

### 2.4 Texte d'explication pour l'utilisateur

Ce texte va dans la page explicative et dans l'infobulle du badge :

> « Nous affichons d'abord le résultat sur 30 ans, parce qu'en climat une seule année ou une seule décennie peut être un coup de chance ou de malchance. Sur 30 ans et plusieurs modèles, ce hasard se compense et il reste la tendance due au changement climatique. Vous pouvez zoomer sur 10 ans, 5 ans, une période de votre choix, ou même suivre une saison simulée jour par jour pour comprendre le déroulé. Mais plus la période est courte, plus le résultat dépend du hasard. Une saison simulée montre ce qui *pourrait* arriver, pas ce qui *va* arriver. »

## 3. Vocabulaire

| Terme | Définition |
|---|---|
| **Stade** | Phase du cycle (levée, tallage, floraison, remplissage…), bornée par des codes BBCH |
| **Degrés-jours** | Chaleur accumulée : chaque jour ajoute des degrés-jours selon la méthode de la culture (`SIMPLE` : `max(0, t_moy − t_base)` ; `PLAFOND` et `MIN_MAX` : voir §4). **Le jour du semis n'en ajoute pas** : le premier jour compté est le lendemain. On passe au stade suivant quand le stade a accumulé ses `dj_passage`. |
| **Règle** | Condition climatique d'un stade, en deux niveaux : un test sur chaque jour, puis une limite sur l'ensemble du stade. Chaque règle appartient à une **famille** : `FROID`, `CHALEUR`, `EAU` ou `CYCLE`. |
| **Cycle** | Une simulation : un semis, dans une saison simulée, déroulé jusqu'à la récolte ou jusqu'à la mort de la culture |
| **Campagne** | Année du semis (décision du 17/12/2026 : un cycle appartient à une période par sa date de semis, quelle que soit la saison). |
| **Période** | Ensemble de campagnes consécutives : 30, 10 ou 5 ans, ou libre |
| **Simulation** | Une source × un modèle × un scénario (une ligne de `dim_modele`) |

## 4. Déroulé d'un cycle

1. On part d'une date de semis.
2. Chaque jour, on ajoute les degrés-jours du jour au stade en cours, et on met à jour les règles de ce stade.
3. Quand le stade a accumulé ses `dj_passage`, on le clôture et on évalue toutes ses règles.
4. Si une règle **éliminatoire** atteint le niveau létal, la culture meurt : le cycle s'arrête à ce stade.
5. Sinon, on continue jusqu'au dernier stade (la récolte).
6. Si la culture n'a pas fini son cycle après `duree_max_cycle` jours, le cycle est « non bouclé » : il n'a pas fait assez chaud.

Plus il fait chaud, plus les stades arrivent tôt. Les règles sont donc testées **sur la période réelle du stade dans chaque saison simulée**.

**Les conditions suivent les phases, jamais le calendrier (décision du 17/12/2026).** Une règle est attachée à un stade de la plante, pas à des dates : la vernalisation se compte de la levée à l'épi 1 cm, pas « de décembre à février ». Quand une source donne une période fixe (par exemple l'échaudage « du 1er avril au 30 juin »), on retient la version attachée au stade. Ainsi le moteur reste juste même si les saisons se décalent fortement, à n'importe quel horizon.

**Les besoins de la plante sont des conditions de phase.** Chaque phase vérifie ce dont la culture a besoin à ce moment-là : du froid, de la chaleur, de l'eau. Pour les cultures d'hiver (blé, orge, colza), la phase d'hiver vérifie la **vernalisation** : on compte les jours entre 3 et 10 °C (comparateur `ENTRE`) et on compare au besoin (45 à 60 jours pour le blé) : en dessous de 45, la phase échoue ; de 45 à 60, elle est à risque ; à 60 ou plus, elle passe. Sans cette condition, un blé semé au printemps serait jugé viable alors qu'il ne fait pas d'épi. Elle n'est pas encore dans le référentiel de l'application (à ajouter au J3).

**Une règle, deux niveaux.** Exemple, l'échaudage pendant le remplissage :
- *le jour* : un jour est critique si `t_max > 25 °C` ;
- *le stade* : on compte les jours critiques du stade et on compare à la limite `seuil_stade = 4`.

**Journée exactement au seuil (décision du 11/12/2026, contrat v2.2 §6).** Le gel est **inclusif** : un jour gèle si `t_min ≤ seuil_jour` (comparateur `<=`). À −2,0 °C pour un seuil de −2 °C, le jour compte. On retient la lecture la plus prudente, et les sources donnent le seuil comme la température à partir de laquelle le dégât apparaît. Pour la chaleur, le comparateur est celui de chaque source (`>` en général). Tests : `jimmy_data/tests/test_seuil_jour.py`.

Les agrégats possibles sont `nb_jours`, `max_consecutifs` (plus longue suite de jours critiques) et `cumul` (somme sur le stade). Le comparateur `ENTRE` compte les jours dans une plage, par exemple les jours vernalisants.

**Méthode des degrés-jours** : on utilise **celle de la source** des `dj_passage`. On ne mélange pas des degrés-jours STICS avec une formule WOFOST. Trois méthodes, car les sources du référentiel n'utilisent pas la même :
- `SIMPLE` : `max(0, t_moy − t_base)` ;
- `PLAFOND` : `max(0, min(t_moy, t_plafond) − t_base)`, la température **moyenne** plafonnée (blé : base 0, plafond 25 ; calendrier des Chambres d'agriculture) ;
- `MIN_MAX` : `max(0, (t_min + min(t_max, t_plafond)) / 2 − t_base)` (maïs : base 6, plafond 30 ; ARVALIS, Lorgeou).

**Décision (03/12/2026)** : `methode_dj` est une **colonne de `dim_culture`**, pas un paramètre global, car le blé et le maïs n'ont pas la même méthode. Valeurs du référentiel candidat : blé `PLAFOND` (base 0, plafond 25 °C), maïs `MIN_MAX` (base 6, plafond 30 °C), tournesol `SIMPLE`. Elles viennent des sources citées par chaque culture et restent à relire par DATA.

## 5. Niveaux, score et profils

### 5.1 Niveau d'une règle

On compare l'agrégat `A` du stade à sa limite `S`. L'écart `e` est positif quand on est du mauvais côté :
- maximum toléré : `e = (A − S) / S` ;
- minimum requis : `e = (S − A) / S`.

| Niveau | Condition (marges par défaut) |
|---|---|
| `OK` | `e < −10 %` |
| `RISQUE` | de −10 % à +25 % |
| `CRITIQUE` | de +25 % à +50 %, ou au-delà pour une règle non éliminatoire |
| `LETAL` | au-delà de +50 %, **règle éliminatoire seulement**. La culture meurt. |

Avec 4 jours d'échaudage tolérés :

| Jours observés | 3 | 4 | 6 | 7 |
|---|---|---|---|---|
| Niveau | OK | RISQUE | CRITIQUE | LETAL |

**Marges absolues** (`type_marge = ABSOLUE`). Même règle, **sans la division par `S`** : `e = A − S` (« maximum toléré ») ou `e = S − A` (« minimum requis »), dans l'unité de l'agrégat (jours, °C, mm). `OK` si `e < −m_risque`, `RISQUE` si `e ≤ m_critique`, `CRITIQUE` si `e ≤ m_letal` ou si la règle n'est pas éliminatoire, `LETAL` au-delà. Avec `m = marge relative × S`, on retrouve **exactement** les niveaux relatifs : pour `S = 4`, des marges `0,4 / 1 / 2` donnent les mêmes niveaux que `10 % / 25 % / 50 %` (3 jours OK, 4 et 5 RISQUE, 6 CRITIQUE, 7 LETAL).

**Pas de `S = 0`.** Avec `S = 0` et `A = 0`, `e = 0` n'est pas inférieur à `−m_risque` : la règle donnerait `RISQUE` alors qu'aucun jour de stress n'a eu lieu. Pour « aucun jour toléré », on écrit `seuil_stade = 0,5` avec des marges absolues (`0 / 1 / 2` : 0 jour OK, 1 jour RISQUE, 2 jours CRITIQUE ; ou `0 / 0 / 0` pour une règle éliminatoire : 1 jour tue la culture).

### 5.2 Score d'un cycle

```
score_cycle = 100 × Π sur les règles r  ( 1 − min(1, poids[culture, famille(r)] × pénalité[niveau(r)]) )
```

| Niveau | Pénalité de base (`param_calcul`) |
|---|---|
| OK | 0 |
| RISQUE | 0,30 |
| CRITIQUE | 0,70 |
| LETAL | le cycle vaut 0 |

Le **poids** vient de `profil_score`. Il vaut 1 si la culture n'a pas encore de profil calibré. Lecture :
- avec des poids de 1, un seul RISQUE donne 70 et un seul CRITIQUE donne 30 ;
- deux RISQUE donnent 49 : des stress modérés qui s'additionnent pèsent, sans jamais descendre sous 0 ;
- un poids `EAU` de 1,5 fait passer un RISQUE hydrique de 70 à 55 ;
- la pénalité est plafonnée à 1 (facteur 0, score 0) : avec le poids, un CRITIQUE (0,70) y arrive dès un poids supérieur à 1,43, et un RISQUE (0,30) dès 3,34. Un poids élevé rend donc une règle aussi destructrice qu'un LETAL **sans que le cycle soit compté comme mort**. À garder en tête en calibrant (le schéma accepte des poids jusqu'à 5).

### 5.3 Date de semis, fenêtre et verdict

Pour un point, une culture, une période et une simulation, on simule un cycle par campagne et par date de semis. **On teste les dates de semis sur toute l'année**, tous les `pas_semis` jours (décision du 17/12/2026). Pour chaque date, on déroule les phases une à une ; une date est bonne si toutes ses phases passent au vert. Le moteur trouve donc lui-même quand semer, même si les saisons se décalent.

`semis_min` et `semis_max` restent dans `dim_culture`, mais ils ne limitent plus le calcul : ils décrivent la **pratique d'aujourd'hui** (sources ARVALIS, Terres Inovia…). La page les affiche à côté de la fenêtre calculée (« aujourd'hui : du 1er octobre au 30 novembre ; sur 2041-2050 : du 25 octobre au 20 décembre ») et en tire le **décalage** en jours. Sur le passé récent (1991-2020), une fenêtre calculée loin de la pratique d'aujourd'hui signale une erreur dans nos seuils.

Conséquences sur le calcul (à faire au J3) : une période `a..b` prend tous les semis du 1er janvier `a` au 31 décembre `b`, et la série doit aller assez loin pour que ces cycles finissent ; la complétude se mesure du premier semis à la dernière récolte possible, sans date fixe ; les dates moyennes (semis, récolte) se calculent en faisant le tour de l'année, pour une fenêtre qui chevauche le 31 décembre. Le contrat (§3, « plage livrée », qui commence au 1er juillet de l'année `a-1`) sera adapté dans la même version. Le calcul passe d'environ 9 à 52 dates par an.
- `score(date)` est la moyenne des scores des cycles évaluables ;
- `proba_reussite(date)` est la part des cycles qui ne sont pas morts.

On en tire :
- la **fenêtre de semis** : le plus grand bloc de dates **contiguës** dont le score est au moins égal au meilleur score moins 10 points ;
- le **verdict d'une simulation**, lu sur le meilleur score :

| Meilleur score | Verdict |
|---|---|
| ≥ 80 | `VIABLE` |
| ≥ 50 et < 80 | `A_RISQUE` |
| < 50 | `NON_VIABLE` (« non viable, même au meilleur moment ») |
| moins de 70 % de cycles évaluables | `NON_EVALUABLE` |
| complétude de la simulation **sur l'horizon** sous `horizon_vote_min` (93 %) | `NON_EVALUABLE` : elle ne vote pas pour cet horizon (décision D2, par exemple `EC_Earth3P_HR` sur 2041-2050, complétude 90,5 %) |

- le **verdict affiché** : la médiane des simulations retenues **d'une même source**. À égalité, on retient le moins favorable. On affiche aussi l'accord et la fourchette. C'est implémenté et testé dans `v_verdict_commune`.

### 5.4 Calibration : profils de score par culture

Les marges, les pénalités, les poids et les seuils de verdict sont **calibrés sur le passé**, culture par culture, sur **toute la France métropolitaine**.

1. **Climat réellement observé.** Un modèle climatique ne reproduit pas les vraies années : son « 2016 » n'est pas le vrai 2016. On fait donc tourner le moteur sur des **observations**, campagne par campagne, pour chaque département. La réanalyse SAFRAN de Météo-France couvre la France à 8 km, et c'est elle qui sert à corriger DRIAS (§8) : on calibre et on projette donc sur la même base. Licence Ouverte 2.0 (Météo-France), accès obtenu (§10).
2. **Rendements réellement observés.** On prend les rendements départementaux de Schauberger et al. (jusqu'en 2018) et de la Statistique agricole annuelle d'Agreste (ensuite), pour tous les départements où la culture occupe une surface significative. On retire leur tendance de long terme (progrès génétique, pratiques) pour garder **l'anomalie de chaque année**.
3. **Comparaison.** Pour chaque culture, on compare le score du moteur de chaque campagne et de chaque département à l'anomalie de rendement. Un bon réglage donne un score bas les années de mauvais rendement.
4. **Réglage.** On cherche, culture par culture, ce qui sépare le mieux les campagnes de perte (rendement au moins 10 % sous la tendance du département) des autres, mesuré par l'AUC avec des intervalles par rééchantillonnage des années. On cale en laissant de côté une année, puis un bloc de départements. Si l'AUC ne se distingue pas du hasard (cas du blé, `plan-calage-seuils-par-stade.md` §15), le score reste **indicatif**.
5. **Résultat.** Un **profil par culture**, enregistré dans `profil_score` avec la période et la zone de calibration. Par exemple, une culture qui perd du rendement surtout les années sèches prendra un poids `EAU` élevé.
6. **Contrôle.** Sur la référence 1991-2020, une culture bien implantée dans une région, comme le blé tendre dans le Bassin parisien, doit sortir `VIABLE`.

> Limite à assumer : une partie des mauvaises années vient de causes que le moteur ne voit pas (maladies, excès d'eau, pratiques). La calibration vise donc l'**ordre** des années, pas les quintaux.

### 5.5 Validation des dates de stades

Deuxième contrôle, indépendant du score : **les stades tombent-ils au bon moment de l'année ?** Climadiag Agriculture simule des dates de stades pour le blé et le maïs à partir d'une commune et d'une date de semis. On place notre moteur dans les mêmes conditions et on compare. Si Climadiag met la floraison du blé fin mai et nous mi-avril, nos `dj_passage` ou notre `t_base` sont faux. On corrige le référentiel **avant** la calibration du score. Climadiag sert de témoin, jamais de source.

## 6. Données manquantes

- La complétude se calcule **règle par règle**. Une règle est évaluable si au moins 93 % des jours de son stade ont toutes ses variables ; « avec réserve » de 86 à 92 % ; non évaluable en dessous. Un **stade** est évaluable si **toutes** ses règles le sont (c'est sa règle la moins complète qui décide).
- Un **cycle** est non évaluable si l'un de ses stades l'est **avant** que la culture ne soit morte.
- La complétude d'une règle se compte sur les jours où **toutes** ses variables sont présentes.
- Si `t_min > t_max`, le jour est **incohérent** : `t_min`, `t_max` et `t_moy` de ce jour sont traitées comme **manquantes**, et l'anomalie est comptée. Elles n'apportent aucun degré-jour et baissent la complétude des règles qui les utilisent (tests T10).
- Si `t_min` et `t_max` sont cohérentes mais que `t_moy` est absente ou sort de `[t_min ; t_max]`, le moteur prend `(t_min + t_max) / 2` pour ce jour et compte l'anomalie (T07).
- Un jour **sans la température nécessaire** (absent, ou devenu manquant ci-dessus) n'apporte **aucun degré-jour** : on n'extrapole pas (T11). `SIMPLE` et `PLAFOND` ont besoin de `t_moy`, `MIN_MAX` de `t_min` et `t_max`.

## 7. Paramètres (`param_calcul`)

| Clé | Défaut | Section |
|---|---|---|
| `marge_rel_risque`, `marge_rel_critique`, `marge_rel_letal` | 0,10 · 0,25 · 0,50 | §5.1 |
| `penalite_risque`, `penalite_critique` | 0,30 · 0,70 | §5.2 |
| `pas_semis` | 7 jours | §5.3 |
| `tolerance_fenetre` | 10 points | §5.3 |
| `verdict_viable_min`, `verdict_risque_min` | 80 · 50 | §5.3 |
| `evaluable_min_pct` | 70 | §5.3 |
| `stade_calculable_min`, `stade_reserve_min` | 93 · 86 | §6 |
| `horizon_vote_min` | 93 | §5.3 |
| `methode_dj` | **par culture** (colonne de `dim_culture`) : `SIMPLE`, `PLAFOND` ou `MIN_MAX`, celle de la source des `dj_passage` | §4 |

Ces valeurs sont des **points de départ** : la calibration (§5.4) les remplace.

## 8. Sources de données climatiques

### 8.1 Comparatif

| | Open-Meteo (actuel) | DRIAS-2020 | NEX-GDDP-CMIP6 |
|---|---|---|---|
| Producteur | Open-Meteo, à partir de CMIP6 HighResMIP | Météo-France, à partir d'Euro-Cordex (CMIP5) | NASA, à partir de CMIP6 ScenarioMIP |
| Modèles | 7 | 12 couples modèle global / modèle régional | 35 annoncés (Tech Note v2) ; 30 importés |
| Scénarios | 1, proche du RCP 8.5 | RCP 2.6, 4.5 et 8.5 | 4 SSP annoncés (Tech Note v2) ; SSP2-4.5 et SSP5-8.5 importés |
| Période | 1950-2050 | 1950-2100 | 1950-2100 |
| Grille | ≈ 10 km (réduction statistique sur ERA5-Land) | 8 km, grille SAFRAN | ≈ 25 km |
| Correction de biais | Linéaire, mensuelle | ADAMONT, à partir des **observations SAFRAN** | BCSD |
| Unités | °C, mm | K, kg·m⁻²·s⁻¹ | K, kg·m⁻²·s⁻¹ |
| Accès | API HTTP, quota d'appels | Compte, commande sur le portail, CSV ou NetCDF | Fichiers NetCDF publics (AWS S3 sans compte, ou THREDDS avec découpage géographique) |
| Quota | Oui | Pas de quota d'appels documenté, à vérifier | Aucun : téléchargement de fichiers |

### 8.2 « Le même modèle des deux côtés » : impossible, et comment on s'en protège

Les trois sources **ne contiennent pas les mêmes données**, même quand les noms se ressemblent :
- Open-Meteo sert `MPI_ESM1_2_XR` et `MRI_AGCM3_2_S` (expérience HighResMIP) ;
- NEX-GDDP sert `MPI-ESM1-2-HR` et `MRI-ESM2-0` (expérience ScenarioMIP) ;
- DRIAS-2020 sert des couples Euro-Cordex de la génération CMIP5.

Ce ne sont ni les mêmes versions de modèles, ni les mêmes simulations, ni la même correction, ni la même grille. Un même point et une même année donneront des valeurs différentes, et c'est normal.

D'où les règles suivantes :
1. **Une simulation = source × modèle × scénario**, une ligne de `dim_modele`. On ne confond jamais deux sources.
2. **Une fourchette ne mélange jamais deux sources ni deux scénarios** (R8). Chaque couple source × scénario a sa propre fourchette et son propre verdict médian. Un scénario n'est pas un « cas meilleur » à moyenner avec un « cas pire » : c'est une autre hypothèse sur les émissions futures. On compare les scénarios **côte à côte et nommés**, jamais mélangés.
   - Si une donnée n'existe que dans une source (par exemple le vent de NEX-GDDP pour le gel radiatif), on ne l'utilise que pour les résultats de **cette** source, et on l'écrit.
3. **Comparer les sources devient un test de robustesse.** Si Open-Meteo et DRIAS donnent le même verdict avec des modèles et des corrections différents, le résultat est solide. S'ils divergent, on l'affiche.
4. **Le format de sortie, lui, est identique** : chaque source passe par un **adaptateur** qui produit des séries au format E1 du contrat (°C, mm/jour, une ligne par jour). Le moteur ne sait pas d'où viennent les données.
5. **Les points de grille dépendent de la source.** Une commune est rattachée au point le plus proche **dans chaque source**.

### 8.3 Pourquoi viser les sources téléchargeables

- **Plus de quota** : on télécharge une fois, on calcule en local.
- **Plus de modèles et plusieurs scénarios.**
- **Au-delà de 2050**, jusqu'en 2100.
- **La France entière devient réaliste.** Avec l'API Open-Meteo, chaque point × modèle coûte environ 1 600 appels pondérés (série 1990-2050). Pour plusieurs milliers de points en France, on arrive à des millions d'appels.
- **Une meilleure correction pour la France** avec DRIAS, calée sur les observations SAFRAN, celles-là mêmes qui servent à la calibration (§5.4).

**Volume à prévoir pour la France métropolitaine** (ordre de grandeur, 4 variables journalières en nombres flottants sur 4 octets, sans compression) :

| Source | Calcul | Volume brut |
|---|---|---|
| NEX-GDDP-CMIP6 | ≈ 2 600 mailles de 0,25° × ≈ 86 600 jours (historique 1950-2014 + 2 scénarios 2015-2100) × 16 octets ≈ 3,6 Go par modèle, × 35 modèles | ≈ 125 Go |
| DRIAS-2020 | 8 981 points × ≈ 54 800 jours (1951-2100) × 16 octets ≈ 7,9 Go par simulation, × une trentaine de simulations (une partie de l'historique est partagée) | ≈ 200 Go |

Soit environ 300 Go bruts, et nettement moins une fois compressés en Parquet : c'est compatible avec un stockage de 500 Go. Ces chiffres sont à confirmer par un premier téléchargement (T28, T29).

> On télécharge les **sorties** des modèles climatiques, pas les modèles eux-mêmes. Faire tourner un modèle CMIP6 demande un supercalculateur et des mois de calcul. Ce sont ses sorties journalières qui sont publiées, et c'est tout ce dont le moteur a besoin.

C'est le rôle du **service Jimmy-Data** (`architecture.md` §3.4) : notre propre API, qui sert les séries de toutes les sources au même format et lance le moteur à la demande.

## 9. Autres limites et pistes

### 9.1 Gel radiatif et échelle

Le `t_min` d'une maille n'est pas la température au niveau de la plante. Par nuit claire et sans vent, l'air au ras du sol devient nettement plus froid qu'à 2 m.

Ce qui nous protège en grande partie : **les seuils agronomiques sont exprimés « sous abri »**, c'est-à-dire à 2 m, la même hauteur que le `t_min` des modèles. Par exemple, une journée à −4 °C à −5 °C peut endommager les épis d'une céréale qui a dépassé le stade épi 1 cm (ARVALIS). **Point à vérifier source par source** : la page ARVALIS ne précise pas « sous abri ».

**Règle de sourcing** : un seuil de gel n'entre dans le référentiel que s'il est exprimé sous abri, ce qui doit être noté dans `source_ref`.

Restent l'écart entre une maille et une parcelle (bas-fonds, combes), et les nuits radiatives elles-mêmes. Piste : NEX-GDDP fournit aussi le vent et le rayonnement infrarouge descendant au pas journalier, de quoi construire un indicateur de « nuit propice au gel radiatif ».

### 9.2 Sol, variétés, irrigation

| Élément | Donnée | Usage | Priorité |
|---|---|---|---|
| **Sol** | Carte de la réserve utile en eau issue de la Base de données géographique des sols de France (INRAE, 1/1 000 000, classe dominante par unité de sol) | **Bilan hydrique par stade** : réserve du sol + pluie − évapotranspiration (formule de Hargreaves : température min/max et latitude). Le stress `EAU` devient un vrai déficit hydrique au lieu d'un simple cumul de pluie. Chaque point de grille reçoit la réserve utile des sols agricoles de sa maille. | **Haute** |
| **Variétés** | Groupes de précocité (Arvalis, Terres Inovia) | Un jeu de `dj_passage` par précocité, donc une variété précoce et une tardive à comparer | Moyenne |
| **Irrigation** | Pas de donnée parcellaire simple | Un mode « irrigué » qui désactive les règles `EAU`, présenté comme **option d'adaptation** (F8) et non comme un état réel | Basse |

## 10. Points à vérifier

- [x] Fin réelle de la plage Open-Meteo : **2050-12-31 pour 6 modèles sur 7**, *constaté par nos requêtes le 28/11 (T14)* ; **la documentation d'Open-Meteo indique `until 2050-01-01`** : à revérifier avant chaque précalcul ; `EC_Earth3P_HR` s'arrête au **2050-01-01**. Conséquence : on garde l'horizon 2041-2050 ; pour EC_Earth3P_HR il est `AVEC_RESERVE` (90,5 %) et 2046-2050 est `NON_EVALUABLE` (vérifié par `verifier_couverture`, Jimmy-Data `plans-action.md` 1.4 et 1.11).
- [x] Les 7 modèles Open-Meteo répondent tous au format attendu : 7 modèles × 6 399 points = 44 793 séries, 0 erreur. Deux réserves à trancher par DATA : `FGOALS_f3_H` (0,19 % de jours incohérents, `t_min > t_max`) et `EC_Earth3P_HR` (fin 2050-01-01), voir `transmission-data.md` de Jimmy-Data.
- [~] DRIAS-2020 : format **NetCDF et non CSV** (grille 12 × 17 sur le 77, `K` et `kg.m-2.s-1`, conforme à l'adaptateur) ; limite : **une seule requête de données quotidiennes par commande**, livraison en zip ; ALADIN63 RCP4.5 et RCP8.5 importés pour la France. **Conditions d'utilisation : non relevées**, à lire sur le portail avant publication.
- [~] NEX-GDDP-CMIP6 : volume mesuré pour la France, 5 modèles × 2 scénarios = 37 Go (22 Go de séries + 15 Go de brut effaçable), environ 1 h par simulation ; 30 modèles et 59 simulations importés depuis. **Licence** : les fichiers annoncent CC-BY-SA 4.0 (trois sur quatre) ou CC-BY 4.0 ; le registre AWS indique **CC0** (depuis septembre 2022, d'après l'audit du 03/12, à relire sur le registre). Dans le doute, on cite NASA NEX-GDDP-CMIP6 et les modèles CMIP6 utilisés, ce qui satisfait aussi CC-BY.
- [x] Accès aux observations et aux rendements : SAFRAN « SIM quotidienne » (Météo-France, Licence Ouverte 2.0), 9 892 points, 1990-2025 ; Agreste SAA départemental, blé, maïs, colza et tournesol, **2010-2025** (aucun fichier départemental plus ancien trouvé ; avant 2019, le calage utilise Schauberger et al. 2022 et comble ses trous avec Agreste). Contours : IGN Admin Express, **Licence Ouverte 2.0**. Sources à citer sur l'application (page « Sources et licences », mentions exactes : « Source : Météo-France », « IGN – Admin Express », Open-Meteo et CMIP6).
- [ ] Stades, `dj_passage` et règles par stade sourcés pour le blé tendre d'hiver et le maïs grain, avec des seuils de gel sous abri. **Ouvert** : un référentiel candidat existe (`sql/04_referentiel_candidat.sql`, fichiers plante STICS 10.5.0) mais toutes ses lignes sont `est_test = true`, `seuil_stade` est « calculé, non sourcé », et `methode_dj` est renseignée **par culture** (blé `PLAFOND`, maïs `MIN_MAX`, tournesol `SIMPLE`, voir §4), à confirmer par DATA. Reste à sourcer : `seuil_stade`, la relecture par une personne, et les stades du blé.
- [x] Carte de réserve utile : carte à 90 m en mm (Román Dobarco et al., doi 10.15454/9IRARJ, Licence Ouverte 2.0), préférée à la carte par classes BDGSF ; passage à la commune puis au point par `reserve_utile_commune.csv` et `reserve_utile_point_<SOURCE>.csv`. Limites : 360 communes sans valeur (toute la Corse) ; moyenne sur tous les sols, pas seulement agricoles.
