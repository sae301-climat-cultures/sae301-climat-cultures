# Client de l'API FLORA-Data — conception

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026, refait le 16/12/2026 · Pôle DEV
> Le site ne parle qu'à notre API FLORA-Data (`architecture.md` §3.4). Open-Meteo n'est appelé que par FLORA-Data, pour remplir son stock de séries (§9).

## 1. Rôle

Le client est le module du site qui interroge l'API FLORA-Data (`app/services/flora_data_client.py`). Il sert à ce qui ne peut pas être précalculé : tout le reste est lu dans PostgreSQL.

| | MVP | Projet complet |
|---|---|---|
| Courbe climatique d'une commune | `GET /series` : températures et pluie du point de la commune, 7 modèles | Idem, avec le choix de la source et du scénario |
| Verdict sur une période libre | `GET /evaluation` : blé, une commune, campagnes `[a ; b]` | Toutes les cultures calculées |
| Saison simulée jour par jour | — | `GET /cycle` |
| Où est l'API | Second site sur AlwaysData, séries du 77 | Cloud, séries de la France |

Le client n'est jamais indispensable : si l'API ne répond pas, la page montre le précalculé et le dit (§6).

## 2. Points d'entrée utilisés

Adresse de base : variable d'environnement `FLORA_DATA_URL`. Toutes les requêtes sont des `GET` en HTTPS.

| Route | Paramètres | Réponse utilisée |
|---|---|---|
| `/sante` | — | `{"statut": "ok", "simulations": n}` : message si le service est arrêté |
| `/series` | `source`, `modele`, `scenario`, `id_point`, `debut` et `fin` (dates `AAAA-MM-JJ`), `format=json` | Lignes E1 (`date, t_min, t_max, t_moy, precip`), `null` pour une valeur absente. Un modèle par appel : 7 appels par courbe, mis en cache |
| `/evaluation` | `source`, `scenario`, `id_point`, `culture`, `debut`, `fin` (années de campagne) | Par modèle : verdict, meilleur score, fenêtre de semis, courbe de semis (mêmes champs que `fact_indicateur` et `fact_semis`, contrat §8) ; plus la synthèse entre modèles et le badge de fiabilité |
| `/cycle` (projet complet) | idem + `date_semis` | `TraceCycle` (contrat §8) |

`/points`, `/simulations` et `/bilans` servent à la préparation des données, pas au site.

## 3. Ce qui est envoyé

| Paramètre | D'où il vient | Contrôle avant l'appel |
|---|---|---|
| `id_point` | Table `rattachement_commune` de la base, **jamais une saisie** | Présent en base pour la commune et la source |
| `source`, `scenario`, `modele` | Table `dim_modele` | Simulation `retenu = true` |
| `culture` | Table `dim_culture` | Culture calculable (MVP : le blé) |
| `debut`, `fin` | Formulaire de la fiche commune | Entiers, `1991 ≤ debut ≤ fin ≤ 2050` ; sinon message, sans appel |

## 4. Erreurs

| Cas | Détection | Réaction du site |
|---|---|---|
| Paramètre refusé | HTTP 400, `{"erreur": "…"}` | Message « période ou commune non prise en charge » ; journalisé |
| Point ou simulation inconnus | HTTP 404 | Même message ; journalisé comme anomalie (base et API désaccordées) |
| Trop de requêtes | HTTP 429 | « Service très demandé, réessayez dans une minute » ; aucun nouvel essai |
| Fonction pas encore disponible | HTTP 501 | La fonction est masquée, pas d'erreur affichée |
| Erreur serveur | HTTP 5xx | Précalculé + message ; aucun nouvel essai pendant la page |
| Réseau | Connexion 1 s, lecture 3 s dépassées | Idem |
| Réponse invalide | JSON illisible, champs ou longueurs inattendus, réponse de plus de 2 Mo | Rejetée, rien dans le cache, journalisée |

Une page ne fait jamais plus d'un essai : l'utilisateur attend 3 s au plus.

## 5. Cache

| Règle | Détail |
|---|---|
| Outil | Flask-Caching, cache fichier, hors du dossier servi et hors de Git |
| Clé | Route + paramètres triés (empreinte SHA-256) ; jamais la clé d'accès |
| Durée | 3 600 s. Les séries ne changent pas, mais le référentiel peut être corrigé |
| Ce qui n'est pas mis en cache | Les erreurs et les réponses rejetées |

## 6. Repli quand l'API manque

- La carte, le verdict, la fenêtre de semis et les stades viennent de la base : ils s'affichent toujours.
- La courbe climatique et la période libre affichent « Calcul à la demande indisponible pour le moment », dans une zone `role="status"`.
- `/sante` est interrogé une fois par minute au plus ; le résultat est gardé en cache.

## 7. Sécurité

| Risque | Mesure |
|---|---|
| Appel détourné vers un autre serveur | `FLORA_DATA_URL` fixée par l'environnement, jamais par une requête ; TLS vérifié |
| Abus de l'API par un tiers | Clé d'accès partagée entre le site et l'API (`FLORA_DATA_CLE`, en-tête HTTP), limite de débit côté API |
| Fuite de la clé | Seulement dans `.env` et les variables d'AlwaysData ; jamais dans les journaux, le cache ou les messages |
| Injection | Paramètres pris en base ou convertis en entiers bornés ; l'API valide à nouveau contre son catalogue |
| Réponse piégée | Taille plafonnée, JSON validé avant usage, rendu échappé par Jinja |

## 8. Plan de test (pytest, sans réseau)

L'API est simulée : aucun test n'a besoin de FLORA-Data en marche.

| # | Cas | Résultat attendu |
|---|---|---|
| C1 | `/series` répond 200 | Lignes lues, valeurs `null` gardées comme absentes |
| C2 | Même appel deux fois | Un seul appel réseau, le second vient du cache |
| C3 | 400, 404 | Message prévu, rien dans le cache |
| C4 | 429 | Message prévu, aucun nouvel essai |
| C5 | 501 sur `/evaluation` | Fonction masquée, page en 200 |
| C6 | Délai dépassé, 5xx | Page en 200 avec le précalculé et le message |
| C7 | JSON tronqué ou trop gros | Réponse rejetée, rien dans le cache |
| C8 | `debut > fin`, année hors bornes | Aucun appel, message à l'utilisateur |
| C9 | Clé d'accès | Envoyée dans l'en-tête, absente des journaux et du cache |
| C10 | Commune sans point rattaché | Aucun appel |

Test manuel, sur AlwaysData : temps de réponse de `/evaluation` pour une commune du 77, et mémoire occupée par les deux sites.

## 9. En amont : l'adaptateur Open-Meteo de FLORA-Data

FLORA-Data remplit son stock une seule fois par point × modèle, avec son client Open-Meteo (`flora_data/adaptateurs/openmeteo_client.py`, testé). Le site n'est jamais concerné.

| Sujet | Règle |
|---|---|
| Point d'entrée | `https://climate-api.open-meteo.com/v1/climate` (ou l'adresse client avec la clé de l'équipe) |
| Paramètres | Un modèle par appel ; `daily` = `temperature_2m_min, temperature_2m_max, temperature_2m_mean, precipitation_sum` ; du `1990-07-01` au `2050-12-31` ; `timezone=Europe/Paris` |
| Coût | 1 appel par tranche de 14 jours : environ 1 580 appels pondérés par série. Offre gratuite : 600 par minute, 5 000 par heure, 10 000 par jour ; clé de l'équipe : environ 5 millions par mois |
| Stock actuel | 44 793 séries pour la France, dont 623 pour le 77 : aucun appel à refaire pour le MVP ni pour la France |
| Erreurs | 400 : pas de nouvel essai ; 429 : arrêt du lot, reprise plus tard ; 5xx et réseau : 3 essais (2, 4, 8 s) ; réponse incomplète rejetée ; valeurs incohérentes gardées et comptées dans le bilan E3 |
| Cache | Empreinte des paramètres sans la clé, écriture atomique, aucune expiration (projections figées) |
| Clé | Dans `.env` seulement, jamais dans les journaux ni dans l'URL enregistrée |

Le client Open-Meteo de la PR #104 (gestion d'erreurs, cache, journal) suit la même logique ; elle sert de base au client FLORA-Data, dont seules l'adresse et les routes diffèrent.

## 10. Points ouverts

- [ ] Écrire `/evaluation` dans FLORA-Data (aujourd'hui 501) et décrire sa réponse dans le contrat (v2.3).
- [ ] Ajouter la clé d'accès à l'API FLORA-Data.
- [ ] Mesurer disque et mémoire des deux sites sur AlwaysData.
