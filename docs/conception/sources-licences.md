# Sources et licences

> SAÉ 3.01 · FLORA2050 · groupe FA2 · J2 · 03/12/2026
> Texte à afficher dans la page « Sources et licences » de l'application, et liste de ce qu'il reste à vérifier.
> **Statut** : ✅ vérifié sur la source primaire · 🟠 à vérifier avant la mise en ligne.

## Mentions à afficher

| Donnée | Producteur | Licence | Mention à afficher | Statut |
|---|---|---|---|---|
| Projections climatiques (7 modèles HighResMIP, réduites à 10 km) | Open-Meteo, à partir de CMIP6 | CC BY 4.0 ; API gratuite pour un usage **non commercial** | « Données climatiques : Open-Meteo.com, à partir du programme CMIP6 » | ✅ (open-meteo.com/en/terms, /en/docs/climate-api) |
| Observations SAFRAN (SIM quotidienne) | Météo-France | Licence Ouverte 2.0 | « Source : Météo-France » (libellé exact à confirmer sur la fiche data.gouv.fr) | ✅ licence, 🟠 libellé |
| Contours des communes | IGN, Admin Express | Licence Ouverte 2.0 (et non ODbL) | « Source : IGN – Admin Express » | ✅ (data.gouv.fr) |
| Fond de carte | OpenStreetMap | ODbL | « © les contributeurs d'OpenStreetMap » (affichée par Leaflet) | 🟠 |
| NEX-GDDP-CMIP6 | NASA | CC-BY-SA 4.0 ou CC-BY 4.0 dans les fichiers ; CC0 sur le registre AWS depuis 09/2022 | « NASA NEX-GDDP-CMIP6 » et les modèles CMIP6 utilisés | ✅ registre AWS ; 🟠 « 35 modèles » (Tech Note v2 non relue, PDF indisponible) |
| DRIAS-2020 (référence ALADIN63_CNRM-CM5, exploration seulement) | Météo-France | Licence Ouverte 2.0 (Etalab) : « Les données mises à disposition sur les portails DRIAS-climat et DRIAS-Eau sont couvertes par la licence Etalab » (drias-climat.fr/accompagnement/conditions et /conditionsEDC, lues le 04/12/2026) | « DRIAS, données Météo-France, CERFACS, IPSL », avec la date de dernière mise à jour. Formule imposée par le guide de téléchargement DRIAS (21/09/2021, p. 1) : données gratuites, réutilisables « sous réserve qu'ils ne soient PAS ALTÉRÉS », sens non « dénaturé », « et que leur source « DRIAS, données Météo-France, CERFACS, IPSL » soit mentionnée » | ✅ (guide lu le 04/12/2026) |
| Rendements départementaux, jusqu'en 2018 | Schauberger et al. (2022), doi 10.5880/PIK.2021.001 | CC BY 4.0 | « Schauberger et al., 2022 » | ✅ (fichier `LICENSE_CC-BY4.0.txt` du jeu de données) |
| Rendements départementaux, depuis 2010 | Agreste, Statistique agricole annuelle | À confirmer | « Source : Agreste, SAA » | 🟠 |
| Réserve utile des sols | Román Dobarco et al., doi 10.15454/9IRARJ | À confirmer (page protégée contre les robots) | À définir | 🟠 |
| Fichiers plante STICS 10.5.0 (stades, seuils) | INRAE | À confirmer (CeCILL-C selon l'audit, non vérifié) | « Paramètres : STICS, INRAE » | 🟠 |

## Rappels de bonne foi à afficher avec les résultats

- Les résultats sont des **projections issues de modèles**, pas des prévisions : « Saison plausible simulée par un modèle : ce n'est pas une prévision. »
- Le scénario par défaut (Open-Meteo, HighResMIP, proche du RCP 8.5) est **nommé en clair** à côté du verdict.
- Pour le blé, le score est **indicatif** : le calage sur les rendements est non concluant (`plan-calage-seuils-par-stade.md` §15).

## À faire avant la mise en ligne

1. DRIAS : licence lue le 04/12/2026 (Licence Ouverte 2.0). Mention imposée trouvée dans le guide de téléchargement (https://www.drias-climat.fr/document/DRIAS-Guide-telechargement_2021-09-21.pdf, p. 1). Les conditions du compte interdisent seulement de céder ou partager ses identifiants.
2. Relire le registre AWS de NEX-GDDP-CMIP6 et la Tech Note v2 (nombre de modèles et de scénarios).
3. Vérifier la licence d'Agreste, de la réserve utile et de STICS.
4. Confirmer le libellé exact de la mention Météo-France.
5. Open-Meteo : l'usage gratuit est réservé au non commercial ; si le projet sort du cadre pédagogique, revoir l'offre.
