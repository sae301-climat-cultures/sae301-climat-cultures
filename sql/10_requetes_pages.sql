-- =============================================================================
-- FLORA2050 · 10_requetes_pages.sql
-- Requêtes des pages, écrites à la main, pour SQLAlchemy : text(requete) avec paramètres liés :nom.
-- Chaque bloc commence par « -- name: » ; app/models peut les charger par leur nom.
-- Paramètres communs : :culture (id_culture), :horizon (id_horizon), :source, :scenario.
-- Les synthèses ne portent que sur les simulations retenues d'UNE source et d'UN scénario.
-- Les verdicts sont lus dans mv_verdict_commune, rafraîchie par le chargement des faits.
-- =============================================================================

-- name: carte_communes
-- Carte (F1) : verdict de chaque commune d'un département, pour une culture et une période.
SELECT v.code_insee, c.nom, v.verdict, v.n_modeles_accord, v.n_modeles, v.score_min, v.score_max
FROM flora.mv_verdict_commune v
JOIN flora.dim_commune c ON c.code_insee = v.code_insee
WHERE c.code_dept = :dept
  AND v.id_culture = :culture AND v.id_horizon = :horizon
  AND v.source_donnees = :source AND v.scenario = :scenario
ORDER BY c.nom;

-- name: detail_commune
-- Couche 1 de la page résultat : verdict, accord, fourchette, fenêtre, stade et règle qui bloquent le plus.
WITH f AS (
    SELECT fi.*
    FROM flora.fact_indicateur fi
    JOIN flora.rattachement_commune rc ON rc.id_point = fi.id_point AND rc.code_insee = :commune
                                      AND rc.source_donnees = :source
    JOIN flora.dim_modele m  ON m.id_modele = fi.id_modele AND m.retenu
                            AND m.source_donnees = :source AND m.scenario = :scenario
    WHERE fi.id_culture = :culture AND fi.id_horizon = :horizon
),
bloquant AS (                       -- stade et règle les plus souvent cités par les modèles
    SELECT id_stade_bloquant, id_regle_bloquante, count(*) AS n
    FROM f WHERE id_stade_bloquant IS NOT NULL
    GROUP BY id_stade_bloquant, id_regle_bloquante
    ORDER BY n DESC, id_stade_bloquant
    LIMIT 1
)
SELECT v.code_insee, c.nom AS commune, cu.nom AS culture, h.libelle AS periode, h.type_periode,
       v.verdict, v.n_modeles_accord, v.n_modeles, v.score_min, v.score_max,
       v.fenetre_min_debut, v.fenetre_max_fin,
       (SELECT min(proba_reussite_max) FROM f) AS proba_min,
       (SELECT max(proba_reussite_max) FROM f) AS proba_max,
       (SELECT sum(nb_annees_periode) FROM f) AS saisons_simulees,
       s.nom_stade AS stade_bloquant, r.code AS regle_bloquante, r.famille AS famille_bloquante,
       b.n AS n_modeles_stade_bloquant
FROM flora.mv_verdict_commune v
JOIN flora.dim_commune c  ON c.code_insee = v.code_insee
JOIN flora.dim_culture cu ON cu.id_culture = v.id_culture
JOIN flora.dim_horizon h  ON h.id_horizon = v.id_horizon
LEFT JOIN bloquant b      ON true
LEFT JOIN flora.dim_stade s   ON s.id_stade = b.id_stade_bloquant
LEFT JOIN flora.regle_stade r ON r.id_regle = b.id_regle_bloquante
WHERE v.code_insee = :commune AND v.id_culture = :culture AND v.id_horizon = :horizon
  AND v.source_donnees = :source AND v.scenario = :scenario;

-- name: evolution_reference
-- Couche 2 : la période choisie comparée à la référence de même durée (règle R5).
SELECT h.libelle AS periode, h.role, v.verdict, v.n_modeles_accord, v.n_modeles,
       v.score_min, v.score_max, v.fenetre_min_debut, v.fenetre_max_fin
FROM flora.dim_horizon choisie
JOIN flora.dim_horizon h ON h.type_periode = choisie.type_periode
                        AND (h.id_horizon = choisie.id_horizon OR h.role = 'REFERENCE')
JOIN flora.mv_verdict_commune v ON v.id_horizon = h.id_horizon
WHERE choisie.id_horizon = :horizon
  AND v.code_insee = :commune AND v.id_culture = :culture
  AND v.source_donnees = :source AND v.scenario = :scenario
ORDER BY h.annee_debut;

-- name: courbe_semis
-- Couche 2 : score selon la date de semis, médiane et fourchette entre modèles.
SELECT fs.jour_semis,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY fs.score) AS score_median,
       min(fs.score) AS score_min, max(fs.score) AS score_max,
       min(fs.proba_reussite) AS proba_min, max(fs.proba_reussite) AS proba_max,
       count(fs.score) AS n_modeles
FROM flora.fact_semis fs
JOIN flora.rattachement_commune rc ON rc.id_point = fs.id_point AND rc.code_insee = :commune
                                      AND rc.source_donnees = :source
JOIN flora.dim_modele m  ON m.id_modele = fs.id_modele AND m.retenu
                        AND m.source_donnees = :source AND m.scenario = :scenario
WHERE fs.id_culture = :culture AND fs.id_horizon = :horizon
GROUP BY fs.jour_semis
ORDER BY fs.jour_semis;

-- name: deroule_stades
-- Couche 2 : déroulé phase par phase pour une date de semis (30 ans seulement, cf. contrat §7.1).
-- Comptes cumulés sur les modèles retenus ; règle principale = la plus citée.
WITH st AS (
    SELECT fst.*
    FROM flora.fact_stade fst
    JOIN flora.rattachement_commune rc ON rc.id_point = fst.id_point AND rc.code_insee = :commune
                                      AND rc.source_donnees = :source
    JOIN flora.dim_modele m  ON m.id_modele = fst.id_modele AND m.retenu
                            AND m.source_donnees = :source AND m.scenario = :scenario
    WHERE fst.id_culture = :culture AND fst.id_horizon = :horizon AND fst.jour_semis = :jour_semis
),
par_regle AS (                      -- pour chaque stade et règle : nombre de modèles qui la citent
    SELECT id_stade, id_regle_principale, count(*) AS n,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY agregat_median) AS agregat_median
    FROM st WHERE id_regle_principale IS NOT NULL
      AND n_risque + n_critique + n_letal > 0       -- une règle jamais franchie n'est pas une contrainte
    GROUP BY id_stade, id_regle_principale
),
regle AS (                          -- la règle la plus citée par stade
    SELECT DISTINCT ON (id_stade) id_stade, id_regle_principale, agregat_median
    FROM par_regle
    ORDER BY id_stade, n DESC, id_regle_principale
)
SELECT ds.ordre, ds.nom_stade,
       sum(st.n_atteint) AS n_atteint, sum(st.n_ok) AS n_ok, sum(st.n_risque) AS n_risque,
       sum(st.n_critique) AS n_critique, sum(st.n_letal) AS n_letal,
       round(avg(st.debut_moyen)) AS debut_moyen, round(avg(st.fin_moyen)) AS fin_moyen,
       r.code AS regle_principale, r.famille, r.seuil_stade, rg.agregat_median
FROM st
JOIN flora.dim_stade ds    ON ds.id_stade = st.id_stade
LEFT JOIN regle rg         ON rg.id_stade = st.id_stade
LEFT JOIN flora.regle_stade r ON r.id_regle = rg.id_regle_principale
GROUP BY ds.ordre, ds.nom_stade, r.code, r.famille, r.seuil_stade, rg.agregat_median
ORDER BY ds.ordre;

-- name: detail_par_modele
-- Couche 3 (Explorer) : le résultat de chaque simulation retenue.
SELECT m.code_api AS modele, m.institut, fi.verdict, fi.score_max, fi.proba_reussite_max,
       fi.debut_fenetre_semis, fi.fin_fenetre_semis, s.nom_stade AS stade_bloquant, fi.completude
FROM flora.fact_indicateur fi
JOIN flora.rattachement_commune rc ON rc.id_point = fi.id_point AND rc.code_insee = :commune
                                      AND rc.source_donnees = :source
JOIN flora.dim_modele m  ON m.id_modele = fi.id_modele AND m.retenu
                        AND m.source_donnees = :source AND m.scenario = :scenario
LEFT JOIN flora.dim_stade s ON s.id_stade = fi.id_stade_bloquant
WHERE fi.id_culture = :culture AND fi.id_horizon = :horizon
ORDER BY fi.score_max DESC NULLS LAST, m.code_api;

-- name: bilan_commune
-- Bilan commune : toutes les cultures d'une commune pour une période.
SELECT cu.nom AS culture, v.verdict, v.n_modeles_accord, v.n_modeles, v.score_min, v.score_max,
       v.fenetre_min_debut, v.fenetre_max_fin
FROM flora.mv_verdict_commune v
JOIN flora.dim_culture cu ON cu.id_culture = v.id_culture
WHERE v.code_insee = :commune AND v.id_horizon = :horizon
  AND v.source_donnees = :source AND v.scenario = :scenario
ORDER BY CASE v.verdict WHEN 'VIABLE' THEN 1 WHEN 'A_RISQUE' THEN 2 WHEN 'NON_VIABLE' THEN 3 ELSE 4 END, cu.nom;

-- name: repartition_departement
-- Bilan départemental : part des communes par verdict (même calcul que v_verdict_departement, sur la copie
-- matérialisée).
SELECT v.verdict, count(*) AS n_communes, round(count(*)::numeric / sum(count(*)) OVER (), 3) AS part_communes
FROM flora.mv_verdict_commune v
JOIN flora.dim_commune c ON c.code_insee = v.code_insee
WHERE c.code_dept = :dept AND v.id_culture = :culture AND v.id_horizon = :horizon
  AND v.source_donnees = :source AND v.scenario = :scenario
GROUP BY v.verdict
ORDER BY CASE v.verdict WHEN 'VIABLE' THEN 1 WHEN 'A_RISQUE' THEN 2 WHEN 'NON_VIABLE' THEN 3 ELSE 4 END;

-- name: fiche_culture
-- Fiche culture (F2) : stades et règles avec leurs sources. Les lignes de test ne sont jamais montrées comme sourcées.
SELECT s.ordre, s.nom_stade, s.bbch_debut, s.bbch_fin, s.dj_passage,
       r.code, r.famille, r.variable, r.comparateur, r.seuil_jour, r.seuil_jour_2, r.agregat,
       r.seuil_stade, r.sens, r.eliminatoire, r.statut_source,
       r.source_ref, r.source_url, r.verifie_par, r.date_verif,
       (s.est_test OR coalesce(r.est_test, false)) AS est_test
FROM flora.dim_stade s
LEFT JOIN flora.regle_stade r ON r.id_stade = s.id_stade
WHERE s.id_culture = :culture
ORDER BY s.ordre, r.famille, r.code;

-- name: liste_communes
-- Accueil : suggestions de communes (recherche par début de nom, insensible à la casse).
SELECT code_insee, nom
FROM flora.dim_commune
WHERE code_dept = :dept
  -- % et _ tapés par l'utilisateur sont neutralisés : ce ne sont pas des jokers
  AND nom ILIKE replace(replace(replace(:debut_nom, '\', '\\'), '%', '\%'), '_', '\_') || '%'
ORDER BY nom
LIMIT 20;

-- name: recherche_communes
-- Accueil : recherche d'une commune dans toute la France par début de nom (ou code INSEE exact).
SELECT code_insee, nom, code_dept
FROM flora.dim_commune
WHERE nom ILIKE replace(replace(replace(:debut_nom, '\', '\'), '%', '\%'), '_', '\_') || '%'
   OR code_insee = :debut_nom
ORDER BY length(nom), nom
LIMIT 20;

-- name: liste_cultures
-- Menus : cultures proposées, avec leur saison.
SELECT id_culture, nom, saison, est_test
FROM flora.dim_culture
ORDER BY nom;

-- name: liste_horizons
-- Menus : périodes précalculées (celles qui ont au moins un fait pour la source et le scénario).
SELECT h.id_horizon, h.libelle, h.type_periode, h.role, h.annee_debut, h.annee_fin
FROM flora.dim_horizon h
WHERE EXISTS (SELECT 1 FROM flora.fact_indicateur fi
              JOIN flora.dim_modele m ON m.id_modele = fi.id_modele
              WHERE fi.id_horizon = h.id_horizon AND m.source_donnees = :source AND m.scenario = :scenario)
ORDER BY CASE h.type_periode WHEN 'TRENTENAIRE' THEN 1 WHEN 'DECENNAL' THEN 2 ELSE 3 END, h.annee_debut;

-- name: commune
-- En-tête de la fiche commune : nom, département, point de la source et distance.
SELECT c.code_insee, c.nom, c.code_dept, c.lat_centre, c.lon_centre, rc.id_point, rc.distance_km
FROM flora.dim_commune c
LEFT JOIN flora.rattachement_commune rc ON rc.code_insee = c.code_insee AND rc.source_donnees = :source
WHERE c.code_insee = :commune;

-- name: points_departement
-- Carte (F1) : position des communes du département, pour placer les verdicts.
SELECT code_insee, nom, lat_centre, lon_centre
FROM flora.dim_commune
WHERE code_dept = :dept
ORDER BY nom;

-- name: resume_climat
-- Story 3.3 : résumé climatique de la commune, médiane et fourchette entre modèles, toutes périodes.
SELECT h.libelle AS periode, h.type_periode, h.role,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY r.jours_gel)    AS gel_median,
       min(r.jours_gel) AS gel_min, max(r.jours_gel) AS gel_max,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY r.jours_chauds) AS chaud_median,
       min(r.jours_chauds) AS chaud_min, max(r.jours_chauds) AS chaud_max,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY r.precip_cumul) AS pluie_median,
       min(r.precip_cumul) AS pluie_min, max(r.precip_cumul) AS pluie_max,
       count(*) AS n_modeles
FROM flora.fact_resume_climat r
JOIN flora.rattachement_commune rc ON rc.id_point = r.id_point AND rc.code_insee = :commune
                                      AND rc.source_donnees = :source
JOIN flora.dim_modele m ON m.id_modele = r.id_modele AND m.retenu
                       AND m.source_donnees = :source AND m.scenario = :scenario
JOIN flora.dim_horizon h ON h.id_horizon = r.id_horizon
GROUP BY h.libelle, h.type_periode, h.role, h.annee_debut
ORDER BY CASE h.type_periode WHEN 'TRENTENAIRE' THEN 1 ELSE 2 END, h.annee_debut;

-- name: culture
-- En-tête de la fiche culture, avec sa source.
SELECT id_culture, nom, type_cycle, saison, type_varietal, t_base, t_plafond, methode_dj, semis_min, semis_max,
       source_ref, source_url, source_type, verifie_par, date_verif, est_test
FROM flora.dim_culture
WHERE id_culture = :culture;

-- name: precision_culture
-- Familles de risque que le référentiel évalue pour la culture. Une famille absente (l'eau pour le blé et le
-- maïs : aucun seuil sourcé) rend le verdict moins précis ; la page le dit (décision du 04/12/2026).
SELECT coalesce(bool_or(r.famille = 'EAU'), false)     AS eau,
       coalesce(bool_or(r.famille = 'FROID'), false)   AS froid,
       coalesce(bool_or(r.famille = 'CHALEUR'), false) AS chaleur
FROM flora.regle_stade r
JOIN flora.dim_stade s USING (id_stade)
WHERE s.id_culture = :culture;

-- name: precision_commune
-- Limites propres à la commune (C7) : distance au point de grille, et règle d'eau réellement évaluée au point
-- (faux là où la réserve utile du sol est inconnue, en Corse surtout : la règle n'y est pas évaluée).
SELECT rc.distance_km,
       EXISTS (SELECT 1 FROM flora.completude co
               JOIN flora.regle_stade r USING (id_regle)
               WHERE co.id_point = rc.id_point AND co.id_culture = :culture AND r.famille = 'EAU') AS eau_evaluee
FROM flora.rattachement_commune rc
WHERE rc.code_insee = :commune AND rc.source_donnees = :source;
