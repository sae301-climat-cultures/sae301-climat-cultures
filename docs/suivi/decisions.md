# Journal des décisions

Les décisions qui ont façonné la conception, avec leur date. Chaque décision est déjà appliquée dans les documents de conception ; ce journal garde seulement pourquoi et quand. La plus récente l'emporte.

| N° | Date | Décision | Pourquoi | Où c'est appliqué |
|---|---|---|---|---|
| I1 | 21/12/2026 | Socle d'indicateurs : les 6 indicateurs annuels du prof sont les parents, nos indicateurs par stade s'y rattachent ; deux verdicts côte à côte, naïf (annuel) et par stade, distingués par une colonne `methode` | Rendre ce que demande le prof et montrer ce que le calcul par stade apporte | `socle-indicateurs.md` ; à coder en J4 (#190 à #199) |
| E7 | 18/12/2026 | Le site s'appelle Magensia (avant : FLORA2050). Le nom technique `flora` reste (schéma, rôles, variables, projet Docker) | Renommer le schéma aurait changé des migrations déjà appliquées | Gabarits, documents |
| E6 bis | 18/12/2026 | Projet complet : tout le précalculé reste dans Jimmy-Data et le site l'appelle pour tout ; seuls les comptes et les favoris restent dans la base d'AlwaysData | Une seule façon d'obtenir des données ; pas de deuxième base à remplir | `architecture.md` §1, contrat §1 |
| R1 | 18/12/2026 | Responsables de traitement : Simon Jamain, Ethan Scelles, Manoah Gille ; contact magensia.enterprise@gmail.com ; référents RGPD : le pôle DATA ; pas de DPO | Article 37 non applicable | `rgpd.md` §4, page Confidentialité |
| S1 | 17/12/2026 | Semis testés sur toute l'année ; une campagne est l'année du semis ; règles attachées aux stades, jamais au calendrier | Le moteur trouve lui-même quand semer, même si les saisons se décalent | `calcul-indicateurs.md` §3 et §5, contrat §3 (plage livrée) |
| E6 | 14 au 16/12/2026 | MVP : blé dans le 77, Open-Meteo et DRIAS (RCP 4.5, RCP 8.5) jamais mélangés, tout le site sur AlwaysData, carte à la forme de la France. Projet complet : France, 10 cultures, toutes les sources | Base AlwaysData limitée à 1 Go ; la France pèse 3,9 Go | `architecture.md` §1, `docConception.md` §2 |
| C2.2 | 11/12/2026 | Contrat v2.2 : agrégat `satisfaction_eau`, gel inclusif (`t_min ≤ seuil`), échantillon E1 testé en CI | Lecture la plus prudente des sources de gel | Contrat §6, tag `contrat-v2.2` |
| E1 | 10/12/2026 | Site et base sur AlwaysData ; l'API Jimmy-Data reste hors d'AlwaysData et ne traite aucune donnée personnelle | Hébergeur gratuit avec PostgreSQL et HTTPS | `architecture.md` |
| E5 | 04/12/2026 | Règle CHALEUR du tournesol plafonnée à RISQUE | Le seuil de 28 °C est la limite haute de l'optimum, pas un seuil de dégâts | Référentiel |
| E3 | 04/12/2026 | Blé resourcé sans AgriClim : 3 stades (épi 1 cm 950 dj, épiaison 1 620, maturité épiaison + 780) | Pas de source primaire pour le stade 2 nœuds | Référentiel |
| E2 | 04/12/2026 | Eau : règle là où un seuil est sourcé (tournesol, ETR/ETM ≥ 0,7) ; ailleurs, avertissement « Moins précis » | Aucun seuil sourcé pour le blé et le maïs | Fiche commune, `calcul-indicateurs.md` §11 |
| A5 | 04/12/2026 | Un cycle n'est plus coupé à `duree_max_cycle` ; `NON_BOUCLE` au bout de 365 jours ; règle `CYCLE_LONG` | Un cycle long perd du rendement, il ne meurt pas | Contrat §8 |
| A7 | 04/12/2026 | Un jour sans `t_min` ou sans `t_max` est manquant pour toutes les variables | Open-Meteo ne livre jamais `t_moy` seule | Contrat §8, `calcul-indicateurs.md` §7 |
| A8 | 04/12/2026 | À longueur égale, fenêtre du meilleur score, puis la plus précoce | Résultat déterministe | Contrat §8 |
| C12 | 04/12/2026 | Périodes de 30 et 10 ans ; 5 ans au projet complet | Le hasard météo domine sous 10 ans | `calcul-indicateurs.md` §6 |
| C14 | 04/12/2026 | Table `fact_resume_climat` (jours de gel, jours chauds, pluie) | Repères climatiques de la fiche commune | Schéma |
| D2 | 03/12/2026 | Une simulation sous 93 % de complétude sur une période ne vote pas | `EC_Earth3P_HR` s'arrête au 01/01/2050 | `calcul-indicateurs.md` §5 |
| C2 | 03/12/2026 | Deux badges : verdict, et fiabilité selon la seule durée de la période | Deux questions différentes | Contrat §7.3 |
| R4 | 03/12/2026 | Méthode des degrés-jours par culture : `SIMPLE`, `PLAFOND`, `MIN_MAX` | Les sources du blé et du maïs n'utilisent pas la même formule | `dim_culture` |
| A4 | 03/12/2026 | Marges absolues possibles ; jamais `S = 0` (on écrit 0,5) | Sinon zéro jour de stress donnerait RISQUE | `calcul-indicateurs.md` §4 |
