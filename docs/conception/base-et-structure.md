# Base de données et organisation du code

Mis à jour le 11/12/2026. Ce document résume :
- le rôle de chaque table du schéma `flora` ;
- pourquoi le code est rangé dans un dossier `app/`, avec un fichier `wsgi.py` à côté.

Les définitions exactes (colonnes, contraintes) sont dans `sql/01_schema.sql` et `sql/05_comptes.sql`. Les requêtes des pages sont dans `sql/10_requetes_pages.sql`.

## 1. Les tables du schéma `flora`

Le schéma est **en étoile** :
- au centre, les **faits**, c'est-à-dire les résultats du moteur, calculés à l'avance ;
- autour, les **dimensions**, qui décrivent ces faits (où, quand, quelle culture, quel modèle climatique).

Le site ne fait que **lire** ces tables. Seules les tables des comptes (§1.6) sont écrites par l'application.

### 1.1 Où : les lieux

| Table | Une ligne = | À quoi elle sert |
|---|---|---|
| `dim_point_grille` | un point de la grille climatique d'une source (ex. `P_48.50_2.70` pour Open-Meteo) | Unité de calcul : le moteur travaille sur les séries d'un point, pas d'une commune. Chaque source a sa propre grille. |
| `dim_commune` | une commune (code INSEE, nom, département) | Unité d'affichage : ce que l'utilisateur cherche et consulte. Carte, recherche, liste des communes d'un département. |
| `rattachement_commune` | une commune × une source → son point | Fait le lien entre ce qu'on affiche (la commune) et ce qu'on calcule (le point). Il est rempli par l'échange E2 (`commune_point.csv`). Une commune a un seul point par source. |

### 1.2 Quand, et avec quel climat

| Table | Une ligne = | À quoi elle sert |
|---|---|---|
| `dim_horizon` | une période de lecture (ex. 2041-2070), sur 30, 10 ou 5 ans | Choix de la période dans les pages. Une période est marquée **référence** : c'est elle qui sert de point de comparaison pour montrer l'évolution. |
| `dim_modele` | une simulation = source × modèle climatique × scénario | Permet d'ajouter une source (DRIAS, NEX-GDDP…) ou un scénario sans toucher aux faits. Le champ « retenu » dit si le modèle vote dans le verdict. |

### 1.3 Quoi : le référentiel agronomique

Ces tables sont figées par le contrat d'interface v2.2. Elles sont remplies par les migrations 02 à 04.

| Table | Une ligne = | À quoi elle sert |
|---|---|---|
| `dim_culture` | une culture (blé tendre, maïs…) | Liste des cultures et page « culture ». |
| `dim_stade` | un stade de développement d'une culture (levée, floraison…), avec ses codes BBCH et le cumul de degrés-jours pour l'atteindre | Déroulé des stades sur la fiche commune. Bornes du calcul phénologique. |
| `regle_stade` | une règle de risque appliquée à un stade (ex. gel pendant la floraison) | Le cœur du référentiel : variable, seuil du jour et comparateur, agrégat sur le stade, marges risque / critique / létal, **source scientifique et relecteur** (obligatoires pour une règle réelle, la base refuse sinon). Affichée sur la page « sources ». |
| `profil_score` | une culture × une famille de stress → un poids | Sensibilité de la culture à chaque stress, pour le score. Lue par le moteur (dépôt data), pas par les pages. Elle reste en base pour que le score puisse être vérifié. |
| `param_calcul` | un paramètre du moteur (clé, valeur, description) | Aucune constante cachée dans le code : les paramètres utilisés sont écrits en base. Lue par le moteur, pas par les pages. Même raison que ci-dessus. |

### 1.4 Les résultats du moteur (faits)

Ils sont calculés à l'avance par `jimmy_data.precalcul` (dépôt data), puis chargés par `sql/20_charger_faits.sql`. Le **grain**, c'est-à-dire ce que représente une ligne, va du plus large au plus fin :

| Table | Une ligne = | À quoi elle sert |
|---|---|---|
| `fact_indicateur` | point × culture × période × modèle | Le résumé : verdict (`VIABLE`, `A_RISQUE`, `NON_VIABLE`, `NON_EVALUABLE`), meilleur score, meilleure date de semis, fenêtre de semis, stade et règle bloquants, complétude. C'est ce qu'on voit en premier sur la fiche commune. |
| `fact_semis` | … × une date de semis | Score et probabilité de réussite pour chaque date de semis testée. Sert à la courbe « quand semer ? ». |
| `fact_stade` | … × une date de semis × un stade | Pour chaque stade : combien d'années l'atteignent, avec quel niveau de risque, à quelles dates. Sert au déroulé des stades. **C'est la plus grosse table (≈ 700 000 lignes pour l'Île-de-France et le Gers).** |
| `completude` | ligne de `fact_indicateur` × une règle | Part des jours avec des données utilisables pour chaque règle, et statut `CALCULABLE`, `AVEC_RESERVE` ou `INSUFFISANT`. Le site affiche ainsi la fiabilité du résultat au lieu de la cacher. |
| `fact_resume_climat` | point × période × modèle | Repères climatiques simples : jours de gel, jours chauds, cumul de pluie (moyennes annuelles). |

### 1.5 Les vues de synthèse

| Vue | À quoi elle sert |
|---|---|
| `v_verdict_commune` | Synthèse entre modèles climatiques. Le verdict retenu est le **médian** ; en cas d'égalité, c'est le moins favorable. Seuls les modèles retenus comptent. On ne mélange jamais deux sources ni deux scénarios. |
| `mv_verdict_commune` | Copie **matérialisée** de la vue précédente : le résultat est stocké au lieu d'être recalculé à chaque page. Sans elle, une page de département prendrait plusieurs secondes. Elle est rafraîchie à chaque chargement de faits. Lue par la carte, la fiche commune et les départements. |
| `v_verdict_departement` | Répartition des communes d'un département par verdict. On compte les communes, on ne fait **pas** de moyenne des scores. |

### 1.6 Les comptes (`sql/05_comptes.sql`)

Ce sont les seules tables écrites par l'application. Le détail RGPD est dans `docs/conception/rgpd.md`.

| Table | À quoi elle sert |
|---|---|
| `utilisateur` | Compte : adresse e-mail, empreinte du mot de passe (argon2id, jamais le mot de passe), dates de création et de dernière connexion. |
| `vue_partagee` | Un résultat consulté (commune, culture, période, source, scénario, verdict au moment de l'ajout), sans donnée personnelle. Partagé entre utilisateurs et gardé si un compte est supprimé. |
| `favori` | Lien entre un utilisateur et une vue enregistrée, avec un nom facultatif. Supprimé avec le compte, la vue reste. |
| `reinitialisation` | Jetons de « mot de passe oublié » : empreinte SHA-256 du jeton (jamais le jeton), date d'expiration. |
| `echec_connexion` | Compteur d'échecs de connexion : au 6e échec de suite, la connexion est refusée pendant un délai qui double à chaque nouvel échec. On stocke l'empreinte de l'adresse, ni l'adresse ni l'IP. |

### 1.7 Hors du schéma

| Table | À quoi elle sert |
|---|---|
| `public.flora_migration` | Historique des scripts `sql/0*.sql` déjà appliqués : nom du fichier et empreinte. Tenu par `scripts/migrer.py`, qui n'applique chaque script qu'une fois et refuse un script modifié après coup. |

### 1.8 Ce qui prend de la place

Le nombre de tables ne pèse rien. Ce qui compte, c'est le nombre de **lignes** dans `fact_stade` et `fact_semis`.

| Zone | Taille en base |
|---|---|
| MVP : le 77, blé, Open-Meteo et DRIAS, version compacte (résultats seulement) | quelques dizaines de Mo (estimé) |
| Île-de-France + Gers, 3 cultures (en ligne le 11/12/2026) | 171 Mo (mesuré) |
| Projet complet : France entière, 3 cultures | ≈ 3,9 Go (mesuré) |

L'offre gratuite d'AlwaysData est limitée à 1 Go, fichiers et base ensemble. Le MVP y tient largement. Pour la France entière, la base passe dans le cloud (le site reste sur AlwaysData) au lieu de réduire les tables : on garde ainsi le détail par modèle (décision E6, [`architecture.md` §0](architecture.md)).

## 2. Pourquoi un dossier `app/` et un fichier `wsgi.py` à côté

```
sae301-climat-cultures/
├── app/                 le code de l'application (un paquet Python)
│   ├── __init__.py      create_app() : fabrique l'application
│   ├── config.py        configurations (développement, tests, production)
│   ├── db.py            accès à la base, requêtes lues dans sql/10_requetes_pages.sql
│   ├── comptes.py       comptes, favoris (seules écritures en base)
│   ├── affichage.py     mise en forme (dates, verdicts…)
│   ├── blueprints/      les pages, regroupées : main (carte, commune, culture, sources…) et auth (comptes)
│   ├── templates/       le HTML (Jinja)
│   └── static/          CSS
├── wsgi.py              point d'entrée pour le serveur
├── sql/  scripts/  tests/  docs/
```

**`app/` contient le code.** Ce n'est pas un simple script, c'est un **paquet** : il a une fonction `create_app()`, et non une application créée au chargement du fichier. On l'appelle avec la configuration voulue :
- les **tests** appellent `create_app(TestConfig)` sur une base de test ;
- le **développement** utilise la configuration par défaut ;
- la **production** appelle `create_app(ProdConfig)`.

C'est l'organisation recommandée par Flask (*application factory*, avec des *blueprints* pour les pages).

**`wsgi.py` est le point d'entrée du serveur, et rien d'autre.** Un serveur web Python (AlwaysData, gunicorn dans le `Dockerfile`) a besoin d'un fichier qui fournit l'objet application tout prêt. `wsgi.py` fait juste ça : `create_app(ProdConfig)`, avec deux noms pour le même objet. AlwaysData appelle `wsgi.py:app` ; gunicorn appelle `wsgi:application`, le nom standard.

**Pourquoi il est à l'extérieur de `app/` :**
- il est à la racine, là où le serveur le cherche (son répertoire de travail est la racine du projet) ;
- le dossier `app/` ne contient que du code réutilisable, et il ne lance rien quand on l'importe. Les tests peuvent donc l'importer sans démarrer une application de production ;
- c'est la séparation classique entre *ce que fait l'application* (`app/`) et *comment on la lance* (`wsgi.py`).

Il y avait auparavant un `app.py` à la racine. Il a été supprimé le 11/12/2026 : il portait le même nom que le dossier `app/`, ce qui créait une confusion à l'import, et il faisait double emploi avec `wsgi.py`.
