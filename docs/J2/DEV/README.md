# DEV

| Attendu | Dossier | Contenu |
|---|---|---|
| Document de conception | `1-Document-conception/` | `docConception.md` : le document de conception (contexte, périmètre, architecture, choix justifiés et alternatives écartées, données, calcul, interfaces, écrans, RGPD, tests, risques). `architecture.md` : composants, flux et hébergement, MVP et projet complet. `calcul-indicateurs.md` et `base-et-structure.md` : le détail du calcul et des tables. `maquettes-finalisees/` : la maquette cliquable `maquette/maquette-magensia.html`, à ouvrir dans un navigateur, sa justification `maquette/justificationMaquette_Magensia.pdf`, et la description des écrans dans `maquettes-ihm.md` |
| Conception du client API avec plan de tests | `2-Client-API-et-plan-de-tests/` | `clientApi.md` : endpoints, erreurs, cache. `jimmy_data_client.py` : le client. `plan-de-tests.md` : le plan de tests et la recette déjà passée. `tests/` : les tests automatiques |
| Échantillon de séries au format du contrat | `3-Echantillon-series-format-contrat/` | 4 séries de Melun en 2049 (4 modèles climatiques), produites par `export_echantillon.py` |

## En plus

| Document | Ce qu'il appuie |
|---|---|
| `code-application/` | Le code complet de l'application : pages, comptes et favoris (RGPD), tests, Docker, CI |
| `suivi/decisions.md` | Les décisions qui ont façonné la conception, avec leur date |
| `suivi/avancement.md` | Ce qui est fait, comment c'est vérifié, ce qui reste à faire |
| `suivi/limites-connues.md` | Ce qui n'est pas encore vérifié, et ce qu'on fait en attendant |
