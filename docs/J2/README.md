# Rendu J2 : Conception · Magensia · SAÉ 3.01 · Groupe FA2

Magensia (FLORA2050 jusqu'au 18/12/2026) dit à un non-expert si une culture restera viable dans sa commune d'ici 2050, quand la semer et pourquoi.

Les fichiers viennent de nos dépôts GitHub au 20/12/2026 : l'application `sae301-climat-cultures` et le pipeline avec son API, `jimmy-data`. Dans chaque dépôt, le tag `J2` pointe sur cet état. Certains fichiers gardent l'ancien nom FLORA2050.

## Ensemble (à la racine)

| Attendu | Où |
|---|---|
| Contrat d'interface DEV ↔ DATA | `contratInterface.md` : version 2.3 (sept échanges, dont l'API Jimmy-Data ; règles du contrat ; producteur, format, champs et garanties de chaque échange) |
| Base déployée sur AlwaysData | Site et base en ligne : https://sae301-climat.alwaysdata.net. Mise en place : `base-deployee-alwaysdata.md`. Déploiement automatique à chaque fusion dans `main` : `Base-AlwaysData-deploiement/workflows/` (CI sur base vide, déploiement, chargement des données) et `migrer.py` (chaque script SQL appliqué une seule fois) |

## DATA

Modèle dimensionnel, script de création de la base, référentiel cultures et seuils, module de calcul des indicateurs, RGPD, jeu de séries de test : voir `DATA/README.md`.

## DEV

Document de conception (architecture, maquettes, choix justifiés), client API et plan de tests, échantillon de séries au format du contrat : voir `DEV/README.md`.

## Pour lire vite

Commencer par `DEV/1-Document-conception/docConception.md` : le document de conception en une vingtaine de pages, qui renvoie aux documents détaillés.
