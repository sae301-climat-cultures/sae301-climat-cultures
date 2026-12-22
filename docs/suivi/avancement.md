# État d'avancement à la fin de la conception

Ce qui est fait, où le trouver, et ce qui reste pour le MVP.

## Fait

| Livrable | Où | Vérifié par |
|---|---|---|
| Schéma en étoile, comptes, migrations | `sql/01` à `05`, `scripts/migrer.py` | CI : migrations sur base vide, deuxième passe vide |
| Référentiel blé, maïs, tournesol, sourcé et relu | `sql/04_referentiel_candidat.sql`, page Sources | Contrainte de traçabilité, relecture par Ethan Scelles |
| Moteur, précalcul, bilan hydrique | Dépôt `jimmy-data` | 313 tests (1 ignoré) |
| API Jimmy-Data : `/sante`, `/simulations`, `/points`, `/communes`, `/bilans`, `/series`, `/faits`, `/v1/climate` ; clé d'accès et limite de débit | `jimmy_data/api.py` | Tests du dépôt data, dont `/faits` contre le précalcul |
| Contrat d'interface v2.3 | `docs/conception/contratInterface.md` | `tests/test_echantillon_e1.py` en CI |
| Échantillon E1 au format du contrat (Melun 2049, 4 modèles) et cas limites | `docs/contrat/echantillon_E1/` | Même test |
| Site : la maquette cliquable en ligne à la place des pages ; pages calculées (accueil, département, fiche commune, fiche culture, sources, comptes, Confidentialité) gardées derrière le réglage `FLORA_MAQUETTE=0` | `app/` | 87 tests sur PostgreSQL jetable |
| Client de l'API Jimmy-Data | `app/services/jimmy_data_client.py` | 12 tests, API simulée |
| Site en ligne sur AlwaysData (base de démonstration Île-de-France et Gers, 171 Mo) | https://sae301-climat.alwaysdata.net | `deployer.yml` à chaque fusion dans `main` ; recette de décembre 2026 |
| Maquette à jour, en ligne, et sa justification | `app/static/maquette-magensia.html`, `docs/conception/maquette/` | Reprise pour coller au MVP : communes du 77, blé seul, page Département, choix de la période, de la source et du scénario |
| Conception RGPD | `docs/conception/rgpd.md` | Tests R-1 à R-11 |
| Site : pages calculées affichées sur AlwaysData (`FLORA_MAQUETTE=0`) ; maquette du rendu J2 toujours consultable à `/static/maquette-magensia.html` | `app/`, `app/static/` | Pages en ligne vérifiées manuellement ; tests ciblés : 39 passés (`tests/test_maquette.py`, `tests/test_pages.py`) |

Contrôles sur la base France (Open-Meteo, 7 modèles) : blé à Melun `VIABLE` 7 modèles sur 7 sur 1991-2020, 2011-2020 et 2021-2050 ; fiche commune en 0,2 à 0,3 s, carte de département en 0,5 s.

## Reste pour le MVP

- Précalculer le blé dans le 77 avec les semis testés toute l'année et la nouvelle plage livrée, pour Open-Meteo, DRIAS RCP 4.5 et DRIAS RCP 8.5.
- Charger la base du MVP directement depuis l'API (cas F-1, F-2, F-3 et F-7 du plan de tests).
- Ajouter au site le choix de la source et du scénario (cas P-13 et M-9).
- Ajouter la règle de vernalisation du blé au référentiel.
- Remplacer la base de démonstration en ligne par celle du MVP.

Les vérifications encore ouvertes sont dans [`limites-connues.md`](limites-connues.md), les décisions dans [`decisions.md`](decisions.md).
