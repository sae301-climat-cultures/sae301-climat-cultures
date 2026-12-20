# DATA

| Attendu | Dossier | Contenu |
|---|---|---|
| Modèle dimensionnel (schéma en étoile) | `1-Modele-dimensionnel/` | `base-et-structure.md` : le schéma en étoile, le grain des faits et le rôle de chaque table. `dictionnaire_donnees.xlsx` : chaque colonne, son type et son sens |
| Script de création de la base | `2-Script-creation-base/` | `01_schema.sql` (schéma, contraintes, vues), `02` données de référence, `03` modèles NEX-GDDP et DRIAS, `04` référentiel, `05` comptes. `migrer.py` les applique dans l'ordre, une seule fois chacun. `donnees-peuplement/` : les fichiers qui remplissent les tables (communes et points du 77, règles, archive chargée dans la base en ligne) |
| Référentiel cultures et seuils, vérifié et sourcé | `3-Referentiel-cultures-seuils/` | `README.md` : méthode. `referentiel/seuils.csv` : toutes les valeurs trouvées, leur source et laquelle est retenue, avec la raison. `referentiel/seuils_retenus.csv` : une valeur par seuil, prête à importer. `referentiel/sources.csv` : la liste des sources. `verification-referentiel-cultures.md` : la vérification culture par culture |
| Module de calcul des indicateurs | `4-Module-calcul-indicateurs/` | Le paquet Python `jimmy_data` : `moteur.py` (déroulé des stades, règles, score), `bilan_hydrique.py`, `precalcul.py`, `periodes.py`, et ses tests dans `jimmy_data/tests/`. `calcul-indicateurs.md` explique le calcul (cycle, règles, score, verdict, calibration, limites) ; `moteur-precalcul-eau.md` détaille le précalcul et le bilan hydrique. `requetes-sql/` : les requêtes en étoile lues par les pages |
| Conception RGPD | `5-Conception-RGPD/` | `rgpd.md` : données personnelles, protection, effacement, responsables de traitement et contact |
| Jeu de séries de test | `6-Jeu-series-test/` | `jeu_test_moteur/` : 12 séries avec leurs résultats attendus et un oracle (année sans gel T01, canicule T03 et T04, valeurs manquantes T05 et T06). `cas_limites_format_contrat/` : les mêmes cas au format du contrat, testés en CI |

## En plus

| Document | Ce qu'il appuie |
|---|---|
| `inventaire-sources-climatiques.md` | Le choix des sources (Open-Meteo, DRIAS, NEX-GDDP) et de leurs modèles |
| `incoherences-open-meteo.md` | Les défauts trouvés dans les séries et leur traitement |
| `plan-calage-seuils-par-stade.md` | Le calage des seuils par stade de la plante |
| `sources-licences.md` | La licence de chaque source de données |
| `referentiel-en-base.md` | Comment le référentiel passe de DATA à la base |
| `transmission-data.md`, `donnees-app.md` | Ce que DATA transmet à l'application |
| `plans-action.md` | Les plans d'action du pôle |
| `README-api-jimmy-data.md` | L'API Jimmy-Data, qui sert les séries et les résultats précalculés |
