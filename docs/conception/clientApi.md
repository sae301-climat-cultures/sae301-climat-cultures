# Client de l'API Jimmy-Data — conception

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026, refait le 16/12/2026 · Pôle DEV
> Le site ne parle qu'à notre API Jimmy-Data (`architecture.md` §3.4), jamais à Open-Meteo ni à DRIAS. Au MVP, le client sert au chargement de la base ; au projet complet, il sert aussi aux pages.

## 1. Rôle

Un seul module, `app/services/jimmy_data_client.py`, utilisé à deux niveaux :

| | MVP | Projet complet |
|---|---|---|
| Qui l'utilise | La commande de chargement (`scripts/charger_depuis_jimmy_data.py`), lancée par l'équipe ou par le workflow de chargement | En plus, les pages du site |
| Ce qu'il demande | Les communes et leurs points (`/communes`), les bilans de complétude (`/bilans`), les résultats précalculés (`/faits/<table>`) ; des séries au besoin (`/v1/climate`) | En plus : séries d'une commune (`/series`), période libre (`/evaluation`), saison simulée (`/cycle`) |
| Sources | Open-Meteo (HighResMIP) et DRIAS (RCP 4.5, RCP 8.5), une simulation par appel | En plus, NEX-GDDP |
| Où est l'API | Poste de l'équipe, ou machine cloud | Cloud, à côté de la base |

Au MVP, aucune page n'appelle le client : le site lit tout dans PostgreSQL.

## 2. Points d'entrée utilisés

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

## 3. Le chargement (MVP)

1. `/sante`, puis `/simulations` : la simulation demandée existe.
2. `/communes` : communes et points de la zone (E2), importés par `importer_e2.py`.
3. `/bilans` et `/faits/<table>` pour chaque simulation : Open-Meteo HighResMIP, DRIAS RCP 4.5, DRIAS RCP 8.5.
4. Tout est écrit dans un dossier de travail, vérifié (en-têtes, nombre de lignes, une seule source par fichier), puis chargé **en une transaction**. Une erreur avant la fin ne change rien à la base en ligne.
5. Le résumé donne le nombre de lignes par table et la taille de la base, à comparer à 1 Go.

## 4. Erreurs

| Cas | Détection | Chargement (MVP) | Pages (projet complet) |
|---|---|---|---|
| Paramètre refusé | HTTP 400, `{"erreur": "…"}` | Arrêt, message clair | Message, rien en cache |
| Simulation ou point inconnus | HTTP 404 | Arrêt : la base et l'API ne sont pas d'accord | Message, journalisé |
| Trop de requêtes | HTTP 429 | Pause d'une minute, puis reprise | Message, aucun nouvel essai |
| Fonction absente | HTTP 501 | Arrêt (route à écrire) | Fonction masquée |
| Erreur serveur, réseau | 5xx, délai dépassé | 3 essais (2, 4, 8 s), puis arrêt | Précalculé et message, délai de 3 s au plus |
| Réponse invalide | En-tête, colonnes ou longueurs inattendus ; plus de 200 Mo | Arrêt, rien chargé | Rejetée, rien en cache |

## 5. Cache et repli (projet complet)

- Flask-Caching, cache fichier hors du dossier servi ; clé = route et paramètres triés, jamais la clé d'accès ; durée 3 600 s ; jamais d'erreur en cache.
- Si l'API ne répond pas, la carte, le verdict, la fenêtre de semis et les stades restent affichés (ils viennent de la base) ; la courbe climatique et la période libre affichent « Calcul à la demande indisponible pour le moment », dans une zone `role="status"`.

## 6. Sécurité

| Risque | Mesure |
|---|---|
| Appel détourné | `JIMMY_DATA_URL` fixée par l'environnement, jamais par une requête ; TLS vérifié dès que l'API est hors du poste |
| Abus de l'API par un tiers | Clé d'accès partagée (`JIMMY_DATA_CLE`, en-tête HTTP), limite de débit côté API |
| Fuite de la clé | Seulement dans `.env` et les secrets GitHub ; jamais dans les journaux, le cache ou les messages |
| Données mélangées | Une simulation par appel ; le chargement refuse un fichier qui contient deux sources |
| Injection | Paramètres pris dans la base ou dans une liste fixe ; l'API valide à nouveau contre son catalogue |

## 7. Plan de test (pytest, sans réseau)

L'API est simulée : aucun test n'a besoin de Jimmy-Data en marche.

| # | Cas | Résultat attendu |
|---|---|---|
| C1 | Chargement complet sur des réponses enregistrées (Open-Meteo et DRIAS) | Lignes attendues dans chaque table ; deux sources distinctes |
| C2 | `/faits/<table>` contient deux sources | Refusé, rien chargé |
| C3 | 404 ou 501 au milieu du chargement | Arrêt, base inchangée |
| C4 | 429 puis 200 | Pause, puis chargement complet |
| C5 | 5xx quatre fois | Arrêt après 3 essais, base inchangée |
| C6 | CSV tronqué ou colonne manquante | Refusé, rien chargé |
| C7 | Clé d'accès | Dans l'en-tête, jamais dans les journaux |
| C8 | Chargement rejoué deux fois | Même base, pas de doublon |

Projet complet, en plus : réponse en cache au second appel ; page en 200 avec le précalculé si l'API est absente ou dépasse 3 s ; période libre invalide refusée sans appel.

## 8. En amont : les adaptateurs de Jimmy-Data

Jimmy-Data remplit son stock une seule fois ; le site n'est jamais concerné.

| Source | Comment | Stock pour le 77 |
|---|---|---|
| Open-Meteo | Client HTTP `flora_data/adaptateurs/openmeteo_client.py` (testé) : un modèle par appel, `daily` = `temperature_2m_min, temperature_2m_max, temperature_2m_mean, precipitation_sum`, du `1990-07-01` au `2050-12-31`. Environ 1 580 appels pondérés par série ; clé de l'équipe : environ 5 millions par mois. 400 : pas de nouvel essai ; 429 : arrêt et reprise ; 5xx : 3 essais. Cache par empreinte des paramètres, sans la clé | 623 séries (89 points × 7 modèles), 153 Mo |
| DRIAS | Fichiers NetCDF commandés sur le portail, convertis par l'adaptateur DRIAS ; pas de quota | 216 séries (108 points × 2 scénarios), 281 Mo, 1990-2100 |

Le client Open-Meteo de la PR #104 est devenu le client Jimmy-Data (`app/services/jimmy_data_client.py`, 16/12/2026) : même logique (appel, cache, nettoyage, analyse), même gestion d'erreurs. Comme Jimmy-Data répond comme Open-Meteo sur `/v1/climate`, seule l'adresse a changé (`JIMMY_DATA_URL`). Il lit en plus `/communes` et `/faits/<table>`, et vérifie le nombre de lignes reçues.

**Précalculs en base, plus tard.** Côté Jimmy-Data, `/faits/<table>` lit aujourd'hui les CSV du précalcul. Le jour où ils seront chargés en base, il suffit de régler `JIMMY_DATA_FAITS=base` : la route et le client ne changent pas (test `test_faits_en_base_rend_la_meme_chose_que_les_fichiers`).

## 9. Points ouverts

- [x] Écrire `/faits/<table>`, `/communes`, `/v1/climate` et la clé d'accès dans Jimmy-Data (16/12/2026).
- [ ] Écrire la commande de chargement (`scripts/charger_depuis_jimmy_data.py`) avec le client.
- [ ] Précalculer DRIAS (RCP 4.5 et RCP 8.5) pour le blé dans le 77.
- [ ] Ajouter au site le choix de la source et du scénario (aujourd'hui, une seule source, fixée par la configuration).
