# Données de peuplement des tables

| Fichier | Tables remplies | Comment |
|---|---|---|
| `../02_donnees_reference.sql`, `../03_modeles_nex_drias.sql`, `../04_referentiel_candidat.sql` | `dim_horizon`, `dim_modele`, `param_calcul`, `dim_culture`, `dim_stade`, `regle_stade`, `profil_score` | Appliqués par `migrer.py` |
| `regles_candidates.csv` | `regle_stade` | Source du script `04_referentiel_candidat.sql` : chaque règle avec son seuil, ses marges, sa source et son relecteur |
| `communes-points-77/OPEN_METEO/` et `communes-points-77/DRIAS/` | `dim_point_grille`, `dim_commune`, `rattachement_commune` | Échange E2 pour le 77 (507 communes ; 89 points Open-Meteo, 108 points DRIAS). Importés par `scripts/importer_e2.py` |
| `donnees-base-en-ligne.zip` | Toutes les tables de faits, plus E2 | L'archive chargée dans la base en ligne (Île-de-France et Gers, 3 cultures, Open-Meteo) par le workflow `charger-donnees.yml` |

Le référentiel complet des seuils (toutes les cultures, toutes les valeurs trouvées et celle retenue) est dans `../../3-Referentiel-cultures-seuils/`.

Sources : noms et centres des communes, IGN Admin Express et INSEE (Licence Ouverte). Les résultats précalculés sont tirés des projections climatiques d'[Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0, données modifiées par notre calcul) et de DRIAS (Météo-France, CERFACS, IPSL, Licence Ouverte).
