# Document de conception : Magensia

Version du 18/12/2026, équipe FA2.

Ce document résume la conception du site. Chaque partie renvoie au document qui donne le détail.

| Document | Contenu |
|---|---|
| [`architecture.md`](architecture.md) | Composants, flux, hébergement, organisation du code |
| [`base-et-structure.md`](base-et-structure.md) | Modèle dimensionnel, rôle de chaque table |
| [`calcul-indicateurs.md`](calcul-indicateurs.md) | Moteur de calcul, score, verdict, calibration, limites |
| [`contratInterface.md`](../../contratInterface.md) | Contrat d'interface DEV ↔ DATA, API Jimmy-Data |
| [`clientApi.md`](../2-Client-API-et-plan-de-tests/clientApi.md) | Client de l'API dans le site |
| [`maquettes-ihm.md`](maquettes-finalisees/maquettes-ihm.md) et [`maquette`](maquettes-finalisees/maquette/maquette-magensia.html) | Écrans, formulaires, accessibilité |
| [`rgpd.md`](../../DATA/5-Conception-RGPD/rgpd.md) | Données personnelles, sécurité, registre |
| [`plan-de-tests.md`](../2-Client-API-et-plan-de-tests/plan-de-tests.md) | Tests automatiques et recette |
| [`sources-licences.md`](../../DATA/En-plus/sources-licences.md) | Sources des données et mentions |

## 1. Contexte et objectifs

Un agriculteur, un conseiller ou un élu se demande si une culture tiendra dans sa commune d'ici 2050. Magensia répond à partir de projections climatiques : pour une commune, une culture et une période, le site dit si la culture est viable, quand la semer, à quel stade elle souffre et à quel point les modèles climatiques sont d'accord.

Objectifs :
- un verdict lisible (Viable, À risque, Non viable) avec la fourchette entre modèles et un badge de fiabilité ;
- la meilleure période de semis et le déroulé des stades, pour comprendre pourquoi ;
- des seuils agronomiques sourcés et relus, affichés avec leur source ;
- un site utilisable sans compte, avec un compte facultatif pour garder des favoris.

Ce que le site ne fait pas :
- des prévisions : une projection donne des saisons plausibles, pas la météo d'une année précise ;
- du conseil à la parcelle : le sol, la variété et l'irrigation ne sont pas connus ;
- du calcul pendant la navigation au MVP : tout est calculé à l'avance.

## 2. Périmètre

| | MVP | Projet complet |
|---|---|---|
| Territoire | Le 77 (507 communes) | France métropolitaine |
| Cultures | Blé tendre d'hiver | Les 10 cultures du référentiel |
| Sources | Open-Meteo (7 modèles) et DRIAS (RCP 4.5, RCP 8.5) | Toutes les sources et tous leurs modèles, NEX-GDDP compris |
| Périodes | 30 et 10 ans | En plus : 5 ans, période libre, saison simulée |
| Résultats | Précalculés, dans la base d'AlwaysData | Précalculés, servis par l'API Jimmy-Data |
| Comptes et favoris | Base d'AlwaysData | Base d'AlwaysData |

Le site est le même aux deux paliers. Seuls le volume et l'endroit où le site lit les résultats changent.

## 3. Architecture

```mermaid
flowchart LR
    OM[("Open-Meteo, DRIAS")] --> J["API Jimmy-Data<br/>séries · moteur · précalcul"]
    J -- "MVP : chargement" --> PG[("PostgreSQL<br/>AlwaysData")]
    J -. "projet complet : appels du site" .-> WEB
    WEB["Site Flask<br/>AlwaysData"] --> PG
    NAV["Navigateur"] --> WEB
```

Il y a deux dépôts :
- `jimmy-data` (pôle DATA) télécharge les séries une fois, les contrôle, fait tourner le moteur et sert le tout par une API HTTP ;
- `sae301-climat-cultures` (pôle DEV) contient le site Flask, le schéma SQL et le chargement.

Ils ne se parlent que par le contrat d'interface.

Au MVP, les résultats précalculés sont chargés dans la base d'AlwaysData, et les pages ne lisent que la base. Au projet complet, la France entière ne tient plus dans 1 Go : les résultats restent dans Jimmy-Data, et le site les lui demande. La base d'AlwaysData ne garde alors que les comptes et les favoris. Le site n'a ainsi qu'une seule façon d'obtenir des données.

Détail : [`architecture.md`](architecture.md).

## 4. Choix techniques

| Sujet | Choix | Alternatives écartées | Pourquoi |
|---|---|---|---|
| Site | Flask, gabarits Jinja, une feuille de style, SVG dessiné côté serveur | Framework JavaScript (React) | Pages simples, aucun calcul côté navigateur, moins de code à maintenir |
| Base | PostgreSQL, schéma en étoile | Base orientée documents | Requêtes par commune, culture et période ; contraintes pour refuser une donnée mal sourcée |
| Hébergement | AlwaysData, offre gratuite | VPS, Heroku | Gratuit, PostgreSQL inclus, HTTPS fourni, hébergeur français |
| Données climatiques | Notre API Jimmy-Data, alimentée une fois par Open-Meteo et DRIAS | Appeler Open-Meteo depuis le site | Pas de quota pendant la navigation, mêmes séries pour tous, une seule façon de lire les sources |
| Unité de calcul | Point de grille (environ 10 km), affiché par commune | Calcul par commune | 89 points pour 507 communes dans le 77 : le même calcul n'est pas refait |
| Résultats | Précalculés | Calcul à chaque visite | Pages en moins d'une seconde, aucune charge sur le serveur gratuit |
| Synthèse entre modèles | Vue matérialisée `mv_verdict_commune` | Calcul dans le code Python | Fiche commune en 0,2 s au lieu de 12 s sur la base France |
| Sources climatiques | Open-Meteo pour les 7 modèles, DRIAS pour les scénarios officiels français | NEX-GDDP au MVP | NEX ajoute 32 modèles mais pèse plusieurs centaines de Go : gardé pour le projet complet |
| Mots de passe | argon2id | bcrypt, SHA-256 | Recommandé par l'OWASP, résistant au calcul sur carte graphique |
| Déploiement | GitHub Actions à chaque fusion dans `main` | Copie à la main | Tests, migrations et contrôle des pages à chaque mise en ligne |

## 5. Données

Le modèle est un schéma en étoile. Le grain de la table principale `fact_indicateur` est : une ligne par point de grille, culture, période et simulation climatique.

```mermaid
erDiagram
    dim_point_grille ||--o{ fact_indicateur : ""
    dim_culture ||--o{ fact_indicateur : ""
    dim_horizon ||--o{ fact_indicateur : ""
    dim_modele ||--o{ fact_indicateur : ""
    fact_indicateur ||--o{ fact_semis : "détail par date de semis"
    fact_indicateur ||--o{ fact_stade : "détail par stade"
    fact_indicateur ||--o{ completude : "par règle"
    dim_commune ||--o{ rattachement_commune : ""
    dim_point_grille ||--o{ rattachement_commune : ""
    dim_culture ||--o{ dim_stade : ""
    dim_stade ||--o{ regle_stade : ""
```

- Dimensions : lieu (point de grille, et commune par le rattachement), culture, période, simulation (source × modèle × scénario).
- Faits : verdict et score (`fact_indicateur`), détail par date de semis (`fact_semis`) et par stade (`fact_stade`), complétude des données, repères climatiques.
- Référentiel : stades et règles de risque par culture. Une règle réelle doit avoir une source, un lien et un relecteur, sinon la base la refuse.
- Comptes : utilisateur, favoris, jetons, échecs de connexion. Ce sont les seules tables que le site écrit.

Le MVP tient en quelques dizaines de Mo. La France entière avec 3 cultures pèse 3,9 Go (mesuré).

Détail : [`base-et-structure.md`](base-et-structure.md), script `sql/01_schema.sql`.

## 6. Calcul des indicateurs

Le moteur simule la saison de la culture jour par jour, sur chaque série climatique :
1. La culture avance de stade en stade selon les degrés-jours accumulés.
2. À chaque stade, des règles comptent les jours à risque (gel, échaudage, chaleur, manque d'eau) et les comparent à un seuil sourcé. Chaque règle donne un niveau : OK, RISQUE, CRITIQUE ou LETAL.
3. Le score d'une saison part de 100 et perd une part pour chaque stress : `score = 100 × Π(1 − poids × pénalité)`. Un stress LETAL tue la culture, et la saison vaut 0.
4. On teste une date de semis tous les 7 jours, sur 30 ou 10 campagnes. La fenêtre de semis est le plus long bloc de dates qui restent à 10 points du meilleur score.
5. Le verdict d'une simulation se lit sur le meilleur score : Viable à 80 ou plus, À risque de 50 à 80, Non viable sous 50. Le verdict affiché est la médiane des modèles d'une même source et d'un même scénario.

Les données manquantes ne sont jamais inventées : une simulation trop incomplète sur la période ne vote pas, et la page le dit. Les seuils viennent de la littérature (ARVALIS, INRAE, Terres Inovia, FAO-56). Le calage sur les rendements observés n'est pas concluant pour le blé : le score est présenté comme indicatif.

Détail : [`calcul-indicateurs.md`](calcul-indicateurs.md). Code : dépôt `jimmy-data`, `jimmy_data/moteur.py`.

## 7. Interfaces

Le contrat d'interface fixe sept échanges entre DATA et DEV : séries (E1), communes et points (E2), complétude (E3), référentiel (E4), résultats (E5), module de calcul (E6) et API Jimmy-Data (E7). Pour chacun, il donne le producteur, le format, les champs et les garanties. Il est versionné par tag Git (`contrat-v2.3`) et vérifié en CI par l'échantillon E1.

Le site parle à Jimmy-Data par un seul module, `app/services/jimmy_data_client.py` :
- il envoie la clé d'accès dans un en-tête, jamais dans l'URL ;
- il refait 3 essais sur une erreur serveur, mais pas sur une erreur de paramètre ;
- il vérifie le nombre de lignes reçues ;
- il ne met jamais une erreur en cache.

Au MVP, il sert au chargement. Au projet complet, il sert aussi aux pages.

Détail : [`contratInterface.md`](../../contratInterface.md), [`clientApi.md`](../2-Client-API-et-plan-de-tests/clientApi.md).

## 8. Écrans

Le site en ligne affiche la maquette cliquable, reprise pour coller au MVP : les communes du 77, le blé seul, et le choix de la période, de la source et du scénario.

| Écran | Rôle |
|---|---|
| Accueil | Choisir une commune de Seine-et-Marne et la culture, puis aller vers le résultat, la carte, le bilan ou la fiche culture |
| Département | Répartition des 507 communes par verdict, carte de France (seul le 77 est calculé), carte des communes et tableau équivalent |
| Résultat | Verdict de la période choisie, sa cause, l'accord des modèles, et un graphique par indicateur avec sa fourchette |
| Bilan commune | Le blé d'une commune sur toutes les périodes, chacune comparée à sa référence |
| Fiche culture | Seuils retenus et leurs sources, façon de calculer, limites |
| Compte | Création d'un compte facultatif, pour garder des favoris, et ce que nous conservons |

Le verdict est toujours écrit avec un mot et une icône, jamais avec la couleur seule. Chaque graphique a un tableau équivalent, et la carte a le tableau des communes. La cible est le niveau WCAG 2.1 AA. Les pages calculées depuis la base restent dans le code : le réglage `FLORA_MAQUETTE=0` les remet en ligne.

Détail : [`maquettes-ihm.md`](maquettes-finalisees/maquettes-ihm.md).

## 9. RGPD et sécurité

Le site s'utilise sans compte. Le compte ne garde que l'e-mail, l'empreinte du mot de passe et les favoris.

- Le seul cookie est celui de session, déposé seulement à la connexion. Il n'y a pas de bandeau cookies et pas de mesure d'audience.
- L'utilisateur peut exporter ses données en JSON et supprimer son compte tout de suite.
- Un compte inactif depuis 2 ans est purgé.
- Mesures de sécurité : argon2id, message de connexion identique dans tous les cas, attente qui double après 5 échecs, jetons de réinitialisation hachés et valables une heure, CSRF, HTTPS, rôle en base limité aux tables du compte.
- Responsables de traitement : Simon Jamain, Ethan Scelles et Manoah Gille. Contact : magensia.enterprise@gmail.com.

Détail : [`rgpd.md`](../../DATA/5-Conception-RGPD/rgpd.md).

## 10. Tests

| Niveau | Outil | Quand |
|---|---|---|
| Format du contrat (échantillon E1, cas limites) | pytest | Chaque PR |
| Moteur de calcul | pytest, dépôt `jimmy-data` (jeu à résultats connus) | Chaque fusion du dépôt data |
| Base et requêtes des pages | pytest sur un PostgreSQL vide, migrations comprises | Chaque PR |
| Pages, comptes, client de l'API | pytest, client Flask, API simulée | Chaque PR |
| Déploiement | Contrôle des pages en ligne | Chaque mise en production |
| Parcours, accessibilité | Recette à la main | Avant chaque livraison |

Une PR ne se fusionne que si la CI est verte.

Détail : [`plan-de-tests.md`](../2-Client-API-et-plan-de-tests/plan-de-tests.md).

## 11. Risques et limites

| Risque ou limite | Effet | Ce qu'on fait |
|---|---|---|
| Seuils agronomiques mal calibrés | Verdict trop sévère ou trop clément | Seuils sourcés et relus ; score affiché comme indicatif ; contrôle « blé en Seine-et-Marne sur 2011-2020 = Viable » |
| Désaccord entre modèles | Résultat incertain | Fourchette entre modèles et badge de fiabilité, jamais un chiffre seul |
| Une seule série par point de grille | Le relief local est lissé | Distance au point affichée au-delà de 7 km |
| Gel radiatif, sol, variété, irrigation non pris en compte | Résultat moins précis à l'échelle de la parcelle | Écrit sur la fiche commune |
| Eau évaluée seulement là où un seuil est sourcé | Blé et maïs sans règle d'eau | Avertissement « Moins précis » sur la page |
| Base AlwaysData limitée à 1 Go | La France ne tient pas | MVP limité au 77 ; projet complet servi par l'API |
| API indisponible au projet complet | Page sans résultat | Délai de 3 s, message clair, cache d'une heure |
