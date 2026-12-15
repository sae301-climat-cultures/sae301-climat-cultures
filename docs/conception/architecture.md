# Architecture applicative — FLORA2050

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026
> **Périmètre : le MVP tout sur AlwaysData, puis la version complète avec les données dans le cloud et le site sur AlwaysData** (décision E6 des 14 et 15/12/2026, [`decision-perimetre-mvp.md`](decision-perimetre-mvp.md)). Ce qui est marqué « après MVP » décrit la suite, pas le livrable.
> Reprend l'architecture du document d'analyse du J1 et l'adapte au modèle phénologique (`contratInterface.md`, `noteConception.md`).

## 1. Vue d'ensemble

```mermaid
flowchart LR
    subgraph Local["Poste de l'équipe (précalcul)"]
        CLI["flora precalcul<br/>(commande Python)"]
        API["Client Open-Meteo<br/>+ cache fichier"]
        MOT["Moteur phénologique<br/>flora-data (flora_data)"]
        CLI --> API --> MOT
    end
    OM[("Open-Meteo<br/>Climate API")]
    API <-- HTTPS --> OM
    MOT -- "faits (CSV → COPY)" --> PG
    subgraph AD["AlwaysData"]
        WEB["Flask (site Python WSGI natif)<br/>routes · services · templates Jinja"]
        PG[("PostgreSQL<br/>schéma en étoile")]
        WEB -- "SQLAlchemy : SQL écrit à la main, paramètres liés" --> PG
    end
    NAV["Navigateur<br/>HTML · CSS · JS natif<br/>Leaflet · Chart.js"] -- HTTPS --> WEB
```

Deux chaînes séparées (le service FLORA-Data du §3.4, dans son propre dépôt, regroupe les adaptateurs de données et regroupera le moteur derrière une seule API) :
- **Précalcul**, en local : appel de l'API, simulation des cycles, export des faits, import dans PostgreSQL. C'est la seule chaîne qui consomme du quota API.
- **Consultation**, sur AlwaysData : Flask lit les tables de faits et rend les pages. **Aucun appel API, aucun calcul lourd** pendant la navigation. Dans le MVP, l'application n'appelle pas non plus FLORA-Data.

## 2. Choix techniques (repris du J1)

| Couche | Choix | Justification |
|---|---|---|
| Back | Python 3 + Flask | Léger, compatible avec les 256 Mo de RAM d'AlwaysData. Kit de démarrage du prof. Même langage que le moteur DATA : intégration sans traduction. |
| Base | PostgreSQL, schéma en étoile, 6 périodes précalculées | **171 Mo** pour l'Île-de-France et le Gers (mesuré le 11/12/2026), dans l'offre gratuite d'AlwaysData de **1 Go** (fichiers et base). La France fait 3,9 Go : elle ira dans une base PostgreSQL dans le cloud, lue par le même site (décision E6). |
| Accès aux données | SQLAlchemy (déjà en place dans `app/config.py`), pilote psycopg. Requêtes du schéma en étoile **écrites à la main** avec `text()` et des paramètres liés. ORM possible pour les tables applicatives (compte, favoris). | On garde l'outillage de l'équipe tout en écrivant et en expliquant nous-mêmes les jointures en étoile, qui sont évaluées. Les paramètres liés empêchent l'injection SQL. |
| Front | Jinja (rendu serveur) + CSS + JS natif | Pas de chaîne de build, HTML sémantique accessible, moins de surface d'attaque. |
| Graphiques | Chart.js | Points, barres d'erreur, bandes (fourchettes). Chaque graphique est doublé d'un tableau pour l'accessibilité. |
| Carte | Leaflet + OpenStreetMap + contours GeoJSON des communes | Polygones cliquables. Attribution OSM obligatoire. Information jamais portée par la couleur seule. Source des contours : IGN Admin Express (Licence Ouverte 2.0), mention « IGN – Admin Express » à afficher. |
| Cache utilisateur | Flask-Caching (fichier, 3 600 s) | Après MVP (F10). Expiration gérée par la bibliothèque. |
| Cache partagé | Tables `vue_partagee` + `favori` (PostgreSQL) | Après MVP (F9, F10). Un favori est un pointeur. |
| Sécurité | Flask-Login, Flask-WTF (CSRF), argon2 | Après MVP (F9). On ne réinvente pas la cryptographie. |
| Secrets | python-dotenv, `.env` hors Git | Aucune clé ni mot de passe dans le code ou le dépôt. |
| Tests | pytest | Tests du moteur (résultats attendus écrits avant le code) et de l'application. |
| Déploiement | AlwaysData, site « Python WSGI » natif (décision D17) | En ligne depuis le 11/12/2026, déployé à chaque fusion dans `main`. |

## 3. Ce qui change depuis le J1

### 3.1 Le point de grille devient l'unité de calcul

| | J1 | J2 |
|---|---|---|
| Appel API | Par commune | Par **point de grille** (≈ 10 km) |
| Faits stockés | Par commune | Par **point de grille** |
| Affichage | Commune | Commune, par jointure `rattachement_commune` (commune × source → point) |
| Département | Agrégation de points | **Répartition** des communes par verdict |

Pourquoi :
- plusieurs communes partagent le même point : calculer par commune referait le même calcul plusieurs fois et dupliquerait les lignes (≈ 500 communes pour ≈ 60 points dans le 77, à vérifier) ;
- le volume de `fact_stade` est divisé d'autant, ce qui garde la base petite : 171 Mo pour les 1 724 communes du MVP en ligne ;
- le passage à la France entière ne change rien au code : le département reste un paramètre, il faut seulement une base plus grande, dans le cloud (3,9 Go, décision E6).

### 3.2 Le moteur phénologique est un module isolé

Le moteur est un **paquet Python pur**, hébergé dans le dépôt **`sae301-flora-data`** (décision C4 du 03/12/2026) : il ne sera pas recopié dans le dépôt de l'application. Il ne connaît ni Flask, ni PostgreSQL, ni l'API. Il reçoit une série (format E1 du contrat) et un référentiel, et il renvoie des faits ou la trace d'un cycle (contrat, E5 et E6).

Conséquences :
- **testable seul** avec pytest et des séries synthétiques, sans base ni réseau ;
- **une seule implémentation** des règles de noteConception §3 à §5, utilisée par le précalcul et, plus tard, par la vue « saison simulée » ;
- DEV et DATA travaillent en parallèle : DATA développe le moteur sur l'échantillon de séries, DEV développe l'application sur des faits d'exemple au bon format.

### 3.3 Les tables de détail sont précalculées

`fact_semis` (score selon la date de semis) et `fact_stade` (déroulé phase par phase) sont produites par le précalcul, comme `fact_indicateur`. La page résultat ne fait que des `SELECT`. Seule la saison simulée jour par jour (story 4.6, après MVP) serait calculée à la demande, à partir de séries en cache.

### 3.4 Service FLORA-Data : notre propre API de données et de calcul

**Dans le MVP, FLORA-Data ne sert qu'à préparer les résultats**, sur le poste de l'équipe. Les appels de l'application vers ce service (période libre, saison simulée) viennent après le MVP : `GET /evaluation` et `GET /cycle` répondent 501 aujourd'hui. Le schéma ci-dessous montre la cible.

Pour sortir des quotas, prendre plusieurs sources et scénarios, et calculer les périodes libres et les saisons simulées, on crée un service séparé de l'application web.

```mermaid
flowchart LR
    OM["Open-Meteo<br/>(API)"] --> AOM["Adaptateur<br/>Open-Meteo"]
    DR["DRIAS-2020<br/>(NetCDF du portail)"] --> ADR["Adaptateur<br/>DRIAS"]
    NX["NEX-GDDP-CMIP6<br/>(NetCDF, THREDDS)"] --> ANX["Adaptateur<br/>NEX-GDDP"]
    AOM & ADR & ANX --> ST[("Séries normalisées<br/>format E1, Parquet<br/>par point × simulation")]
    ST --> QC["Contrôle qualité<br/>bilan E3"] --> SV
    ST --> SV["Service FLORA-Data<br/>(API HTTP)"]
    MOT["Moteur flora.calcul"] --- SV
    SV -- "précalcul : faits" --> PG[("PostgreSQL")]
    WEB["Application web"] -- "période libre, saison simulée" --> SV
    WEB --> PG
```

| Point d'entrée | Rôle | Réponse |
|---|---|---|
| `GET /series` | Série d'un point × simulation sur une plage | CSV ou JSON au format E1 |
| `GET /simulations` | Sources, modèles et scénarios disponibles | JSON |
| `GET /points` | Points de grille d'une source | JSON |
| `GET /bilans` | Bilan de complétude d'une simulation (par point et par période) | CSV ou JSON au format E3 |
| `GET /sante` | État du service | JSON |
| `GET /evaluation` | Verdict, fenêtre et courbe de semis pour une **période libre** | JSON, mêmes champs que `fact_indicateur` et `fact_semis` |
| `GET /cycle` | Trace d'une **saison simulée** (année, puis zoom mois, semaine, jour) | JSON `TraceCycle` (contrat E6) |

**Dépôt séparé.** FLORA-Data vit dans son propre dépôt (`sae301-flora-data`), à côté de celui de l'application. On ne mélange pas le code de production de l'application web avec les briques d'extraction et leurs centaines de Go de données. Les deux dépôts ne se parlent que par le contrat d'interface (E1 à E3) et par cette API. Chacun a son `docker compose` : l'application joint FLORA-Data sur `FLORA_DATA_URL`.

Règles :
- **les adaptateurs** convertissent unités, noms de variables et grilles. Tout ce qui sort est au format E1 ;
- **les séries sont stockées une fois**, en Parquet (compact, lecture rapide par point). Plus aucun appel externe après le téléchargement ;
- **un seul contrôle qualité pour toutes les sources** : bilan E3 par point × simulation × période, sans jamais corriger une valeur ;
- **une commune a un point par source**, car chaque source a sa grille (table de rattachement commune × source) ;
- **les réponses à la demande sont mises en cache** : même requête, même réponse, sans recalcul ;
- **sécurité** : paramètres validés contre la liste des points, des simulations et des cultures connus, limite de débit par client, pas de chemin de fichier construit à partir d'une saisie, accès en lecture seule aux séries.

**Hébergement : décision E6 du 14/12/2026, qui remplace le budget de 2 Go de C5.** L'application et la base (faits précalculés, référentiel des seuils) sont sur AlwaysData, en offre gratuite (1 Go, 256 Mo de RAM), avec la zone du MVP. Dans la phase complète, la base passe dans le cloud (offre gratuite, région de l'Union européenne) et le site reste sur AlwaysData ; l'API FLORA-Data y rejoint la base au palier 2. Ce qui reste en local, c'est uniquement l'API FLORA-Data (séries climatiques accumulées, moteur et calcul du précalcul), pour les données qu'on ne trouve pas en ligne (décision E1 rectifiée le 10/12/2026).

Dans tous les cas, l'application reste utilisable sans le service : les périodes de 30 et 10 ans sont en base.

### 3.5 Lecture multi-échelle

| Niveau | Où est la donnée |
|---|---|
| 30 ans (par défaut), avec détail par stade | Précalculé en base (`fact_indicateur`, `fact_semis`, `fact_stade`) |
| 10 ans | Précalculé en base, comme les 30 ans |
| 5 ans (après MVP) | À précalculer plus tard (décision C12) |
| Période libre (après MVP) | Service FLORA-Data, `GET /evaluation` |
| 1 an, puis mois, semaine, jour (après MVP) | Service FLORA-Data, `GET /cycle` |

Le contrat ne garantit le détail par stade que pour 30 ans. Dans le MVP, il est stocké pour les 6 périodes, car la place le permet.

## 4. Organisation du code

On garde la structure déjà en place dans le dépôt (factory Flask et blueprints). **Le moteur n'est plus dans ce dépôt** : il vit dans `sae301-flora-data` avec ses tests (décision C4) ; l'application ne lit que les faits précalculés. Les adaptateurs de données sont aussi dans FLORA-Data (§3.4).

```
wsgi.py                     # Point d'entrée WSGI (ProdConfig : AlwaysData, Docker). En dev : flask --app "app:create_app()" run
app/                        # Application Flask (DEV)
├── __init__.py             # create_app()
├── config.py               # Configuration depuis les variables d'environnement (.env)
├── extensions.py
├── blueprints/
│   ├── main/               # Accueil, carte, résultat, fiche culture, bilan commune
│   └── auth/               # Compte et favoris (après MVP)
├── models/                 # SQLAlchemy : requêtes en étoile écrites à la main (text()), modèles ORM du compte et des favoris
├── services/               # Appels à FLORA-Data (période libre, saison simulée ; après MVP)
└── templates/              # Vues Jinja (base.html commun)
```

Dans `sae301-flora-data` (à titre indicatif) : `flora_data/` contient les adaptateurs, le moteur (`simuler_cycle()`, `evaluer()`, règles, score) et `flora_data/tests/jeu_test_moteur/` (jeu de tests T20).


Dépôt `sae301-flora-data` (local) :

```
flora_data/
├── adaptateurs/            # open_meteo (+ client HTTP), nex_gddp, drias
├── stockage.py             # Parquet par point × simulation, métadonnées, bilans
├── qualite.py              # Bilan E3 commun à toutes les sources
├── rattachement.py         # Commune × source → point (E2)
├── outils/                 # Lignes de commande : import, rattachement, bilan
└── api.py                  # /series, /simulations, /points, /bilans, /evaluation, /cycle
```

Correspondance MVC : `blueprints` = contrôleurs, `templates` = vues, `models` = modèle.

**Points à régler dans le code existant :**
- **SQLite en développement.** `DevConfig` pointe sur `sqlite:///dev.db`, mais le schéma (`sql/`) utilise des fonctions propres à PostgreSQL (`percentile_disc` dans les vues, index partiels, expressions régulières dans les contraintes). Il faut aussi une base PostgreSQL en développement (locale ou AlwaysData), lue depuis `DATABASE_URL`. Il faut également ajouter `SQLAlchemy` (ou `Flask-SQLAlchemy`) et `psycopg` à `requirements.txt`, qui ne les contient pas encore.
- `requirements.txt` contient gunicorn, alors que le J1 prévoyait uWSGI sur AlwaysData. Les deux peuvent fonctionner : à vérifier sur AlwaysData et à noter dans ce document.

## 5. Pages et données lues

| Page (maquette) | Données | Tables |
|---|---|---|
| Accueil | Cultures, horizons, communes | `dim_culture`, `dim_horizon`, `dim_commune` |
| Carte (F1) | Verdict par commune | `v_verdict_commune` |
| Résultat commune × culture | Verdict, accord, fenêtre de semis, courbe de semis, déroulé par stades, comparaison à la référence | `fact_indicateur`, `fact_semis`, `fact_stade` |
| Fiche culture (F2) | Stades, règles, sources et statuts | `dim_stade`, `regle_stade` |
| Bilan commune | Verdict de chaque culture | `v_verdict_commune` |
| Compte (après MVP) | Email, favoris | `utilisateur`, `favori`, `vue_partagee` |

## 6. Faisabilité

| Contrainte | Estimation | Statut |
|---|---|---|
| Quota API | Série du 1990-07-01 au 2050-12-31 (≈ 22 100 jours), soit ≈ 1 580 appels pondérés par point × modèle. Pour ≈ 60 points × 7 modèles : **≈ 660 000 appels pondérés**, une seule fois, puis tout vient du cache. | Avec la clé de l'équipe (≈ 5 M/mois) : OK. Sans clé : hors de portée. Pour la France entière : millions d'appels, donc **sources téléchargeables** obligatoires (§3.4). |
| Calcul | ≈ 60 points × 3 cultures × 7 modèles × ≈ 10 dates × 60 campagnes ≈ 760 000 cycles. Les périodes réutilisent les mêmes cycles. | Quelques minutes en local avec numpy. Hors serveur web. |
| Base | Île-de-France et Gers : 171 Mo, dont ≈ 700 000 lignes dans `fact_stade` (mesuré) | Compatible avec 1 Go. France : 3,9 Go, incompatible avec l'offre gratuite d'AlwaysData, donc base dans le cloud (décision E6). |
| RAM serveur | Flask + SQLAlchemy, sans calcul | Compatible avec 256 Mo. |
| Temps de page | `SELECT` indexés sur les clés de faits | Cible < 1 s par requête, < 3 s par page. |

## 7. Risques d'architecture

| Risque | Parade |
|---|---|
| Le référentiel par stades n'est pas prêt à temps | Le moteur et l'application avancent sur un référentiel de test, marqué comme tel, sans jamais l'afficher comme sourcé. |
| La base et les fichiers dépassent 1 Go | Ne publier que la zone du MVP, relever la taille après chaque chargement. La France ira dans une base dans le cloud (décision E6). |
| Phase complète : AlwaysData gratuit ne peut pas joindre une base extérieure | À tester en SSH avant le palier 1. Sinon : base France réduite (≈ 0,6 Go) ou accord du prof pour une autre solution. |
| Phase complète : la base dans le cloud est exposée | TLS, port ouvert aux seules adresses d'AlwaysData et de l'équipe, secrets en variables d'environnement. |
| Contours GeoJSON trop lourds pour la carte | Simplifier les géométries (mapshaper) et servir un fichier statique par département. |
| Dérive entre le moteur et le contrat | Tests pytest écrits à partir des exemples de noteConception §4. Toute modification du contrat passe par une nouvelle version. |
