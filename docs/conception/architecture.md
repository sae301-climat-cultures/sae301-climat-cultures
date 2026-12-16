# Architecture applicative — FLORA2050

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026
> Décrite à deux niveaux : le **MVP** (§0, livré au J3) et le **projet complet**, vers lequel elle tend.
> Reprend l'architecture du document d'analyse du J1 et l'adapte au modèle phénologique (`contratInterface.md`, `noteConception.md`).

## 0. Le MVP et le projet complet

Le code est le même aux deux niveaux. Ce qui change, c'est le volume de données et l'endroit où elles sont hébergées.

| | MVP | Projet complet |
|---|---|---|
| Territoire | Le 77 : 507 communes, rattachées à 89 points de grille | France métropolitaine : 34 746 communes, 6 399 points |
| Cultures | Blé tendre d'hiver | Blé, maïs et tournesol (déjà calculés), puis les autres cultures du référentiel, une par une quand leurs seuils sont relus |
| Données climatiques | Open-Meteo, 7 modèles, scénario HighResMIP, servies par FLORA-Data | En plus, DRIAS et ses deux scénarios, pour comparer les scénarios sans mélanger les sources |
| Périodes | 30 et 10 ans précalculées ; période libre calculée à la demande | En plus : 5 ans, évolution année par année, saison simulée jour par jour |
| Site Flask | AlwaysData, offre gratuite | AlwaysData, inchangé |
| Base PostgreSQL | AlwaysData : référentiel, résultats du 77, comptes | Cloud gratuit, région de l'Union européenne, France entière. Le site ne change que `DATABASE_URL`. |
| API FLORA-Data | Second site sur AlwaysData, avec les séries du 77 (153 Mo) | Dans le cloud, avec les séries de la France (11 Go pour Open-Meteo) |
| Client API (§3.4) | Le site demande à FLORA-Data les séries d'une commune et la période libre | En plus : la saison simulée et le choix du scénario |
| Taille de la base | Quelques dizaines de Mo (estimé ; 171 Mo mesurés pour l'Île-de-France et le Gers avec 3 cultures) | 3,9 Go avec 3 cultures (mesuré) ; environ 10 Go avec 10 cultures (estimé) |

Règles valables aux deux niveaux :
- ce qui peut être précalculé l'est, et le site le lit en base. FLORA-Data ne sert qu'à ce qui dépend d'un choix libre de l'utilisateur ;
- si FLORA-Data ne répond pas, les pages affichent le précalculé et le disent ;
- le site n'appelle jamais Open-Meteo, ni un poste de l'équipe : seulement des services hébergés ;
- on ne mélange jamais deux sources, le scénario est nommé à côté du verdict, et le détail par modèle est conservé.

**Passage au projet complet** (décision E6, `points-ouverts.md`) : accord de l'enseignant pour un hébergeur en plus d'AlwaysData ; connexion d'AlwaysData vers une base extérieure testée ; document RGPD mis à jour (nouveau sous-traitant).

**Écart avec le J1** : le J1 prévoyait les principales cultures du 77, plus deux cultures non cultivées aujourd'hui. Le MVP approfondit le blé, seule culture dont toutes les données sont prêtes ; les autres reviennent au projet complet.

## 1. Vue d'ensemble

```mermaid
flowchart LR
    subgraph Local["Poste de l'équipe (préparation)"]
        OM[("Open-Meteo<br/>Climate API")] --> ADA["Adaptateur Open-Meteo<br/>+ cache"]
        ADA --> PQ[("Séries Parquet<br/>format E1")]
        PQ --> PRE["Précalcul<br/>(moteur phénologique)"]
    end
    subgraph AD["AlwaysData (MVP)"]
        WEB["Flask (site Python WSGI)<br/>routes · services · templates Jinja"]
        PG[("PostgreSQL<br/>schéma en étoile")]
        API["API FLORA-Data<br/>séries du 77 + moteur"]
        WEB -- "SQL écrit à la main, paramètres liés" --> PG
        WEB -- "client FLORA-Data (HTTPS)" --> API
    end
    PRE -- "faits (CSV → COPY)" --> PG
    PQ -- "copie des séries du 77" --> API
    NAV["Navigateur<br/>HTML · CSS · SVG"] -- HTTPS --> WEB
```

Trois chaînes (le service FLORA-Data du §3.4 vit dans son propre dépôt) :
- **Préparation**, sur le poste de l'équipe : téléchargement des séries, simulation des cycles, export des faits, chargement dans PostgreSQL. C'est la seule chaîne qui consomme du quota Open-Meteo.
- **Consultation** : Flask lit les tables de faits et rend les pages. Carte, verdicts, fenêtre de semis et stades viennent tous de la base.
- **Direct** : pour la période libre et la courbe climatique d'une commune, le client du site interroge l'API FLORA-Data (§3.4).

Au projet complet, PostgreSQL et l'API FLORA-Data passent dans le cloud ; le site, les chaînes et le code ne changent pas.

## 2. Choix techniques (repris du J1)

| Couche | Choix | Justification |
|---|---|---|
| Back | Python 3 + Flask | Léger, compatible avec les 256 Mo de RAM d'AlwaysData. Kit de démarrage du prof. Même langage que le moteur DATA : intégration sans traduction. |
| Base | PostgreSQL, schéma en étoile, 6 périodes précalculées | MVP : le 77 et le blé tiennent dans l'offre gratuite d'AlwaysData (**1 Go**, fichiers et base). Projet complet : la France (3,9 Go) va dans une base PostgreSQL dans le cloud, lue par le même site. |
| Accès aux données | SQLAlchemy (déjà en place dans `app/config.py`), pilote psycopg. Requêtes du schéma en étoile **écrites à la main** avec `text()` et des paramètres liés. ORM possible pour les tables applicatives (compte, favoris). | On garde l'outillage de l'équipe tout en écrivant et en expliquant nous-mêmes les jointures en étoile, qui sont évaluées. Les paramètres liés empêchent l'injection SQL. |
| Front | Jinja (rendu serveur) + CSS + JS natif | Pas de chaîne de build, HTML sémantique accessible, moins de surface d'attaque. |
| Graphiques | SVG généré côté serveur (gabarits Jinja) | Aucune bibliothèque JavaScript. Courbe de semis avec la bande entre modèles. Chaque graphique est doublé d'un tableau pour l'accessibilité. |
| Carte | MVP : SVG d'un point par commune, sans fond de carte. Projet complet : contours communaux (Admin Express, simplifiés) | Information jamais portée par la couleur seule. Aucune tuile externe, donc aucun appel à un tiers depuis le navigateur. |
| Client API | `requests` vers l'API FLORA-Data (`app/services/`), délai de 3 s, cache de 3 600 s | Une page ne reste jamais bloquée : si le service ne répond pas, elle affiche le précalculé (`clientApi.md`). |
| Cache utilisateur | Flask-Caching (fichier, 3 600 s) | MVP : réponses du client FLORA-Data. Projet complet : vues fréquentes (F10). |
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
- plusieurs communes partagent le même point : calculer par commune referait le même calcul plusieurs fois et dupliquerait les lignes (507 communes pour 89 points dans le 77) ;
- le volume de `fact_stade` est divisé d'autant, ce qui garde la base petite ;
- le passage à la France entière ne change rien au code : le département reste un paramètre, il faut seulement une base plus grande (3,9 Go, §0).

### 3.2 Le moteur phénologique est un module isolé

Le moteur est un **paquet Python pur**, hébergé dans le dépôt **`sae301-flora-data`** (décision C4 du 03/12/2026) : il ne sera pas recopié dans le dépôt de l'application. Il ne connaît ni Flask, ni PostgreSQL, ni l'API. Il reçoit une série (format E1 du contrat) et un référentiel, et il renvoie des faits ou la trace d'un cycle (contrat, E5 et E6).

Conséquences :
- **testable seul** avec pytest et des séries synthétiques, sans base ni réseau ;
- **une seule implémentation** des règles de noteConception §3 à §5, utilisée par le précalcul et, plus tard, par la vue « saison simulée » ;
- DEV et DATA travaillent en parallèle : DATA développe le moteur sur l'échantillon de séries, DEV développe l'application sur des faits d'exemple au bon format.

### 3.3 Les tables de détail sont précalculées

`fact_semis` (score selon la date de semis) et `fact_stade` (déroulé phase par phase) sont produites par le précalcul, comme `fact_indicateur`. La page résultat ne fait que des `SELECT`. Seuls la période libre (MVP) et la saison simulée jour par jour (story 4.6, projet complet) sont calculées à la demande, par FLORA-Data.

### 3.4 Service FLORA-Data : notre propre API de données et de calcul

FLORA-Data a deux rôles : préparer les résultats précalculés, sur le poste de l'équipe, et répondre au site pour ce qui ne peut pas être précalculé. Le schéma ci-dessous montre le projet complet ; la dernière colonne du tableau dit ce qui sert au MVP.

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

| Point d'entrée | Rôle | Réponse | MVP | État au 16/12 |
|---|---|---|---|---|
| `GET /sante` | État du service | JSON | oui | fait |
| `GET /simulations` | Sources, modèles et scénarios disponibles | JSON | oui | fait |
| `GET /points` | Points de grille d'une source | JSON | oui | fait |
| `GET /series` | Série d'un point × simulation sur une plage : courbe climatique d'une commune | CSV ou JSON au format E1 | oui | fait |
| `GET /bilans` | Bilan de complétude d'une simulation (par point et par période) | CSV ou JSON au format E3 | oui, en préparation | fait |
| `GET /evaluation` | Verdict, fenêtre et courbe de semis pour une **période libre** | JSON, mêmes champs que `fact_indicateur` et `fact_semis` | oui | **à écrire** (répond 501) |
| `GET /cycle` | Trace d'une **saison simulée** (année, puis zoom mois, semaine, jour) | JSON `TraceCycle` (contrat E6) | non, projet complet | à écrire |

**Dépôt séparé.** FLORA-Data vit dans son propre dépôt (`sae301-flora-data`), à côté de celui de l'application. On ne mélange pas le code de production de l'application web avec les briques d'extraction et leurs centaines de Go de données. Les deux dépôts ne se parlent que par le contrat d'interface (E1 à E3) et par cette API. Chacun a son `docker compose` : l'application joint FLORA-Data sur `FLORA_DATA_URL`.

Règles :
- **les adaptateurs** convertissent unités, noms de variables et grilles. Tout ce qui sort est au format E1 ;
- **les séries sont stockées une fois**, en Parquet (compact, lecture rapide par point). Plus aucun appel externe après le téléchargement ;
- **un seul contrôle qualité pour toutes les sources** : bilan E3 par point × simulation × période, sans jamais corriger une valeur ;
- **une commune a un point par source**, car chaque source a sa grille (table de rattachement commune × source) ;
- **les réponses à la demande sont mises en cache** : même requête, même réponse, sans recalcul ;
- **sécurité** : paramètres validés contre la liste des points, des simulations et des cultures connus, limite de débit par client, clé d'accès partagée avec le site seul (à ajouter), pas de chemin de fichier construit à partir d'une saisie, accès en lecture seule aux séries.

**Hébergement (décision E6).** MVP : un second site sur AlwaysData, à côté de l'application, avec les seules séries du 77 (153 Mo) ; le stock complet (séries de la France, DRIAS, NEX) et le précalcul restent sur le poste de l'équipe. Projet complet : l'API et les séries de la France dans le cloud, à côté de la base.

Dans tous les cas, l'application reste utilisable sans le service : les périodes de 30 et 10 ans sont en base.

### 3.5 Lecture multi-échelle

| Niveau | Où est la donnée |
|---|---|
| 30 ans (par défaut), avec détail par stade | Précalculé en base (`fact_indicateur`, `fact_semis`, `fact_stade`) |
| 10 ans | Précalculé en base, comme les 30 ans |
| Période libre (MVP) | Service FLORA-Data, `GET /evaluation` |
| 5 ans (projet complet) | À précalculer (décision C12) |
| 1 an, puis mois, semaine, jour (projet complet) | Service FLORA-Data, `GET /cycle` |

Le contrat ne garantit le détail par stade que pour 30 ans. Il est stocké pour les 6 périodes tant que la place le permet.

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
├── services/               # Client FLORA-Data : séries d'une commune, période libre (MVP), saison simulée (projet complet)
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
| Résultat, en direct (MVP) | Courbe climatique de la commune ; verdict sur une période libre | API FLORA-Data `/series`, `/evaluation` |
| Fiche culture (F2) | Stades, règles, sources et statuts | `dim_stade`, `regle_stade` |
| Bilan commune | Verdict de chaque culture | `v_verdict_commune` |
| Compte (déjà fait, hors engagement du MVP) | Email, favoris | `utilisateur`, `favori`, `vue_partagee` |

## 6. Faisabilité

| Contrainte | Estimation | Statut |
|---|---|---|
| Quota Open-Meteo | Le site n'appelle jamais Open-Meteo. Les séries sont téléchargées une fois par FLORA-Data : celles du 77 (623 séries) et de la France (44 793) sont déjà en stock. | MVP et projet complet : aucun appel à refaire. |
| Précalcul | Blé, France entière : 4,7 min sur un échantillon extrapolé ; le 77 en représente 1,4 % | MVP : quelques secondes. Hors serveur web. |
| Période libre | Une commune, 7 modèles : environ 0,3 s en local (lecture et évaluation mesurées séparément) | À mesurer sur AlwaysData. |
| Base | MVP : quelques dizaines de Mo (estimé). France, 3 cultures : 3,9 Go (mesuré) | MVP dans 1 Go ; projet complet dans le cloud. |
| Disque AlwaysData (1 Go) | Séries du 77 (153 Mo), deux environnements Python (FLORA-Data utilise pandas et pyarrow), base | **À mesurer** avant le déploiement de FLORA-Data. |
| RAM serveur (256 Mo) | Flask + SQLAlchemy pour le site ; pandas pour FLORA-Data | **À mesurer** avec les deux sites en marche. |
| Temps de page | `SELECT` indexés sur les clés de faits ; appel direct borné à 3 s | Cible < 1 s par requête, < 3 s par page. |

## 7. Risques d'architecture

| Risque | Parade |
|---|---|
| Le référentiel par stades n'est pas prêt à temps | Le moteur et l'application avancent sur un référentiel de test, marqué comme tel, sans jamais l'afficher comme sourcé. |
| MVP : les deux sites dépassent 1 Go de disque ou 256 Mo de RAM | FLORA-Data reste sur le poste de l'équipe pour la démonstration ; le site marche sans lui (pas de période libre). Mesure à faire avant le déploiement. |
| MVP : FLORA-Data ne répond pas | Délai de 3 s, puis la page affiche le précalculé et un message (`clientApi.md`). |
| Projet complet : AlwaysData gratuit ne peut pas joindre une base extérieure | À tester en SSH avant le passage. Sinon : base France réduite (≈ 0,6 Go) ou accord de l'enseignant pour une autre solution. |
| Projet complet : la base dans le cloud est exposée | TLS, port ouvert aux seules adresses d'AlwaysData et de l'équipe, secrets en variables d'environnement. |
| Contours GeoJSON trop lourds pour la carte | Simplifier les géométries (mapshaper) et servir un fichier statique par département. |
| Dérive entre le moteur et le contrat | Tests pytest écrits à partir des exemples de noteConception §4. Toute modification du contrat passe par une nouvelle version. |
