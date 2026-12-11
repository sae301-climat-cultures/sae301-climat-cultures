# Client API Open-Meteo — conception

> SAÉ 3.01 · Groupe FA2 · J2 · 20/11/2026 · Pôle DEV
> Sortie attendue : séries au format de `contratInterface.md` (E1 à E3).

## 1. Rôle

Adaptateur Open-Meteo du service FLORA-Data (architecture §3.4). Il récupère, **une seule fois par point × modèle**, les séries journalières de toute la plage utile, les met en cache, puis les exporte au format E1. Il n'est jamais appelé pendant la navigation : l'application lit la base ou le service FLORA-Data, jamais Open-Meteo directement.

## 2. Endpoint et paramètres

| | Valeur |
|---|---|
| URL (gratuite) | `https://climate-api.open-meteo.com/v1/climate` |
| URL (avec clé) | `https://customer-climate-api.open-meteo.com/v1/climate` + `apikey` |
| Méthode | `GET` |

| Paramètre | Valeur | Remarque |
|---|---|---|
| `latitude`, `longitude` | Centre de la commune ou du point | Ces valeurs viennent du référentiel, **jamais d'une saisie utilisateur** |
| `start_date`, `end_date` | `1990-07-01` → `2050-12-31` | Plage unique couvrant toutes les périodes, dont la référence 1991-2020 (contratInterface §3). Fin réelle **à vérifier** (T14). |
| `models` | **Un seul modèle par appel** | Le nommage des variables pour plusieurs modèles n'est pas documenté. On reste sur le format testé au J1. |
| `daily` | `temperature_2m_min,temperature_2m_max,temperature_2m_mean,precipitation_sum` | 4 variables : pas de surcoût lié au nombre de variables |
| `timezone` | `Europe/Paris` | Comme au J1 |
| `cell_selection` | `land` (défaut) | Explicite, pour la reproductibilité |
| `disable_bias_correction` | `false` (défaut) | Explicite. Limite documentée dans noteConception §8.2. |

L'API renvoie les coordonnées **du point de grille réellement utilisé** (`latitude`, `longitude`) et son altitude (`elevation`). Ce sont elles qui définissent `id_point` (contratInterface §4). Deux communes qui renvoient le même point partagent la même série : **on n'appelle qu'une fois**.

## 3. Coût en quota

Open-Meteo compte 1 appel par tranche de 14 jours, jusqu'à 10 variables. Une série de ≈ 22 100 jours pèse donc ≈ 1 580 appels.

| Volume | Appels pondérés |
|---|---|
| 1 point × 1 modèle | ≈ 1 580 |
| MVP : ≈ 60 points × 7 modèles | ≈ 660 000 |

Limites de l'offre gratuite : 600 appels par minute, 5 000 par heure, 10 000 par jour. Le précalcul doit donc **s'arrêter proprement et reprendre** là où il en était (§5).

## 4. Erreurs

| Cas | Détection | Réaction |
|---|---|---|
| Paramètre invalide | HTTP 400, JSON `{"error": true, "reason": "..."}` | Pas de nouvel essai. On journalise `reason` et on passe au suivant. |
| Quota dépassé | HTTP 429 | On arrête le lot. On reprend plus tard grâce au cache. **Pas de boucle de nouveaux essais** qui brûlerait le quota. |
| Erreur serveur | HTTP 5xx | 3 essais maximum, avec attente croissante (2 s, 4 s, 8 s), puis abandon de ce point × modèle. |
| Réseau | Délai dépassé, connexion refusée | Délai de 30 s par appel. Même règle que 5xx. |
| Réponse incomplète | Tableaux de `daily` de longueurs différentes, `time` absent, variable manquante | Rejet de la réponse. **Rien n'est écrit dans le cache.** |
| Valeurs incohérentes | `t_min > t_max`, `t_moy` hors de `[t_min ; t_max]`, `precip < 0` | Réponse **conservée telle quelle**. L'anomalie va dans le bilan de complétude (contratInterface §5). On ne corrige jamais. |

## 5. Cache

| Règle | Détail |
|---|---|
| Emplacement | `cache/openmeteo/`, **hors du dossier servi par Flask** et hors de Git (`.gitignore`) |
| Clé | Empreinte SHA-256 des paramètres de l'appel, triés et **sans la clé API**. Le nom de fichier ne vient jamais directement des paramètres. |
| Contenu | Réponse brute de l'API + métadonnées (`params`, `date_appel`, `url_sans_cle`) |
| Écriture | Dans un fichier temporaire, puis renommage. Un arrêt brutal ne laisse pas de fichier à moitié écrit. |
| Lecture | Si la clé existe, aucun appel réseau |
| Expiration | Aucune : les projections CMIP6 sont figées. On vide le cache seulement si les paramètres changent (fin de plage, modèles). |
| Reprise | Le précalcul parcourt la liste point × modèle et saute tout ce qui est déjà en cache |

## 6. Export pour DATA

Pour chaque point × modèle, à partir du cache :
1. `serie_{id_point}_{modele}_{scenario}.csv` au format de contratInterface §3 (`;`, `.`, UTF-8, champ vide pour une valeur absente) ;
2. une ligne de `bilan_completude.csv` par horizon (contratInterface §5) ;
3. `point_grille.csv` et `commune_point.csv` (contratInterface §4).

## 7. Sécurité

| Risque | Mesure |
|---|---|
| **Fuite de la clé API** | Clé uniquement dans `.env`. Jamais dans le code, les logs, les messages d'erreur ou le cache. L'URL journalisée est toujours `url_sans_cle`. |
| **Clé exposée via le dépôt** | `.env` dans `.gitignore`. Un `.env.example` vide est versionné. Si la clé a déjà été commitée un jour, il faut la **régénérer** : la supprimer de Git ne suffit pas. |
| **Épuisement du quota par un tiers** | Aucun appel API déclenché par une requête web au MVP. Après MVP, si un calcul à la demande est ajouté : seulement pour des combinaisons point × modèle × horizon **présentes en base**, avec une limite de débit par session. |
| **Parcours de répertoire** | Les noms de fichiers du cache sont des empreintes, jamais des valeurs saisies |
| **Réponse piégée ou trop grosse** | TLS vérifié (pas de `verify=False`), taille de réponse plafonnée, JSON validé (clés et longueurs attendues) avant toute écriture |
| **Licence** | Données sous CC BY 4.0 : attribution « Open-Meteo » sur toutes les pages (déjà dans la maquette) |

## 8. Plan de test (pytest, sans réseau)

L'API est simulée par des réponses enregistrées. Aucun test ne consomme de quota.

| # | Cas | Résultat attendu |
|---|---|---|
| 1 | Réponse 200 complète | CSV conforme au contrat, autant de lignes que de jours |
| 2 | Même appel deux fois | 1 seul appel réseau, le second vient du cache |
| 3 | HTTP 400 avec `reason` | Aucun nouvel essai, `reason` journalisée, rien dans le cache |
| 4 | HTTP 429 | Arrêt du lot, rien dans le cache, reprise possible |
| 5 | 5xx puis 200 | Succès au 2ᵉ essai |
| 6 | 5xx quatre fois | Abandon après 3 essais |
| 7 | Tableaux `daily` de longueurs différentes | Réponse rejetée, rien dans le cache |
| 8 | Une valeur `null` dans `t_min` | Champ vide dans le CSV, complétude de `t_min` < 100 % |
| 9 | `t_moy > t_max` sur un jour | Valeur conservée, anomalie comptée dans le bilan |
| 10 | Clé API dans `.env` | Absente des logs, du cache et des messages d'erreur |
| 11 | Arrêt pendant l'écriture du cache | Aucun fichier partiel lisible |
| 12 | Deux communes sur le même point | Un seul appel, deux lignes dans `commune_point.csv` |

Un test manuel, avec quota, valide ensuite : la fin réelle de la plage (2050), la structure de la réponse pour chacun des 3 modèles retenus, et le temps de réponse d'un appel de 40 ans.

## 9. Points ouverts

- [ ] Fin réelle de la plage : 2050-01-01 ou 2050-12-31 (T14).
- [ ] Clé de l'équipe : vérifier que son usage par un projet pédagogique est conforme aux conditions d'Open-Meteo. L'offre gratuite interdit l'usage commercial, mais la clé n'est pas exigée pour un usage non commercial.
