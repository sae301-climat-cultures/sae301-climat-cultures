# Backlog priorisé — FLORA2050 (SAÉ 3.01, groupe FA2)

Source unique : `backlog/backlog.csv`. Le script `scripts/creer_issues.ps1` en crée une issue GitHub par ligne.

**Ordre de priorité** : tâches du jalon J2 (J2.1 → J2.4), puis stories MVP dans l'ordre de réalisation, puis stories après MVP.

Changements par rapport au backlog du J1 :

- modèle phénologique : 4.1 et 4.2 réécrites (simulation par stades, niveaux gradués), 4.3 à 4.6 nouvelles ;
- 8.1 « décalage du semis » est remplacée par 4.3 « fenêtre de semis », au cœur du MVP ;
- lecture multi-échelle : 30 ans par défaut (1.5, MVP), zoom 10/5 ans, période libre et saison simulée (1.6, 1.7, 4.6) ;
- 3.4 (comparaison à la référence) et T.1 (fourchette entre modèles) passent en MVP ;
- les 7 modèles Open-Meteo sont visés ; comparaison de scénarios (6.6) et de sources (6.7) ajoutées ;
- 5.2 devient une répartition des communes par verdict, pas une agrégation de points.

## Jalon J2.1 — Cadrage et conception

| ID | Tâche | Pôle |
|---|---|---|
| T01 | Valider et figer le contrat d'interface | DEV+DATA |
| T02 | Schéma en étoile : dimensions, faits, grain | DATA |
| T03 | Architecture applicative : front, back, choix justifiés | DEV |
| T04 | Positionnement concurrentiel dans le cahier des charges | DEV+DATA |

## Jalon J2.2 — Données, base, client API et sources

| ID | Tâche | Pôle |
|---|---|---|
| T05 | Sourcing test 1 : pynar / WOFOST pour le blé | DATA |
| T06 | Sourcing test 2 : STICS pour une variété de blé française | DATA |
| T07 | Sourcing test 3 : 3 règles par stade pour le blé (Arvalis) | DATA |
| T08 | Sourcing test 4 : IA de recherche pour la découverte de documents | DATA |
| T09 | Sourcing test 5 : une ligne complète avec traçabilité | DATA |
| T10 | Référentiel blé tendre d'hiver complet et relu | DATA |
| T11 | Référentiel maïs grain complet et relu | DATA |
| T12 | Script SQL de création de la base | DATA |
| T13 | Conception du client API Open-Meteo | DEV |
| T14 | Vérifier la couverture réelle d'Open-Meteo et les 7 modèles | DEV |
| T15 | Rattacher les communes du 77 aux points de grille | DEV+DATA |
| T16 | Exporter un échantillon de séries au format du contrat | DEV |
| T17 | Déployer PostgreSQL sur AlwaysData et charger le schéma | DEV |
| T27 | Concevoir le service FLORA-Data | DEV |
| T28 | Évaluer DRIAS-2020 | DEV+DATA |
| T29 | Évaluer NEX-GDDP-CMIP6 | DEV+DATA |

## Jalon J2.3 — Requêtes, scoring, tests, RGPD, maquette, doc

| ID | Tâche | Pôle |
|---|---|---|
| T18 | Requêtes SQL : jointures en étoile et vues de restitution | DATA |
| T19 | Scoring : passe complète et calibration | DATA |
| T20 | Jeu de tests du moteur avec résultats attendus | DATA |
| T21 | Conception RGPD | DEV+DATA |
| T22 | Maquette : compléments pour le modèle par stades | DEV |
| T23 | Document de conception | DEV+DATA |
| T24 | Journal IA | DEV+DATA |
| T30 | Maquette : réponse unique, couches et lecture multi-échelle | DEV |
| T31 | Concevoir le bilan hydrique avec la réserve utile du sol | DATA |
| T32 | Plan de calibration sur la France entière | DATA |

## Jalon J2.4 — Clôture

| ID | Tâche | Pôle |
|---|---|---|
| T25 | Relecture croisée et vérification de faisabilité | DEV+DATA |
| T26 | Poser le tag J2 | DEV+DATA |

## Stories MVP (ordre de réalisation)

Fiche culture, données climatiques et rattachement en parallèle, puis calcul, puis carte et restitution.

| ID | Story | Feature | Pôle |
|---|---|---|---|
| 2.1 | Consulter les stades et les règles d'une culture | F2 Fiche culture | DEV |
| 2.2 | Voir la source et le statut de chaque valeur | F2 Fiche culture | DEV |
| 2.3 | Référentiel phénologique sourcé | F2 Fiche culture | DATA |
| 3.1 | Acquérir les séries par point de grille, horizon et modèle | F3 Données climatiques | DEV |
| 3.2 | Précalculer le 77 | F3 Données climatiques | DEV+DATA |
| 3.3 | Résumé climatique de la commune | F3 Données climatiques | DEV+DATA |
| 3.4 | Comparer à la période de référence | F3 Données climatiques | DEV+DATA |
| 5.1 | Rattacher chaque commune au point de grille le plus proche | F5 Commune ↔ grille | DEV+DATA |
| 4.1 | Simuler les cycles stade par stade | F4 Calcul du verdict | DATA |
| 4.2 | Niveaux gradués et score | F4 Calcul du verdict | DATA |
| 4.3 | Fenêtre de semis | F4 Calcul du verdict | DATA |
| 4.4 | Verdict et synthèse entre modèles | F4 Calcul du verdict | DATA |
| 4.5 | Déroulé phase par phase | F4 Calcul du verdict | DEV+DATA |
| 1.1 | Choisir une culture et une période | F1 Carte de viabilité | DEV |
| 1.2 | Carte des communes du 77 colorées par verdict | F1 Carte de viabilité | DEV |
| 1.3 | Détail d'une commune : verdict, fenêtre de semis, stade bloquant | F1 Carte de viabilité | DEV+DATA |
| 1.5 | Résultat sur 30 ans avec badge de fiabilité | F1 Carte de viabilité | DEV+DATA |
| T.1 | Fourchette entre modèles sur la carte et le détail | F11 Fourchette entre modèles | DEV+DATA |

## Stories après MVP

| ID | Story | Feature | Pôle |
|---|---|---|---|
| 1.4 | Rechercher une commune par son nom | F1 Carte de viabilité | DEV |
| 1.6 | Zoomer sur 10 ou 5 ans | F1 Carte de viabilité | DEV |
| 1.7 | Choisir une période libre | F1 Carte de viabilité | DEV+DATA |
| 4.6 | Explorer une saison simulée : année, mois, semaine, jour | F4 Calcul du verdict | DEV+DATA |
| 5.2 | Synthèse à l'échelle du département | F5 Commune ↔ grille | DATA |
| 6.1 | Valeurs par modèle | F6 Comparaison des modèles | DEV+DATA |
| 6.2 | Modèle à l'écart | F6 Comparaison des modèles | DATA |
| 6.3 | Verdict par modèle | F6 Comparaison des modèles | DEV |
| 6.4 | Évolution par horizon | F6 Comparaison des modèles | DEV+DATA |
| 6.5 | Lien vers la fiche modèle | F6 Comparaison des modèles | DEV |
| 6.6 | Comparer les scénarios d'émissions | F6 Comparaison des modèles | DEV+DATA |
| 6.7 | Comparer les sources de données | F6 Comparaison des modèles | DEV+DATA |
| 7.1 | Page explicative : démarche | F7 Page explicative | DEV+DATA |
| 7.2 | Fiches modèles | F7 Page explicative | DEV |
| 7.3 | Projection et limites | F7 Page explicative | DEV+DATA |
| 7.4 | Sources | F7 Page explicative | DEV |
| 8.2 | Cultures de substitution | F8 Vision de transition | DATA |
| 8.3 | Leviers humains | F8 Vision de transition | DEV+DATA |
| 8.4 | Sensibilisation | F8 Vision de transition | DEV |
| 9.1 | Créer un compte | F9 Compte et favoris | DEV |
| 9.2 | Connexion et déconnexion | F9 Compte et favoris | DEV |
| 9.3 | Mot de passe oublié | F9 Compte et favoris | DEV |
| 9.4 | Modifier son compte | F9 Compte et favoris | DEV |
| 9.5 | Supprimer son compte (RGPD) | F9 Compte et favoris | DEV+DATA |
| 9.6 | Consulter et exporter ses données (RGPD) | F9 Compte et favoris | DEV+DATA |
| 9.7 | Ajouter un favori | F9 Compte et favoris | DEV |
| 9.8 | Liste des favoris | F9 Compte et favoris | DEV |
| 9.9 | Gérer ses favoris | F9 Compte et favoris | DEV |
| 10.1 | Cache utilisateur 1 h | F10 Cache des visualisations | DEV |
| 10.2 | Expiration du cache utilisateur | F10 Cache des visualisations | DEV |
| 10.3 | Cache partagé des favoris | F10 Cache des visualisations | DEV |
| 10.4 | Conservation des vues partagées | F10 Cache des visualisations | DEV |
| T.2 | Fourchette dans la vue climatique | F11 Fourchette entre modèles | DEV |
