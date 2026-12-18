# Plan de tests d'ensemble : Magensia

> SAÉ 3.01 · Groupe FA2 · J2 · 11/12/2026
> Rassemble tous les tests du projet : ce que chacun vérifie, où il se trouve, et s'il tourne seul (CI) ou à la main.

## 1. Stratégie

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

Les valeurs agronomiques des jeux de test sont fictives (`est_test = true`) : un test vérifie un calcul, pas la vérité agronomique.

## 2. Données d'entrée : contrat E1 et cas limites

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

## 3. Calcul (dépôt `jimmy-data`)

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

## 4. Base de données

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

Commande pour B-7 et B-8 (base de test uniquement, le schéma est recréé) :

```
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_contraintes.sql
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_vues.sql
```

**À faire** : ajouter ces deux scripts à la CI, après les migrations.

## 5. Pages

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

## 5 bis. Client de l'API Jimmy-Data et chargement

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
| F-8 | Page DRIAS | Déplacé au §5 (P-13) : c'est un test de page, pas du client | | | | |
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

- HTTP 429 (F-4) : `clientApi.md` §4 annonce « pause d'une minute, puis reprise », mais `_get()` lève tout de suite `ErreurQuota`, sans attendre ni retenter. À corriger : `clientApi.md` §4 (dire que `_get()` lève `ErreurQuota` et que la pause et la reprise reviennent à la commande de chargement), ou ajouter la pause dans `_get()`.
- Attentes sur 5xx et réseau (F-4) : `clientApi.md` §4 annonce 3 essais avec des attentes de 2, 4 et 8 s. Avec `ESSAIS = 3` et `time.sleep(2 ** essai)`, `_get()` fait 3 appels séparés par 2 attentes, de 2 s puis 4 s : l'attente de 8 s n'arrive jamais. À corriger : `clientApi.md` §4 (« 3 essais, attentes de 2 puis 4 s »).
- Colonnes du CSV de `/faits` (F-5) : `clientApi.md` §4 (« Réponse invalide ») prévoit de refuser une colonne manquante, mais `faits()` ne vérifie que le nombre de lignes (`X-Lignes`). À corriger : ajouter un contrôle de l'en-tête par table dans `faits()`, ou limiter `clientApi.md` §4 au contrôle de `X-Lignes` au MVP.
- Cache du client (F-10) : `clientApi.md` §5 et `architecture.md` §2 placent le cache dans le projet complet, mais `appeler()` en a déjà un au MVP (`data/cache/`). À corriger : `clientApi.md` §5 (dire que le cache fichier existe dès le MVP).
- Comportements non documentés (F-14, F-15) : `main()` continue modèle par modèle après une erreur, et `serie()` lit les clés suffixées par le modèle ; aucun document ne les décrit. À corriger : `clientApi.md` §1 ou §3 (dire à quoi sert `main()` au MVP et ce qu'il fait d'un modèle en erreur).

## 6. RGPD et sécurité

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

## 7. Déploiement

`deployer.yml`, à chaque fusion dans `main` : tests (`ci.yml`), mise à jour du code sur AlwaysData, migrations, redémarrage du site, puis contrôle que `/api/health`, `/` et `/sources` répondent en 200. Un échec fait échouer le run, visible sur la PR.

`charger-donnees.yml` (release `donnees-*`) : migrations, import E2, chargement des faits ; tout code de sortie non nul fait échouer le run (`shell: bash`, pipefail).

## 8. Recette manuelle (avant chaque jalon)

Chaque test est passé au jalon où ce qu'il vérifie existe : M-9 au J3 avec DRIAS, M-6 pendant le travail sur l'accessibilité, après le MVP.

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

## 9. Lancer les tests

```
pip install -r requirements.txt pytest
python scripts/tester_avec_pgserver.py        # PostgreSQL jetable + migrations + pytest, comme la CI
python -m pytest -q tests/test_echantillon_e1.py   # format E1 seul, sans base
```

## 10. Recette du 11/12/2026 (site en ligne)

Testeur : Lord le 11/12 ; M-3 et M-4 par AG7 le 17/12. Site : https://sae301-climat.alwaysdata.net, version `main` e4949bf.

| # | Résultat | Constat |
|---|---|---|
| M-1 | ✅ OK | « Melun » mène directement à la fiche (une seule commune). Les 3 cultures × 2 périodes donnent chacune verdict, fiabilité et fourchette (ex. maïs : ⚠ À risque, 66 à 95, sur 1991-2020 ; ✔ Viable, 73 à 100, sur 2021-2050). Le choix reste sélectionné et dans l'URL. |
| M-2 | ✅ OK | Fiche → département (même culture et période) → 507 liens vers les communes, qui gardent culture et période. |
| M-3 | ✅ OK (17/12, AG7) | Création de compte, ajout d'un favori, déconnexion puis reconnexion : le favori est retrouvé. |
| M-4 | ✅ OK (17/12, AG7) | Export puis suppression du compte : fichier téléchargé, compte supprimé. Remarque : dans le JSON exporté, chaque favori n'a que le code INSEE, sans le nom de la commune. Corrigé le 17/12 (PR #111) : l'export donne aussi le nom. |
| M-5 | ✅ OK (code) | Éléments natifs seulement (liens, boutons, champs, listes) ; aucun `outline: none` : focus visible du navigateur. À confirmer au clavier pendant M-3. |
| M-6 | Prévu pour l'accessibilité (après le MVP) | NVDA sur la fiche commune. Pas demandé au J2 : l'accessibilité est notée après le MVP. Le verdict a déjà un libellé et une icône en plus de la couleur (contrat §7.1). |
| M-7 | ❌ → ✅ corrigé | Badge « À risque » : contraste 4,24 (< 4,5) → couleur `#9c5d00`, 5,28. Bordure des champs : 1,89 (< 3) → `#7d8573`, 3,84. Les 15 autres couples texte / fond passent (5,1 à 14,3). |
| M-8 | ❌ → ✅ corrigé | À 360 px, la fiche commune débordait (largeur 467 px, tableaux trop larges). Après correction (tableaux qui défilent seuls, en-tête et listes qui passent à la ligne) : 360 px sur l'accueil, le département, la fiche commune et le compte. |
| M-9 | Prévu au J3 (MVP) | Quand DRIAS sera précalculé et le choix de la source ajouté au site. |
