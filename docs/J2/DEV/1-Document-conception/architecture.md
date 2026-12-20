# Architecture applicative

Ce document décrit les composants de Magensia, comment les données circulent entre eux, et où chacun est hébergé. Les choix techniques et leurs raisons sont dans [`docConception.md`](docConception.md) §4.

## 1. Deux paliers

Le code est le même aux deux paliers. Ce qui change, c'est le volume de données, l'hébergement et la façon dont les pages obtiennent les résultats.

| | MVP | Projet complet |
|---|---|---|
| Territoire | Le 77 : 507 communes, 89 points Open-Meteo et 108 points DRIAS. La carte a déjà la forme de la France ; les autres départements sont grisés, « pas encore calculé » | France métropolitaine : 34 746 communes |
| Cultures | Blé tendre d'hiver | Les 10 cultures du référentiel, chacune publiée quand ses seuils sont relus |
| Sources | Celles dont le MVP a besoin : Open-Meteo (7 modèles, HighResMIP) pour le verdict et la fourchette, DRIAS (1 modèle, RCP 4.5 et RCP 8.5) pour comparer deux scénarios | Toutes les sources et tous leurs modèles utilisables : Open-Meteo, DRIAS (tous les couples du portail), NEX-GDDP (32 modèles, SSP2-4.5 et SSP5-8.5) |
| Périodes | 30 et 10 ans, précalculées | En plus : 5 ans, période libre, saison simulée jour par jour |
| Site Flask | AlwaysData (offre gratuite) | AlwaysData |
| Résultats précalculés | Dans la base PostgreSQL d'AlwaysData, version compacte (quelques dizaines de Mo, aucune série) | Dans Jimmy-Data, qui les sert au site par son API |
| Base du site | Référentiel, résultats, comptes et favoris | Comptes et favoris seulement |
| API Jimmy-Data | Sur le poste de l'équipe ou une machine cloud ; appelée seulement pour le chargement | Dans le cloud ; appelée par les pages pour tout ce qu'elles affichent |

Pourquoi le projet complet passe tout par l'API : la France entière pèse 3,9 Go avec 3 cultures et Open-Meteo seul, bien plus que le 1 Go d'AlwaysData. Plutôt que de recopier les résultats dans une deuxième base, on les laisse là où ils sont calculés. Le site n'a plus qu'une seule façon d'obtenir des données : appeler Jimmy-Data. Les comptes restent chez AlwaysData, ce qui ne change rien pour le RGPD.

Règles communes :
- deux sources ne sont jamais mélangées, et la source et le scénario sont nommés à côté de chaque verdict ;
- le détail par modèle est gardé ;
- DRIAS n'a qu'un modèle : la page le dit, et n'affiche pas de fourchette entre modèles.

## 2. Composants et flux

### MVP

```mermaid
flowchart LR
    subgraph P["Poste de l'équipe ou machine cloud"]
        OM[("Open-Meteo")] --> J
        DR[("DRIAS")] --> J
        J["API Jimmy-Data<br/>séries · moteur · précalcul"]
    end
    CL["Chargement<br/>(GitHub Actions)"]
    subgraph AD["AlwaysData"]
        WEB["Flask<br/>routes · gabarits Jinja"]
        PG[("PostgreSQL<br/>schéma en étoile")]
        WEB -- "SQL, paramètres liés" --> PG
    end
    J -- "communes, bilans, faits" --> CL
    CL -- "COPY, une transaction" --> PG
    NAV["Navigateur"] -- HTTPS --> WEB
```

Trois chaînes :
1. Préparation, dans Jimmy-Data : téléchargement des séries (une seule fois), contrôle qualité, simulation des cycles, résultats précalculés.
2. Chargement : le workflow `charger-donnees.yml` récupère les communes, les bilans et les faits d'une zone, d'une culture et d'une simulation, puis les écrit dans PostgreSQL en une transaction (`scripts/charger_donnees.py`, `sql/20_charger_faits.sql`). Une erreur ne change rien à la base en ligne. Les données lui arrivent dans une release GitHub `donnees-*`, préparée depuis Jimmy-Data. Le client de l'API (`app/services/jimmy_data_client.py`) lit déjà `/communes` et `/faits` ; le chargement du MVP s'en servira pour tout demander à l'API, sans passer par une release.
3. Consultation : Flask lit la base et rend les pages. Aucun appel extérieur, aucun calcul pendant la navigation.

### Projet complet

```mermaid
flowchart LR
    subgraph C["Cloud"]
        J["API Jimmy-Data<br/>séries · moteur · résultats"]
    end
    subgraph AD["AlwaysData"]
        WEB["Flask"]
        PG[("PostgreSQL<br/>comptes et favoris")]
        WEB --> PG
    end
    WEB -- "HTTPS + clé : faits, référentiel, séries, période libre, saison simulée" --> J
    NAV["Navigateur"] -- HTTPS --> WEB
```

Les pages demandent à Jimmy-Data les résultats précalculés (`/faits`), le référentiel (`/referentiel`), les séries (`/series`), la période libre (`/evaluation`) et la saison simulée (`/cycle`). Les réponses sont gardées une heure dans le cache du site. Si l'API ne répond pas en 3 secondes, la page affiche un message à la place du résultat.

## 3. Jimmy-Data

Jimmy-Data est notre propre API de données et de calcul, dans un dépôt à part (`jimmy-data`). On ne mélange pas le code du site avec les outils d'extraction et leurs centaines de Go de séries. Les deux dépôts ne se parlent que par le [contrat d'interface](../../contratInterface.md).

```mermaid
flowchart LR
    OM["Open-Meteo (API)"] --> A1["Adaptateur"]
    DR["DRIAS (NetCDF)"] --> A2["Adaptateur"]
    NX["NEX-GDDP (NetCDF)"] --> A3["Adaptateur"]
    A1 & A2 & A3 --> ST[("Séries au format E1<br/>Parquet")]
    ST --> QC["Bilan de complétude E3"]
    ST --> MOT["Moteur et précalcul"]
    MOT --> F[("Résultats E5")]
    ST & F --> API["API HTTP"]
```

- Les adaptateurs convertissent unités, noms de variables et grilles : tout ce qui sort est au format E1.
- Les séries sont stockées une fois, en Parquet. Plus aucun appel extérieur après le téléchargement.
- Un seul contrôle qualité pour toutes les sources (bilan E3), qui ne corrige jamais une valeur.
- Les résultats sont lus dans des fichiers CSV ou dans une base (`JIMMY_DATA_FAITS=base`) : la route `/faits` rend la même chose dans les deux cas.
- Sécurité : paramètres validés contre la liste des points, simulations et cultures connus ; limite de débit ; clé d'accès partagée avec le site ; aucun chemin de fichier construit à partir d'une saisie ; séries en lecture seule.

## 4. Le point de grille, unité de calcul

On calcule par point de grille (environ 10 km) et on affiche par commune, grâce à `rattachement_commune` (commune × source → point).

- Plusieurs communes partagent un point : 507 communes pour 89 points dans le 77. Calculer par commune referait le même calcul plusieurs fois.
- Les tables de détail sont divisées d'autant.
- Passer à la France ne change pas le code : le département reste un paramètre.

## 5. Organisation du code

Application (`sae301-climat-cultures`) :

```
wsgi.py                 point d'entrée du serveur (create_app(ProdConfig))
app/
├── __init__.py         create_app() : fabrique l'application
├── config.py           configuration lue dans les variables d'environnement
├── db.py               accès à la base, requêtes lues dans sql/10_requetes_pages.sql
├── comptes.py          comptes et favoris (seules écritures en base)
├── affichage.py        mise en forme : périodes, verdicts, dessins SVG
├── blueprints/main/    pages : accueil, département, commune, culture, sources
├── services/           client de l'API Jimmy-Data
├── templates/          gabarits Jinja
└── static/             CSS
sql/                    schéma, données de référence, requêtes des pages, chargement
scripts/                migrations, import, chargement, export de l'échantillon E1
tests/                  pytest
```

`app/` est un paquet avec une fabrique `create_app()`, comme le recommande Flask : les tests créent l'application avec leur configuration, la production avec la sienne. `wsgi.py` est à la racine parce que c'est là que le serveur le cherche, et pour qu'importer `app/` ne démarre rien.

Jimmy-Data (`jimmy-data`) :

```
jimmy_data/
├── adaptateurs/        Open-Meteo, DRIAS, NEX-GDDP
├── stockage.py         séries Parquet par point × simulation
├── qualite.py          bilan E3
├── rattachement.py     commune × source → point (E2)
├── moteur.py           simulation des cycles, règles, score
├── bilan_hydrique.py   bilan FAO-56 pour les règles d'eau
├── precalcul.py        résultats E5 pour une zone, une culture, une simulation
└── api.py              routes HTTP (E7)
```

## 6. Pages et données

| Page | Données | MVP : lu dans | Projet complet : demandé à |
|---|---|---|---|
| Accueil et recherche | Communes, cultures | `dim_commune`, `dim_culture` | `/communes`, `/referentiel` |
| Département | Verdict par commune, répartition | `mv_verdict_commune`, `v_verdict_departement` | `/faits/fact_indicateur` |
| Fiche commune | Verdict, fourchette, fenêtre, courbe de semis, stades, climat | `fact_indicateur`, `fact_semis`, `fact_stade`, `fact_resume_climat` | `/faits/<table>`, `/series`, `/evaluation`, `/cycle` |
| Fiche culture | Stades, règles, sources | `dim_stade`, `regle_stade` | `/referentiel` |
| Compte | E-mail, favoris | `utilisateur`, `favori`, `vue_partagee` | base du site (inchangé) |

## 7. Déploiement

- Le site tourne sur AlwaysData en site « Python WSGI ». Il est déployé à chaque fusion dans `main` par GitHub Actions : tests, mise à jour du code, migrations, redémarrage, puis contrôle que les pages répondent ([`deploiement-alwaysdata.md`](../../base-deployee-alwaysdata.md)).
- Les migrations (`scripts/migrer.py`) appliquent chaque script `sql/0*.sql` une seule fois et refusent un script modifié après coup.
- Les données arrivent par le workflow `charger-donnees.yml`, lancé à la main ou par la publication d'une release `donnees-*`.
- Secrets (`DATABASE_URL`, `SECRET_KEY`, clé de l'API) : variables d'environnement et secrets GitHub, jamais dans le dépôt.

## 8. Performances

| Contrainte | Mesure | Conséquence |
|---|---|---|
| Quota Open-Meteo | Le site ne l'appelle jamais. Les séries du 77 (623) et de la France (44 793) sont déjà téléchargées | Aucun appel à refaire |
| Précalcul | Blé, Open-Meteo, France entière : 4,7 min | Le 77 prend quelques secondes |
| Base AlwaysData (1 Go) | MVP : quelques dizaines de Mo | Tient largement |
| Mémoire du serveur (256 Mo) | Flask et SQLAlchemy, sans calcul | Compatible |
| Temps de page | Avec la vue matérialisée `mv_verdict_commune` : fiche commune 0,2 à 0,3 s, département 0,5 s (base France) | Cible : moins de 3 s par page |
