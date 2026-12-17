# Document de conception · FLORA2050 · SAÉ 3.01 · Groupe FA2 · Jalon J2

> Assemblé le 17/12/2026 depuis le commit `1fc06c0` par `scripts/assembler_conception.py`.
> Ne pas modifier ce fichier : corriger les documents de `docs/conception/`, puis relancer le script.

## Sommaire

1. [Architecture applicative](#partie-1)
2. [Moteur phénologique, lecture multi-échelle et scoring](#partie-2)
3. [Contrat d'interface DEV ↔ DATA](#partie-3)
4. [Maquettes IHM et spécification des écrans](#partie-4)
5. [Données personnelles (RGPD)](#partie-5)
6. [Plan de tests](#partie-6)
7. [Sources et licences](#partie-7)
8. [Annexe A · Client de l'API Jimmy-Data](#partie-8)
9. [Annexe B · État d'avancement](#partie-9)
10. [Annexe C · Décisions et points ouverts](#partie-10)

---

<a id="partie-1"></a>

# 1. Architecture applicative

*Source : `docs/conception/architecture.md`*

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026
> Décrite en deux paliers, fixés : **palier 1, le MVP** (§0, livré au J3 : le blé dans le 77) et **palier 2, le projet complet** (la France et les 10 cultures du référentiel).
> Reprend l'architecture du document d'analyse du J1 et l'adapte au modèle phénologique (`contratInterface.md`, `noteConception.md`).

### 0. Le MVP et le projet complet

Le périmètre est fixé en deux paliers. **Palier 1, le MVP** : le blé dans le 77. **Palier 2, le projet complet** : la France métropolitaine et les 10 cultures dont nous avons commencé à recenser les seuils. **Sources** : au MVP, on ne prend que les sources dont une fonctionnalité du MVP a besoin (Open-Meteo pour le verdict, DRIAS pour le choix du scénario) ; au projet complet, toutes les sources et tous leurs modèles utilisables : Open-Meteo (7 modèles), DRIAS (tous les couples de modèles du portail, RCP 4.5 et RCP 8.5) et NEX-GDDP (les 32 modèles sur 35 qui ont T min et T max, SSP2-4.5 et SSP5-8.5). Le code est le même aux deux paliers. Ce qui change, c'est le volume de données, leur hébergement, et ce que le site demande en direct.

| | MVP | Projet complet |
|---|---|---|
| Territoire | Le 77 : 507 communes, rattachées à 89 points Open-Meteo et 108 points DRIAS. La carte garde déjà la forme de la France : seul le 77 a des résultats, les autres départements sont affichés « pas encore calculé » | France métropolitaine : 34 746 communes |
| Cultures | Blé tendre d'hiver | Les 10 cultures du référentiel (`docs/data/seuils-toutes-cultures/`) : blé tendre d'hiver, maïs grain, tournesol (déjà calculés), orge d'hiver, colza d'hiver, betterave sucrière, pomme de terre, soja, vigne (raisin de cuve) et olivier. Une culture n'est publiée que quand ses seuils sont relus |
| Données climatiques | **Open-Meteo** : 7 modèles, scénario HighResMIP (proche du RCP 8.5). **DRIAS** : 1 modèle (CNRM-CM5 descendu par ALADIN63), corrigé sur les observations françaises, scénarios RCP 4.5 et RCP 8.5. Les deux sources ne sont jamais mélangées. | Toutes les sources et tous leurs modèles utilisables : Open-Meteo (7 modèles), DRIAS (tous les couples de modèles du portail, RCP 4.5 et RCP 8.5) et NEX-GDDP (les 32 modèles sur 35 qui ont T min et T max, SSP2-4.5 et SSP5-8.5) |
| Périodes | 30 et 10 ans, précalculées | En plus : 5 ans, période libre, évolution année par année, saison simulée jour par jour |
| Site Flask | AlwaysData, offre gratuite | AlwaysData, inchangé |
| Base PostgreSQL | AlwaysData, **version compacte** : seulement les résultats précalculés dont les pages ont besoin, sans aucune série | Cloud gratuit (région de l'Union européenne), France entière. Le site ne change que `DATABASE_URL`. |
| API Jimmy-Data | Sur le poste de l'équipe, ou sur une machine dans le cloud. Elle ne sert qu'au précalcul : **le site ne l'appelle jamais**. | Dans le cloud, à côté de la base. Le site l'appelle pour ce qui ne peut pas être précalculé. |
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

### 1. Vue d'ensemble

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
- **Préparation**, dans Jimmy-Data : téléchargement des séries (une seule fois), simulation des cycles, résultats précalculés. C'est la seule chaîne qui consomme du quota Open-Meteo.
- **Chargement** : le client demande à Jimmy-Data les résultats d'une zone, d'une culture et d'une source, puis les charge dans PostgreSQL (`sql/20_charger_faits.sql`). Il est lancé par l'équipe ou par le workflow de chargement.
- **Consultation** : Flask lit la base et rend les pages. Aucun appel externe, aucun calcul pendant la navigation.

Au projet complet, s'ajoute une quatrième chaîne, **direct** : les pages demandent à Jimmy-Data, dans le cloud, ce qui dépend d'un choix libre (période libre, saison simulée).

### 2. Choix techniques (repris du J1)

| Couche | Choix | Justification |
|---|---|---|
| Back | Python 3 + Flask | Léger, compatible avec les 256 Mo de RAM d'AlwaysData. Kit de démarrage du prof. Même langage que le moteur DATA : intégration sans traduction. |
| Base | PostgreSQL, schéma en étoile, 6 périodes précalculées | MVP : version compacte du 77 (résultats seulement), dans l'offre gratuite d'AlwaysData (**1 Go**, fichiers et base). Projet complet : la France (3,9 Go) dans une base PostgreSQL dans le cloud, lue par le même site. |
| Accès aux données | SQLAlchemy (déjà en place dans `app/config.py`), pilote psycopg. Requêtes du schéma en étoile **écrites à la main** avec `text()` et des paramètres liés. ORM possible pour les tables applicatives (compte, favoris). | On garde l'outillage de l'équipe tout en écrivant et en expliquant nous-mêmes les jointures en étoile, qui sont évaluées. Les paramètres liés empêchent l'injection SQL. |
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

### 3. Ce qui change depuis le J1

#### 3.1 Le point de grille devient l'unité de calcul

| | J1 | J2 |
|---|---|---|
| Appel API | Par commune | Par **point de grille** (≈ 10 km) |
| Faits stockés | Par commune | Par **point de grille** |
| Affichage | Commune | Commune, par jointure `rattachement_commune` (commune × source → point) |
| Département | Agrégation de points | **Répartition** des communes par verdict |

Pourquoi :
- plusieurs communes partagent le même point : calculer par commune referait le même calcul plusieurs fois et dupliquerait les lignes (507 communes pour 89 points dans le 77) ;
- le volume de `fact_stade` est divisé d'autant, ce qui garde la base petite ;
- le passage à la France entière ne change rien au code : le département reste un paramètre, il faut seulement une base plus grande (3,9 Go, §0).

#### 3.2 Le moteur phénologique est un module isolé

Le moteur est un **paquet Python pur**, hébergé dans le dépôt **`jimmy-data`** (décision C4 du 03/12/2026) : il ne sera pas recopié dans le dépôt de l'application. Il ne connaît ni Flask, ni PostgreSQL, ni l'API. Il reçoit une série (format E1 du contrat) et un référentiel, et il renvoie des faits ou la trace d'un cycle (contrat, E5 et E6).

Conséquences :
- **testable seul** avec pytest et des séries synthétiques, sans base ni réseau ;
- **une seule implémentation** des règles de noteConception §3 à §5, utilisée par le précalcul et, plus tard, par la vue « saison simulée » ;
- DEV et DATA travaillent en parallèle : DATA développe le moteur sur l'échantillon de séries, DEV développe l'application sur des faits d'exemple au bon format.

#### 3.3 Les tables de détail sont précalculées

`fact_semis` (score selon la date de semis) et `fact_stade` (déroulé phase par phase) sont produites par le précalcul, comme `fact_indicateur`. La page résultat ne fait que des `SELECT`. Au projet complet, seules la période libre et la saison simulée jour par jour (story 4.6) seront calculées à la demande, par Jimmy-Data.

#### 3.4 Service Jimmy-Data : notre propre API de données et de calcul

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
| `GET /evaluation` | Verdict, fenêtre et courbe de semis pour une **période libre** | JSON, mêmes champs que `fact_indicateur` et `fact_semis` | non, projet complet | à écrire (répond 501) |
| `GET /cycle` | Trace d'une **saison simulée** (année, puis zoom mois, semaine, jour) | JSON `TraceCycle` (contrat E6) | non, projet complet | à écrire |

**Dépôt séparé.** Jimmy-Data vit dans son propre dépôt (`jimmy-data`), à côté de celui de l'application. On ne mélange pas le code de production de l'application web avec les briques d'extraction et leurs centaines de Go de données. Les deux dépôts ne se parlent que par le contrat d'interface (E1 à E3) et par cette API. Chacun a son `docker compose` : l'application joint Jimmy-Data sur `JIMMY_DATA_URL`.

Règles :
- **les adaptateurs** convertissent unités, noms de variables et grilles. Tout ce qui sort est au format E1 ;
- **les séries sont stockées une fois**, en Parquet (compact, lecture rapide par point). Plus aucun appel externe après le téléchargement ;
- **un seul contrôle qualité pour toutes les sources** : bilan E3 par point × simulation × période, sans jamais corriger une valeur ;
- **une commune a un point par source**, car chaque source a sa grille (table de rattachement commune × source) ;
- **les réponses à la demande sont mises en cache** : même requête, même réponse, sans recalcul ;
- **sécurité** : paramètres validés contre la liste des points, des simulations et des cultures connus, limite de débit par client, clé d'accès partagée avec le site seul (à ajouter), pas de chemin de fichier construit à partir d'une saisie, accès en lecture seule aux séries.

**Hébergement (décision E6).** MVP : sur le poste de l'équipe, ou sur une machine dans le cloud, avec tout le stock de séries ; seul le client de chargement la joint. Projet complet : dans le cloud, à côté de la base, joignable par le site avec une clé.

Dans tous les cas, l'application reste utilisable sans le service : les périodes de 30 et 10 ans sont en base.

#### 3.5 Lecture multi-échelle

| Niveau | Où est la donnée |
|---|---|
| 30 ans (par défaut), avec détail par stade | Précalculé en base (`fact_indicateur`, `fact_semis`, `fact_stade`) |
| 10 ans | Précalculé en base, comme les 30 ans |
| Période libre (projet complet) | Service Jimmy-Data, `GET /evaluation` |
| 5 ans (projet complet) | À précalculer (décision C12) |
| 1 an, puis mois, semaine, jour (projet complet) | Service Jimmy-Data, `GET /cycle` |

Le contrat ne garantit le détail par stade que pour 30 ans. Il est stocké pour les 6 périodes tant que la place le permet.

### 4. Organisation du code

On garde la structure déjà en place dans le dépôt (factory Flask et blueprints). **Le moteur n'est plus dans ce dépôt** : il vit dans `jimmy-data` avec ses tests (décision C4) ; l'application ne lit que les faits précalculés. Les adaptateurs de données sont aussi dans Jimmy-Data (§3.4).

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
- **SQLite en développement.** `DevConfig` pointe sur `sqlite:///dev.db`, mais le schéma (`sql/`) utilise des fonctions propres à PostgreSQL (`percentile_disc` dans les vues, index partiels, expressions régulières dans les contraintes). Il faut aussi une base PostgreSQL en développement (locale ou AlwaysData), lue depuis `DATABASE_URL`. Il faut également ajouter `SQLAlchemy` (ou `Flask-SQLAlchemy`) et `psycopg` à `requirements.txt`, qui ne les contient pas encore.
- `requirements.txt` contient gunicorn, alors que le J1 prévoyait uWSGI sur AlwaysData. Les deux peuvent fonctionner : à vérifier sur AlwaysData et à noter dans ce document.

### 5. Pages et données lues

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

### 6. Faisabilité

| Contrainte | Estimation | Statut |
|---|---|---|
| Quota Open-Meteo | Le site n'appelle jamais Open-Meteo. Les séries sont téléchargées une fois par Jimmy-Data : celles du 77 (623 séries) et de la France (44 793) sont déjà en stock. DRIAS se télécharge en fichiers, sans quota (216 séries pour le 77). | Aucun appel à refaire. |
| Précalcul | Blé, Open-Meteo, France entière : 4,7 min (échantillon extrapolé). Le 77 en représente 1,4 % ; DRIAS ajoute 216 séries | MVP : quelques secondes. Hors serveur web. |
| Base | MVP : version compacte du 77, blé, Open-Meteo et DRIAS : quelques dizaines de Mo (estimé). France, 3 cultures, Open-Meteo : 3,9 Go (mesuré) | MVP dans 1 Go ; projet complet dans le cloud. |
| RAM serveur (256 Mo) | Flask et SQLAlchemy, sans calcul | Compatible. |
| Temps de page | `SELECT` indexés sur les clés de faits | Cible < 1 s par requête, < 3 s par page. |

### 7. Risques d'architecture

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

---

<a id="partie-2"></a>

# 2. Moteur phénologique, lecture multi-échelle et scoring

*Source : `docs/conception/noteConception.md`*

> SAÉ 3.01 « Climat & Cultures » · FLORA2050 · Groupe FA2 · J2
> Deux niveaux (`architecture.md` §0). **MVP** : le blé dans le 77 ; Open-Meteo (7 modèles, HighResMIP) et DRIAS (1 modèle, RCP 4.5 et RCP 8.5), jamais mélangés ; 30 et 10 ans précalculés. **Projet complet** : la France et les 10 cultures du référentiel ; 5 ans, période libre, saison simulée jour par jour ; toutes les sources et tous leurs modèles (Open-Meteo, DRIAS, NEX-GDDP). Au MVP, seulement les sources dont ses fonctionnalités ont besoin. Les tableaux marquent ce qui relève du projet complet.
> Ce document explique **comment** les résultats sont calculés et **pourquoi**. Les formats échangés entre pôles sont dans `contratInterface.md`. Le découpage technique est dans `architecture.md`.

---

### 1. Principes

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

### 2. Lecture multi-échelle : 30 ans d'abord, puis zoom

#### 2.1 Pourquoi 30 ans

Le climat d'une période mélange deux choses :
- **le signal** : le réchauffement, lent et régulier ;
- **la variabilité naturelle** : le hasard du temps qu'il fait, qui peut aligner plusieurs hivers doux ou plusieurs étés pourris sans lien avec le réchauffement.

Plus la période est courte, plus le hasard pèse. Pour la température annuelle, il domine les projections jusqu'à environ 15 ans, et plus longtemps encore pour la pluie, qui est plus chaotique. C'est pourquoi les études d'adaptation travaillent sur 30 ans, et c'est le niveau que l'application affiche en premier.

#### 2.2 Les niveaux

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

#### 2.3 Ne pas perdre l'utilisateur : une réponse, puis des couches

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

#### 2.4 Texte d'explication pour l'utilisateur

Ce texte va dans la page explicative et dans l'infobulle du badge :

> « Nous affichons d'abord le résultat sur 30 ans, parce qu'en climat une seule année ou une seule décennie peut être un coup de chance ou de malchance. Sur 30 ans et plusieurs modèles, ce hasard se compense et il reste la tendance due au changement climatique. Vous pouvez zoomer sur 10 ans, 5 ans, une période de votre choix, ou même suivre une saison simulée jour par jour pour comprendre le déroulé. Mais plus la période est courte, plus le résultat dépend du hasard. Une saison simulée montre ce qui *pourrait* arriver, pas ce qui *va* arriver. »

### 3. Vocabulaire

| Terme | Définition |
|---|---|
| **Stade** | Phase du cycle (levée, tallage, floraison, remplissage…), bornée par des codes BBCH |
| **Degrés-jours** | Chaleur accumulée : chaque jour ajoute des degrés-jours selon la méthode de la culture (`SIMPLE` : `max(0, t_moy − t_base)` ; `PLAFOND` et `MIN_MAX` : voir §4). **Le jour du semis n'en ajoute pas** : le premier jour compté est le lendemain. On passe au stade suivant quand le stade a accumulé ses `dj_passage`. |
| **Règle** | Condition climatique d'un stade, en deux niveaux : un test sur chaque jour, puis une limite sur l'ensemble du stade. Chaque règle appartient à une **famille** : `FROID`, `CHALEUR`, `EAU` ou `CYCLE`. |
| **Cycle** | Une simulation : un semis, dans une saison simulée, déroulé jusqu'à la récolte ou jusqu'à la mort de la culture |
| **Campagne** | Année du semis (décision du 17/12/2026 : un cycle appartient à une période par sa date de semis, quelle que soit la saison). |
| **Période** | Ensemble de campagnes consécutives : 30, 10 ou 5 ans, ou libre |
| **Simulation** | Une source × un modèle × un scénario (une ligne de `dim_modele`) |

### 4. Déroulé d'un cycle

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

### 5. Niveaux, score et profils

#### 5.1 Niveau d'une règle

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

#### 5.2 Score d'un cycle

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

#### 5.3 Date de semis, fenêtre et verdict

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

#### 5.4 Calibration : profils de score par culture

Les marges, les pénalités, les poids et les seuils de verdict sont **calibrés sur le passé**, culture par culture, sur **toute la France métropolitaine**.

1. **Climat réellement observé.** Un modèle climatique ne reproduit pas les vraies années : son « 2016 » n'est pas le vrai 2016. On fait donc tourner le moteur sur des **observations**, campagne par campagne, pour chaque département. La réanalyse SAFRAN de Météo-France couvre la France à 8 km, et c'est elle qui sert à corriger DRIAS (§8) : on calibre et on projette donc sur la même base. Licence Ouverte 2.0 (Météo-France), accès obtenu (§10).
2. **Rendements réellement observés.** On prend les rendements départementaux de Schauberger et al. (jusqu'en 2018) et de la Statistique agricole annuelle d'Agreste (ensuite), pour tous les départements où la culture occupe une surface significative. On retire leur tendance de long terme (progrès génétique, pratiques) pour garder **l'anomalie de chaque année**.
3. **Comparaison.** Pour chaque culture, on compare le score du moteur de chaque campagne et de chaque département à l'anomalie de rendement. Un bon réglage donne un score bas les années de mauvais rendement.
4. **Réglage.** On cherche, culture par culture, ce qui sépare le mieux les campagnes de perte (rendement au moins 10 % sous la tendance du département) des autres, mesuré par l'AUC avec des intervalles par rééchantillonnage des années. On cale en laissant de côté une année, puis un bloc de départements. Si l'AUC ne se distingue pas du hasard (cas du blé, `plan-calage-seuils-par-stade.md` §15), le score reste **indicatif**.
5. **Résultat.** Un **profil par culture**, enregistré dans `profil_score` avec la période et la zone de calibration. Par exemple, une culture qui perd du rendement surtout les années sèches prendra un poids `EAU` élevé.
6. **Contrôle.** Sur la référence 1991-2020, une culture bien implantée dans une région, comme le blé tendre dans le Bassin parisien, doit sortir `VIABLE`.

> Limite à assumer : une partie des mauvaises années vient de causes que le moteur ne voit pas (maladies, excès d'eau, pratiques). La calibration vise donc l'**ordre** des années, pas les quintaux.

#### 5.5 Validation des dates de stades

Deuxième contrôle, indépendant du score : **les stades tombent-ils au bon moment de l'année ?** Climadiag Agriculture simule des dates de stades pour le blé et le maïs à partir d'une commune et d'une date de semis. On place notre moteur dans les mêmes conditions et on compare. Si Climadiag met la floraison du blé fin mai et nous mi-avril, nos `dj_passage` ou notre `t_base` sont faux. On corrige le référentiel **avant** la calibration du score. Climadiag sert de témoin, jamais de source.

### 6. Données manquantes

- La complétude se calcule **règle par règle**. Une règle est évaluable si au moins 93 % des jours de son stade ont toutes ses variables ; « avec réserve » de 86 à 92 % ; non évaluable en dessous. Un **stade** est évaluable si **toutes** ses règles le sont (c'est sa règle la moins complète qui décide).
- Un **cycle** est non évaluable si l'un de ses stades l'est **avant** que la culture ne soit morte.
- La complétude d'une règle se compte sur les jours où **toutes** ses variables sont présentes.
- Si `t_min > t_max`, le jour est **incohérent** : `t_min`, `t_max` et `t_moy` de ce jour sont traitées comme **manquantes**, et l'anomalie est comptée. Elles n'apportent aucun degré-jour et baissent la complétude des règles qui les utilisent (tests T10).
- Si `t_min` et `t_max` sont cohérentes mais que `t_moy` est absente ou sort de `[t_min ; t_max]`, le moteur prend `(t_min + t_max) / 2` pour ce jour et compte l'anomalie (T07).
- Un jour **sans la température nécessaire** (absent, ou devenu manquant ci-dessus) n'apporte **aucun degré-jour** : on n'extrapole pas (T11). `SIMPLE` et `PLAFOND` ont besoin de `t_moy`, `MIN_MAX` de `t_min` et `t_max`.

### 7. Paramètres (`param_calcul`)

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

### 8. Sources de données climatiques

#### 8.1 Comparatif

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

#### 8.2 « Le même modèle des deux côtés » : impossible, et comment on s'en protège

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

#### 8.3 Pourquoi viser les sources téléchargeables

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

### 9. Autres limites et pistes

#### 9.1 Gel radiatif et échelle

Le `t_min` d'une maille n'est pas la température au niveau de la plante. Par nuit claire et sans vent, l'air au ras du sol devient nettement plus froid qu'à 2 m.

Ce qui nous protège en grande partie : **les seuils agronomiques sont exprimés « sous abri »**, c'est-à-dire à 2 m, la même hauteur que le `t_min` des modèles. Par exemple, une journée à −4 °C à −5 °C peut endommager les épis d'une céréale qui a dépassé le stade épi 1 cm (ARVALIS). **Point à vérifier source par source** : la page ARVALIS ne précise pas « sous abri ».

**Règle de sourcing** : un seuil de gel n'entre dans le référentiel que s'il est exprimé sous abri, ce qui doit être noté dans `source_ref`.

Restent l'écart entre une maille et une parcelle (bas-fonds, combes), et les nuits radiatives elles-mêmes. Piste : NEX-GDDP fournit aussi le vent et le rayonnement infrarouge descendant au pas journalier, de quoi construire un indicateur de « nuit propice au gel radiatif ».

#### 9.2 Sol, variétés, irrigation

| Élément | Donnée | Usage | Priorité |
|---|---|---|---|
| **Sol** | Carte de la réserve utile en eau issue de la Base de données géographique des sols de France (INRAE, 1/1 000 000, classe dominante par unité de sol) | **Bilan hydrique par stade** : réserve du sol + pluie − évapotranspiration (formule de Hargreaves : température min/max et latitude). Le stress `EAU` devient un vrai déficit hydrique au lieu d'un simple cumul de pluie. Chaque point de grille reçoit la réserve utile des sols agricoles de sa maille. | **Haute** |
| **Variétés** | Groupes de précocité (Arvalis, Terres Inovia) | Un jeu de `dj_passage` par précocité, donc une variété précoce et une tardive à comparer | Moyenne |
| **Irrigation** | Pas de donnée parcellaire simple | Un mode « irrigué » qui désactive les règles `EAU`, présenté comme **option d'adaptation** (F8) et non comme un état réel | Basse |

### 10. Points à vérifier

- [x] Fin réelle de la plage Open-Meteo : **2050-12-31 pour 6 modèles sur 7**, *constaté par nos requêtes le 28/11 (T14)* ; **la documentation d'Open-Meteo indique `until 2050-01-01`** : à revérifier avant chaque précalcul ; `EC_Earth3P_HR` s'arrête au **2050-01-01**. Conséquence : on garde l'horizon 2041-2050 ; pour EC_Earth3P_HR il est `AVEC_RESERVE` (90,5 %) et 2046-2050 est `NON_EVALUABLE` (vérifié par `verifier_couverture`, Jimmy-Data `plans-action.md` 1.4 et 1.11).
- [x] Les 7 modèles Open-Meteo répondent tous au format attendu : 7 modèles × 6 399 points = 44 793 séries, 0 erreur. Deux réserves à trancher par DATA : `FGOALS_f3_H` (0,19 % de jours incohérents, `t_min > t_max`) et `EC_Earth3P_HR` (fin 2050-01-01), voir `transmission-data.md` de Jimmy-Data.
- [~] DRIAS-2020 : format **NetCDF et non CSV** (grille 12 × 17 sur le 77, `K` et `kg.m-2.s-1`, conforme à l'adaptateur) ; limite : **une seule requête de données quotidiennes par commande**, livraison en zip ; ALADIN63 RCP4.5 et RCP8.5 importés pour la France. **Conditions d'utilisation : non relevées**, à lire sur le portail avant publication.
- [~] NEX-GDDP-CMIP6 : volume mesuré pour la France, 5 modèles × 2 scénarios = 37 Go (22 Go de séries + 15 Go de brut effaçable), environ 1 h par simulation ; 30 modèles et 59 simulations importés depuis. **Licence** : les fichiers annoncent CC-BY-SA 4.0 (trois sur quatre) ou CC-BY 4.0 ; le registre AWS indique **CC0** (depuis septembre 2022, d'après l'audit du 03/12, à relire sur le registre). Dans le doute, on cite NASA NEX-GDDP-CMIP6 et les modèles CMIP6 utilisés, ce qui satisfait aussi CC-BY.
- [x] Accès aux observations et aux rendements : SAFRAN « SIM quotidienne » (Météo-France, Licence Ouverte 2.0), 9 892 points, 1990-2025 ; Agreste SAA départemental, blé, maïs, colza et tournesol, **2010-2025** (aucun fichier départemental plus ancien trouvé ; avant 2019, le calage utilise Schauberger et al. 2022 et comble ses trous avec Agreste). Contours : IGN Admin Express, **Licence Ouverte 2.0**. Sources à citer sur l'application (page « Sources et licences », mentions exactes : « Source : Météo-France », « IGN – Admin Express », Open-Meteo et CMIP6).
- [ ] Stades, `dj_passage` et règles par stade sourcés pour le blé tendre d'hiver et le maïs grain, avec des seuils de gel sous abri. **Ouvert** : un référentiel candidat existe (`sql/04_referentiel_candidat.sql`, fichiers plante STICS 10.5.0) mais toutes ses lignes sont `est_test = true`, `seuil_stade` est « calculé, non sourcé », et `methode_dj` est renseignée **par culture** (blé `PLAFOND`, maïs `MIN_MAX`, tournesol `SIMPLE`, voir §4), à confirmer par DATA. Reste à sourcer : `seuil_stade`, la relecture par une personne, et les stades du blé.
- [x] Carte de réserve utile : carte à 90 m en mm (Román Dobarco et al., doi 10.15454/9IRARJ, Licence Ouverte 2.0), préférée à la carte par classes BDGSF ; passage à la commune puis au point par `reserve_utile_commune.csv` et `reserve_utile_point_<SOURCE>.csv`. Limites : 360 communes sans valeur (toute la Corse) ; moyenne sur tous les sols, pas seulement agricoles.

---

<a id="partie-3"></a>

# 3. Contrat d'interface DEV ↔ DATA

*Source : `docs/conception/contratInterface.md`*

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

### 1. Parties et échanges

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

### 2. Conventions communes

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

### 3. E1 · Séries climatiques (DEV → DATA)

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

### 4. E2 · Points et communes (DEV → DATA)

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

### 5. E3 · Bilan de complétude (DEV → DATA)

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

### 6. E4 · Référentiel phénologique (DATA → DEV)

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

### 7. E5 · Résultats (DATA → DEV)

#### 7.1 Tables de faits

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

#### 7.2 Vues de restitution

| Vue | Colonnes garanties | Usage |
|---|---|---|
| `v_verdict_commune` | `code_insee`, `id_culture`, `id_horizon`, `source_donnees`, `scenario`, `verdict`, `n_modeles`, `n_modeles_accord`, `score_min`, `score_max`, `fenetre_min_debut`, `fenetre_max_fin` | Carte et détail commune |
| `v_verdict_departement` | `code_dept`, `id_culture`, `id_horizon`, `source_donnees`, `scenario`, `verdict`, `n_communes`, `part_communes` | Bilan départemental |

Les vues ne portent que sur les simulations `dim_modele.retenu = true`, et lisent chaque commune par le point de **la source du modèle** (`rattachement_commune`). DEV ne recalcule jamais une synthèse entre modèles : il lit les vues. Une synthèse porte toujours sur **une source et un scénario** : DEV affiche les deux à côté du verdict, et ne présente jamais côte à côte deux scénarios sans les nommer.

#### 7.3 Badge de fiabilité

DEV affiche toujours un badge de fiabilité calculé à partir de la durée de la période :

| Durée | Badge |
|---|---|
| ≥ 30 ans | Robuste |
| 10 à 29 ans | Indicatif |
| 2 à 9 ans | Fragile |
| 1 an ou moins (saison simulée, mois, semaine, jour) | Illustration |

Le nombre de saisons simulées (années × simulations) est affiché à côté du badge.

### 8. E6 · Module de calcul (DATA → DEV)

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

### 8 bis. E7 · API Jimmy-Data (DATA → DEV, v2.3 proposée)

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

### 9. Responsabilités en cas d'écart

| Problème | Qui corrige |
|---|---|
| CSV hors format (séparateur, unités, dates, doublons) | DEV |
| Série incomplète ou incohérente | DEV la signale dans E3, DATA décide de son exploitabilité |
| Valeur de référentiel fausse ou mal sourcée | DATA |
| Fait incohérent avec le référentiel | DATA |
| Affichage d'un fait non conforme au tableau du §7.1 | DEV |

---

<a id="partie-4"></a>

# 4. Maquettes IHM et spécification des écrans

*Source : `docs/conception/maquettes-ihm.md`*

> SAÉ 3.01 · Groupe FA2 · J2 · 11/12/2026
> Maquettes : `docs/conception/maquettes/index.html` (ouvrir dans un navigateur). Elles sont tirées des écrans réels
> du site en ligne, puis annotées ; `construire.py` les régénère.

### 1. Démarche

La maquette du J1 (`02-J1-Analyse/4-Maquette`, PDF et HTML interactif) a servi de cible. Au J2, les écrans existent
dans l'application : la maquette finalisée est donc **l'écran réel enregistré en HTML**, avec des repères numérotés
et un panneau de notes. Cela prouve que chaque maquette est réalisable avec l'architecture retenue (Flask, gabarits
Jinja, une feuille de style, SVG généré côté serveur, aucun framework JavaScript) : elle en sort.

### 2. Carte des écrans

| Code | Écran | Route | Rôle | Compte |
|---|---|---|---|---|
| E01 | Accueil et recherche | `/` | Chercher une commune (nom ou INSEE) ou partir d'une culture | Non |
| E01b | Résultats | `/?q=` | Choisir la commune ; un seul résultat mène directement à E03 | Non |
| E02 | Département | `/departement/<dept>` | Répartition des verdicts, carte, tableau des communes | Non |
| E03 | Fiche commune | `/commune/<insee>` | Verdict, fiabilité, fourchette entre modèles, courbe de semis, déroulé des stades, climat | Non |
| E04 | Fiche culture | `/culture/<id>` | Stades, règles, seuils et sources | Non |
| E05 | Sources et licences | `/sources` | Attribution des données | Non |
| E06 | Connexion, inscription, mot de passe oublié | `/compte/…` | Accès au compte | — |
| E07 | Mon compte | `/compte/` | Favoris, export, changement d'e-mail ou de mot de passe, suppression | Oui |
| E08 | Confidentialité | `/confidentialite` | Information RGPD | Non |

Navigation : E01 → E01b → E02 ou E03 ; E02 → E03 ; E03 → E04, et favori → E07. L'en-tête mène partout à E01, E05,
E06 (ou E07) ; le pied de page à E05 et E08.

### 3. Formulaires

| Écran | Champs | Contrôles |
|---|---|---|
| E01 | Commune ou code INSEE | 2 caractères au moins ; recherche par préfixe, `%` et `_` neutralisés |
| E02, E03 | Culture (liste), période (liste) | Valeurs prises dans la base ; choix gardés dans l'URL (`?culture=&horizon=`) ; culture ou période inconnue → « aucun résultat », pas d'erreur |
| E03 | Date de semis (clic sur un point de la courbe) | `?semis=<jour>` |
| E06 | E-mail, mot de passe | CSRF ; même message pour e-mail inconnu et mauvais mot de passe ; 6ᵉ essai refusé |
| E06b | E-mail, mot de passe | 12 caractères variés ou 14 ; adresse déjà prise refusée sans le dire |
| E07 | Nouvel e-mail, mots de passe, suppression | Mot de passe actuel exigé pour chaque action sensible |

### 4. Restitution et incertitude

- **Verdict** : couleur + icône + mot (✔ Viable, ⚠ À risque, ✖ Non viable, ? Non évaluable). La couleur n'est jamais seule.
- **Fourchette** : « n modèles sur 7 », meilleur score « de … à … », part des saisons récoltées « de … à … % » ;
  sur la courbe, une bande du modèle le plus pessimiste au plus optimiste autour de la médiane.
- **Fiabilité** : badge selon la durée de la période (contrat §7.3) : Robuste (≥ 30 ans), Indicatif (10 à 29),
  Fragile (2 à 9), Illustration (1 an). Neutre en couleur ; la phrase d'accord entre modèles est au survol et en texte
  pour les lecteurs d'écran.
- **Lecture en couches** sur E03 : couche 0 bilan de toutes les cultures, couche 1 verdict, couche 2 déroulé des stades,
  détail par modèle replié.
- **Avertissements** : ce que le verdict ne prend pas en compte (eau, gel, chaleur sans seuil sourcé), point de grille
  éloigné de plus de 7 km.

### 5. Accessibilité (visée WCAG 2.1 AA)

Lien d'évitement ; `lang="fr"` ; titres hiérarchisés et sections nommées (`aria-labelledby`) ; libellés liés aux
champs ; tableaux avec `scope` ; graphiques SVG `role="img"` avec description, et toujours un tableau équivalent
(carte → tableau des communes) ; messages d'état `role="status"` ; focus visible au clavier ; mise en page fluide.
Les contrôles à la main sont dans le plan de tests (§8, M-5 à M-9).

### 6. MVP et projet complet

Les écrans sont ceux du site en ligne. Pour le MVP (`architecture.md` §0) :
- E01, E02, E03 : la culture proposée est le blé, et le département est le 77 ;
- carte : elle garde la forme de la France ; seul le 77 est coloré et cliquable, les autres départements sont grisés avec la mention « pas encore calculé » ;
- E02, E03 : un choix de la source et du scénario, nommé en clair : « Open-Meteo, HighResMIP (7 modèles) », « DRIAS, RCP 4.5 », « DRIAS, RCP 8.5 ». Avec DRIAS, la fourchette « n modèles sur 7 » est remplacée par « un seul modèle » ;
- toutes les données affichées viennent de la base : aucune page n'appelle l'API Jimmy-Data ;
- pied de page et E05 : « Données climatiques : Open-Meteo.com, à partir du programme CMIP6, servies par notre API Jimmy-Data ». La mention d'Open-Meteo est l'attribution exigée par sa licence (CC BY 4.0) : elle reste. Quand DRIAS est affiché, sa mention s'ajoute : « DRIAS, données Météo-France, CERFACS, IPSL ».

Projet complet : choix de la culture parmi les 10 du référentiel, toute la France (tous les départements de la carte actifs), toutes les sources et tous leurs modèles (NEX-GDDP en plus) ; sur E03, la courbe climatique de la commune, la période libre et la saison simulée jour par jour, servies en direct par l'API Jimmy-Data (avec un message si elle ne répond pas).

### 7. Évolutions après le J2

- Carte du département : fond des contours communaux (aujourd'hui un point par commune).
- Comparaison de deux périodes côte à côte sur E03.
- Recherche avec suggestions pendant la saisie (`/api/communes` existe déjà).

---

<a id="partie-5"></a>

# 5. Données personnelles (RGPD)

*Source : `docs/conception/rgpd.md`*

> SAÉ 3.01 · Groupe FA2 · J2 · Tâche T21
> Périmètre : le compte utilisateur et les favoris (F9, après MVP), et tout ce que l'application conserve sur un visiteur. Ce document est à valider en équipe avant le développement de F9.

### 1. Principe directeur

**L'application est entièrement utilisable sans compte.** Le compte ne sert qu'à retrouver ses favoris. On collecte donc le **strict minimum** pour ce service, et rien d'autre.

### 2. Données personnelles traitées

| Donnée | Pourquoi | Obligatoire | Où | Durée de conservation |
|---|---|---|---|---|
| Adresse e-mail | Identifiant de connexion, réinitialisation du mot de passe | Oui (pour un compte) | `utilisateur.email` | Tant que le compte existe |
| Empreinte du mot de passe | Authentification | Oui | `utilisateur.mdp_hash` (argon2id) | Tant que le compte existe |
| Favoris (commune, culture, période, nom donné) | Le service demandé | Non | `favori` | Tant que le compte existe |
| Date de création, date de dernière connexion | Gérer les comptes inactifs | Oui | `utilisateur` | Tant que le compte existe |
| Jeton de réinitialisation du mot de passe | Mot de passe oublié | Temporaire | `reinitialisation` (empreinte du jeton seulement) | 1 heure, puis supprimé |
| Cookie de session | Rester connecté | Si connecté | Navigateur | Fin de session ou déconnexion |
| Journaux techniques de l'hébergeur (adresse IP, date, page) | Sécurité, diagnostic | Automatique | AlwaysData | Selon l'hébergeur, à vérifier |

**Ce qu'on ne collecte pas** : nom, prénom, téléphone, adresse, profession, localisation de l'appareil, données de navigation à des fins de mesure d'audience ou de publicité.

> La commune et la culture d'un favori ne sont pas des données sensibles, mais elles disent quelque chose de l'utilisateur (par exemple l'emplacement probable de son exploitation). Elles sont donc traitées comme des données personnelles.

### 3. Base légale et finalités

| Traitement | Finalité | Base légale (art. 6 RGPD) |
|---|---|---|
| Compte et favoris | Permettre à l'utilisateur de retrouver ses vues | Exécution du service demandé par l'utilisateur (6.1.b) |
| Réinitialisation du mot de passe | Récupérer l'accès au compte | Exécution du service (6.1.b) |
| Journaux techniques | Sécurité de l'application | Intérêt légitime (6.1.f) |

Il n'y a aucune finalité commerciale, aucune revente, aucun profilage et aucun transfert hors de l'Union européenne prévus. AlwaysData, hébergeur français, est le **sous-traitant** de l'hébergement : localisation des données à vérifier et à mentionner.

**À compléter avant la mise en ligne (article 28 du RGPD)** : (1) le **responsable de traitement** (l'équipe, l'IUT ?) à nommer ; (2) le **contrat ou les conditions de sous-traitance** d'AlwaysData à référencer (les conditions générales du service, à relire) ; (3) la **durée de conservation des journaux techniques** de l'hébergeur ; (4) ~~la longueur minimale du mot de passe~~ : fixée, voir §5.

**Délégué à la protection des données (DPO) : aucun, décidé le 17/12/2026.** L'article 37 du RGPD ne l'impose qu'aux organismes publics, aux traitements qui suivent des personnes à grande échelle et aux données sensibles à grande échelle ; un site qui ne garde qu'un e-mail et des favoris n'entre dans aucun de ces cas. **Référents RGPD : le pôle DATA (Lord, Simon et Wesley)**, décidé le 17/12/2026 : ils vérifient que le site reste conforme à ce document et répondent aux demandes des utilisateurs. Restent à fixer : le responsable de traitement (point 1) et l'adresse de contact affichée sur la page Confidentialité.

**API Jimmy-Data** : au MVP, seule la commande de chargement l'appelle ; elle ne reçoit aucune donnée d'internaute. Au projet complet, le site l'appellera : elle garde l'adresse IP de l'appelant (le site) une minute en mémoire pour limiter le débit, puis l'oublie, et n'écrit aucun journal de requêtes.

**Projet complet (décision E6, [`architecture.md` §0](#partie-1))** : la base, comptes compris, passera chez un fournisseur cloud. Avant ce passage : région en France ou dans l'Union européenne, conditions de sous-traitance du fournisseur référencées, registre (§11) et page Confidentialité mis à jour.

**Décision E1 rectifiée le 10/12/2026** : AlwaysData reste l'hébergeur de l'application et de la base (comptes, favoris, faits précalculés, seuils). Seule l'API Jimmy-Data tourne en local, et elle ne traite aucune donnée personnelle. La page Confidentialité de l'application le dit.

### 4. Cookies

- **Un seul cookie : le cookie de session Flask**, strictement nécessaire à la connexion. Il est exempté de consentement : **pas de bandeau cookies**.
- **Aucun outil de mesure d'audience, aucun traceur tiers.** Si l'équipe en ajoute un plus tard, la question du consentement se repose.
- **Cartes et polices.** Les tuiles OpenStreetMap et les polices doivent être servies sans dépôt de traceur. Les polices sont auto-hébergées (Inter), plutôt que chargées depuis un service tiers qui verrait l'adresse IP des visiteurs.

### 5. Sécurité

| Mesure | Détail |
|---|---|
| Mot de passe | Haché avec **argon2id** (paquet `argon2-cffi`), jamais stocké ni journalisé en clair. Longueur (fixée le 04/12/2026, `app/comptes.py`) : **12 caractères avec majuscules, minuscules, chiffres et caractères spéciaux, ou 14 caractères avec majuscules, minuscules et chiffres**, soit environ 80 bits d'entropie, d'après la recommandation de la CNIL (délibération 2022-100, <https://www.cnil.fr/fr/mots-de-passe-une-nouvelle-recommandation-pour-maitriser-sa-securite>, lien testé le 04/12). |
| Messages de connexion | Toujours « e-mail ou mot de passe incorrect », jamais « ce compte n'existe pas », pour ne pas révéler quels e-mails sont inscrits. Même règle pour « mot de passe oublié ». |
| Tentatives de connexion | Limitées (par exemple 5 essais, puis attente croissante), pour freiner la force brute. |
| Jeton de réinitialisation | Aléatoire (`secrets.token_urlsafe`), à usage unique, valable 1 heure. **Seule son empreinte est stockée.** |
| Cookie de session | `HttpOnly`, `Secure`, `SameSite=Lax`. Nouvel identifiant de session à la connexion. |
| Formulaires | Jeton CSRF (Flask-WTF) sur tous les formulaires qui modifient des données. |
| Transport | HTTPS uniquement (certificat AlwaysData). |
| Secrets | `SECRET_KEY`, `DATABASE_URL` et la clé API dans `.env`, hors Git. |
| Droits en base | L'application ne lit et n'écrit que les tables du compte. Les tables de résultats sont en lecture seule pour elle (rôle `flora_web`). |
| Requêtes | SQLAlchemy, paramètres liés uniquement. |

### 6. Droits des personnes

| Droit | Mise en œuvre | Story |
|---|---|---|
| Information | Page « Confidentialité » liée dans le pied de page et sur le formulaire d'inscription (§8) | 9.1 |
| Accès et portabilité | Bouton « Télécharger mes données » : un fichier JSON avec l'e-mail, les dates et les favoris | 9.6 |
| Rectification | Modifier son e-mail et son mot de passe | 9.4 |
| Effacement | Bouton « Supprimer mon compte », avec confirmation par mot de passe. Suppression **immédiate et définitive** du compte, de ses favoris et de ses jetons, par cascade. | 9.5 |
| Opposition, limitation | Sans objet en pratique : il suffit de supprimer son compte. Contact de l'équipe indiqué dans la page Confidentialité. | – |

**Vues partagées et effacement.** Le résultat d'une vue mise en favori est stocké une seule fois dans `vue_partagee`. Ce résultat ne contient **aucune donnée personnelle** : c'est un calcul pour une commune, une culture et une période. Il n'est relié à personne. Supprimer un compte supprime les **favoris**, qui sont les pointeurs, mais pas la vue partagée. Elle reste utile aux autres et ne permet pas de retrouver qui l'a consultée.

### 7. Comptes inactifs

Un compte sans connexion depuis **2 ans** (choix de l'équipe, à valider) est supprimé. Un e-mail de prévenance est envoyé 30 jours avant. Cette règle passe par une tâche planifiée ; pour la SAÉ, un script lancé à la main suffit.

### 8. Information des utilisateurs

Il faut une page **Confidentialité**, accessible depuis le pied de page, qui indique :
- qui est responsable du traitement : l'équipe du projet pédagogique, avec un contact ;
- les données collectées, pourquoi, et combien de temps (§2, §3) ;
- l'hébergeur et le lieu d'hébergement ;
- l'absence de cookie autre que la session (§4) ;
- comment exercer ses droits (§6) et la possibilité de saisir la CNIL.

Le formulaire d'inscription rappelle en une ligne : « Seuls votre e-mail et vos favoris sont conservés. Vous pouvez supprimer votre compte à tout moment. »

### 9. Tables du compte (proposition)

```sql
CREATE TABLE utilisateur (
    id_utilisateur   SERIAL       PRIMARY KEY,
    email            VARCHAR(254) NOT NULL UNIQUE,
    mdp_hash         TEXT         NOT NULL,                 -- argon2id
    date_creation    TIMESTAMP    NOT NULL DEFAULT now(),
    derniere_connexion TIMESTAMP
);
CREATE TABLE vue_partagee (                                   -- aucune donnée personnelle
    id_vue           SERIAL       PRIMARY KEY,
    code_insee       VARCHAR(5)   NOT NULL REFERENCES dim_commune (code_insee),
    id_culture       SMALLINT     NOT NULL REFERENCES dim_culture (id_culture),
    id_horizon       SMALLINT     NOT NULL REFERENCES dim_horizon (id_horizon),
    source_donnees   VARCHAR(20)  NOT NULL,                  -- une synthèse = une source × un scénario
    scenario         VARCHAR(10)  NOT NULL,
    resultat         JSONB        NOT NULL,
    date_calcul      TIMESTAMP    NOT NULL DEFAULT now(),
    UNIQUE (code_insee, id_culture, id_horizon, source_donnees, scenario)
);
CREATE TABLE favori (
    id_utilisateur   INTEGER      NOT NULL REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    id_vue           INTEGER      NOT NULL REFERENCES vue_partagee (id_vue),   -- pas de cascade : la vue reste
    nom              VARCHAR(80),
    date_ajout       TIMESTAMP    NOT NULL DEFAULT now(),
    PRIMARY KEY (id_utilisateur, id_vue)
);
CREATE TABLE reinitialisation (
    jeton_hash       CHAR(64)     PRIMARY KEY,               -- SHA-256 du jeton, jamais le jeton
    id_utilisateur   INTEGER      NOT NULL REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    expire_le        TIMESTAMP    NOT NULL
);
```

### 10. Tests RGPD (résultats attendus)

| # | Cas | Attendu |
|---|---|---|
| 1 | Inscription | `mdp_hash` commence par `$argon2id$`, le mot de passe n'apparaît ni en base ni dans les logs |
| 2 | Connexion avec un e-mail inconnu | Même message et même code HTTP qu'avec un mauvais mot de passe |
| 3 | 6 tentatives ratées de suite | La 6ᵉ est refusée avant même la vérification du mot de passe |
| 4 | Export de mes données | Le JSON contient l'e-mail, les dates et les favoris, et **aucune** empreinte de mot de passe ni jeton |
| 5 | Suppression du compte | Plus aucune ligne dans `utilisateur`, `favori` ni `reinitialisation` pour cet utilisateur. La `vue_partagee` existe toujours. |
| 6 | Jeton de réinitialisation utilisé deux fois | Le 2ᵉ usage est refusé |
| 7 | Jeton de plus d'une heure | Refusé |
| 8 | Formulaire sans jeton CSRF | Refusé (HTTP 400) |
| 9 | Cookies déposés à la première visite, sans connexion | Aucun cookie autre que celui de session |
| 10 | Navigation complète sans compte | Toutes les pages du MVP fonctionnent |

### 11. Registre des traitements (fiche)

| Rubrique | Contenu |
|---|---|
| Traitement | Comptes utilisateurs et favoris de FLORA2050 |
| Responsable | Équipe FA2, projet pédagogique SAÉ 3.01, IUT de Créteil-Vitry |
| Finalité | Permettre à un utilisateur de retrouver ses vues favorites |
| Personnes concernées | Utilisateurs qui créent un compte |
| Données | E-mail, empreinte du mot de passe, favoris, dates de création et de dernière connexion |
| Destinataires | L'équipe projet. Sous-traitant : AlwaysData (hébergement). |
| Transferts hors UE | Aucun (à confirmer avec l'hébergeur) |
| Durée | Jusqu'à la suppression du compte, ou 2 ans d'inactivité |
| Sécurité | §5 |

### 11. Mise en œuvre (04/12/2026)

Branche `dev` du dépôt application (fusion `696aaf1`). Fichiers : `sql/05_comptes.sql`, `app/comptes.py`, `app/templates/compte/`, `app/templates/main/confidentialite.html`. Les tests 1 à 10 du §10 sont dans `tests/test_comptes.py`. Ils passent sur un PostgreSQL jetable (`python scripts/tester_avec_pgserver.py`).

| Point | État |
|---|---|
| argon2id, message générique, 6e essai refusé (attente qui double), jeton haché d'une heure à usage unique, CSRF, cookie HttpOnly et SameSite=Lax (Secure en production) | fait, testé |
| Export JSON, changement d'e-mail et de mot de passe, suppression par cascade (les vues partagées restent) | fait, testé |
| Aucun cookie sans compte (test 9), site entier sans compte (test 10) | fait, testé, et vérifié sur la base France |
| Échecs de connexion : empreinte SHA-256 de l'e-mail, ni adresse ni IP | fait (`echec_connexion`) |
| Purge des comptes inactifs depuis 2 ans | `flask --app "app:create_app()" comptes-inactifs`, à planifier |
| E-mail de réinitialisation et de prévenance avant purge | **non branché** (pas de serveur d'envoi) |
| Alternative en tableau à la carte (accessibilité) | fait : la page département liste les communes et leurs verdicts dans un tableau |
| Responsable de traitement, journaux de l'hébergeur | à compléter (voir §3) ; hébergeur : AlwaysData (E1 rectifiée le 10/12) |

---

<a id="partie-6"></a>

# 6. Plan de tests

*Source : `docs/conception/plan-de-tests.md`*

> SAÉ 3.01 · Groupe FA2 · J2 · 11/12/2026
> Rassemble tous les tests du projet : ce que chacun vérifie, où il se trouve, et s'il tourne seul (CI) ou à la main.

### 1. Stratégie

| Niveau | Ce qu'on vérifie | Outil | Quand |
|---|---|---|---|
| Données d'entrée (E1, E2) | Le format du contrat d'interface et les cas limites | pytest, sans base | À chaque PR (CI) |
| Calcul (pôle DATA) | Moteur phénologique, seuils, bilan hydrique, qualité des séries | pytest, dépôt `jimmy-data` | Avant chaque fusion du dépôt data |
| Base de données | Schéma, contraintes, vues, requêtes des pages | pytest + scripts SQL | CI (pytest) ; scripts SQL à la main |
| Pages | Chaque écran répond et affiche ce qu'il doit | pytest (client Flask) | À chaque PR (CI) |
| RGPD et sécurité | Comptes, mots de passe, jetons, CSRF, cookies, export, suppression | pytest | À chaque PR (CI) |
| Déploiement | Le site en ligne répond après chaque mise en production | GitHub Actions (`deployer.yml`) | À chaque fusion dans `main` |
| Recette | Parcours d'un utilisateur, accessibilité | À la main, grille §8 | Avant chaque jalon |

**Règle** : une PR vers `dev` ne peut être fusionnée que si la CI est verte. La CI (`ci.yml`) crée un PostgreSQL vide, applique toutes les migrations (`scripts/migrer.py`), vérifie qu'une deuxième passe n'a « rien à appliquer », puis lance `pytest tests`.

Les valeurs agronomiques des jeux de test sont **fictives** (`est_test = true`) : un test vérifie un calcul, pas la vérité agronomique.

### 2. Données d'entrée : contrat E1 et cas limites

Fichier : `tests/test_echantillon_e1.py`. Jeux : `docs/contrat/echantillon_E1/` (Melun 2049, 4 modèles) et `docs/contrat/echantillon_E1/cas_limites/` (résultats attendus dans `attendus.md`).

| # | Cas | Attendu | Auto |
|---|---|---|---|
| E1-1 | Chaque série de l'échantillon | En-tête, séparateur `;`, nom de fichier conforme au contrat v2.2, une ligne par jour | ✅ |
| E1-2 | Jours de gel de Melun 2049 | Gel (t_min ≤ 0) / gel fort (≤ −2) : 8/0, 34/17, 38/21, 21/6 selon le modèle | ✅ |
| E1-3 | Valeur manquante (`t_min` ou `t_max` vide) | Le jour est manquant (§8) et ne compte jamais comme gel : 2/1 | ✅ |
| E1-4 | Jour pile au seuil (0.00, −0.00, 0.01) | Gel inclusif : 0.00 et −0.00 comptent, 0.01 non : 6/3 | ✅ |
| E1-5 | Valeurs aberrantes (kelvins, t_min > t_max) | Le jour incohérent est écarté : 3/1 | ✅ |
| E1-6 | Année sans gel, bissextile (2048, 366 jours) | 0/0, 29 février compris | ✅ |
| E1-7 | `attendus.md` et fichiers sur disque | Les deux listes sont identiques | ✅ |

Fichier : `tests/test_import_e2.py` (import des faits précalculés E2).

| # | Cas | Attendu | Auto |
|---|---|---|---|
| E2-1 | Fichier conforme | Lu sans erreur | ✅ |
| E2-2 | Point absent de la grille | Refusé | ✅ |
| E2-3 | Deux sources mélangées dans un fichier | Refusé | ✅ |
| E2-4 | Code INSEE de Corse (2A, 2B) / invalide | Accepté / refusé | ✅ |
| E2-5 | Vérification sans base | Possible (mode `--verifier`) | ✅ |
| E2-6 | Chargement rejoué deux fois | Même résultat, pas de doublon | ✅ |
| E2-7 | Même `id_point` dans deux sources | Refusé | ✅ |
| E2-8 | Modèles NEX et DRIAS | Rattachés à la bonne source | ✅ |

### 3. Calcul (dépôt `jimmy-data`)

Dossier : `jimmy_data/tests/` (298 tests, 1 ignoré, au 11/12/2026). Lancement : `python -m pytest -q`.

| Fichier | Vérifie |
|---|---|
| `test_moteur.py`, `jeu_test_moteur/` | Moteur phénologique : stades, degrés-jours, verdict par culture sur un jeu à résultats connus |
| `test_seuil_jour.py`, `test_jours_toleres.py` | Seuils inclusifs, nombre de jours tolérés avant de dégrader le verdict |
| `test_bilan_hydrique.py` | Bilan hydrique et réserve utile |
| `test_qualite.py` | Règles du §8 : jours manquants, incohérents, séries trop courtes |
| `test_referentiel.py`, `test_preparer_referentiel.py`, `test_references.py` | Référentiel des seuils : format, codes, sources |
| `test_calage.py`, `test_calibration.py` | Calage des modèles sur la période de référence |
| `test_open_meteo.py`, `test_openmeteo_client.py` | Client de l'API Open-Meteo : réponses, erreurs, nouvelles tentatives, cache |
| `test_drias.py` | Lecture des séries DRIAS |
| `test_precalcul.py`, `test_jimmy_data.py` | Production des faits E2 de bout en bout |

### 4. Base de données

| # | Cas | Où | Auto |
|---|---|---|---|
| B-1 | Migrations sur base vide, puis deuxième passe « rien à appliquer » | `ci.yml` | ✅ |
| B-2 | Toutes les requêtes des pages s'exécutent | `tests/test_requetes_sql.py` | ✅ |
| B-3 | Carte, détail d'une commune, évolution, courbe de semis, déroulé des stades, répartition départementale | `tests/test_requetes_sql.py` | ✅ |
| B-4 | Fiche culture signale les lignes de test | `tests/test_requetes_sql.py` | ✅ |
| B-5 | Recherche d'une commune : `%` et `_` ne sont pas des jokers | `tests/test_requetes_sql.py` | ✅ |
| B-6 | Source inconnue : aucun résultat | `tests/test_requetes_sql.py` | ✅ |
| B-7 | Contraintes du schéma : lignes valides acceptées, invalides refusées, cascade | `tests/sql/test_contraintes.sql` | ✋ psql, base de test |
| B-8 | Synthèse entre modèles (médiane basse, NON_EVALUABLE ne vote pas, modèle non retenu ignoré, sources non mélangées) et vue matérialisée identique à la vue | `tests/sql/test_vues.sql` | ✋ psql, base de test |

Commande pour B-7 et B-8 (base de **test** uniquement, le schéma est recréé) :

```
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_contraintes.sql
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_vues.sql
```

**À faire** : ajouter ces deux scripts à la CI, après les migrations.

### 5. Pages

Fichier : `tests/test_pages.py` (client de test Flask sur la base de CI).

| # | Page | Attendu | Auto |
|---|---|---|---|
| P-1 | `/api/health` | 200 | ✅ |
| P-2 | `/` et `/api/communes?q=` | Accueil, recherche d'une commune | ✅ |
| P-3 | `/commune/<insee>` | Verdict, fourchette entre modèles, badge de fiabilité qui suit la période, lien Open-Meteo à côté des données | ✅ |
| P-4 | `/departement/<dept>` | Répartition des communes par verdict | ✅ |
| P-5 | `/culture/<id>` | Fiche de la culture, réglages provisoires annoncés | ✅ |
| P-6 | `/sources` | Sources citées, contours sous ODbL, réserve utile | ✅ |
| P-7 | Eau non évaluée | Avertissement affiché ; absent si l'eau est évaluée ; motif « pas de réserve utile » | ✅ |
| P-8 | Badge de fiabilité | Robuste ≥ 30 ans, Indicatif 10-29, Fragile 2-9, Illustration 1 an | ✅ |
| P-9 | Libellés de période | Jour 1 = « début janvier », 15 = « mi-janvier », 288 = « mi-octobre » | ✅ |
| P-10 | Graduations des courbes | Sans doublon | ✅ |
| P-11 | Chaque requête appelée par une page existe dans `10_requetes_pages.sql` | ✅ |
| P-12 | Code INSEE, département ou culture inconnus ; culture ou période inconnue dans l'URL | 404 ; pour les paramètres, « aucun résultat » (vérifié en ligne le 11/12 : 404, 404, 404, 200, 200) | ✋ recette |
| P-13 | Fiche d'une commune avec DRIAS (RCP 4.5 ou RCP 8.5) | Source et scénario nommés, mention « un seul modèle », ni fourchette entre modèles ni « n modèles sur 7 » (`architecture.md` §0 et §7) | à écrire J3 |

### 5 bis. Client de l'API Jimmy-Data et chargement

Fichier : `tests/test_jimmy_data_client.py`, 12 tests. `requests.get` et `time.sleep` sont remplacés par la fixture `api` : aucun test ne dépend du réseau. Les cas « à écrire J3 » attendent la commande de chargement (`scripts/charger_depuis_jimmy_data.py`).

| # | Cas | Entrée | Attendu | Comment le test échoue | Test réel | État |
|---|---|---|---|---|---|---|
| F-1 | Chargement complet d'une zone et d'une culture, pour Open-Meteo puis DRIAS, à partir de réponses enregistrées | Réponses 200 successives sur `/sante`, `/communes` et `/faits/<table>` pour `OPEN_METEO` puis `DRIAS` (à prévoir) | Les 5 étapes du chargement (`clientApi.md` §3 ; `architecture.md` §1) : lignes attendues par table, rattachement commune → point propre à chaque source (`contratInterface.md` §7.1), sans mélanger les deux sources (`architecture.md` §0) | Le futur test échoue si une table n'a pas le bon nombre de lignes, si une commune est rattachée au point de l'autre source, ou si les deux sources sont agrégées ensemble | aucun | à écrire J3 |
| F-2 | Réponse CSV de `/faits/<table>` contenant deux sources différentes | `Rep(texte="...OPEN_METEO...\n...DRIAS...", entetes={"X-Lignes": "2"})` sur `/faits/<table>` (à prévoir) | Une réponse `/faits/<table>` ne porte que sur une simulation (`contratInterface.md` §8 bis ; `clientApi.md` §3, §6) : refus immédiat, base intacte | Le futur test échoue si le chargement accepte un CSV à deux sources, ou insère les premières lignes avant d'annuler la transaction | aucun | à écrire J3 |
| F-3 | Erreur HTTP 404 ou 501 au milieu du chargement | Réponses 200 sur `/communes` et les premières tables `/faits`, puis `Rep(404)` ou `Rep(501)` (à prévoir) | Arrêt sans nouvel essai (`clientApi.md` §3, §4) et annulation de toute la transaction : base inchangée (`architecture.md` §7) | Le futur test échoue si le chargement continue sur les tables restantes ou laisse des tables à moitié chargées | aucun | à écrire J3 |
| F-4 | Saturation de débit (HTTP 429), puis erreurs serveur 5xx ou réseau répétées | `test_429` : `[Rep(429, {"erreur": "Trop de requêtes"})]`. `test_5xx_et_reseau_trois_essais` : `[Rep(503, None, "indisponible"), ConnectionError(), Rep(corps=REPONSE)]`, puis `[Rep(500, None, "x")] * 3` | `clientApi.md` §4 (« Trop de requêtes », « Erreur serveur, réseau ») : sur 429, pause d'une minute puis reprise ; sur 5xx ou réseau, 3 essais (attentes de 2, 4 et 8 s selon la doc), puis arrêt, base inchangée | `test_429` échoue si `_get()` ne lève plus `ErreurQuota` sur un 429, ou s'il retente (la file ne contient qu'une réponse : un 2ᵉ appel lève `IndexError`). `test_5xx_et_reseau_trois_essais` échoue si `ESSAIS` change ou si `_get()` ne rattrape plus `ConnectionError` | `test_429`, `test_5xx_et_reseau_trois_essais` | partiel : ni pause ni reprise sur 429 (le client lève `ErreurQuota`) ; nombre d'appels limité par la file, sans `assert` explicite ; durées d'attente non vérifiées (`time.sleep` neutralisé) ; base inchangée à couvrir au J3 |
| F-5 | Réponse CSV de `/faits/<table>` tronquée ou sans les colonnes attendues ; paramètres invalides | `[Rep(texte=csv_ok, entetes={"X-Lignes": "2"})]`, `[Rep(texte=csv_ok, entetes={"X-Lignes": "5"})]`, appel sans zone ni point, appel sur `"pas_une_table"` | `clientApi.md` §4 (« Réponse invalide ») et `contratInterface.md` §8 bis (`X-Lignes` vérifié au chargement) : refus par `ErreurJimmyData` si le nombre de lignes diffère de `X-Lignes` ou si une colonne manque, rien chargé | Le test échoue si `faits()` ne compare plus `X-Lignes` au nombre de lignes reçues, ou ne vérifie plus la table (`TABLES_FAITS`) et la zone (`departement` ou `id_points`) | `test_faits_verifie_le_nombre_de_lignes` | partiel : en-tête `X-Lignes` absent non testé ; contrôle des colonnes absent du code (`faits()`) et du test ; base inchangée à couvrir au J3 |
| F-6 | Transmission de la clé `JIMMY_DATA_CLE` sans fuite dans les paramètres, le cache ou les journaux | `JIMMY_DATA_CLE="secret"` et `[Rep(corps=REPONSE)]` | `clientApi.md` §6 (« Fuite de la clé ») : clé envoyée seulement dans l'en-tête `X-Cle-API`, absente des paramètres d'URL, du cache et de `data/erreurs/journal_<commune>.json` | Le test échoue si `_entetes()` n'ajoute plus `X-Cle-API`, ou si `appeler()` met la clé dans `params` | `test_cle_dans_l_en_tete` | partiel : seuls `headers` et `params` sont vérifiés ; absence de la clé non contrôlée dans le journal écrit par `main()`, dans `data/cache/` et sur la sortie standard |
| F-7 | Rejeu à l'identique d'un chargement déjà fait | Deux jeux identiques de réponses 200 sur `/communes` et `/faits/<table>`, l'un après l'autre (à prévoir) | Chargement idempotent (`clientApi.md` §3 ; `contratInterface.md` §7.1) : la simulation est remplacée entièrement, même nombre de lignes par table, aucun doublon | Le futur test échoue si des lignes sont insérées en double, ou si une contrainte d'unicité échoue au second passage | aucun | à écrire J3 |
| F-8 | Page DRIAS | Déplacé au §5 (P-13) : c'est un test de page, pas du client | — | — | — | — |
| F-9 | Erreur client 4xx : pas de nouvel essai, motif lisible | `[Rep(400, {"error": True, "reason": "Unknown model 'X' for source OPEN_METEO."})]` | `clientApi.md` §4 (« Paramètre refusé ») : `ErreurParametres` levée tout de suite avec le message de l'API, sans nouvel essai (1 appel) | Le test échoue si `_get()` retente les 4xx, lève une autre exception qu'`ErreurParametres`, ou si `_raison()` ne lit plus `reason` | `test_erreur_4xx_sans_nouvel_essai_et_raison_lisible` | couvert |
| F-10 | Appel `/v1/climate` compatible Open-Meteo, puis second appel identique servi depuis le cache | `[Rep(corps=REPONSE)]` (une seule réponse pour deux appels à `appeler()`) | `clientApi.md` §2 (`/v1/climate`, paramètres d'Open-Meteo) : GET sur `/v1/climate` avec `models`, `source` et les 4 variables `daily`. Cache : aucune promesse au MVP, le §5 le décrit pour le projet complet (voir écarts) | Le test échoue si l'URL n'est plus `/v1/climate`, si `models`, `source` ou `daily` changent, ou si `appeler()` ne lit ou n'écrit plus le cache | `test_appel_comme_open_meteo_puis_cache` | couvert (cache en avance sur la doc) |
| F-11 | Échec HTTP 500 jamais écrit en cache | `[Rep(500, None, "x")] * 3 + [Rep(corps=REPONSE)]` | `clientApi.md` §5 (« jamais d'erreur en cache ») : rien n'est écrit dans `data/cache/` après un échec ; l'appel suivant interroge l'API (`depuis_cache == False`) | Le test échoue si `appeler()` écrit dans le cache avant d'avoir reçu une réponse 200 (écriture placée avant `_get()` ou dans un `finally`) | `test_erreur_jamais_en_cache` | couvert |
| F-12 | Envoi de `source="DRIAS"` et du scénario, sans mélange des sources | `[Rep(corps=REPONSE)]` (`REPONSE` porte `"source": "OPEN_METEO"`) | `clientApi.md` §6 (« Données mélangées ») et `architecture.md` §0 : `source` et `scenario` transmis en paramètres ; une réponse d'une autre source ou d'un autre scénario est refusée | Le test échoue si `appeler()` n'envoie plus `source`, ou n'ajoute plus `scenario` quand il est fourni | `test_drias_envoie_source_et_scenario` | partiel : seuls les paramètres envoyés sont vérifiés ; une réponse `OPEN_METEO` reçue pour une demande DRIAS passe sans erreur |
| F-13 | `nettoyer()` garde le code INSEE et les valeurs absentes | `REPONSE` (`temperature_2m_min[0] = -1.234`, `temperature_2m_mean[1] = None`) et commune `77186` | `contratInterface.md` §2 (« Valeur absente ») et §3 (E1) : `id_commune` reporté, arrondi à 2 décimales, `None` conservé (jamais `0` ni `-999`) | Le test échoue si `nettoyer()` remplace `None` par une valeur, change l'arrondi, ou n'écrit plus `id_commune` | `test_nettoyer_garde_la_commune_et_les_absences` | couvert |
| F-14 | Lecture d'une variable quand les clés `daily` sont suffixées par le modèle | `{"time": ["2049-01-01"], "temperature_2m_min_FGOALS_f3_H": [1.0]}` | Aucune règle écrite : format de réponse d'Open-Meteo, repris par `/v1/climate` (voir écarts). `serie()` lit `<variable>_<modele>` quand `<variable>` est absente | Le test échoue si le repli sur la clé suffixée est retiré de `serie()` | `test_cles_suffixees_par_le_modele` | couvert (comportement non documenté) |
| F-15 | `main()` avec un modèle valide, un modèle en erreur et une commune inconnue | `[Rep(corps=REPONSE), Rep(400, {"error": True, "reason": "Unknown model"})]` sur `"77288"`, puis appel sur `"99999"` | Aucune règle écrite : `clientApi.md` §3 décrit le chargement, qui s'arrête à la première erreur, pas `main()`. Comportement du code : un modèle en erreur est noté dans le journal sans arrêter les autres ; une commune inconnue lève `IndexError` (voir écarts) | Le test échoue si `main()` ne rattrape plus `ErreurJimmyData` modèle par modèle, n'écrit plus l'erreur dans le journal, ou ne lève plus `IndexError` sur une commune inconnue | `test_main_produit_la_serie_et_le_journal` | couvert par rapport au code ; comportement non documenté |
| F-16 | Commune du 77 trouvée par son code INSEE, code postal `77000` refusé | Lecture de `ressources/communes.csv` (chargé dans `jd.COMMUNES`), aucun appel | `contratInterface.md` §2 (« Code commune : code INSEE, `VARCHAR(5)`, jamais un entier ») : codes INSEE uniques (plus de 500 communes du 77), résolution exacte par code INSEE, `None` pour un code postal | Le test échoue si `lire_communes()` dédoublonne sur une autre colonne que `code_commune_INSEE`, ou si `id_dans_communes()` compare autre chose que le code INSEE | `test_communes_par_code_insee` | couvert (teste les données autant que le client : lit un vrai fichier) |

Côté Jimmy-Data (dépôt data) : `/faits` rend exactement le précalcul (même nombre de lignes, mêmes valeurs).

**Écarts relevés entre la documentation et le code du client**

- **HTTP 429 (F-4)** : `clientApi.md` §4 annonce « pause d'une minute, puis reprise », mais `_get()` lève tout de suite `ErreurQuota`, sans attendre ni retenter. À corriger : `clientApi.md` §4 (dire que `_get()` lève `ErreurQuota` et que la pause et la reprise reviennent à la commande de chargement), ou ajouter la pause dans `_get()`.
- **Attentes sur 5xx et réseau (F-4)** : `clientApi.md` §4 annonce 3 essais avec des attentes de 2, 4 et 8 s. Avec `ESSAIS = 3` et `time.sleep(2 ** essai)`, `_get()` fait 3 appels séparés par 2 attentes, de 2 s puis 4 s : l'attente de 8 s n'arrive jamais. À corriger : `clientApi.md` §4 (« 3 essais, attentes de 2 puis 4 s »).
- **Colonnes du CSV de `/faits` (F-5)** : `clientApi.md` §4 (« Réponse invalide ») prévoit de refuser une colonne manquante, mais `faits()` ne vérifie que le nombre de lignes (`X-Lignes`). À corriger : ajouter un contrôle de l'en-tête par table dans `faits()`, ou limiter `clientApi.md` §4 au contrôle de `X-Lignes` au MVP.
- **Cache du client (F-10)** : `clientApi.md` §5 et `architecture.md` §2 placent le cache dans le projet complet, mais `appeler()` en a déjà un au MVP (`data/cache/`). À corriger : `clientApi.md` §5 (dire que le cache fichier existe dès le MVP).
- **Comportements non documentés (F-14, F-15)** : `main()` continue modèle par modèle après une erreur, et `serie()` lit les clés suffixées par le modèle ; aucun document ne les décrit. À corriger : `clientApi.md` §1 ou §3 (dire à quoi sert `main()` au MVP et ce qu'il fait d'un modèle en erreur).

### 6. RGPD et sécurité

Fichier : `tests/test_comptes.py`. Les cas sont ceux de `rgpd.md` §10.

| # | Cas | Attendu | Auto |
|---|---|---|---|
| R-1 | Inscription | Empreinte argon2id ; mot de passe absent de la base et des journaux | ✅ |
| R-2 | Mot de passe trop faible | Refusé | ✅ |
| R-3 | E-mail inconnu à la connexion | Même message et même code qu'un mauvais mot de passe | ✅ |
| R-4 | 6ᵉ tentative ratée | Refusée avant la vérification | ✅ |
| R-5 | Export de mes données | JSON avec e-mail, dates, favoris ; ni empreinte ni jeton | ✅ |
| R-6 | Suppression du compte | Plus de ligne dans `utilisateur`, `favori`, `reinitialisation` ; la vue partagée reste | ✅ |
| R-7 | Jeton de réinitialisation réutilisé / de plus d'une heure | Refusé | ✅ |
| R-8 | Formulaire sans jeton CSRF | 400 | ✅ |
| R-9 | Première visite sans connexion | Aucun cookie | ✅ |
| R-10 | Inscription avec une adresse déjà prise | Refusée sans dire si l'adresse existe | ✅ |
| R-11 | Comptes inactifs | Purgés selon `rgpd.md` §7 | ✅ |
| R-12 | Navigation complète sans compte | Toutes les pages du MVP fonctionnent | ✋ recette |
| R-13 | Secrets | Aucun secret dans le dépôt ; `DATABASE_URL` et les clés passent par les secrets GitHub | ✋ revue de PR |

### 7. Déploiement

`deployer.yml`, à chaque fusion dans `main` : tests (`ci.yml`), mise à jour du code sur AlwaysData, migrations, redémarrage du site, puis contrôle que `/api/health`, `/` et `/sources` répondent en 200. Un échec fait échouer le run, visible sur la PR.

`charger-donnees.yml` (release `donnees-*`) : migrations, import E2, chargement des faits ; tout code de sortie non nul fait échouer le run (`shell: bash`, pipefail).

### 8. Recette manuelle (avant chaque jalon)

| # | Parcours | Attendu |
|---|---|---|
| M-1 | Accueil → recherche « Melun » → fiche commune → changer culture et horizon | Le verdict et la fourchette changent ; l'URL garde les choix |
| M-2 | Fiche commune → département → une autre commune | Navigation sans impasse, bouton retour du navigateur cohérent |
| M-3 | Créer un compte → ajouter un favori → se déconnecter → se reconnecter | Le favori est retrouvé |
| M-4 | Exporter puis supprimer son compte | Fichier téléchargé, compte supprimé, plus de connexion possible |
| M-5 | Tout le parcours M-1 au clavier seul | Tous les éléments atteignables, focus visible |
| M-6 | Lecteur d'écran (NVDA) sur la fiche commune | Verdict, badge et fourchette annoncés en texte |
| M-7 | Contrastes (outil WAVE ou Lighthouse) | Aucun contraste insuffisant (WCAG AA) |
| M-8 | Écran de téléphone (360 px) | Pas de défilement horizontal, carte utilisable |
| M-9 | Fiche d'une commune du 77, blé → passer d'Open-Meteo à DRIAS RCP 4.5, puis RCP 8.5 | Source et scénario nommés à chaque fois ; « un seul modèle » avec DRIAS ; jamais de mélange des deux sources |

Résultat de chaque recette : date, testeur, cas OK / KO, lien vers l'issue ouverte pour chaque KO.

### 9. Lancer les tests

```
pip install -r requirements.txt pytest
python scripts/tester_avec_pgserver.py        # PostgreSQL jetable + migrations + pytest, comme la CI
python -m pytest -q tests/test_echantillon_e1.py   # format E1 seul, sans base
```

### 10. Recette du 11/12/2026 (site en ligne)

Testeur : Lord le 11/12 ; M-3 et M-4 par AG7 le 17/12. Site : https://sae301-climat.alwaysdata.net, version `main` e4949bf.

| # | Résultat | Constat |
|---|---|---|
| M-1 | ✅ OK | « Melun » mène directement à la fiche (une seule commune). Les 3 cultures × 2 périodes donnent chacune verdict, fiabilité et fourchette (ex. maïs : ⚠ À risque, 66 à 95, sur 1991-2020 ; ✔ Viable, 73 à 100, sur 2021-2050). Le choix reste sélectionné et dans l'URL. |
| M-2 | ✅ OK | Fiche → département (même culture et période) → 507 liens vers les communes, qui gardent culture et période. |
| M-3 | ✅ OK (17/12, AG7) | Création de compte, ajout d'un favori, déconnexion puis reconnexion : le favori est retrouvé. |
| M-4 | ✅ OK (17/12, AG7) | Export puis suppression du compte : fichier téléchargé, compte supprimé. Remarque : dans le JSON exporté, chaque favori n'a que le code INSEE, sans le nom de la commune (amélioration, pas un défaut du droit d'accès). |
| M-5 | ✅ OK (code) | Éléments natifs seulement (liens, boutons, champs, listes) ; aucun `outline: none` : focus visible du navigateur. À confirmer au clavier pendant M-3. |
| M-6 | ⏳ à faire | NVDA sur la fiche commune. |
| M-7 | ❌ → ✅ corrigé | Badge « À risque » : contraste 4,24 (< 4,5) → couleur `#9c5d00`, 5,28. Bordure des champs : 1,89 (< 3) → `#7d8573`, 3,84. Les 15 autres couples texte / fond passent (5,1 à 14,3). |
| M-8 | ❌ → ✅ corrigé | À 360 px, la fiche commune débordait (largeur 467 px, tableaux trop larges). Après correction (tableaux qui défilent seuls, en-tête et listes qui passent à la ligne) : 360 px sur l'accueil, le département, la fiche commune et le compte. |
| M-9 | ⏳ à faire | Quand DRIAS sera précalculé et le choix de la source ajouté au site. |

---

<a id="partie-7"></a>

# 7. Sources et licences

*Source : `docs/conception/sources-licences.md`*

> SAÉ 3.01 · FLORA2050 · groupe FA2 · J2 · 03/12/2026, revu le 10/12/2026 (point D4)
> Texte à afficher dans la page « Sources et licences » de l'application, et liste de ce qu'il reste à vérifier.
> **Statut** : ✅ vérifié sur la source primaire · 🟠 à vérifier avant la mise en ligne.

### Mentions à afficher

| Donnée | Producteur | Licence | Mention à afficher | Statut |
|---|---|---|---|---|
| Projections climatiques (7 modèles HighResMIP, réduites à 10 km) | Open-Meteo, à partir de CMIP6 | CC BY 4.0 (open-meteo.com/en/licence : « API data are offered under Attribution 4.0 International ») ; API gratuite **non commerciale** (open-meteo.com/en/terms : « You may only use the free API services for non-commercial purposes ») | Un **lien vers open-meteo.com à côté de chaque endroit où les données s'affichent** (« You must include a link next to any location Open-Meteo data are displayed »), un lien vers la licence, et l'indication que les données ont été modifiées. La page de l'API climat demande aussi de citer le programme CMIP6. Fait dans le pied de page (toutes les pages) et sous le verdict de la fiche commune. Les séries passent par notre API Jimmy-Data : la mention le dit, et Open-Meteo reste cité comme source. | ✅ (lu le 10/12/2026) |
| Noms, codes et centres des communes | IGN (Admin Express) et INSEE, via geo.api.gouv.fr (`jimmy_data/rattachement.py`) | Licence Ouverte 2.0 | « Source : IGN – Admin Express, INSEE » | ✅ licence relue le 17/12/2026 : le dépôt `datagouv/decoupage-administratif`, qui alimente geo.api.gouv.fr, indique « Données : Licence Ouverte » (code : MIT) ; sources INSEE (COG, populations), DGCL (EPCI), La Poste (codes postaux, passés de l'ODbL à la Licence Ouverte) |
| Contours des communes (calcul de la réserve utile par commune, `exporter_contours.py`) | Jeu « Contours administratifs » de data.gouv.fr, constitué à partir d'IGN Admin Express et d'OpenStreetMap (outre-mer) | **ODbL** (champ `license` = `odc-odbl` de l'API data.gouv.fr, lu le 10/12/2026). L'ancienne ligne « Licence Ouverte 2.0 (et non ODbL) » visait Admin Express lui-même, pas ce fichier | « Contours administratifs (data.gouv.fr), d'après IGN Admin Express ; © les contributeurs d'OpenStreetMap » | ✅ licence ; 🟠 voir point 3 ci-dessous |
| Fond de carte | — | — | Aucun : la carte du département est un SVG de points, sans tuiles OpenStreetMap ni Leaflet | ✅ sans objet |
| Réserve utile des sols | Román Dobarco et al., INRAE, doi 10.15454/9IRARJ | **Non lue** : l'entrepôt Recherche Data Gouv bloque les accès automatiques (protection Anubis, 10/12/2026) | « Réserve utile : Román Dobarco et al., INRAE » ; texte de citation à recopier depuis l'entrepôt | 🟠 à lire dans un navigateur (l'entrepôt était en maintenance le 17/12/2026) |
| Paramètres STICS (stades, seuils) | INRAE | Logiciel STICS sous **CeCILL-C** (stics.inrae.fr/eng/download : « STICS is licensed under a CeCILL-C license ») ; aucune licence trouvée pour les fichiers de paramètres (forge INRAE non lue). STICS 11.1.0 est sorti le 08/12/2026 ; nous utilisons 10.5.0 | « Paramètres : STICS, INRAE » | ✅ logiciel ; 🟠 fichiers de paramètres |
| Observations SAFRAN (SIM quotidienne, calage) | Météo-France, jeu « Données changement climatique - SIM quotidienne » | Licence Ouverte 2.0 (champ `license` = `lov2`, lu le 10/12/2026) ; la fiche ne propose pas de libellé de mention | « Source : Météo-France » (mention de la Licence Ouverte : source et date de mise à jour) | ✅ |
| Rendements départementaux, jusqu'en 2018 (calage) | Schauberger et al. (2022), doi 10.5880/PIK.2021.001 | CC BY 4.0 | « Schauberger et al., 2022 » | ✅ (fichier `LICENSE_CC-BY4.0.txt` du jeu de données) |
| Rendements départementaux, depuis 2010 (calage) | Agreste, Statistique agricole annuelle | Licence Ouverte (champ `license` = `fr-lo` sur data.gouv.fr ; les mentions légales d'Agreste annoncent la Licence Ouverte 2.0 et une réutilisation libre « sans licences ni versement de redevances ») | « Source : Agreste », avec la source précise et la date de dernière mise à jour | ✅ (lu le 10/12/2026) |
| NEX-GDDP-CMIP6 (exploration, rien n'est affiché) | NASA | **CC0** depuis 09/2022 (registre AWS : « all NEX-GDDP-CMIP6 outputs are made available under a blanket Creative Commons Zero license ») ; CC-BY-SA 4.0 avant | « NASA Earth Exchange Global Daily Downscaled Projections (NEX-GDDP-CMIP6) », consulté le <date> sur registry.opendata.aws/nex-gddp-cmip6 (doi 10.7917/OFSG3345) | ✅ licence ; nombre de modèles absent des deux pages (Tech Note v2 non lue) |
| DRIAS-2020 (MVP : affiché, RCP 4.5 et RCP 8.5) | Météo-France | Licence Ouverte 2.0 (Etalab) : « Les données mises à disposition sur les portails DRIAS-climat et DRIAS-Eau sont couvertes par la licence Etalab » (drias-climat.fr/accompagnement/conditions et /conditionsEDC, lues le 04/12/2026) | « DRIAS, données Météo-France, CERFACS, IPSL », avec la date de dernière mise à jour. Formule imposée par le guide de téléchargement DRIAS (21/09/2021, p. 1) : données réutilisables « sous réserve qu'ils ne soient PAS ALTÉRÉS », sens non « dénaturé » | ✅ (guide lu le 04/12/2026) ; mention à ajouter au pied de page dès que DRIAS est affiché |

### Rappels de bonne foi à afficher avec les résultats

- Les résultats sont des **projections issues de modèles**, pas des prévisions : « Saison plausible simulée par un modèle : ce n'est pas une prévision. »
- Le scénario par défaut (Open-Meteo, HighResMIP, proche du RCP 8.5) est **nommé en clair** à côté du verdict.
- Pour le blé, le score est **indicatif** : le calage sur les rendements est non concluant (`plan-calage-seuils-par-stade.md` §15).
- Le manque d'eau n'est évalué que pour le tournesol (bilan FAO-56 simplifié) ; pour le blé, seule culture du MVP, et pour le maïs, la page le signale (« Moins précis »).

### À faire avant la mise en ligne

1. **Réserve utile** (doi 10.15454/9IRARJ) : ouvrir la page dans un navigateur, recopier la licence et le texte de citation.
2. **Fichiers de paramètres STICS** : lire les conditions sur la forge INRAE (compte requis).
3. **Contours ODbL** : la table de réserve utile par commune est calculée à partir de ces contours. Si elle est diffusée (en base publique ou en téléchargement), l'ODbL demande de la proposer sous la même licence et de citer la source ; à trancher en équipe.
4. ~~**geo.api.gouv.fr** : relire la licence affichée par le service.~~ Fait le 17/12/2026 : Licence Ouverte (voir le tableau).
5. **Open-Meteo** : l'usage gratuit est réservé au non commercial ; si le projet sort du cadre pédagogique (publicité, abonnement), il faut une offre payante.
6. ~~DRIAS~~ : fait le 04/12/2026. ~~Agreste, SAFRAN, NEX~~ : faits le 10/12/2026.

---

<a id="partie-8"></a>

# 8. Annexe A · Client de l'API Jimmy-Data

*Source : `docs/conception/clientApi.md`*

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026, refait le 16/12/2026 · Pôle DEV
> Le site ne parle qu'à notre API Jimmy-Data (`architecture.md` §3.4), jamais à Open-Meteo ni à DRIAS. Au MVP, le client sert au chargement de la base ; au projet complet, il sert aussi aux pages.

### 1. Rôle

Un seul module, `app/services/jimmy_data_client.py`, utilisé à deux niveaux :

| | MVP | Projet complet |
|---|---|---|
| Qui l'utilise | La commande de chargement (`scripts/charger_depuis_jimmy_data.py`), lancée par l'équipe ou par le workflow de chargement | En plus, les pages du site |
| Ce qu'il demande | Les communes et leurs points (`/communes`), les bilans de complétude (`/bilans`), les résultats précalculés (`/faits/<table>`) ; des séries au besoin (`/v1/climate`) | En plus : séries d'une commune (`/series`), période libre (`/evaluation`), saison simulée (`/cycle`) |
| Sources | Open-Meteo (HighResMIP) et DRIAS (RCP 4.5, RCP 8.5), une simulation par appel | Toutes les sources et tous leurs modèles utilisables : Open-Meteo, DRIAS (tous les couples du portail) et NEX-GDDP |
| Où est l'API | Poste de l'équipe, ou machine cloud | Cloud, à côté de la base |

Au MVP, aucune page n'appelle le client : le site lit tout dans PostgreSQL.

### 2. Points d'entrée utilisés

Adresse de base : variable d'environnement `JIMMY_DATA_URL`. Toutes les requêtes sont des `GET`.

| Route | Paramètres | Réponse | Niveau |
|---|---|---|---|
| `/sante` | — | `{"statut": "ok", "simulations": n}` | MVP |
| `/simulations` | — | Liste source × modèle × scénario | MVP |
| `/points` | `source` | Points de grille et rattachement des communes (E2) | MVP |
| `/communes` | `source`, `departement` | Rattachement commune → point (E2), CSV ou JSON | MVP, fait |
| `/v1/climate` | **Les paramètres d'Open-Meteo** : `latitude`, `longitude`, `start_date`, `end_date`, `models`, `daily` ; en plus `source` et `scenario` (obligatoire pour DRIAS) | **La réponse d'Open-Meteo** (`daily.time` et une liste par variable), servie depuis nos fichiers, sans quota ; en plus `id_point`, `distance_km` | MVP, fait |
| `/bilans` | `source`, `modele`, `scenario`, `format=csv` | Bilan de complétude (E3) | MVP |
| `/faits` | — | Simulations précalculées : source, scénario, tables, modèles | MVP, fait |
| `/faits/<table>` | `source`, `scenario`, `departement` ou `id_point`, et au choix `culture`, `modele`, `horizon` | Résultats précalculés d'une table (`fact_indicateur`, `fact_semis`, `fact_stade`, `fact_resume_climat`, `completude`), CSV tel qu'écrit par le précalcul ; en-tête `X-Lignes` | MVP, fait |
| `/series` | `source`, `modele`, `scenario`, `id_point`, `debut` et `fin` (dates `AAAA-MM-JJ`), `format=json` | Lignes E1 ; un modèle par appel | Projet complet |
| `/evaluation` | `source`, `scenario`, `id_point`, `culture`, `debut`, `fin` (années) | Verdict et courbe de semis par modèle (contrat §8 bis) | Projet complet |
| `/cycle` | idem + `modele`, `date_semis` | `TraceCycle` (contrat §8) | Projet complet |

### 3. Le chargement (MVP)

1. `/sante`, puis `/simulations` : la simulation demandée existe.
2. `/communes` : communes et points de la zone (E2), importés par `importer_e2.py`.
3. `/bilans` et `/faits/<table>` pour chaque simulation : Open-Meteo HighResMIP, DRIAS RCP 4.5, DRIAS RCP 8.5.
4. Tout est écrit dans un dossier de travail, vérifié (en-têtes, nombre de lignes, une seule source par fichier), puis chargé **en une transaction**. Une erreur avant la fin ne change rien à la base en ligne.
5. Le résumé donne le nombre de lignes par table et la taille de la base, à comparer à 1 Go.

### 4. Erreurs

| Cas | Détection | Chargement (MVP) | Pages (projet complet) |
|---|---|---|---|
| Paramètre refusé | HTTP 400, `{"erreur": "…"}` | Arrêt, message clair | Message, rien en cache |
| Simulation ou point inconnus | HTTP 404 | Arrêt : la base et l'API ne sont pas d'accord | Message, journalisé |
| Trop de requêtes | HTTP 429 | Pause d'une minute, puis reprise | Message, aucun nouvel essai |
| Fonction absente | HTTP 501 | Arrêt (route à écrire) | Fonction masquée |
| Erreur serveur, réseau | 5xx, délai dépassé | 3 essais (2, 4, 8 s), puis arrêt | Précalculé et message, délai de 3 s au plus |
| Réponse invalide | En-tête, colonnes ou longueurs inattendus ; plus de 200 Mo | Arrêt, rien chargé | Rejetée, rien en cache |

### 5. Cache et repli (projet complet)

- Flask-Caching, cache fichier hors du dossier servi ; clé = route et paramètres triés, jamais la clé d'accès ; durée 3 600 s ; jamais d'erreur en cache.
- Si l'API ne répond pas, la carte, le verdict, la fenêtre de semis et les stades restent affichés (ils viennent de la base) ; la courbe climatique et la période libre affichent « Calcul à la demande indisponible pour le moment », dans une zone `role="status"`.

### 6. Sécurité

| Risque | Mesure |
|---|---|
| Appel détourné | `JIMMY_DATA_URL` fixée par l'environnement, jamais par une requête ; TLS vérifié dès que l'API est hors du poste |
| Abus de l'API par un tiers | Clé d'accès partagée (`JIMMY_DATA_CLE`, en-tête HTTP), limite de débit côté API |
| Fuite de la clé | Seulement dans `.env` et les secrets GitHub ; jamais dans les journaux, le cache ou les messages |
| Données mélangées | Une simulation par appel ; le chargement refuse un fichier qui contient deux sources |
| Injection | Paramètres pris dans la base ou dans une liste fixe ; l'API valide à nouveau contre son catalogue |

### 7. Plan de test (pytest, sans réseau)

L'API est simulée : aucun test n'a besoin de Jimmy-Data en marche. Les cas de test du client et du chargement (F-1 à F-16) et leur état sont tenus dans `plan-de-tests.md` §5 bis ; la page DRIAS est le cas P-13 (§5). Les écarts relevés entre ce document et le code y sont listés.

Projet complet, en plus : réponse en cache au second appel ; page en 200 avec le précalculé si l'API est absente ou dépasse 3 s ; période libre invalide refusée sans appel.

### 8. En amont : les adaptateurs de Jimmy-Data

Jimmy-Data remplit son stock une seule fois ; le site n'est jamais concerné.

| Source | Comment | Stock pour le 77 |
|---|---|---|
| Open-Meteo | Client HTTP `jimmy_data/adaptateurs/openmeteo_client.py` (testé) : un modèle par appel, `daily` = `temperature_2m_min, temperature_2m_max, temperature_2m_mean, precipitation_sum`, du `1990-07-01` au `2050-12-31`. Environ 1 580 appels pondérés par série ; clé de l'équipe : environ 5 millions par mois. 400 : pas de nouvel essai ; 429 : arrêt et reprise ; 5xx : 3 essais. Cache par empreinte des paramètres, sans la clé | 623 séries (89 points × 7 modèles), 153 Mo |
| DRIAS | Fichiers NetCDF commandés sur le portail, convertis par l'adaptateur DRIAS ; pas de quota | 216 séries (108 points × 2 scénarios), 281 Mo, 1990-2100 |

Le client Open-Meteo de la PR #104 est devenu le client Jimmy-Data (`app/services/jimmy_data_client.py`, 16/12/2026) : même logique (appel, cache, nettoyage, analyse), même gestion d'erreurs. Comme Jimmy-Data répond comme Open-Meteo sur `/v1/climate`, seule l'adresse a changé (`JIMMY_DATA_URL`). Il lit en plus `/communes` et `/faits/<table>`, et vérifie le nombre de lignes reçues.

**Précalculs en base, plus tard.** Côté Jimmy-Data, `/faits/<table>` lit aujourd'hui les CSV du précalcul. Le jour où ils seront chargés en base, il suffit de régler `JIMMY_DATA_FAITS=base` : la route et le client ne changent pas (test `test_faits_en_base_rend_la_meme_chose_que_les_fichiers`).

### 9. Points ouverts

- [x] Écrire `/faits/<table>`, `/communes`, `/v1/climate` et la clé d'accès dans Jimmy-Data (16/12/2026).
- [ ] Écrire la commande de chargement (`scripts/charger_depuis_jimmy_data.py`) avec le client.
- [ ] Précalculer DRIAS (RCP 4.5 et RCP 8.5) pour le blé dans le 77.
- [ ] Ajouter au site le choix de la source et du scénario (aujourd'hui, une seule source, fixée par la configuration).

---

<a id="partie-9"></a>

# 9. Annexe B · État d'avancement

*Source : `docs/conception/avancement-j2.md`*

Relecture du 09/12 : commits, branches et compteurs de tests remis à jour ; aucun changement de code depuis le 04/12 sur Forgejo.

Ce document dit **ce qui est fait, où, et comment le vérifier**. Les décisions et les questions encore ouvertes sont dans [`points-ouverts.md`](#partie-10) (§1 bis, §1 ter, §1 quater). Ici, on ne répète pas les décisions : on montre où elles sont appliquées.

### 1. Où vit quoi

| Quoi | Dépôt | Branche | Dernier commit |
|---|---|---|---|
| Conception (contrat figé `contrat-v1`, note, points ouverts, RGPD, ce document) | `sae301-climat-cultures` | `feature/j2-conception`, **fusionnée dans `dev`** | `a90360e` (dernier merge) |
| Application : schéma SQL, imports E2, 5 pages, `wsgi.py`, Docker | `sae301-climat-cultures` | `dev` (`feature/j2-schema-sql`, `feature/j2-import-e2`, `feature/j2-pages`, `feature/docker`, `chore/retrait-client-openmeteo` fusionnées, D20) | `a90360e` |
| Application : comptes et favoris, blé resourcé, eau, avertissement « Moins précis », chaleur du tournesol plafonnée | `sae301-climat-cultures` | `feature/j2-comptes`, **fusionnée dans `dev`** (décision du 04/12 au soir) | `696aaf1` (merge) |
| Moteur, précalcul, référentiel, bilan hydrique | `jimmy-data` | `feat/pipeline-donnees-reelles`, **fusionnée dans `main`** le 09/12 | `075b911` |

Tout est poussé sur **Forgejo** (remote `forgejo`). Rien n'est poussé sur le GitHub `origin`, resté au 20/11. Seule branche de l'application non fusionnée dans `dev` : `feature/j2-backlog`.

### 2. Ce qui est fait

#### 2.1 Moteur et précalcul (dépôt data)

- **Moteur phénologique** (`jimmy_data/moteur.py`) :
  - vectorisé, il simule tous les semis d'une série d'un coup ;
  - identique à l'oracle T20 (`c2c0a08`) ;
  - issues : OK / RISQUE / CRITIQUE / LETAL / NON_BOUCLE / NON_EVALUABLE ;
  - score = 100 × Π(1 − poids × pénalité).
- **Agrégats** :
  - `nb_jours`, `max_consecutifs`, `cumul` ;
  - `duree_cycle` (règle `CYCLE_LONG`, décision A5) ;
  - **`satisfaction_eau`** (nouveau, `32fee71`) : ETR/ETM par stade, calculé par le bilan hydrique FAO-56 de `jimmy_data/bilan_hydrique.py`. Si la réserve utile du point est inconnue, la règle n'est pas évaluée et le reste du cycle l'est.
- **Précalcul France** (`jimmy_data/precalcul.py`) :
  - couverture : 7 modèles Open-Meteo HighResMIP, 6 399 points, 6 périodes, semis tous les 7 jours ;
  - durée : environ 2 min par modèle sur la machine de dev (14 min au total le 04/12, 0 erreur) ;
  - sortie : CSV à clés naturelles dans `F:/jimmy-data/export/precalcul/OPEN_METEO/HIGHRESMIP/` ;
  - réserve utile lue dans `reference/sol/reserve_utile_point_<SOURCE>.csv`.
- **Chargement** :
  - `jimmy_data.outils.charger_faits` produit un script psql à partir de `sql/20_charger_faits.sql` (tables de transit, ANALYZE, contrôle des comptes, `REFRESH` de `mv_verdict_commune`) ;
  - France entière : environ 30 min, base de 4,2 Go.

#### 2.2 Référentiel candidat (dépôt data → `sql/04_referentiel_candidat.sql`)

Généré par `python -m jimmy_data.outils.preparer_referentiel --donnees F:/jimmy-data`. Il contient 16 règles, toutes `est_test = true`.

| Culture | Stades | Règles | Nouveau le 04/12 |
|---|---|---|---|
| Blé tendre d'hiver | 3 : semis → épi 1 cm (950 dj), → épiaison (670), → maturité physiologique (780) | GEL, GEL_LETAL, GEL_MONTAISON, GEL_FLORAISON, ECHAUDAGE, CYCLE_LONG (P90 286 j) | **Resourcé sans AgriClim** (B5, `0d639c8`). Sources : ARVALIS 2022 (épi 1 cm 650-1250), INRAE Clermont UMR 1095 (épiaison 1620), ARVALIS (maturité = épiaison + 780). Le stade 2 nœuds est fusionné, faute de source primaire. |
| Maïs grain | 4 | GEL, CHALEUR_FLORAISON, ARRET_REMPLISSAGE, GEL_AUTOMNE (−2, éliminatoire), CYCLE_LONG (203 j) | — |
| Tournesol | 3 | GEL, GEL_FLORAISON, CHALEUR (**plafonnée à RISQUE**, E5), **EAU_VEGETATIVE**, CYCLE_LONG (167 j) | **Règle d'eau** (E2). Seuil : ETR/ETM ≥ 0,7 de la levée à la floraison (Terres Inovia, via Terre-net, 24/06/2026). En dessous : RISQUE (pénalité 0,30, l'ordre de perte cité à 50 %), jamais CRITIQUE. |

Hypothèses du bilan hydrique, écrites dans la règle :
- ETo de Hargreaves, faute de rayonnement, de vent et d'humidité dans les données ;
- réservoir plein au semis ;
- Kc constant par stade : 0,35 / 0,72 / 0,82, d'après le tableau 12 de FAO-56 ;
- p = 0,45 (tableau 22) ;
- pluie entièrement utile.

Contrôle (modèle CMCC) : à Auch et à Melun (RU ≈ 115 mm), le ratio ne descend jamais sous 0,77, ni en 1991-2020 ni en 2031-2050. La règle pèse surtout sur les sols superficiels, comme sur les cartes de Terres Inovia.

#### 2.3 Application (`dev`, après fusion de `feature/j2-comptes`)

- **5 pages** (D18) : accueil et recherche, département (carte), commune, culture, sources. Elles lisent `mv_verdict_commune`. Temps de réponse : fiche commune 0,2 à 0,3 s, carte de département 0,5 s.
- **Avertissement « Moins précis »** (E2) : requête `precision_culture`, gabarit `main/_precision.html`.
  - Si une culture n'a aucune règle d'eau, de gel ou de chaleur, les pages commune et culture disent ce qui n'est pas pris en compte. Aujourd'hui : l'eau, pour le blé et le maïs.
  - Pour le tournesol, la page dit que l'eau est évaluée par un bilan simplifié.
- **Comptes et favoris** (D19, E4), selon [`rgpd.md`](#partie-5) :
  - tables `sql/05_comptes.sql` : `utilisateur`, `vue_partagee`, `favori`, `reinitialisation`, `echec_connexion` (empreinte SHA-256 de l'e-mail, ni adresse ni IP en clair) ;
  - code : `app/comptes.py`, gabarits `app/templates/compte/`, page `/confidentialite` ;
  - sécurité :
    - mot de passe en argon2id, avec la longueur recommandée par la CNIL ;
    - même message d'erreur pour un e-mail inconnu ou un mauvais mot de passe ;
    - au 6e échec, la connexion est refusée avant même de vérifier le mot de passe, avec une attente qui double ;
    - jeton de réinitialisation haché, valable 1 h, à usage unique ;
    - CSRF sur chaque formulaire ;
    - cookie de session HttpOnly et SameSite=Lax (Secure en production).
  - droits : export JSON, changement d'e-mail et de mot de passe, suppression immédiate (cascade : les vues partagées restent) ;
  - purge des comptes inactifs depuis 2 ans : `flask --app "app:create_app()" comptes-inactifs`.
  - **Pas branché** : l'envoi d'e-mail (le lien de réinitialisation est remis à `ENVOI_LIEN`, ou journalisé en mode debug), et l'e-mail de prévenance 30 jours avant la purge.

#### 2.4 Fin de soirée du 04/12 (après la fusion)

| Quoi | Où | Vérifié par |
|---|---|---|
| **A7 appliqué comme le contrat le fige** : un jour sans `t_min` ou sans `t_max` est manquant pour toutes les variables. Le moteur et l'oracle gardaient `t_moy` et la pluie. Attendus T05 et T06 recalculés à la main (Floraison 22 jours dont 20 présents, récolte +2 jours ; T06 : 20 sur 24). | data `41e2d72` | 294 tests. **Aucun effet sur la France** : 0 jour concerné sur 9,26 millions tirés au sort, donc pas de recalcul. |
| A8 (deux fenêtres de même longueur) couvert par des tests | data `8758922` | 3 tests |
| **C7** : la fiche commune signale une réserve utile inconnue (règle d'eau non évaluée : 131 points sur 6 399, surtout en Corse) et la distance au point de grille au-delà de 7 km | app `454bfc6` | test + base France : Ajaccio prévient, Auch et Gap non |
| Confidentialité : hébergement local (E1, **rectifiée le 10/12** : AlwaysData, seule l'API Jimmy-Data en local) ; `rgpd.md` §11 (mise en œuvre), longueur du mot de passe citée (CNIL) | app `30d3ce7`, conception | lien CNIL testé |
| Contrat : **v2.2 validée et taguée le 11/12** (agrégat `satisfaction_eau`, `sens = min_requis`, gel inclusif ≤, échantillon E1 de référence) | `contratInterface.md`, tag `contrat-v2.2` | `tests/test_echantillon_e1.py` |
| **T23** : document de conception assemblé, `docConception_sae301_FA2.md`, généré par `scripts/assembler_conception.py` | conception | sommaire et 11 liens internes réécrits ; PDF possible avec Calibre (tableaux vérifiés par extraction du texte) |
| `points-ouverts.md` : statuts à jour (A7, A8, C7, C9, R8, T01, T17, T20, T21, T23) | conception | — |

### 3. Comment vérifier

| Quoi | Commande | Résultat |
|---|---|---|
| Tests du dépôt data | `cd jimmy-data && .venv/Scripts/python.exe -m pytest -q jimmy_data/tests` | **294 passés, 1 ignoré** (rejoué le 09/12 sur `075b911`) |
| Tests de l'application (pages, requêtes, **10 tests RGPD §10**) | `python scripts/tester_avec_pgserver.py` (branche `dev`, venv avec `pgserver`) : PostgreSQL jetable, aucune base existante touchée | 44 passés le 04/12 (pas rejoué le 09/12) |
| SQL (schéma, contraintes, vues) sur PostgreSQL jetable | `FLORA_BRANCHE=dev python F:/sae301/tester_sql.py` | TOUT PASSE le 04/12 |
| Base locale France | `F:\sae301\.venv-sql\Scripts\python.exe F:\sae301\base_locale.py creer` (avec `FLORA_APP` = dossier de la branche) | rechargée le 04/12 vers 18 h 30 depuis `dev` : 3,9 Go, `fact_stade` 17,5 M lignes |
| Pages en local | `flask --app "app:create_app()" run --port 8100` avec `DATABASE_URL` = sortie de `base_locale.py url` | — |

Contrôles sur la nouvelle base (04/12 au soir : blé resourcé, eau, chaleur plafonnée) :

| Commune | Culture | 1991-2020 | 2011-2020 | 2021-2050 |
|---|---|---|---|---|
| Melun (77) | Blé | VIABLE 7/7 | VIABLE 7/7 (**R8 OK**) | VIABLE 7/7 |
| Melun (77) | Maïs | A_RISQUE 4/7 | VIABLE 4/7 | VIABLE 6/7 |
| Melun (77) | Tournesol | VIABLE 7/7 | VIABLE 7/7 | VIABLE 7/7 |
| Auch (32) | Blé | VIABLE 7/7 | VIABLE 7/7 | VIABLE 7/7 |
| Auch (32) | Maïs | A_RISQUE 4/7 | A_RISQUE 4/7 | A_RISQUE 2/7 |
| Auch (32) | Tournesol | VIABLE 5/7 | VIABLE 5/7 | **A_RISQUE 5/7** (était NON_VIABLE avant E5) |

France 2021-2050 (communes) :

| Culture | VIABLE | A_RISQUE | NON_VIABLE |
|---|---|---|---|
| Blé | 28 351 | 5 196 | 1 199 |
| Maïs | 19 812 | 12 224 | 2 710 |
| Tournesol | 26 466 | 7 056 | 1 224 |

Les NON_VIABLE restants sont en montagne : Savoie, Hautes-Alpes, Haute-Savoie, Isère, Alpes-de-Haute-Provence (blé) ; Haute-Loire, Puy-de-Dôme, Cantal, Savoie, Doubs (maïs) ; Savoie, Hautes-Alpes, Isère, Hautes-Pyrénées (tournesol).

Parcours réel sur la base France (script hors dépôt) :
- aucun cookie après une visite sans compte ;
- fiche commune en 0,1 s, carte du Gers en 0,5 s ;
- inscription, ajout d'un favori, export JSON, puis suppression du compte : tout fonctionne.

Bug trouvé ainsi et corrigé sur `dev` (`b397d83`) : l'encadré « Moins précis » s'affichait pour toutes les cultures, parce que la macro et la variable portaient le même nom. Un test vérifie maintenant aussi le cas contraire.

### 4. Ce qui reste

| N° | Sujet | Qui décide | État |
|---|---|---|---|
| E5 | Règle CHALEUR du tournesol plafonnée à RISQUE (décidé le 04/12 au soir) | — | **fait** : Auch passe à A_RISQUE en 2021-2050 |
| — | Fusion de `feature/j2-comptes` dans `dev` | Lord | **faite** (`696aaf1`, poussée sur Forgejo) |
| — | Relire les sources nouvelles du 04/12 (blé resourcé, règle d'eau du tournesol) puis remplir `verifie_par` | Lord | **fait** : relues par Lord le 04/12 (data `9566ef1`, app `dev`, base locale mise à jour) |
| — | Refaire R8 et regarder la carte France sur la nouvelle base | — | **fait** (voir §3) |
| — | Contrat v2.2 (ex-v1.1 proposée le 04/12, plus gel inclusif et échantillon E1), tag `contrat-v2.2` | DEV + DATA | **fait** le 11/12/2026 |
| E1 | Hébergement : application et base (précalcul, seuils) sur AlwaysData ; seule l'API Jimmy-Data en local (rectifié le 10/12) | — | **fait** le 11/12/2026 : en ligne avec l'Île-de-France et le Gers, 171 Mo |
| E6 | Périmètre : MVP = blé dans le 77, Open-Meteo et DRIAS, tout le site sur AlwaysData (base compacte), Jimmy-Data pour le précalcul seulement ; carte à la forme de la France, seul le 77 calculé ; projet complet = France et 10 cultures, base et API dans le cloud ([`architecture.md` §0](#partie-1)). À faire : ~~route `/faits` et clé d'accès~~ (faites le 16/12, dépôt `jimmy-data`), précalcul DRIAS, client de chargement, choix de la source dans le site, données « 77, blé » | Lord | **décidé** le 16/12/2026, à valider en équipe |
| — | Seuils d'eau du blé et du maïs | DATA | aucun seuil trouvé ; la page le signale |
| — | Envoi d'e-mail (réinitialisation, prévenance de purge) | — | non branché |
| — | Fusion de `feat/pipeline-donnees-reelles` dans `main` (dépôt data) | Lord | **faite** le 09/12 (`00817b9`, poussée sur Forgejo) |
| T22, T25 | Maquettes Figma ; relecture croisée du document de conception assemblé | équipe | **fait** : maquettes HTML (PR #101) ; Figma, tous les écrans faits (AG7, 17/12/2026) ; relecture croisée le 11/12/2026 |
| — | Branche `feature/j2-backlog` (backlog de l'équipe, scripts d'issues GitHub) non fusionnée dans `dev` | équipe | pas touchée |
| — | Pousser `dev` sur le GitHub de l'équipe (D20 : seulement sur demande) | Lord | pas demandé |

---

<a id="partie-10"></a>

# 10. Annexe C · Décisions et points ouverts

*Source : `docs/conception/points-ouverts.md`*

> SAÉ 3.01 · FLORA2050 · groupe FA2 · J2 · mis à jour le 03/12/2026 après audit indépendant
> Tout ce qui reste à trancher, vérifier ou écrire, **en un seul endroit**. Un point = une ligne = un seul statut.
> **Périmètre et hébergement : décision E6 (§1 sexies)**, décrite aux deux niveaux, MVP et projet complet, dans [`architecture.md` §0](#partie-1).
> Une décision prise est reportée dans `contratInterface.md`, `noteConception.md` ou le SQL, puis la ligne passe à ✅.

**Légende** : ✅ décidé ou fait · 🟢 proposition prête, à valider · 🟠 décision à prendre, avec recommandation · 🔴 bloque la suite.
**Principe de travail** : tout se développe en local ; on teste, on échoue, on explore ; **on ne pousse que ce qui est finalisé**.

### 1. Décisions prises

| # | Décision | Où c'est écrit |
|---|---|---|
| **C1** | Contrat modifié validé (rattachement commune par source, points à 3 décimales, `modele` à 60 caractères) | `contratInterface.md` ; à figer au tag J2 (T26) |
| **C2** | **Deux badges** : verdict (Viable / À risque / Pas viable) et fiabilité (Robuste / Indicatif / Fragile / Illustration). La fiabilité ne dépend que de la durée de la période ; les accords entre modèles et sources s'affichent dans une phrase au survol | note §2.3, contrat §7.3 |
| **C4** | Le moteur vit dans `jimmy-data` ; le jeu de tests T20 y est (`jimmy_data/tests/jeu_test_moteur/`) | `jimmy-data` |
| **C5** | Tout ce qui peut aller sur AlwaysData y va (application, faits précalculés). Le reste reste en local : modèles et séries, moteur, précalcul, API Jimmy-Data. ~~Budget : large sur 2 Go.~~ **Budget remplacé par E6 (14/12/2026)** : 1 Go en tout pour le MVP, 171 Mo utilisés par la base ; phase complète : base dans le cloud | ce document |
| **D2** | Une simulation dont la complétude sur un horizon est sous `horizon_vote_min` (93 %) ne vote pas pour cet horizon (`NON_EVALUABLE`) | note §5.3 et §7, `02_donnees_reference.sql` |
| **D5** | ~~Open-Meteo seul au MVP~~ **Modifiée par E6 (16/12/2026) : DRIAS entre dans le MVP**, à côté d'Open-Meteo, et ses deux simulations passeront à `retenu = true` ; NEX reste en exploration (projet complet) | `03_modeles_nex_drias.sql` |
| **A4** | Marges absolues : `e = A − S` (ou `S − A`) dans l'unité de l'agrégat ; OK si `e < −m_risque`, RISQUE si `e ≤ m_critique`, CRITIQUE si `e ≤ m_letal` ou règle non éliminatoire, LETAL au-delà. Avec `m = marge relative × S`, mêmes niveaux que le relatif (testé). Pas de `S = 0` : on écrit `0,5` | note §5.1, `01_schema.sql` (`seuil_stade > 0`) |
| **R4** | `methode_dj` **par culture** (`dim_culture`) : `SIMPLE`, `PLAFOND` (température moyenne plafonnée : blé) ou `MIN_MAX` (maïs) | note §4, contrat §6, `01_schema.sql` |
| **R5** | Pour le blé : seuils de la littérature, score présenté comme **indicatif**. Le calage sur rendements est **non concluant** (voir R5 ci-dessous) | `plan-calage-seuils-par-stade.md` §15 |
| **A11** | Un jour sans la température nécessaire (absent ou `t_min > t_max`) n'apporte aucun degré-jour ; `t_min > t_max` rend les trois températures du jour manquantes | note §6, tests T10 et T11 |

### 1 bis. Décisions du 04/12/2026 (Lord)

Numérotation de la liste du 04/12 (A = moteur, B = référentiel, C = périmètre, D = livraison). Remplace les statuts ci-dessous
quand ils diffèrent.

| # | Décision |
|---|---|
| A5 | **Plus de coupure arbitraire par `duree_max_cycle`.** Le cycle continue tant que rien ne le tue : il finit à maturité ou sur un `LETAL`. Un cycle trop long est pénalisé (perte de rendement), il n'est pas tué. Spécification détaillée à valider : voir la note du 04/12 dans `noteConception.md` (à écrire). |
| A7 | Open-Meteo ne présente jamais `t_moy` sans `t_min` et `t_max` (0 cas sur 6,1 millions de jours tirés au sort, 7 modèles, 1991-2050) : un jour sans `t_min` ou sans `t_max` est **manquant pour tout**, comme A11. `t_moy` n'est jamais utilisée seule pour remplacer un minimum ou un maximum. |
| A8 | Deux fenêtres de semis de même longueur : celle du meilleur score, puis la plus précoce. |
| T01 | Contrat figé avec A5, A7, A8, puis tag. |
| B5 | Blé gardé dans le MVP : référentiel à **resourcer** sans AgriClim (ARVALIS 2022 et 2023, INRAE Clermont, fichiers STICS des variétés ARVALIS). |
| B6 | Gel du tournesol : trouver les vraies valeurs par stade. |
| B7 | Colza hors MVP. |
| B8 | **Règles d'eau dans le MVP** : bilan hydrique (pluie, ETP, réserve utile des sols), seuils à sourcer. |
| B9 | `profil_score` : lignes `DEFAUT` à poids 1 insérées explicitement. |
| B10 | `param_calcul` gardé, affiché « provisoire » (R9). |
| C11 | **Précalcul France entière** dès maintenant ; ~~si AlwaysData ne suffit pas, base sur serveur local~~. **Modifiée par E6 (14/12/2026)** : seule la zone du MVP est publiée ; la France ira dans une base dans le cloud, lue par le site d'AlwaysData. |
| C12 | Périodes décennales et trentenaires (6) ; quinquennales plus tard. |
| C13 | Open-Meteo, 7 modèles, HighResMIP nommé en clair (D5, D6 confirmés). **Complétée par E6 (16/12/2026)** : DRIAS (RCP 4.5, RCP 8.5) en plus, jamais mélangé. |
| C14 | Table `fact_resume_climat` (C3) ajoutée. |
| C15 | Open-Meteo : une série par point, limite affichée (C6). |
| D16 | Moteur et précalcul en local dans `jimmy-data`, export CSV, chargement par `\copy`. |
| D17 | AlwaysData : site « Python WSGI » natif (C8). |
| D18 | Pages du MVP : accueil et recherche, carte du département, fiche commune (couches 1 et 2), fiche culture avec sources, sources et licences. |
| D19 | Comptes et favoris selon `rgpd.md` §9, après les pages ; faits partagés (option (a) de l'énoncé) à justifier dans la note. |
| D20 | Fusion dans `dev` dans l'ordre prévu, poussée sur Forgejo. GitHub de l'équipe seulement sur demande. |

### 1 quater. Décisions du 04/12/2026 au soir (Lord)

État détaillé de ce qui est fait, où, et comment le vérifier : [`avancement-j2.md`](#partie-9).

| N° | Décision | Où c'est fait |
|----|----------|---------------|
| E1 | ~~Hébergement : la base France (4,2 Go) reste en local, pas sur AlwaysData.~~ **Rectifiée le 10/12/2026** : application et base (précalcul, seuils) sur AlwaysData ; seule l'API Jimmy-Data reste en local. | — |
| E2 | Eau : on branche une règle **là où un seuil est sourcé** ; ailleurs la page prévient que le verdict est moins précis et dit ce qui manque. Tournesol : ETR/ETM > 70 % en phase végétative sans conséquence (Terres Inovia). Blé et maïs : aucun seuil, avertissement « Moins précis ». | data `32fee71`, app `feature/j2-comptes` |
| E3 | Blé resourcé sans AgriClim (B5) : 3 stades, épi 1 cm 950, épiaison 1620, maturité épiaison + 780 ; stade 2 nœuds fusionné (pas de source primaire). | data `0d639c8` |
| E4 | Comptes et favoris (D19) faits selon `rgpd.md` ; les 10 tests du §10 passent sur PostgreSQL. Envoi d'e-mail non branché. **Fusion de `feature/j2-comptes` dans `dev` demandée le 04/12 au soir.** | app `dev` |
| E5 | **Tranché le 04/12 au soir : la règle CHALEUR du tournesol est plafonnée à RISQUE** (jamais CRITIQUE ; marges absolues : OK jusqu'à S − 10 %, RISQUE au-delà). Contexte : tournesol NON_VIABLE dans le Gers. Le 28 °C est sourcé mais décrit comme la limite haute de l'optimum, pas un seuil de dégâts ; la tolérance de 2 jours et les marges relatives sont calculées, non sourcées. | data `f9798a9`, app `dev` ; recalculé et rechargé : Auch passe à A_RISQUE en 2021-2050 |

### 1 quinquies. Rectification du 10/12/2026 (Lord)

**E1 rectifiée le 10/12/2026 (Lord)** : l'application et la base PostgreSQL (faits précalculés, référentiel des seuils) sont sur **AlwaysData**. Ce qui reste en local, c'est **uniquement l'API Jimmy-Data** (séries climatiques accumulées, moteur et calcul du précalcul), pour les données qu'on ne trouve pas en ligne.

### 1 sexies. Décision des 14 au 16/12/2026 (Lord) : périmètre et hébergement

| N° | Décision | Où c'est écrit |
|---|---|---|
| **E6** | **MVP** : le blé dans le 77 (507 communes) ; Open-Meteo et DRIAS (RCP 4.5, RCP 8.5), jamais mélangés ; tout le site sur AlwaysData avec une base compacte, sans aucune série ; la carte garde la forme de la France, seul le 77 y a des résultats ; l'API Jimmy-Data (ex-FLORA-Data) reste sur le poste de l'équipe ou une machine cloud, pour le précalcul, et n'est appelée que par la commande de chargement. **Projet complet** : la France métropolitaine et les 10 cultures du référentiel, toutes les sources et tous leurs modèles (Open-Meteo, DRIAS, NEX-GDDP) ; base et API dans le cloud, site toujours sur AlwaysData ; pages qui appellent l'API (période libre, saison simulée). Décidée du 14 au 16/12/2026. Modifie C5, C9, C11, D5 et C13. | [`architecture.md` §0](#partie-1), `clientApi.md` |

### 1 ter. Ce qui est fait au 04/12/2026 (fin de journée)

| Décision | Fait | Où |
|---|---|---|
| A5 | Le cycle n'est plus coupé à `duree_max_cycle` (gardée à titre indicatif). Il tourne jusqu'à `duree_limite_cycle` = 365 jours (`param_calcul`), une simple garde technique. S'il n'a pas fini, son issue est `NON_BOUCLE`, avec un score de 0. Règle `CYCLE_LONG` par culture (famille `CYCLE`, agrégat `duree_cycle`, non éliminatoire). Le seuil est le P90 de la durée semis-maturité des cycles **qui survivent**, sur 1991-2020, avec les règles du référentiel. Valeurs : blé 308 j, maïs 203 j, tournesol 167 j. Marges absolues : 10 % et 25 % de ce seuil. Pénalité de rendement, jamais une mort. | `jimmy_data/moteur.py`, `preparer_referentiel.py` ; `01_schema.sql` (`ck_regle_agregat`) |
| A5 (suite) | Gel d'automne : le maïs semé tard meurt avant maturité. Règle `MAIS_GRAIN` stade 4 `GEL_AUTOMNE` `t_min <= -2`, éliminatoire. Sources : Purdue (Nielsen), « 28ºF (-2.2ºC) » ; Iowa State, 07/10/2019, « 28°F or less for a couple hours will result in whole plant death ». Liens testés le 04/12. Sans elle, le P90 du maïs valait 304 jours, en comptant des cycles impossibles. | idem |
| B6 | Tournesol : `GEL_FLORAISON` `t_min <= -1` au stade 3, d'après NDSU 2021, chapitre 13 (« 30°F or less » à la pollinisation). Les cotylédons tolèrent -3,3 °C. La règle levée-floraison garde -1. **À relire.** | idem |
| B9 | `profil_score` : 4 familles à poids 1, méthode `DEFAUT`, pour chaque culture. | `04_referentiel_candidat.sql` |
| C14 | `fact_resume_climat` : jours de gel (`t_min < 0`), jours chauds (`t_max > 25`), cumul de pluie, en moyenne annuelle. | `01_schema.sql` |
| C11, C12, D16 | Le précalcul couvre la France : 7 modèles, 6 périodes, semis tous les 7 jours, environ 0,12 s par série sur un cœur. Il produit des CSV à clés naturelles. Le script `sql/20_charger_faits.sql` les charge : tables de transit, contrôle du nombre de lignes, rechargement possible. Chargement testé sur PostgreSQL jetable avec 40 points, deux fois de suite. | `jimmy_data/precalcul.py`, `outils/charger_faits.py` |

**Mesures sur la base locale (France entière, 04/12/2026)**

Chargement : schéma, E2 (6 399 points, 34 746 communes), puis tous les faits, en 30 minutes. Taille de la base : **4,2 Go**.

| Table | Lignes | Taille |
|---|---|---|
| `fact_stade` | 19,9 M | 2,9 Go |
| `fact_semis` | 5,4 M | 685 Mo |
| `completude` | 4,2 M | 484 Mo |
| `fact_indicateur` | 806 000 | 127 Mo |

C'est trop gros pour un compte AlwaysData gratuit : la France ira dans une base dans le cloud (décision E6 du 14/12/2026).
Autre piste : ne garder `fact_stade` que pour les deux périodes de 30 ans, seules garanties par le contrat (§7.1), soit environ 1 Go de moins.

Pages :
- Avant correction, une fiche commune prenait 12 s et une carte de département plus de 100 s. La vue `v_verdict_commune` était recalculée pour toute la France.
- Après la réécriture de la vue et l'ajout de la copie matérialisée `mv_verdict_commune` (12 s de rafraîchissement), une fiche commune répond en 0,2 à 0,3 s et une carte en 0,5 s.

Contrôle R8 : blé à Melun sur 2011-2020 → **VIABLE, 7 modèles sur 7**, meilleur score de 85 à 100.

**À relire (DATA)** : le tournesol sort `NON_VIABLE` à Auch (Gers, grande région de tournesol). Sur 2021-2050, la règle `CHALEUR` (t_moy > 28, SUNFLO) bloque dans 77 % des cas. Le seuil ou sa tolérance par stade est sans doute trop sévère. Il faut le comparer aux surfaces réelles avant de le garder.

**Pages du MVP (D18)** : les 5 pages sont faites (branche `feature/j2-pages`, fusionnée dans `dev`), avec l'entrée WSGI `wsgi.py` et `docs/deploiement-alwaysdata.md`. Le déploiement n'est pas fait.

**Ce qui reste ouvert après ces travaux :**
- ~~B5 : le blé n'est pas encore resourcé.~~ Fait le 04/12 au soir (E3).
- B8 : règles d'eau. Ce qui est sourcé :
  - FAO-56 donne Kc, p, Zr, Ky et Hargreaves (éq. 52) ;
  - la réserve utile vient d'un raster (`AWCr_mm_0_200.tif`) ;
  - Terres Inovia (24/06/2026) : au-delà de 70 % des besoins en eau couverts (ETR/ETM) en phase végétative, aucune conséquence sur la production du tournesol.

  Il manque des seuils français de déficit, par stade, pour le blé et le maïs.
- T01 : figer le contrat (A5 → `NON_BOUCLE`, A7, A8), puis tag.

### 2. Contrat, architecture, hébergement

| # | Question | Réponse ou proposition | Qui | Statut |
|---|---|---|---|---|
| **C3** | Où stocker le résumé climatique (story 3.3) : aucune table ne le prévoit | Table `fact_resume_climat (id_point, id_horizon, id_modele, jours_gel, jours_chaleur, precip_cumul)`, remplie par le précalcul | DEV + DATA | 🟢 |
| **C6** | Open-Meteo : pour 2 625 points sur 6 399, deux communes du même point diffèrent de plus de 0,5 °C (jusqu'à 8,8 °C), car la maille dépend de l'altitude demandée | MVP : une série par point, affichée comme limite connue (le 77 a peu de relief) | DEV + DATA | 🟠 |
| **C7** | 450 communes à plus de 7 km de leur point ; 360 communes de Corse sans réserve utile | **Fait le 04/12** (app `454bfc6`) : la fiche commune affiche la distance au-delà de 7 km et prévient quand la règle d'eau n'a pas pu être évaluée (131 points sur 6 399) | DATA | ✅ |
| **C8** | Serveur WSGI : `requirements.txt` contient gunicorn, le J1 prévoyait uWSGI | AlwaysData, site « Python WSGI » natif (D17) ; à vérifier au déploiement | DEV | 🟠 |
| **C9** | Volumes en base | Mesurés : 3,9 Go pour la France (§1 ter et `avancement-j2.md`) ; l'offre gratuite fait 1 Go, donc le MVP se limite au 77 ; la France ira dans le cloud (décision E6) | DEV | ✅ |

### 3. Données climatiques, licences, sources

Chiffres vérifiés : 7 modèles Open-Meteo × 6 399 points = 44 793 séries ; 90,5 % de complétude d'EC_Earth3P_HR sur 2041-2050, 81,9 % sur 2046-2050.

| # | Question | Réponse ou proposition | Qui | Statut |
|---|---|---|---|---|
| **D1** | FGOALS_f3_H : 3 688 jours incohérents (0,19 %), dont 588 avec `t_min > t_max` | On le garde. Les jours incohérents sont traités comme manquants (note §6, tests T10) | DATA | 🟢 |
| **D3** | NEX EC-Earth3 : +1,34 °C de `t_moy` et +1,74 °C de `t_max` par rapport à DRIAS sur 1991-2020 (77) | On le garde ; on ne compare qu'au sein d'une même source (R8) | DATA | 🟢 |
| **D4** | **Licences et mentions** | **Revu le 10/12/2026** (`sources-licences.md`, page Sources). Vérifié : Open-Meteo (lien à côté des données, fait dans le pied de page et la fiche commune), SAFRAN (Licence Ouverte 2.0), Agreste (Licence Ouverte), NEX (CC0 depuis 09/2022), STICS (logiciel CeCILL-C), DRIAS (04/12). **Corrigé** : les contours utilisés (jeu data.gouv.fr « Contours administratifs ») sont sous **ODbL**, pas sous Licence Ouverte. Reste : licence de la réserve utile (entrepôt bloqué aux robots, à lire dans un navigateur), fichiers de paramètres STICS, geo.api.gouv.fr, et décision ODbL si la table de réserve utile par commune est diffusée | DEV + DATA | 🟠 |
| **D6** | Scénario par défaut : la note vise la TRACC ; Open-Meteo n'a qu'un scénario (HighResMIP, proche du RCP 8.5) | Défaut = Open-Meteo / HighResMIP, nommé en clair à côté du verdict (R8). TRACC avec NEX ou DRIAS après le MVP | DATA | 🟠 |
| **D7** | Fin de plage Open-Meteo | **Vérifié le 04/12 sur les séries** : 6 modèles jusqu'au 31/12/2050 ; EC_Earth3P_HR s'arrête au 01/01/2050, comme le dit la documentation (d'où sa complétude de 90,5 % sur 2041-2050, décision D2) | DATA | ✅ |

### 4. Référentiel et calage (DATA)

| # | Question | Réponse ou proposition | Qui | Statut |
|---|---|---|---|---|
| **R1** | Référentiel relu par une personne | **Relu par Lord** : maïs et tournesol (03-04/12), règles du blé (03-04/12), puis le 04/12 au soir le blé resourcé (culture et 3 stades : INRAE Clermont, ARVALIS épi 1 cm, ARVALIS maturité ; primaire) et la règle d'eau du tournesol (Terres Inovia via Terre-net ; secondaire). GEL_FLORAISON du tournesol relu par Lord le 04/12 au soir (NDSU, primaire). Restent sans relecteur (vérifié dans `regles_candidates.csv`) : GEL du tournesol au stade 2 (source principale STICS ; NDSU seulement cité en note), GEL_AUTOMNE du maïs (Purdue, Iowa State), et les 3 règles CYCLE_LONG (calculées, sans source). `est_test` reste à `true` partout : le passer à `false` est une décision d'équipe | DATA | 🟠 |
| **R2** | `seuil_stade` « calculé, non sourcé » sur les 11 règles | Méthode du calage du maïs (`plan-calage-seuils-par-stade.md` §6-§7). Pour le blé, voir R5 | DATA | 🟠 |
| **R3** | Valeurs à corriger (`verification-referentiel-cultures.md` §1) : maïs 36 °C à la floraison, blé -4 °C seulement à partir de l'épi 1 cm (la page ARVALIS donne « -4 à -5 °C » sans préciser « sous abri »), colza, tournesol | Blé et maïs corrigés dans `04_referentiel_candidat.sql` ; colza absent ; tournesol à trancher par stade ; la mention « sous abri » reste à vérifier | DATA | 🟠 |
| **R5** | Calage du blé (1991-2025, 71 départements, 2 485 couples département × année) | **Non concluant** : AUC de 0,45 à 0,62 en laissant une année de côté (0,53 à 0,73 en laissant un bloc de départements), les 18 intervalles à 95 % contiennent 0,5 ; maïs, même méthode : 0,73 à 0,79. Deux corrections après audit : fichier Schauberger **RAW** au lieu de `FILTERED` (qui avait retiré les pires années, 2016 en tête) et tendance sans l'année évaluée. Le gel de montaison ressort faiblement mais surtout avant 2006 (rapport de chances 2,7 puis 1,2), la chaleur pas du tout. On garde les seuils de la littérature, score indicatif | DATA | ✅ |
| **R6** | Les 8 choix de calage (§9 du plan de calage) | Seuil du jour central au MVP ; période 1990-2025 ; score indicatif ; semis fixe, à écrire dans les limites. **Poids eau ≥ chaleur : recalculé le 04/12 avec Schauberger RAW** (`explorer_calage_mais_eau`, résultats dans `reference/calage/`). Maïs, 1990-2025, version centrée sur l'année, régression logistique : l'eau prédit les pertes mieux que la chaleur, gain d'AUC +0,111 [+0,059 ; +0,164] en laissant une année de côté et +0,124 [+0,068 ; +0,176] en laissant un bloc de départements. Avant RAW : +0,114 et +0,120. **L'hypothèse tient pour le maïs.** Limite : le test de contrôle (l'eau devrait peser plus sur le non irrigué que sur l'irrigué) n'est pas net, avec +0,045 [−0,010 ; +0,104] contre +0,071 [−0,042 ; +0,184] et des intervalles qui se chevauchent (16 ans d'Agreste). Rien à en tirer pour le blé (R5). Aucun poids changé : `profil_score` reste à 1 partout (B9) | DATA | 🟢 |
| **R7** | Dates de stades jamais comparées à Climadiag | À faire quand le moteur tourne ; Climadiag est un témoin, jamais une source | DATA | 🟠 |
| **R8** | Contrôle : « un blé en Seine-et-Marne sur 2011-2020 doit sortir `VIABLE` » | **OK** : Melun VIABLE 7/7 (base France du 04/12 soir) | DATA | ✅ |
| **R9** | Poids et marges par défaut de `param_calcul` (0,30 / 0,70 ; 10/25/50 % ; 93 %) non calibrés | **Affichés comme provisoires** sur la page Sources (app `dev`, 04/12) ; calibration toujours à faire (T19) | DATA | 🟢 |

### 5. Moteur : trous de la spécification

Trouvés en écrivant les résultats attendus de T20. Chaque convention est **appliquée par les tests** ; si DATA en choisit une autre, on change les attendus, pas le principe. Détail dans le README du jeu de tests.

| # | Trou | Convention retenue | Test | Statut |
|---|---|---|---|---|
| **A1** | Le jour du semis accumule-t-il des degrés-jours ? | Non : le premier jour compté est le lendemain (exemple `TraceCycle` du contrat corrigé) | tous | 🟢 |
| **A2** | Surplus de degrés-jours à la clôture d'un stade | Perdu, pas de report | évité par construction | 🟢 |
| **A3** | Bornes des niveaux | -10 % et +25 % inclus dans RISQUE, +50 % inclus dans CRITIQUE | `niveaux` | 🟢 |
| **A5** | Cycle non bouclé : le contrat n'a pas de valeur d'`issue` | Valeur `NON_BOUCLE` (score 0, compté comme échec dans `proba_reussite`), appliquée par le moteur et l'oracle ; reste à l'écrire dans le contrat (T01) | T08 | 🟢 |
| **A6** | Valeurs manquantes | Pas d'extrapolation ; `AVEC_RESERVE` est un avertissement | T05, T06 | 🟢 |
| **A7** | Jour sans `t_min` ou sans `t_max` | Manquant pour **toutes** les variables (contrat §8) ; `t_moy` jamais utilisée seule. Le moteur ne l'appliquait pas : corrigé le 04/12 (data, avec oracle et attendus T05/T06). Aucun jour concerné dans Open-Meteo (0 sur 9,26 M) | `test_a7_*`, T05, T06 | ✅ |
| **A8** | Fenêtre de semis : deux blocs de même longueur | Celui du meilleur score, sinon le premier ; la longueur prime | `test_a8_*` (data `8758922`) | ✅ |
| **A9** | Anomalies de `t_moy` | Comptées sur les jours du cycle seulement | T07 | 🟢 |
| **A10** | Cycles d'automne (semis N-1, campagne N) | Couvert par T12 (blé fictif en `PLAFOND`, cycle à cheval sur le 31/12) | T12 | ✅ |
| **A11** | Jour absent ou `t_min > t_max` | Aucun degré-jour ; voir §1 | T10, T11 | ✅ |

**Limites connues du jeu de tests** : les résultats attendus sont écrits à la main mais par le même auteur que l'oracle ; ils ne couvrent ni `MIN_MAX` dans un cycle complet, ni `max_consecutifs`, ni plusieurs règles dans un même stade, ni la fonction `evaluer()` (moyenne, `proba_reussite`). Un autre membre doit écrire au moins trois attendus indépendants.

### 6. Clôture du J2

| Tâche | État | Reste à faire |
|---|---|---|
| **T01** Figer le contrat | ✅ | Tag `contrat-v1` (04/12), puis **`contrat-v2.2`** (11/12) : agrégat `satisfaction_eau`, sens `min_requis`, gel inclusif (≤), échantillon E1 de référence testé en CI |
| **T10 / T11** Référentiel relu | 🔴 | R1 |
| **T17** Base | 🟠 | Base sur **AlwaysData** (E1 rectifiée le 10/12) : faits précalculés et seuils. France chargée et vérifiée en local (3,9 Go). Seule l'API Jimmy-Data reste en local |
| **T18** Requêtes SQL | ✅ | `sql/10_requetes_pages.sql` |
| **T19** Scoring et calibration | 🟠 | R5 (non concluant), R6 |
| **T20** Jeu de tests du moteur | ✅ | Jeu T20 + moteur vectorisé ; A1 à A11 tous couverts (A7, A8 ajoutés le 04/12) |
| **T21** RGPD | 🟠 | Comptes faits et testés (`rgpd.md` §11) ; mot de passe selon la CNIL ; tableau à côté de la carte. Manquent : responsable de traitement, journaux d'AlwaysData, envoi d'e-mail |
| **T22 / T30** Maquettes | ✅ | Écrans en HTML (PR #101) et dans Figma, tous les écrans faits (17/12/2026) |
| **T23** Document de conception | 🟠 | Assemblé (`docConception_sae301_FA2.md`, par `scripts/assembler_conception.py` : architecture, note, contrat, RGPD, sources ; annexes client API, avancement, points ouverts). PDF possible avec Calibre. Reste : relecture d'équipe (T25), maquettes (T22) |
| **T24** Journal IA | 🔴 | Chacun le sien, gabarit de l'énoncé §7.2 |
| **T25** Relecture croisée | 🔴 | Après T23 |
| **T26** Tag `J2` | 🔴 | En dernier |

**Ménage et organisation**
- Plusieurs branches de travail ne sont pas poussées (règle : seul le finalisé l'est) ; avant le tag J2, tout doit être fusionné dans `dev`, dans l'ordre `j2-conception` → `j2-schema-sql` → `docker` → `chore/retrait-client-openmeteo`, la branche `feature/j2-import-e2` s'y ajoutant.
- `F:\sae301\PrepaJ2\SAE301-FLORA2050` est une copie **périmée** (20/11) : à archiver.
- Dans `jimmy-data`, le venv local n'a pas `rasterio` : 2 tests (`test_reserve_utile_*`) échouent hors Docker.
- Reste du J1 : vérification manuelle des seuils du blé, tag `jalon-1`.
