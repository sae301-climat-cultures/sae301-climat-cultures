# Client de l'API Jimmy-Data

Le site ne parle qu'à notre API Jimmy-Data, jamais à Open-Meteo ni à DRIAS. Tout passe par un seul module, `app/services/jimmy_data_client.py`. Les routes et leurs réponses sont fixées par le contrat d'interface ([`contratInterface.md`](../../contratInterface.md) §9).

## 1. Rôle

| | MVP | Projet complet |
|---|---|---|
| Qui l'utilise | Le chargement des données dans la base | Le chargement n'existe plus ; les pages du site l'utilisent |
| Ce qu'il demande | `/sante`, `/simulations`, `/communes`, `/bilans`, `/faits/<table>` | En plus : `/referentiel`, `/series`, `/evaluation`, `/cycle` |
| Sources | Open-Meteo (HighResMIP), DRIAS (RCP 4.5, RCP 8.5), une simulation par appel | Toutes les sources et tous leurs modèles |
| Où est l'API | Poste de l'équipe ou machine cloud | Cloud |

Au MVP, aucune page n'appelle le client : le site lit tout dans PostgreSQL.

Fonctions du module :

| Fonction | Rôle |
|---|---|
| `sante()` | Vérifie que l'API répond |
| `communes(source, departement)` | Rattachement commune → point (E2) |
| `faits(table, source, scenario, departement ou id_points, …)` | Une table de résultats en CSV ; vérifie la table demandée, la zone, et que le nombre de lignes reçu est celui de l'en-tête `X-Lignes` |
| `appeler(modele, commune, source, scenario)` | Série d'un modèle par `/v1/climate`, avec le cache disque |
| `nettoyer()`, `analyser()` | Mettent une série au format E1 (valeurs absentes gardées, arrondi à 2 décimales) et comptent les jours de gel et de chaleur |
| `main(commune)` | Outil en ligne de commande : télécharge chaque modèle d'une commune. Un modèle en erreur est noté dans le journal (`data/erreurs/`) sans arrêter les autres |

## 2. Le chargement (MVP)

1. `/sante`, puis `/simulations` : la simulation demandée existe.
2. `/communes` : communes et points de la zone (E2), importés par `scripts/importer_e2.py`.
3. `/bilans` et `/faits/<table>` pour chaque simulation : Open-Meteo HighResMIP, DRIAS RCP 4.5, DRIAS RCP 8.5.
4. Tout est écrit dans un dossier de travail, vérifié (en-têtes, nombre de lignes, une seule source par fichier), puis chargé en une transaction (`scripts/charger_donnees.py`, `sql/20_charger_faits.sql`). Une erreur avant la fin ne change rien à la base en ligne.
5. Le résumé donne le nombre de lignes par table et la taille de la base, à comparer à 1 Go.

## 3. Erreurs

| Cas | Ce que fait le client | Chargement (MVP) | Pages (projet complet) |
|---|---|---|---|
| Paramètre refusé (400) | Lève `ErreurParametres` avec le message de l'API, sans nouvel essai | Arrêt, message clair | Message, rien en cache |
| Point ou simulation inconnus (404) | Lève `ErreurParametres`, sans nouvel essai | Arrêt : la base et l'API ne sont pas d'accord | Message, journalisé |
| Trop de requêtes (429) | Lève `ErreurQuota` tout de suite | Pause d'une minute, puis reprise | Message, aucun nouvel essai |
| Route pas encore écrite (501) | Traitée comme une erreur serveur : 3 essais, puis `ErreurJimmyData` | Arrêt | Fonction masquée |
| Erreur serveur (5xx) ou réseau | 3 essais, séparés par 2 puis 4 secondes, puis `ErreurJimmyData` | Arrêt, base inchangée | Message après 3 s au plus |
| Nombre de lignes différent de `X-Lignes` | Lève `ErreurJimmyData` | Arrêt, rien chargé | Réponse rejetée, rien en cache |

Délais réseau : 3 s pour se connecter, 30 s pour lire. Les pages du projet complet utilisent un délai total de 3 s.

## 4. Cache

- Le client garde un cache disque dès le MVP (`data/cache/`, hors du dossier servi). La clé est une empreinte des paramètres et de l'adresse, jamais de la clé d'accès.
- Seule une réponse 200 est mise en cache, jamais une erreur.
- Au projet complet, les pages gardent les réponses une heure (Flask-Caching). Si l'API ne répond pas, la zone concernée affiche « Données indisponibles pour le moment » dans une zone `role="status"`, et le reste de la page s'affiche.

## 5. Sécurité

| Risque | Mesure |
|---|---|
| Appel détourné | Adresse de l'API fixée par la variable `JIMMY_DATA_URL`, jamais par une requête ; TLS vérifié dès que l'API est hors du poste |
| Abus de l'API par un tiers | Clé partagée (`JIMMY_DATA_CLE`) envoyée dans l'en-tête `X-Cle-API` ; limite de débit côté API |
| Fuite de la clé | Seulement dans `.env` et les secrets GitHub ; jamais dans l'URL, le cache, les journaux ni les messages |
| Données mélangées | Une simulation par appel ; le chargement refuse un fichier qui contient deux sources |
| Injection | Paramètres pris dans la base ou dans une liste fixe ; l'API les valide à nouveau contre son catalogue |

## 6. Tests

L'API est simulée : aucun test n'a besoin de Jimmy-Data en marche ni du réseau. Les cas F-1 à F-16 et leur état sont dans [`plan-de-tests.md`](plan-de-tests.md) §6.

## 7. En amont : les adaptateurs de Jimmy-Data

Jimmy-Data remplit son stock une seule fois, et le site n'est jamais concerné.

| Source | Comment | Stock pour le 77 |
|---|---|---|
| Open-Meteo | Client HTTP `jimmy_data/adaptateurs/openmeteo_client.py` : un modèle par appel, 4 variables journalières, de 1990 à 2050. Environ 1 580 appels pondérés par série, pour un quota d'environ 5 millions par mois | 623 séries (89 points × 7 modèles), 153 Mo |
| DRIAS | Fichiers NetCDF commandés sur le portail, convertis par l'adaptateur DRIAS, sans quota | 216 séries (108 points × 2 scénarios), 281 Mo, 1990-2100 |

Comme `/v1/climate` répond comme l'API d'Open-Meteo, le client du site n'a eu à changer que son adresse quand il est passé d'Open-Meteo à Jimmy-Data.
