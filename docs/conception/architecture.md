# Architecture applicative : Magensia

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026
> Décrite en deux paliers, fixés : palier 1, le MVP (§0, livré au J3 : le blé dans le 77) et palier 2, le projet complet (la France et les 10 cultures du référentiel).
> Reprend l'architecture du document d'analyse du J1 et l'adapte au modèle phénologique (`contratInterface.md`, `noteConception.md`).

## 0. Le MVP et le projet complet

Le périmètre est fixé en deux paliers. Palier 1, le MVP : le blé dans le 77. Palier 2, le projet complet : la France métropolitaine et les 10 cultures dont nous avons commencé à recenser les seuils. Sources : au MVP, on ne prend que les sources dont une fonctionnalité du MVP a besoin (Open-Meteo pour le verdict, DRIAS pour le choix du scénario) ; au projet complet, toutes les sources et tous leurs modèles utilisables : Open-Meteo (7 modèles), DRIAS (tous les couples de modèles du portail, RCP 4.5 et RCP 8.5) et NEX-GDDP (les 32 modèles sur 35 qui ont T min et T max, SSP2-4.5 et SSP5-8.5). Le code est le même aux deux paliers. Ce qui change, c'est le volume de données, leur hébergement, et ce que le site demande en direct.

| | MVP | Projet complet |
|---|---|---|
| Territoire | Le 77 : 507 communes, rattachées à 89 points Open-Meteo et 108 points DRIAS. La carte garde déjà la forme de la France : seul le 77 a des résultats, les autres départements sont affichés « pas encore calculé » | France métropolitaine : 34 746 communes |
| Cultures | Blé tendre d'hiver | Les 10 cultures du référentiel (`docs/data/seuils-toutes-cultures/`) : blé tendre d'hiver, maïs grain, tournesol (déjà calculés), orge d'hiver, colza d'hiver, betterave sucrière, pomme de terre, soja, vigne (raisin de cuve) et olivier. Une culture n'est publiée que quand ses seuils sont relus |
| Données climatiques | Open-Meteo : 7 modèles, scénario HighResMIP (proche du RCP 8.5). DRIAS : 1 modèle (CNRM-CM5 descendu par ALADIN63), corrigé sur les observations françaises, scénarios RCP 4.5 et RCP 8.5. Les deux sources ne sont jamais mélangées. | Toutes les sources et tous leurs modèles utilisables : Open-Meteo (7 modèles), DRIAS (tous les couples de modèles du portail, RCP 4.5 et RCP 8.5) et NEX-GDDP (les 32 modèles sur 35 qui ont T min et T max, SSP2-4.5 et SSP5-8.5) |
| Périodes | 30 et 10 ans, précalculées | En plus : 5 ans, période libre, évolution année par année, saison simulée jour par jour |
| Site Flask | AlwaysData, offre gratuite | AlwaysData, inchangé |
| Base PostgreSQL | AlwaysData, version compacte : seulement les résultats précalculés dont les pages ont besoin, sans aucune série | Cloud gratuit (région de l'Union européenne), France entière. Le site ne change que `DATABASE_URL`. |
| API Jimmy-Data | Sur le poste de l'équipe, ou sur une machine dans le cloud. Elle ne sert qu'au précalcul : le site ne l'appelle jamais. | Dans le cloud, à côté de la base. Le site l'appelle pour ce qui ne peut pas être précalculé. |
| Client API (§3.4) | Commande de chargement : elle demande à Jimmy-Data les résultats précalculés et les communes, puis charge la base | En plus, des appels en direct depuis les pages : séries, période libre, saison simulée |
| Taille de la base | Quelques dizaines de Mo (estimé) | 3,9 Go avec 3 cultures et Open-Meteo seul (mesuré) ; environ 10 Go avec 10 cultures (estimé) |

**Règles communes aux deux niveaux**
- On ne mélange jamais deux sources. La source et le scénario sont nommés à côté de chaque verdict.
- Le détail par modèle est conservé, car des fonctionnalités comparent les modèles.
- DRIAS n'a qu'un modèle : pour lui, il n'y a pas de fourchette entre modèles, et la page le dit. La comparaison des scénarios se fait avec DRIAS seul (RCP 4.5 contre RCP 8.5).
- Au MVP, tout ce que le site affiche est précalculé et lu en base : aucune page n'appelle un service extérieur. Au projet complet, si Jimmy-Data ne répond pas, les pages affichent le précalculé et le disent.

**Ce que DRIAS apporte au MVP** : deux scénarios sur une même source, et une source corrigée sur les observations françaises. Contre SAFRAN, sur 150 communes et 1991-2020, l'écart de température moyenne est de 0,12 °C pour DRIAS et de 0,40 °C pour Open-Meteo (mesure de décembre 2026 ; DRIAS est avantagé, car corrigé sur SAFRAN).

**Passage au projet complet** (décision E6, `points-ouverts.md`) : accord de l'enseignant pour un hébergeur en plus d'AlwaysData ; connexion d'AlwaysData vers une base extérieure testée ; document RGPD mis à jour (nouveau sous-traitant).

**Écart avec le J1** : le J1 prévoyait les principales cultures du 77, plus deux cultures non cultivées aujourd'hui. Le MVP approfondit le blé, seule culture dont toutes les données sont prêtes ; les autres reviennent au projet complet, avec les 10 cultures du référentiel.

**Site en ligne au 11/12/2026** : il montre l'Île-de-France et le Gers, avec 3 cultures et Open-Meteo seul. C'était le test de mise en ligne (base de 171 Mo). Au J3, il passe au périmètre du MVP : blé, 77, Open-Meteo et DRIAS, la carte gardant la forme de la France.

**Nom** : l'API s'appelait FLORA-Data jusqu'au 16/12/2026. Tout est renommé : dépôt GitHub `sae301-climat-cultures/jimmy-data`, paquet Python `jimmy_data`, variables `JIMMY_DATA_*`.

Le site s'appelle Magensia depuis le 18/12/2026 (avant : FLORA2050). Seul le nom affiché change : le schéma de la base, ses rôles, les variables `FLORA_*` et le projet Docker gardent le nom technique `flora`, pour ne toucher ni à la base en production ni aux migrations déjà appliquées.

## 1. Vue d'ensemble

MVP :

```mermaid
flowchart LR
    subgraph P["Poste de l'équipe, ou machine cloud (préparation)"]
        OM[("Open-Meteo")] --> J
        DR[("DRIAS")] --> J
        J["API Jimmy-Data<br/>séries Parquet · moteur · précalcul"]
        CL["Client Jimmy-Data<br/>(commande de chargement)"]
        J -- "résultats précalculés, communes" --> CL
    end
    subgraph AD["AlwaysData"]
        WEB["Flask (site Python WSGI)<br/>routes · templates Jinja"]
        PG[("PostgreSQL compacte<br/>schéma en étoile")]
        WEB -- "SQL écrit à la main, paramètres liés" --> PG
    end
    CL -- "chargement (COPY)" --> PG
    NAV["Navigateur<br/>HTML · CSS · SVG"] -- HTTPS --> WEB
```

Trois chaînes au MVP :
- Préparation, dans Jimmy-Data : téléchargement des séries (une seule fois), simulation des cycles, résultats précalculés. C'est la seule chaîne qui consomme du quota Open-Meteo.
- Chargement : le client demande à Jimmy-Data les résultats d'une zone, d'une culture et d'une source, puis les charge dans PostgreSQL (`sql/20_charger_faits.sql`). Il est lancé par l'équipe ou par le workflow de chargement.
- Consultation : Flask lit la base et rend les pages. Aucun appel externe, aucun calcul pendant la navigation.

Au projet complet, s'ajoute une quatrième chaîne, direct : les pages demandent à Jimmy-Data, dans le cloud, ce qui dépend d'un choix libre (période libre, saison simulée).

## 2. Choix techniques (repris du J1)

| Couche | Choix | Justification |
|---|---|---|
| Back | Python 3 + Flask | Léger, compatible avec les 256 Mo de RAM d'AlwaysData. Kit de démarrage du prof. Même langage que le moteur DATA : intégration sans traduction. |
| Base | PostgreSQL, schéma en étoile, 6 périodes précalculées | MVP : version compacte du 77 (résultats seulement), dans l'offre gratuite d'AlwaysData (1 Go, fichiers et base). Projet complet : la France (3,9 Go) dans une base PostgreSQL dans le cloud, lue par le même site. |
| Accès aux données | SQLAlchemy (déjà en place dans `app/config.py`), pilote psycopg. Requêtes du schéma en étoile écrites à la main avec `text()` et des paramètres liés. ORM possible pour les tables applicatives (compte, favoris). | On garde l'outillage de l'équipe tout en écrivant et en expliquant nous-mêmes les jointures en étoile, qui sont évaluées. Les paramètres liés empêchent l'injection SQL. |
| Front | Jinja (rendu serveur) + CSS + JS natif | Pas de chaîne de build, HTML sémantique accessible, moins de surface d'attaque. |
| Graphiques | SVG généré côté serveur (gabarits Jinja) | Aucune bibliothèque JavaScript. Courbe de semis avec la bande entre modèles. Chaque graphique est doublé d'un tableau pour l'accessibilité. |
| Carte | Même forme aux deux paliers : la France, puis le département, puis la commune. MVP : seul le 77 est cliquable et coloré, les autres départements sont grisés avec la mention « pas encore calculé » ; dans le département, SVG d'un point par commune, sans fond de carte. Projet complet : tous les départements, contours communaux (Admin Express, simplifiés) | Information jamais portée par la couleur seule. Aucune tuile externe, donc aucun appel à un tiers depuis le navigateur. |
| Client API | `requests` vers l'API Jimmy-Data (`app/services/jimmy_data_client.py`) | MVP : dans la commande de chargement, jamais dans une page. Projet complet : aussi dans les pages, avec un délai de 3 s, un cache et un repli sur le précalculé (`clientApi.md`). |
| Cache utilisateur | Flask-Caching (fichier, 3 600 s) | Projet complet : réponses en direct de Jimmy-Data et vues fréquentes (F10). |
| Cache partagé | Tables `vue_partagee` + `favori` (PostgreSQL) | Après MVP (F9, F10). Un favori est un pointeur. |
| Sécurité | Flask-Login, Flask-WTF (CSRF), argon2 | Après MVP (F9). On ne réinvente pas la cryptographie. |
| Secrets | python-dotenv, `.env` hors Git | Aucune clé ni mot de passe dans le code ou le dépôt. |
| Tests | pytest | Tests du moteur (résultats attendus écrits avant le code) et de l'application. |
| Déploiement | AlwaysData, site « Python WSGI » natif (décision D17) | En ligne depuis le 11/12/2026, déployé à chaque fusion dans `main`. |

## 3. Ce qui change depuis le J1

### 3.1 Le point de grille devient l'unité de calcul

| | J1 | J2 |
|---|---|---|
| Appel API | Par commune | Par point de grille (≈ 10 km) |
| Faits stockés | Par commune | Par point de grille |
| Affichage | Commune | Commune, par jointure `rattachement_commune` (commune × source → point) |
| Département | Agrégation de points | Répartition des communes par verdict |

Pourquoi :
- plusieurs communes partagent le même point : calculer par commune referait le même calcul plusieurs fois et dupliquerait les lignes (507 communes pour 89 points dans le 77) ;
- le volume de `fact_stade` est divisé d'autant, ce qui garde la base petite ;
- le passage à la France entière ne change rien au code : le département reste un paramètre, il faut seulement une base plus grande (3,9 Go, §0).

### 3.2 Le moteur phénologique est un module isolé

Le moteur est un paquet Python pur, hébergé dans le dépôt `jimmy-data` (décision C4 du 03/12/2026) : il ne sera pas recopié dans le dépôt de l'application. Il ne connaît ni Flask, ni PostgreSQL, ni l'API. Il reçoit une série (format E1 du contrat) et un référentiel, et il renvoie des faits ou la trace d'un cycle (contrat, E5 et E6).

Conséquences :
- testable seul avec pytest et des séries synthétiques, sans base ni réseau ;
- une seule implémentation des règles de noteConception §3 à §5, utilisée par le précalcul et, plus tard, par la vue « saison simulée » ;
- DEV et DATA travaillent en parallèle : DATA développe le moteur sur l'échantillon de séries, DEV développe l'application sur des faits d'exemple au bon format.

### 3.3 Les tables de détail sont précalculées

`fact_semis` (score selon la date de semis) et `fact_stade` (déroulé phase par phase) sont produites par le précalcul, comme `fact_indicateur`. La page résultat ne fait que des `SELECT`. Au projet complet, seules la période libre et la saison simulée jour par jour (story 4.6) seront calculées à la demande, par Jimmy-Data.

### 3.4 Service Jimmy-Data : notre propre API de données et de calcul

Au MVP, Jimmy-Data ne sert qu'à préparer les résultats : le client de chargement l'appelle, le site jamais. Au projet complet, il répond aussi au site pour ce qui ne peut pas être précalculé. Le schéma ci-dessous montre le projet complet ; les colonnes du tableau disent ce qui sert au MVP.

Pour sortir des quotas, prendre plusieurs sources et scénarios, et calculer les périodes libres et les saisons simulées, on crée un service séparé de l'application web.

```mermaid
flowchart LR
    OM["Open-Meteo<br/>(API)"] --> AOM["Adaptateur<br/>Open-Meteo"]
    DR["DRIAS-2020<br/>(NetCDF du portail)"] --> ADR["Adaptateur<br/>DRIAS"]
    NX["NEX-GDDP-CMIP6<br/>(NetCDF, THREDDS)"] --> ANX["Adaptateur<br/>NEX-GDDP"]
    AOM & ADR & ANX --> ST[("Séries normalisées<br/>format E1, Parquet<br/>par point × simulation")]
    ST --> QC["Contrôle qualité<br/>bilan E3"] --> SV
    ST --> SV["Service Jimmy-Data<br/>(API HTTP)"]
    MOT["Moteur jimmy_data.calcul"] --- SV
    SV -- "précalcul : faits" --> PG[("PostgreSQL")]
    WEB["Application web"] -- "période libre, saison simulée" --> SV
    WEB --> PG
```

| Point d'entrée | Rôle | Réponse | MVP | État au 16/12 |
|---|---|---|---|---|
| `GET /sante` | État du service | JSON | oui | fait |
| `GET /simulations` | Sources, modèles et scénarios disponibles | JSON | oui | fait |
| `GET /points` | Points de grille d'une source | JSON | oui | fait |
| `GET /series` | Série d'un point × simulation sur une plage | CSV ou JSON au format E1 | préparation ; pages au projet complet | fait |
| `GET /bilans` | Bilan de complétude d'une simulation (par point et par période) | CSV ou JSON au format E3 | préparation | fait |
| `GET /faits/<table>` | Résultats précalculés d'une zone, d'une culture et d'une simulation | CSV tel qu'écrit par le précalcul, en-tête `X-Lignes` | oui, chargement | fait (16/12) ; lit les fichiers, ou une base avec `JIMMY_DATA_FAITS=base` |
| `GET /v1/climate` | Mêmes paramètres et même réponse que l'API Climate d'Open-Meteo, depuis nos séries | JSON Open-Meteo | préparation ; pages au projet complet | fait (16/12) |
| `GET /communes` | Rattachement commune → point | CSV ou JSON (E2) | oui, chargement | fait (16/12) |
| `GET /evaluation` | Verdict, fenêtre et courbe de semis pour une période libre | JSON, mêmes champs que `fact_indicateur` et `fact_semis` | non, projet complet | à écrire (répond 501) |
| `GET /cycle` | Trace d'une saison simulée (année, puis zoom mois, semaine, jour) | JSON `TraceCycle` (contrat E6) | non, projet complet | à écrire |

**Dépôt séparé.** Jimmy-Data vit dans son propre dépôt (`jimmy-data`), à côté de celui de l'application. On ne mélange pas le code de production de l'application web avec les briques d'extraction et leurs centaines de Go de données. Les deux dépôts ne se parlent que par le contrat d'interface (E1 à E3) et par cette API. Chacun a son `docker compose` : l'application joint Jimmy-Data sur `JIMMY_DATA_URL`.

Règles :
- les adaptateurs convertissent unités, noms de variables et grilles. Tout ce qui sort est au format E1 ;
- les séries sont stockées une fois, en Parquet (compact, lecture rapide par point). Plus aucun appel externe après le téléchargement ;
- un seul contrôle qualité pour toutes les sources : bilan E3 par point × simulation × période, sans jamais corriger une valeur ;
- une commune a un point par source, car chaque source a sa grille (table de rattachement commune × source) ;
- les réponses à la demande sont mises en cache : même requête, même réponse, sans recalcul ;
- sécurité : paramètres validés contre la liste des points, des simulations et des cultures connus, limite de débit par client, clé d'accès partagée avec le site seul (à ajouter), pas de chemin de fichier construit à partir d'une saisie, accès en lecture seule aux séries.

**Hébergement (décision E6).** MVP : sur le poste de l'équipe, ou sur une machine dans le cloud, avec tout le stock de séries ; seul le client de chargement la joint. Projet complet : dans le cloud, à côté de la base, joignable par le site avec une clé.

Dans tous les cas, l'application reste utilisable sans le service : les périodes de 30 et 10 ans sont en base.

### 3.5 Lecture multi-échelle

| Niveau | Où est la donnée |
|---|---|
| 30 ans (par défaut), avec détail par stade | Précalculé en base (`fact_indicateur`, `fact_semis`, `fact_stade`) |
| 10 ans | Précalculé en base, comme les 30 ans |
| Période libre (projet complet) | Service Jimmy-Data, `GET /evaluation` |
| 5 ans (projet complet) | À précalculer (décision C12) |
| 1 an, puis mois, semaine, jour (projet complet) | Service Jimmy-Data, `GET /cycle` |

Le contrat ne garantit le détail par stade que pour 30 ans. Il est stocké pour les 6 périodes tant que la place le permet.

## 4. Organisation du code

On garde la structure déjà en place dans le dépôt (factory Flask et blueprints). Le moteur n'est plus dans ce dépôt : il vit dans `jimmy-data` avec ses tests (décision C4) ; l'application ne lit que les faits précalculés. Les adaptateurs de données sont aussi dans Jimmy-Data (§3.4).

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
├── services/               # Client Jimmy-Data : chargement (MVP) ; séries, période libre, saison simulée (projet complet)
└── templates/              # Vues Jinja (base.html commun)
```

Dans `jimmy-data` (à titre indicatif) : `jimmy_data/` contient les adaptateurs, le moteur (`simuler_cycle()`, `evaluer()`, règles, score) et `jimmy_data/tests/jeu_test_moteur/` (jeu de tests T20).


Dépôt `jimmy-data` :

```
jimmy_data/
├── adaptateurs/            # open_meteo (+ client HTTP), nex_gddp, drias
├── stockage.py             # Parquet par point × simulation, métadonnées, bilans
├── qualite.py              # Bilan E3 commun à toutes les sources
├── rattachement.py         # Commune × source → point (E2)
├── outils/                 # Lignes de commande : import, rattachement, bilan
└── api.py                  # /series, /simulations, /points, /communes, /v1/climate, /faits, /bilans, /evaluation, /cycle
```

Correspondance MVC : `blueprints` = contrôleurs, `templates` = vues, `models` = modèle.

**Points à régler dans le code existant :**
- SQLite en développement. `DevConfig` pointe sur `sqlite:///dev.db`, mais le schéma (`sql/`) utilise des fonctions propres à PostgreSQL (`percentile_disc` dans les vues, index partiels, expressions régulières dans les contraintes). Il faut aussi une base PostgreSQL en développement (locale ou AlwaysData), lue depuis `DATABASE_URL`. Il faut également ajouter `SQLAlchemy` (ou `Flask-SQLAlchemy`) et `psycopg` à `requirements.txt`, qui ne les contient pas encore.
- `requirements.txt` contient gunicorn, alors que le J1 prévoyait uWSGI sur AlwaysData. Les deux peuvent fonctionner : à vérifier sur AlwaysData et à noter dans ce document.

## 5. Pages et données lues

| Page (maquette) | Données | Tables |
|---|---|---|
| Accueil | Cultures, horizons, communes | `dim_culture`, `dim_horizon`, `dim_commune` |
| Carte (F1) | Verdict par commune | `v_verdict_commune` |
| Résultat commune × culture | Verdict, accord, fenêtre de semis, courbe de semis, déroulé par stades, comparaison à la référence | `fact_indicateur`, `fact_semis`, `fact_stade` |
| Choix de la source et du scénario (MVP) | Open-Meteo HighResMIP (7 modèles), DRIAS RCP 4.5, DRIAS RCP 8.5 | `dim_modele` ; faits filtrés par simulation |
| Résultat, en direct (projet complet) | Courbe climatique de la commune ; verdict sur une période libre | API Jimmy-Data `/series`, `/evaluation` |
| Fiche culture (F2) | Stades, règles, sources et statuts | `dim_stade`, `regle_stade` |
| Bilan commune | Verdict de chaque culture | `v_verdict_commune` |
| Compte (déjà fait, hors engagement du MVP) | Email, favoris | `utilisateur`, `favori`, `vue_partagee` |

## 6. Faisabilité

| Contrainte | Estimation | Statut |
|---|---|---|
| Quota Open-Meteo | Le site n'appelle jamais Open-Meteo. Les séries sont téléchargées une fois par Jimmy-Data : celles du 77 (623 séries) et de la France (44 793) sont déjà en stock. DRIAS se télécharge en fichiers, sans quota (216 séries pour le 77). | Aucun appel à refaire. |
| Précalcul | Blé, Open-Meteo, France entière : 4,7 min (échantillon extrapolé). Le 77 en représente 1,4 % ; DRIAS ajoute 216 séries | MVP : quelques secondes. Hors serveur web. |
| Base | MVP : version compacte du 77, blé, Open-Meteo et DRIAS : quelques dizaines de Mo (estimé). France, 3 cultures, Open-Meteo : 3,9 Go (mesuré) | MVP dans 1 Go ; projet complet dans le cloud. |
| RAM serveur (256 Mo) | Flask et SQLAlchemy, sans calcul | Compatible. |
| Temps de page | `SELECT` indexés sur les clés de faits | Cible < 1 s par requête, < 3 s par page. |

## 7. Risques d'architecture

| Risque | Parade |
|---|---|
| Le référentiel par stades n'est pas prêt à temps | Le moteur et l'application avancent sur un référentiel de test, marqué comme tel, sans jamais l'afficher comme sourcé. |
| Lire DRIAS comme une fourchette | DRIAS n'a qu'un modèle : la page l'écrit, et n'affiche ni « n modèles sur 7 » ni bande entre modèles. |
| Mélanger Open-Meteo et DRIAS | Toutes les requêtes filtrent sur une simulation ; la vue de synthèse ne compare qu'au sein d'une source (test B-8). |
| Jimmy-Data indisponible au moment d'un chargement | Le chargement s'arrête sans rien changer : le site garde la dernière base chargée (chargement en une transaction). |
| La base et les fichiers dépassent 1 Go | Base compacte, zone du MVP seulement ; taille relevée après chaque chargement. |
| Projet complet : AlwaysData gratuit ne peut pas joindre une base extérieure | À tester en SSH avant le passage. Sinon : base France compacte (≈ 0,6 Go estimé) sur AlwaysData, ou accord de l'enseignant pour une autre solution. |
| Projet complet : la base dans le cloud est exposée | TLS, port ouvert aux seules adresses d'AlwaysData et de l'équipe, secrets en variables d'environnement. |
| Contours GeoJSON trop lourds pour la carte | Simplifier les géométries (mapshaper) et servir un fichier statique par département. |
| Dérive entre le moteur et le contrat | Tests pytest écrits à partir des exemples de noteConception §4. Toute modification du contrat passe par une nouvelle version. |
