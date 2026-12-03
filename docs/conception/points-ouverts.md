# Points ouverts avant le gel du J2

> SAÉ 3.01 · FLORA2050 · groupe FA2 · J2 · 03/12/2026
> Tout ce qui reste à trancher, à vérifier ou à écrire, **rassemblé en un seul endroit**, avec pour chaque point : de quoi il s'agit, pourquoi ça compte, ma réponse ou ma proposition, et qui décide.
> La colonne **Décision** est à remplir par l'équipe. Une fois remplie, la décision est reportée dans `contratInterface.md`, `noteConception.md` ou le SQL, et la ligne passe à ✅.

**Légende** : ✅ répondu ou fait · 🟢 proposition prête, il suffit de la valider · 🟠 décision à prendre, avec une recommandation · 🔴 bloque la suite.

## Décisions prises le 03/12/2026

| # | Décision | Suite donnée |
|---|---|---|
| **C1** | Contrat modifié **validé** | Reste à le figer au tag J2 (T26) |
| **C4** | Le moteur vit dans `sae301-flora-data` | Jeu de tests T20 déplacé dans `flora_data/tests/jeu_test_moteur/` (commit local `d4b443d`) |
| **D2** | EC_Earth3P_HR (et toute simulation incomplète) exclue **de l'horizon concerné** | Règle écrite : complétude de la simulation sur l'horizon sous `horizon_vote_min` (93 %) ⇒ `NON_EVALUABLE`, elle ne vote pas. Paramètre ajouté, note §5.3 et §7 mises à jour, 4 tests |
| **D5** | Open-Meteo seul au MVP ; NEX et DRIAS en exploration | Aucune simulation NEX/DRIAS à `retenu = true` pour l'instant |
| **R5** | Refaire le calage sur le **blé**, avec des données sourcées uniquement | Fait en local : `explorer_calage_ble.py`. **Premiers résultats décevants** (voir R5) : le météo explique peu les pertes de blé |
| **A4** | Critique indépendante demandée avant validation | Formule corrigée (celle de l'auteur du référentiel), voir A4 |
| **C2** | **Deux badges** : verdict (Viable / À risque / Pas viable) et fiabilité (Robuste / Indicatif / Fragile / Illustration) | Note §2.3 réécrite ; la fiabilité ne dépend que de la durée |
| **C5** | Tout ce qui peut aller sur AlwaysData y va (application, faits précalculés) ; le reste (modèles, séries, moteur, API FLORA-Data) reste en local | **Large sur 2 Go** (décidé le 03/12) ; quota réel à relever, 77 d'abord |

**Principe de travail** : tout se développe en local ; on teste, on échoue, on explore ; **on ne pousse que ce qui est finalisé**.

## Ce qui reste à décider

| # | Décision | Recommandation |
|---|---|---|
| **R1** | Relecture humaine du référentiel blé et maïs | Personne ne peut le faire à ta place : ouvrir chaque source, remplir `verifie_par` et `date_verif` |
| **R4** | `methode_dj` par culture (modification du schéma) | Colonne dans `dim_culture`, trois méthodes |
| **R5** | Que faire du résultat du blé | ✅ **Validé le 03/12** : seuils de la littérature, score indicatif |
| **A1, A5, A6** | Conventions du moteur (jour du semis, cycle non bouclé, valeurs manquantes) | Celles du jeu de tests |
| **C3** | Où stocker le résumé climatique (story 3.3) | Table `fact_resume_climat` |
| **D4** | Licences DRIAS et NEX | À lire avant la mise en production |

---|---|---|---|
| **C1** | Valider le contrat modifié (DEV + DATA) | Sans lui, le contrat n'est pas figé au tag J2 et les plans 3 et 4 restent bloqués | Valider tel quel : le diff est petit (voir C1) |
| **A4** | Formule des marges absolues | 8 règles sur 11 du référentiel en dépendent ; le moteur ne peut pas être codé sans | Valider la proposition, déjà codée et testée |
| **R5** | Sur quelle culture calibre-t-on le MVP ? | Le calage a été fait sur le **maïs** ; le MVP du J1 est le **blé** | Refaire le calage sur le blé, ou changer la culture du MVP |
| **C4** | Où vit le moteur ? | Détermine où vont le code, les tests et le précalcul | Dans `sae301-flora-data` |
| **C5** | Hébergement | L'offre gratuite d'AlwaysData ne porte pas FLORA-Data ; bloque le plan 6 | Application + faits précalculés sur AlwaysData, FLORA-Data en local |
| **D2** | EC_Earth3P_HR au-delà de 2045 | Une simulation incomplète ne doit pas voter sur l'horizon 2041-2050 | L'exclure de cet horizon (règle à écrire) |
| **C2** | Un ou deux badges de fiabilité ? | Le contrat et la note décrivent deux badges différents | Un seul badge, composite |
| **A1 / A5** | Jour du semis et cycle non bouclé | Changent les dates de stades et les verdicts | Conventions du jeu de tests (voir A1, A5) |

---

## 1. Contrat, architecture, hébergement

| # | Question | Pourquoi ça compte | Ma réponse ou ma proposition | Qui | Décision |
|---|---|---|---|---|---|
| **C1** ✅ | Le contrat a changé (T01, plan 3.5) : E2 par source, `id_point` à 3 décimales pour NEX et DRIAS, `modele` en VARCHAR(60), `rattachement_commune` à la place de `dim_commune.id_point`. DATA l'a-t-il relu ? | C'est la condition du gel au tag J2. Contrat flou = intégration douloureuse en S48 | 🟢 Changements corrigés dans `contratInterface.md` le 03/12 (commit `5dc8205`). À envoyer à DATA avec la liste ci-dessous : **(1)** rattachement par source, **(2)** points à 3 décimales, **(3)** `modele` à 60 caractères, **(4)** colonnes de `dim_culture` complétées | DEV + DATA | |
| **C2** ✅ | **Deux badges.** Contrat §7.3 : badge de **durée**. Note §2.3 : badge de **confiance** à trois critères. | Story 1.5 : deux définitions du même badge, c'est une erreur d'affichage assurée | ✅ **Décidé le 03/12 : on garde les deux.** Le **verdict** (Viable / À risque / Pas viable) est le gros badge ; la **fiabilité** (Robuste / Indicatif / Fragile / Illustration) reste à côté. Le niveau de fiabilité ne dépend que de la **durée** (règle du §2.2 de la note) ; les accords entre modèles et entre sources s'affichent dans une phrase au survol, sans changer le niveau. Note §2.3 réécrite. Le détail (indicateurs, périodes, scores, stade bloquant) est en couche 2, avec les leviers : date de semis, culture, période, source, scénario | DATA + DEV | Décidé |
| **C3** 🟠 | **Résumé climatique** (story 3.3, MVP : jours de gel, de forte chaleur, cumul de pluie). Aucune table du schéma ne le stocke. Qui le produit, et où est-il rangé ? | Le MVP le demande ; les séries sont dans FLORA-Data (Parquet), pas en base | 🟢 Table `fact_resume_climat (id_point, id_horizon, id_modele, jours_gel, jours_chaleur, precip_cumul)`, remplie par le précalcul (DEV, étape 4.6), lue par l'application. Évite d'appeler FLORA-Data à chaque page | DEV + DATA | |
| **C4** ✅ | **Où vit le moteur** : `sae301-flora-data` ou le dépôt de l'application ? | Le précalcul et `/evaluation` ont besoin des séries ; l'application ne lit que les faits | 🟢 Dans `sae301-flora-data`. **Conséquence** : le jeu de tests T20 est aujourd'hui dans `sae301-climat-cultures` (`tests/jeu_test_moteur/`) ; il faudra le déplacer ou le copier à côté du moteur | Équipe | |
| **C5** ✅ | **Hébergement** : où va quoi ? | L'abonnement AlwaysData a des **quotas** (espace disque, base de données, mémoire) | ✅ **Décidé le 03/12 : tout ce qui peut aller sur AlwaysData y va**, c'est-à-dire l'application présentée (celle des démos) et les faits **précalculés**. **Tout ce qui est DATA reste en local** : la masse des modèles et séries (Parquet, NetCDF), le moteur de calcul, le précalcul, et **notre propre API** (FLORA-Data). Le précalcul tourne en local et **pousse seulement les faits finalisés**. **Attention aux quotas**, ordre de grandeur (hypothèses : 2 cultures, 7 modèles Open-Meteo, 13 périodes, `fact_stade` seulement sur 30 ans, ligne ≈ 100 octets avec index) : le **77** (89 points) ≈ 16 000 + 120 000 + 75 000 lignes, soit quelques dizaines de Mo ; la **France** (6 399 points) ≈ 72 fois plus, soit 1 à 2 Go. **Budget retenu le 03/12 : large sur 2 Go.** À faire : relever le quota réel de la base de l'abonnement, charger le 77 d'abord, mesurer | Équipe | Décidé |
| **C6** 🟠 | **Open-Meteo : un point ne vaut pas la même température partout.** Pour 2 625 points sur 6 399, deux communes du même point diffèrent de plus de 0,5 °C (jusqu'à 8,8 °C), car l'API choisit la maille selon l'altitude demandée | Un verdict de commune peut être faussé en montagne | 🟢 MVP : une série par point, affichée comme **limite connue**. Le MVP porte sur le 77 (relief faible). Plusieurs séries par point selon l'altitude : après le MVP | DEV + DATA | |
| **C7** 🟠 | **450 communes à plus de 7 km de leur point Open-Meteo** (relief, littoral) ; **360 communes de Corse** sans réserve utile | Un verdict sur un point éloigné, ou sans bilan hydrique, ne doit pas passer pour fiable | 🟢 Hors du périmètre du MVP (le 77). Plus tard : afficher la distance au point, et « bilan hydrique non disponible » pour la Corse | DATA | |
| **C8** 🟠 | **Serveur d'application sur AlwaysData** : `requirements.txt` contient gunicorn, le J1 prévoyait uWSGI | Le déploiement échoue si l'on se trompe de serveur | À vérifier sur AlwaysData au moment du premier déploiement, puis à noter dans `architecture.md` | DEV | |

## 2. Données climatiques

Déjà répondu le 03/12 (voir `noteConception.md` §10) : fin de plage Open-Meteo (2050-12-31 pour 6 modèles sur 7), les 7 modèles répondent (44 793 séries), format DRIAS (NetCDF), accès SAFRAN et Agreste, réserve utile, source des contours (IGN Admin Express, ODbL), nombre de points du 77 (89 Open-Meteo, 20 NEX, 108 DRIAS pour 507 communes).

| # | Question | Pourquoi ça compte | Ma réponse ou ma proposition | Qui | Décision |
|---|---|---|---|---|---|
| **D1** 🟢 | **FGOALS_f3_H** : le garder ? 3 688 jours incohérents (0,19 %), dont 588 avec `t_min > t_max`, écart médian 0,3 °C, max 1,9 °C | Ces jours faussent surtout les règles de gel et d'échaudage en mai-juillet | **Le garder** (proposition DEV). Les jours incohérents sont traités comme manquants par le moteur (§6). `retenu = true` appliqué dans `02_donnees_reference.sql` | DATA | |
| **D2** ✅ | **EC_Earth3P_HR** : la série s'arrête au 2050-01-01. Horizon 2041-2050 : `AVEC_RESERVE` (90,5 %). 2046-2050 : `NON_EVALUABLE` (81,9 %). Proposition DEV : **l'exclure de l'horizon 2050**, le garder pour les autres | Une simulation presque vide à la fin voterait sur le verdict 2041-2050 | 🟠 **Correction de ma part** : j'ai d'abord noté dans le SQL qu'elle ne votait plus après 2045. C'est faux : `AVEC_RESERVE` n'exclut pas du vote, et `retenu` est un booléen global. Il faut une **règle par horizon** : « une simulation dont la complétude d'un horizon est sous 93 % ne vote pas pour cet horizon ». À écrire dans la note §6 et dans la vue `v_verdict_commune`. Le commentaire du SQL a été corrigé | DATA | |
| **D3** 🟢 | **NEX EC-Earth3** : +1,34 °C de `t_moy` et +1,74 °C de `t_max` par rapport à DRIAS sur 1991-2020 (77). L'accepter ? | En degrés-jours, un modèle plus chaud avance les stades | **Le garder**, ne comparer des résultats qu'au sein d'une même source (R8), et mentionner l'écart dans le badge | DATA | |
| **D4** 🟠 | **Licences et conditions d'utilisation.** DRIAS : conditions **non lues**. NEX : CC-BY-SA 4.0 ou CC-BY 4.0 dans les fichiers, CC0 selon la fiche AWS. Contours : ODbL, source à citer. SAFRAN et Agreste : mentions à afficher | Obligation légale avant publication ; l'application doit afficher les sources | À faire avant la mise en production : lire les conditions DRIAS sur le portail ; pour NEX, retenir la plus stricte (CC-BY-SA 4.0) tant que ce n'est pas clarifié ; une page « Sources et licences » dans l'application | DEV + DATA | |
| **D5** ✅ | **Quelles simulations NEX et DRIAS passent à `retenu = true`** ? (`03_modeles_nex_drias.sql` : 10 NEX et 2 DRIAS, toutes à `false` ; FLORA-Data en stocke 60 NEX.) `HadGEM3-GC31-MM` SSP245 s'arrête au 2009-12-30 | Au MVP, seule la source Open-Meteo est utilisée ; les autres servent à la comparaison de sources (story 6.7) | Open-Meteo seul au MVP. Ne **jamais** retenir `HadGEM3-GC31-MM` SSP245. Pour NEX, une sélection de 5 modèles (CNRM-CM6-1, EC-Earth3, IPSL-CM6A-LR, MPI-ESM1-2-HR, MRI-ESM2-0) dans les deux scénarios, comme le bilan | DATA | |
| **D6** 🟠 | **Source et scénario par défaut.** La note vise un scénario aligné sur la **TRACC** (référence officielle d'adaptation en France). Open-Meteo n'a qu'un scénario, HighResMIP, proche du RCP8.5 | Le scénario affiché par défaut est une hypothèse que l'utilisateur doit voir | Défaut = Open-Meteo / HighResMIP au MVP, **nommé en clair** à côté du verdict (R8). L'alignement TRACC se fait avec NEX ou DRIAS, après le MVP | DATA | |

## 3. Référentiel et calage (DATA)

| # | Question | Pourquoi ça compte | Ma réponse ou ma proposition | Qui | Décision |
|---|---|---|---|---|---|
| **R1** 🔴 | **Référentiel blé et maïs relu par une personne** (T10, T11). Aujourd'hui : `est_test = true` partout | La base refuse une ligne réelle sans `verifie_par` et `date_verif`. « L'IA n'est jamais la source » doit se démontrer | **Je ne peux pas le faire à ta place.** Procédure : ouvrir l'URL de chaque valeur (`source_url`), vérifier la valeur, remplir `verifie_par` et `date_verif`, passer `est_test` à `false`. Commencer par les 9 règles du blé et du maïs (sur 11) | DATA | |
| **R2** 🟠 | **`seuil_stade` « calculé, non sourcé »** sur les 11 règles : combien de jours de stress un stade tolère-t-il ? | Sans lui, un seuil du jour seul déclenche partout (ex. `Tx > 25 °C` au remplissage du blé : 14,6 jours par cycle en Seine-et-Marne) | Méthode déjà établie par le calage du maïs (`plan-calage-seuils-par-stade.md` §6-§7) : 0 à 3 jours tolérés à la floraison (Tx ≥ 32 °C). **À refaire pour le blé** (R5) | DATA | |
| **R3** 🟠 | **Valeurs à corriger** (`verification-referentiel-cultures.md` §1) : maïs 30 → 36 °C à la floraison ; blé : gel à -4 °C **seulement** à partir de l'épi 1 cm ; colza -10 / -15 / -18 °C selon le stade ; tournesol ; orge (valeurs probablement inversées) | Des seuils appliqués à tout le cycle se déclenchent dans 91 % des cycles (blé) | Maïs et blé : déjà corrigés dans `04_referentiel_candidat.sql`. **Le colza n'y est pas** (3 cultures : blé, maïs, tournesol). Tournesol : à trancher par stade. Orge : hors périmètre | DATA | |
| **R4** 🟠 | **`methode_dj`** | Le moteur ne peut pas choisir la formule des degrés-jours | **Rouvert après relecture.** Ma proposition du matin (`PLAFOND` global) reposait sur une définition fausse. Le blé utilise la température **moyenne** plafonnée (`min(t_moy, 25) − 0`), le maïs `(t_min + min(t_max, 30)) / 2 − 6` : **trois méthodes** (`SIMPLE`, `PLAFOND`, `MIN_MAX`, définies note §4), et **une par culture**. Proposition : colonne `methode_dj` dans `dim_culture` (modification du schéma, à valider). Le paramètre global de `02_donnees_reference.sql` repasse à `A_SOURCER` | DATA | |
| **R5** 🟠 | **Calage : quelle culture ?** Fait sur le maïs, le MVP est le blé | Un score calibré sur une culture ne vaut pas pour une autre | ✅ **Calage du blé fait** (1991-2025, 71 départements, 2 379 couples département × année, données sourcées : Schauberger, Agreste, SAFRAN). **Résultat : la météo explique peu les pertes de blé.** AUC hors échantillon 0,54 à 0,59 (maïs : 0,74 à 0,78) ; 0,70 au mieux avec 40 variables et une forêt aléatoire. **La chaleur ne ressort pas** (AUC sous 0,5 ; plus de jours chauds en remplissage, *moins* de pertes). Le **gel de montaison** ressort (au moins 1 jour à −2 °C : perte ×1,8 ; 2 jours : ×2,2, mais 163 et 38 cas seulement ; aucun cas à −4 °C). **Conséquence proposée** : pour le blé, garder les seuils de la littérature, **ne pas prétendre les avoir calés**, afficher le score comme **indicatif** | DATA | |
| **R6** 🟠 | **Les 8 choix de calage** (`plan-calage-seuils-par-stade.md` §9). Déjà fixés : forme de la règle (**C**), cible (**perte ≥ 10 %**) | Ils déterminent le score affiché | **Seuil du jour** : valeur centrale au MVP, fourchette ensuite. **Période** : 1990-2025 (SIM2 1959-1990 après). **Poids** : eau ≥ chaleur. **Ambition** : score **indicatif** (AUC 0,6 à 0,7), affiché comme tel. **Colza** : calé seulement si son AUC dépasse 0,58-0,60, sinon hors calage. **Semis** : le calage suppose un semis fixe au 20 avril, il ne valide pas l'effet d'un décalage ; à écrire dans les limites (§9 du contrat) | DATA | |
| **R7** 🟠 | **Validation des dates de stades contre Climadiag** (note §5.5) : jamais faite | Si la floraison du blé tombe à mi-avril chez nous et fin mai chez Climadiag, les `dj_passage` sont faux | À faire quand le moteur tourne : même commune, même semis. Climadiag sert de témoin, jamais de source | DATA | |
| **R8** 🟠 | **Contrôle de la calibration** : « un blé en Seine-et-Marne sur 2011-2020 doit sortir `VIABLE` » | Si ce n'est pas le cas, les seuils sont trop sévères | Dépend du moteur (plan 4) et de R5 | DATA | |
| **R9** 🟠 | **Poids et marges par défaut** de `param_calcul` (0,30 / 0,70 ; 80 / 50 ; 70 %) : points de départ non calibrés | Ils déterminent tous les verdicts | À remplacer par la calibration (T19). D'ici là, les afficher comme provisoires | DATA | |

## 4. Moteur : trous de la spécification

Trouvés en écrivant les résultats attendus du jeu de tests (T20, `tests/jeu_test_moteur/`). Chaque convention ci-dessous est **appliquée par les tests** ; si DATA en choisit une autre, on change les attendus, pas le principe.

| # | Trou | Convention retenue | Dans les tests | Décision |
|---|---|---|---|---|
| **A1** 🟢 | Le jour du semis accumule-t-il des degrés-jours ? | **Non** : le premier jour compté est le lendemain | toutes les séries | |
| **A2** 🟢 | Un stade se clôt avec un surplus de degrés-jours : report ou perte ? | **Perdu** (pas de report sur le stade suivant) | évité par construction | |
| **A3** 🟢 | Bornes des niveaux. `marge_rel_risque = 0,10` était décrite comme « l'écart à partir duquel une règle passe à RISQUE », alors que le tableau §5.1 dit OK en dessous de -10 % | **-10 % et +25 % inclus dans RISQUE, +50 % inclus dans CRITIQUE** (le tableau de la note). Description du paramètre corrigée dans `02_donnees_reference.sql` | `niveaux` | |
| **A4** ✅ | **Marges absolues** : aucune formule dans la note | 8 règles sur 11 du référentiel candidat | **Corrigé après relecture indépendante** (modèle Opus, rôle de critique). Ma première proposition lisait `m_risque` à l'envers. La formule de l'auteur du référentiel existait déjà (`test_preparer_referentiel.py`) : `e = A − S`, OK si `e < −m_risque`, RISQUE si `e <= m_critique`, CRITIQUE si `e <= m_letal` ou non éliminatoire, LETAL au-delà. Avec `m = marge relative × S` elle redonne **exactement** les niveaux relatifs (testé). Défaut connu : `S = 0` donne RISQUE, d'où `seuil_stade = 0,5`. Documenté note §5.1 | DATA | À valider |
| **A5** 🟠 | **Cycle non bouclé** (120 jours ne suffisent pas) : le contrat n'a pas de valeur d'`issue` | `LETAL`, stade en cours bloquant, score 0, pas de récolte. À écrire dans le contrat §8 | T08 | |
| **A6** 🟠 | Valeurs manquantes : extrapole-t-on ? `AVEC_RESERVE` change-t-il le verdict ? | **Pas d'extrapolation** (on compte sur les jours présents). `AVEC_RESERVE` n'est qu'un **avertissement** | T05 | |
| **A7** 🟠 | `t_moy` hors bornes quand `t_min` ou `t_max` manque | Pas de contrôle possible : `t_moy` gardée telle quelle | non testé | |
| **A8** 🟠 | Fenêtre de semis : deux blocs de même longueur | Celui qui contient le meilleur score, sinon le premier | non testé | |
| **A9** 🟠 | Anomalies de `t_moy` : comptées sur quels jours ? | Seulement les jours **du cycle** | T07 | |
| **A10** 🟠 | **Cycles d'automne** (semis N-1, campagne N) | Non couverts par le jeu de tests actuel (semis de printemps seulement) | — | |

## 5. Clôture du J2 : ce qui reste à produire

| Tâche | État | Reste à faire |
|---|---|---|
| **T01** Figer le contrat | 🔴 | Faire valider C1, puis figer au tag |
| **T10 / T11** Référentiel blé et maïs relu | 🔴 | R1 |
| **T17** Base déployée sur AlwaysData | ❓ | Je n'ai pas vu de preuve de déploiement ; dépend de C5 |
| **T18** Requêtes SQL (jointures en étoile) | ✅ | `sql/10_requetes_pages.sql`, testé |
| **T19** Scoring et calibration | 🟠 | R5, R6 |
| **T20** Jeu de tests du moteur | ✅ | Fait (50 tests). À valider : A1 à A10 |
| **T21** RGPD | ✅ rédigé | **À valider en équipe** (`rgpd.md`). Trois points ouverts : durée de conservation des comptes inactifs (2 ans, « choix de l'équipe, à valider »), longueur minimale du mot de passe (recommandation de la CNIL), localisation des données chez AlwaysData |
| **T22 / T30** Maquettes (stades, lecture multi-échelle) | 🔴 | À faire (DEV). Reste du J1 : générer au moins les écrans E01 à E03 dans Figma |
| **T23** Document de conception | 🔴 | Assembler `architecture.md`, `noteConception.md`, `contratInterface.md`, `rgpd.md`, `clientApi.md` |
| **T24** Journal IA | 🔴 | Chacun le sien, gabarit de l'énoncé §7.2, une ligne par usage |
| **T25** Relecture croisée | 🔴 | Après T23 |
| **T26** Tag `J2` | 🔴 | En dernier |

**Ménage et organisation**
- Fusion dans `dev` (plan 3.2), dans l'ordre : `j2-conception` → `j2-schema-sql` → `docker` → `chore/retrait-client-openmeteo`. La branche `feature/j2-import-e2` vient s'ajouter.
- Branches J2 non poussées sur GitHub (plan 7.3).
- `F:\sae301\PrepaJ2\SAE301-FLORA2050` est une **copie périmée** du dépôt (schéma et contrat du 20/11). À supprimer ou à marquer, pour ne pas la relire par erreur.
- Dans `sae301-flora-data`, le venv local n'a pas `rasterio` : 2 tests (`test_reserve_utile_*`) échouent hors Docker. Ils passent dans le conteneur.
- Reste du J1 : vérification manuelle des seuils du blé (`verifie_par`, `date_verif`), tag `jalon-1`.

## Ce qui a été répondu ou corrigé aujourd'hui

- Contrat : rattachement par source, fiche culture complétée (commit `5dc8205`).
- Note de conception : 5 points à vérifier sur 7 répondus avec leurs sources ; `methode_dj` défini (commit `5dc8205`).
- SQL : `retenu = true` pour les 7 modèles Open-Meteo, `methode_dj = PLAFOND`, descriptions des marges et commentaire EC_Earth3P_HR corrigés (commits `85b8503` et `e998c3b`, branche `feature/j2-import-e2`).
- Jeu de tests du moteur : 50 tests, marges absolues codées (commits `85ad3b3` et `e998c3b`).
- Référentiel candidat et sa documentation commités.
