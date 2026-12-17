# Sources et licences

> SAÉ 3.01 · FLORA2050 · groupe FA2 · J2 · 03/12/2026, revu le 10/12/2026 (point D4)
> Texte à afficher dans la page « Sources et licences » de l'application, et liste de ce qu'il reste à vérifier.
> **Statut** : ✅ vérifié sur la source primaire · 🟠 à vérifier avant la mise en ligne.

## Mentions à afficher

| Donnée | Producteur | Licence | Mention à afficher | Statut |
|---|---|---|---|---|
| Projections climatiques (7 modèles HighResMIP, réduites à 10 km) | Open-Meteo, à partir de CMIP6 | CC BY 4.0 (open-meteo.com/en/licence : « API data are offered under Attribution 4.0 International ») ; API gratuite **non commerciale** (open-meteo.com/en/terms : « You may only use the free API services for non-commercial purposes ») | Un **lien vers open-meteo.com à côté de chaque endroit où les données s'affichent** (« You must include a link next to any location Open-Meteo data are displayed »), un lien vers la licence, et l'indication que les données ont été modifiées. La page de l'API climat demande aussi de citer le programme CMIP6. Fait dans le pied de page (toutes les pages) et sous le verdict de la fiche commune. Les séries passent par notre API Jimmy-Data : la mention le dit, et Open-Meteo reste cité comme source. | ✅ (lu le 10/12/2026) |
| Noms, codes et centres des communes | IGN (Admin Express) et INSEE, via geo.api.gouv.fr (`jimmy_data/rattachement.py`) | Licence Ouverte 2.0 | « Source : IGN – Admin Express, INSEE » | ✅ licence relue le 17/12/2026 : le dépôt `datagouv/decoupage-administratif`, qui alimente geo.api.gouv.fr, indique « Données : Licence Ouverte » (code : MIT) ; sources INSEE (COG, populations), DGCL (EPCI), La Poste (codes postaux, passés de l'ODbL à la Licence Ouverte) |
| Contours des communes (calcul de la réserve utile par commune, `exporter_contours.py`) | Jeu « Contours administratifs » de data.gouv.fr, constitué à partir d'IGN Admin Express et d'OpenStreetMap (outre-mer) | **ODbL** (champ `license` = `odc-odbl` de l'API data.gouv.fr, lu le 10/12/2026). L'ancienne ligne « Licence Ouverte 2.0 (et non ODbL) » visait Admin Express lui-même, pas ce fichier | « Contours administratifs (data.gouv.fr), d'après IGN Admin Express ; © les contributeurs d'OpenStreetMap » | ✅ licence ; 🟠 voir point 3 ci-dessous |
| Fond de carte | — | — | Aucun : la carte du département est un SVG de points, sans tuiles OpenStreetMap ni Leaflet | ✅ sans objet |
| Réserve utile des sols | Román Dobarco et al., INRAE, doi 10.15454/9IRARJ | **Non lue** : l'entrepôt Recherche Data Gouv bloque les accès automatiques (protection Anubis, 10/12/2026) | « Réserve utile : Román Dobarco et al., INRAE » ; texte de citation à recopier depuis l'entrepôt | 🟠 à lire dans un navigateur (l'entrepôt était en maintenance le 17/12/2026) |
| Paramètres STICS (stades, seuils) | INRAE | Logiciel STICS sous **CeCILL-C** (stics.inrae.fr/eng/download : « STICS is licensed under a CeCILL-C license ») ; aucune licence trouvée pour les fichiers de paramètres (forge INRAE non lue). STICS 11.1.0 est sorti le 08/12/2026 ; nous utilisons 10.5.0 | « Paramètres : STICS, INRAE » | ✅ logiciel ; 🟠 fichiers de paramètres |
| Observations SAFRAN (SIM quotidienne, calage) | Météo-France, jeu « Données changement climatique - SIM quotidienne » | Licence Ouverte 2.0 (champ `license` = `lov2`, lu le 10/12/2026) ; la fiche ne propose pas de libellé de mention | « Source : Météo-France » (mention de la Licence Ouverte : source et date de mise à jour) | ✅ |
| Rendements départementaux, jusqu'en 2018 (calage) | Schauberger et al. (2022), doi 10.5880/PIK.2021.001 | CC BY 4.0 | « Schauberger et al., 2022 » | ✅ (fichier `LICENSE_CC-BY4.0.txt` du jeu de données) |
| Rendements départementaux, depuis 2010 (calage) | Agreste, Statistique agricole annuelle | Licence Ouverte (champ `license` = `fr-lo` sur data.gouv.fr ; les mentions légales d'Agreste annoncent la Licence Ouverte 2.0 et une réutilisation libre « sans licences ni versement de redevances ») | « Source : Agreste », avec la source précise et la date de dernière mise à jour | ✅ (lu le 10/12/2026) |
| NEX-GDDP-CMIP6 (exploration, rien n'est affiché) | NASA | **CC0** depuis 09/2022 (registre AWS : « all NEX-GDDP-CMIP6 outputs are made available under a blanket Creative Commons Zero license ») ; CC-BY-SA 4.0 avant | « NASA Earth Exchange Global Daily Downscaled Projections (NEX-GDDP-CMIP6) », consulté le <date> sur registry.opendata.aws/nex-gddp-cmip6 (doi 10.7917/OFSG3345) | ✅ licence ; nombre de modèles absent des deux pages (Tech Note v2 non lue) |
| DRIAS-2020 (MVP : affiché, RCP 4.5 et RCP 8.5) | Météo-France | Licence Ouverte 2.0 (Etalab) : « Les données mises à disposition sur les portails DRIAS-climat et DRIAS-Eau sont couvertes par la licence Etalab » (drias-climat.fr/accompagnement/conditions et /conditionsEDC, lues le 04/12/2026) | « DRIAS, données Météo-France, CERFACS, IPSL », avec la date de dernière mise à jour. Formule imposée par le guide de téléchargement DRIAS (21/09/2021, p. 1) : données réutilisables « sous réserve qu'ils ne soient PAS ALTÉRÉS », sens non « dénaturé » | ✅ (guide lu le 04/12/2026) ; mention à ajouter au pied de page dès que DRIAS est affiché |

## Rappels de bonne foi à afficher avec les résultats

- Les résultats sont des **projections issues de modèles**, pas des prévisions : « Saison plausible simulée par un modèle : ce n'est pas une prévision. »
- Le scénario par défaut (Open-Meteo, HighResMIP, proche du RCP 8.5) est **nommé en clair** à côté du verdict.
- Pour le blé, le score est **indicatif** : le calage sur les rendements est non concluant (`plan-calage-seuils-par-stade.md` §15).
- Le manque d'eau n'est évalué que pour le tournesol (bilan FAO-56 simplifié) ; pour le blé, seule culture du MVP, et pour le maïs, la page le signale (« Moins précis »).

## À faire avant la mise en ligne

1. **Réserve utile** (doi 10.15454/9IRARJ) : ouvrir la page dans un navigateur, recopier la licence et le texte de citation.
2. **Fichiers de paramètres STICS** : lire les conditions sur la forge INRAE (compte requis).
3. **Contours ODbL** : la table de réserve utile par commune est calculée à partir de ces contours. Si elle est diffusée (en base publique ou en téléchargement), l'ODbL demande de la proposer sous la même licence et de citer la source ; à trancher en équipe.
4. ~~**geo.api.gouv.fr** : relire la licence affichée par le service.~~ Fait le 17/12/2026 : Licence Ouverte (voir le tableau).
5. **Open-Meteo** : l'usage gratuit est réservé au non commercial ; si le projet sort du cadre pédagogique (publicité, abonnement), il faut une offre payante.
6. ~~DRIAS~~ : fait le 04/12/2026. ~~Agreste, SAFRAN, NEX~~ : faits le 10/12/2026.
