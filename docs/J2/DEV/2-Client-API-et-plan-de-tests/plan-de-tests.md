# Plan de tests

Ce plan rassemble les tests de Magensia : ce que chacun vérifie, où il se trouve, et s'il tourne seul (CI) ou à la main.

## 1. Ce qui est testé

| Élément | Testé | Pas testé ici |
|---|---|---|
| Format des données (contrat E1, E2) | Échantillon et cas limites | |
| Moteur de calcul | Jeu à résultats connus, dépôt `jimmy-data` | Justesse agronomique des seuils : c'est la relecture du référentiel et la calibration qui la vérifient |
| Base de données | Migrations, contraintes, vues, requêtes des pages | Montée en charge de la base France |
| Client de l'API | Appels, erreurs, cache, clé | API réelle : elle est simulée |
| Pages | Chaque écran et ses cas d'erreur | Rendu visuel : vérifié en recette |
| Comptes et RGPD | Mots de passe, jetons, CSRF, cookies, export, suppression | Envoi d'e-mails, pas encore branché |
| Déploiement | Pages en ligne après chaque mise en production | |

## 2. Approche

| Niveau | Outil | Quand |
|---|---|---|
| Données d'entrée | pytest, sans base | Chaque PR (CI) |
| Calcul | pytest, dépôt `jimmy-data` | Avant chaque fusion du dépôt data |
| Base | pytest sur un PostgreSQL vide, plus deux scripts SQL | CI ; scripts SQL à la main |
| Client de l'API | pytest, `requests.get` et `time.sleep` remplacés | Chaque PR (CI) |
| Pages, comptes | pytest, client de test Flask | Chaque PR (CI) |
| Déploiement | GitHub Actions (`deployer.yml`) | Chaque fusion dans `main` |
| Recette | À la main, grille du §10 | Avant chaque livraison |

La CI (`ci.yml`) crée un PostgreSQL vide, applique toutes les migrations, vérifie qu'une deuxième passe n'a rien à appliquer, puis lance `pytest tests`.

Les valeurs agronomiques des jeux de test sont fictives (`est_test = true`) : un test vérifie un calcul, pas la vérité agronomique.

## 3. Critères de réussite

- Une PR vers `dev` ne se fusionne que si la CI est verte.
- Une mise en production échoue si une page de contrôle (`/api/health`, `/`) ne répond pas en 200.
- Une recette est réussie quand tous ses cas sont OK, ou KO avec une issue ouverte et corrigée avant la livraison suivante.

## 4. Données d'entrée

Fichier : `tests/test_echantillon_e1.py`. Jeux : `docs/contrat/echantillon_E1/` (Melun 2049, 4 modèles) et `docs/contrat/echantillon_E1/cas_limites/` (résultats attendus dans `attendus.md`).

| # | Cas | Attendu | Auto |
|---|---|---|---|
| E1-1 | Chaque série de l'échantillon | En-tête, séparateur `;`, nom de fichier conforme au contrat, une ligne par jour | ✅ |
| E1-2 | Jours de gel de Melun 2049 | Gel (t_min ≤ 0) / gel fort (≤ −2) : 8/0, 34/17, 38/21, 21/6 selon le modèle | ✅ |
| E1-3 | Valeur manquante (`t_min` ou `t_max` vide) | Le jour est manquant et ne compte jamais comme gel : 2/1 | ✅ |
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

## 5. Calcul (dépôt `jimmy-data`)

Dossier `jimmy_data/tests/`, lancé par `python -m pytest -q`.

| Fichier | Vérifie |
|---|---|
| `test_moteur.py`, `jeu_test_moteur/` | Moteur phénologique : stades, degrés-jours, verdict par culture sur un jeu à résultats connus |
| `test_seuil_jour.py`, `test_jours_toleres.py` | Seuils inclusifs, nombre de jours tolérés avant de dégrader le verdict |
| `test_bilan_hydrique.py` | Bilan hydrique et réserve utile |
| `test_qualite.py` | Bilan de complétude : jours manquants, incohérents, séries trop courtes |
| `test_referentiel.py`, `test_preparer_referentiel.py`, `test_references.py` | Référentiel des seuils : format, codes, sources |
| `test_calage.py`, `test_calibration.py` | Calage des modèles sur la période de référence |
| `test_open_meteo.py`, `test_openmeteo_client.py` | Client de l'API Open-Meteo : réponses, erreurs, nouvelles tentatives, cache |
| `test_drias.py` | Lecture des séries DRIAS |
| `test_precalcul.py`, `test_jimmy_data.py` | Production des faits E2 de bout en bout |

## 6. Client de l'API Jimmy-Data

Fichier `tests/test_jimmy_data_client.py`. Aucun test ne dépend du réseau. Les cas notés « MVP » attendent le chargement direct depuis l'API.

| # | Cas | Attendu | Test | État |
|---|---|---|---|---|
| F-1 | Chargement complet d'une zone, Open-Meteo puis DRIAS, sur des réponses enregistrées | Bon nombre de lignes par table, rattachement propre à chaque source, sources jamais mélangées | | MVP |
| F-2 | CSV de `/faits` qui contient deux sources | Refus immédiat, base intacte | | MVP |
| F-3 | 404 ou 501 au milieu du chargement | Arrêt, transaction annulée, base inchangée | | MVP |
| F-4 | 429, puis 5xx ou réseau répétés | 429 : `ErreurQuota` sans nouvel essai ; 5xx ou réseau : 3 essais puis erreur | `test_429`, `test_5xx_et_reseau_trois_essais` | Partiel : durées d'attente non vérifiées, base inchangée à couvrir avec le MVP |
| F-5 | CSV tronqué, table ou zone invalides | Refus si le nombre de lignes diffère de `X-Lignes`, si la table ou la zone manquent | `test_faits_verifie_le_nombre_de_lignes` | Partiel : en-tête `X-Lignes` absent et colonnes manquantes non testés |
| F-6 | Clé `JIMMY_DATA_CLE` | Dans l'en-tête `X-Cle-API`, jamais dans l'URL | `test_cle_dans_l_en_tete` | Partiel : absence dans le journal et le cache non vérifiée |
| F-7 | Chargement rejoué à l'identique | Même nombre de lignes, aucun doublon | | MVP |
| F-9 | Erreur 4xx | `ErreurParametres` avec le message de l'API, un seul appel | `test_erreur_4xx_sans_nouvel_essai_et_raison_lisible` | Couvert |
| F-10 | `/v1/climate` puis même appel | Bons paramètres ; second appel servi par le cache | `test_appel_comme_open_meteo_puis_cache` | Couvert |
| F-11 | Erreur 500 | Jamais écrite en cache | `test_erreur_jamais_en_cache` | Couvert |
| F-12 | Demande DRIAS | `source` et `scenario` envoyés | `test_drias_envoie_source_et_scenario` | Partiel : une réponse d'une autre source n'est pas refusée |
| F-13 | `nettoyer()` | Code INSEE gardé, arrondi à 2 décimales, valeur absente gardée (jamais 0) | `test_nettoyer_garde_la_commune_et_les_absences` | Couvert |
| F-14 | Clés `daily` suffixées par le modèle | Variable lue quand même | `test_cles_suffixees_par_le_modele` | Couvert |
| F-15 | `main()` avec un modèle en erreur et une commune inconnue | Modèle en erreur noté dans le journal, les autres continuent ; commune inconnue refusée | `test_main_produit_la_serie_et_le_journal` | Couvert |
| F-16 | Commune par code INSEE | Trouvée ; un code postal (`77000`) est refusé | `test_communes_par_code_insee` | Couvert |

Côté Jimmy-Data, un test vérifie que `/faits` rend exactement le précalcul.

## 7. Base de données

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

B-7 et B-8 se lancent sur une base de test uniquement, car le schéma est recréé :

```
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_contraintes.sql
psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_vues.sql
```

## 8. Pages

Le site en ligne affiche la maquette (fichier `tests/test_maquette.py`, lignes P-14 à P-16). Les pages calculées depuis la base restent testées avec la maquette coupée (fichier `tests/test_pages.py`, lignes P-1 à P-13).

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
| P-12 | Code INSEE, département ou culture inconnus ; culture ou période inconnue dans l'URL | 404 ; pour les paramètres, « aucun résultat » | ✋ recette |
| P-13 | Fiche d'une commune avec DRIAS (RCP 4.5 ou RCP 8.5) | Source et scénario nommés, mention « un seul modèle », ni fourchette entre modèles ni « n modèles sur 7 » | MVP |
| P-14 | `/` avec la maquette en ligne | La maquette, avec la vue Département | ✅ |
| P-15 | Anciennes adresses (`/departement/77`, `/commune/77288`, `/culture/1`, `/compte/…`, `/sources`, `/confidentialite`) | Renvoi vers la vue de la maquette qui les remplace | ✅ |
| P-16 | `/api/health` avec la maquette en ligne | 200 : les API restent servies | ✅ |

## 9. RGPD et sécurité

Fichier `tests/test_comptes.py`. Les règles testées sont celles de [`rgpd.md`](../../DATA/5-Conception-RGPD/rgpd.md).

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
| R-11 | Comptes inactifs | Purgés après 2 ans | ✅ |
| R-12 | Navigation complète sans compte | Toutes les pages du MVP fonctionnent | ✋ recette |
| R-13 | Secrets | Aucun secret dans le dépôt ; `DATABASE_URL` et les clés passent par les secrets GitHub | ✋ revue de PR |

## 10. Déploiement et recette

`deployer.yml`, à chaque fusion dans `main` : tests, mise à jour du code sur AlwaysData, migrations, redémarrage, puis contrôle des pages. `charger-donnees.yml` : migrations, import E2, chargement des faits ; tout code de sortie non nul fait échouer le run.

Recette à la main, avant chaque livraison. Chaque cas est passé dès que ce qu'il vérifie existe.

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

On note pour chaque recette : la date, le testeur, les cas OK ou KO, et l'issue ouverte pour chaque KO.

## 11. Résultats de la recette de décembre 2026

Site en ligne https://sae301-climat.alwaysdata.net, testé par Ethan Scelles (11/12/2026) et Arvin (M-3 et M-4, 17/12/2026).

| # | Résultat | Constat |
|---|---|---|
| M-1 | ✅ OK | « Melun » mène directement à la fiche (une seule commune). Les 3 cultures × 2 périodes donnent chacune verdict, fiabilité et fourchette (ex. maïs : ⚠ À risque, 66 à 95, sur 1991-2020 ; ✔ Viable, 73 à 100, sur 2021-2050). Le choix reste sélectionné et dans l'URL. |
| M-2 | ✅ OK | Fiche → département (même culture et période) → 507 liens vers les communes, qui gardent culture et période. |
| M-3 | ✅ OK (Arvin) | Création de compte, ajout d'un favori, déconnexion puis reconnexion : le favori est retrouvé. |
| M-4 | ✅ OK (Arvin) | Export puis suppression du compte : fichier téléchargé, compte supprimé. Remarque : dans le JSON exporté, chaque favori n'a que le code INSEE, sans le nom de la commune. Corrigé (PR #111) : l'export donne aussi le nom. |
| M-5 | ✅ OK (code) | Éléments natifs seulement (liens, boutons, champs, listes) ; aucun `outline: none` : focus visible du navigateur. À confirmer au clavier pendant M-3. |
| M-6 | Prévu pour l'accessibilité (après le MVP) | NVDA sur la fiche commune, prévu avec le travail sur l'accessibilité, après le MVP. Le verdict a déjà un libellé et une icône en plus de la couleur. |
| M-7 | ❌ → ✅ corrigé | Badge « À risque » : contraste 4,24 (< 4,5) → couleur `#9c5d00`, 5,28. Bordure des champs : 1,89 (< 3) → `#7d8573`, 3,84. Les 15 autres couples texte / fond passent (5,1 à 14,3). |
| M-8 | ❌ → ✅ corrigé | À 360 px, la fiche commune débordait (largeur 467 px, tableaux trop larges). Après correction (tableaux qui défilent seuls, en-tête et listes qui passent à la ligne) : 360 px sur l'accueil, le département, la fiche commune et le compte. |
| M-9 | Prévu avec le MVP | Quand DRIAS sera précalculé et le choix de la source ajouté au site. |

## 12. Lancer les tests

```
pip install -r requirements.txt pytest
python scripts/tester_avec_pgserver.py             # PostgreSQL jetable, migrations et pytest, comme la CI
python -m pytest -q tests/test_echantillon_e1.py   # format E1 seul, sans base
```
