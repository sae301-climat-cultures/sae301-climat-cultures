-- =============================================================================
-- FLORA2050 · 20_charger_faits.sql : charge les faits précalculés (décision D16 du 04/12/2026)
--
-- Les CSV viennent de `python -m flora_data.precalcul` (dépôt sae301-flora-data). Ils portent des clés
-- naturelles (id_point, nom de culture, libellé de période, code du modèle, ordre du stade, code de règle) :
-- ce script les traduit en identifiants. Il est appelé par `flora_data.outils.charger_faits`, qui ajoute
-- les \copy entre la PARTIE 1 et la PARTIE 2 :
--
--   python -m flora_data.outils.charger_faits --sql <ce fichier> --faits F:/flora-data/export/precalcul/OPEN_METEO/HIGHRESMIP
--   psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f charger.sql
--
-- Rejouable : les faits des simulations chargées (même source, même scénario, mêmes modèles) sont d'abord
-- supprimés. Une ligne dont une clé est inconnue fait échouer le chargement (jointures contrôlées en fin de script).
-- =============================================================================
SET search_path TO flora;
\timing on

-- ---------------------------------------------------------------- PARTIE 1 : tables de transit
DROP TABLE IF EXISTS stg_indicateur, stg_semis, stg_stade, stg_completude, stg_resume, map_modele, map_regle;
CREATE TEMP TABLE stg_indicateur (
    id_point TEXT, culture TEXT, horizon TEXT, modele TEXT, debut_fenetre_semis SMALLINT,
    fin_fenetre_semis SMALLINT, date_semis_max SMALLINT, score_max NUMERIC, proba_reussite_max NUMERIC,
    nb_annees_periode SMALLINT, n_cycles_evaluables SMALLINT, stade_bloquant SMALLINT,
    freq_stade_bloquant NUMERIC, stade_regle_bloquante SMALLINT, regle_bloquante TEXT, recolte_moyenne SMALLINT,
    verdict TEXT, completude NUMERIC);
CREATE TEMP TABLE stg_semis (
    id_point TEXT, culture TEXT, horizon TEXT, modele TEXT, jour_semis SMALLINT, score NUMERIC,
    proba_reussite NUMERIC, n_ok SMALLINT, n_risque SMALLINT, n_critique SMALLINT, n_letal SMALLINT,
    n_non_evaluable SMALLINT, stade_bloquant SMALLINT, stade_regle_bloquante SMALLINT, regle_bloquante TEXT,
    recolte_moyenne SMALLINT);
CREATE TEMP TABLE stg_stade (
    id_point TEXT, culture TEXT, horizon TEXT, modele TEXT, jour_semis SMALLINT, stade SMALLINT,
    n_atteint SMALLINT, n_ok SMALLINT, n_risque SMALLINT, n_critique SMALLINT, n_letal SMALLINT,
    debut_moyen SMALLINT, fin_moyen SMALLINT, regle_principale TEXT, agregat_median NUMERIC);
CREATE TEMP TABLE stg_completude (
    id_point TEXT, culture TEXT, horizon TEXT, modele TEXT, stade SMALLINT, regle TEXT, taux NUMERIC, statut TEXT);
CREATE TEMP TABLE stg_resume (
    id_point TEXT, horizon TEXT, modele TEXT, jours_gel NUMERIC, jours_chauds NUMERIC, precip_cumul NUMERIC,
    completude NUMERIC);

-- ---------------------------------------------------------------- (les \copy sont insérés ici)
-- @@COPY@@

-- ---------------------------------------------------------------- PARTIE 2 : traduction et insertion
-- statistiques des tables de transit : sans elles, le planificateur suppose quelques lignes et joint mal
ANALYZE stg_indicateur; ANALYZE stg_semis; ANALYZE stg_stade; ANALYZE stg_completude; ANALYZE stg_resume;

BEGIN;

-- Correspondances (une seule source et un seul scénario par chargement : voir :source et :scenario)
CREATE TEMP TABLE map_modele AS
SELECT DISTINCT s.modele, m.id_modele
FROM (SELECT modele FROM stg_indicateur UNION SELECT modele FROM stg_resume) s
JOIN dim_modele m ON m.code_api = s.modele AND m.source_donnees = :'source' AND m.scenario = :'scenario';
CREATE TEMP TABLE map_regle AS
SELECT c.nom AS culture, s.ordre AS stade, r.code AS regle, c.id_culture, s.id_stade, r.id_regle
FROM dim_culture c JOIN dim_stade s USING (id_culture) LEFT JOIN regle_stade r USING (id_stade);

DO $$
DECLARE n INTEGER;
BEGIN
    SELECT count(*) INTO n FROM (SELECT DISTINCT modele FROM stg_indicateur) s
    WHERE NOT EXISTS (SELECT 1 FROM map_modele m WHERE m.modele = s.modele);
    IF n > 0 THEN RAISE EXCEPTION '% modèle(s) inconnu(s) pour cette source et ce scénario', n; END IF;
    SELECT count(*) INTO n FROM (SELECT DISTINCT culture FROM stg_indicateur) s
    WHERE NOT EXISTS (SELECT 1 FROM dim_culture c WHERE c.nom = s.culture);
    IF n > 0 THEN RAISE EXCEPTION '% culture(s) inconnue(s)', n; END IF;
    SELECT count(*) INTO n FROM (SELECT DISTINCT horizon FROM stg_indicateur) s
    WHERE NOT EXISTS (SELECT 1 FROM dim_horizon h WHERE h.libelle = s.horizon);
    IF n > 0 THEN RAISE EXCEPTION '% période(s) inconnue(s)', n; END IF;
END $$;

-- rejouable : on remplace les faits des simulations chargées
DELETE FROM fact_indicateur WHERE id_modele IN (SELECT id_modele FROM map_modele);
DELETE FROM fact_resume_climat WHERE id_modele IN (SELECT id_modele FROM map_modele);

INSERT INTO fact_indicateur (id_point, id_culture, id_horizon, id_modele, debut_fenetre_semis, fin_fenetre_semis,
       date_semis_max, score_max, proba_reussite_max, nb_annees_periode, n_cycles_evaluables, id_stade_bloquant,
       freq_stade_bloquant, id_regle_bloquante, recolte_moyenne, verdict, completude)
SELECT s.id_point, c.id_culture, h.id_horizon, m.id_modele, s.debut_fenetre_semis, s.fin_fenetre_semis,
       s.date_semis_max, s.score_max, s.proba_reussite_max, s.nb_annees_periode, s.n_cycles_evaluables,
       st.id_stade, s.freq_stade_bloquant, r.id_regle, s.recolte_moyenne, s.verdict, s.completude
FROM stg_indicateur s
JOIN dim_culture c ON c.nom = s.culture
JOIN dim_horizon h ON h.libelle = s.horizon
JOIN map_modele m ON m.modele = s.modele
LEFT JOIN dim_stade st ON st.id_culture = c.id_culture AND st.ordre = s.stade_bloquant
LEFT JOIN map_regle r ON r.culture = s.culture AND r.stade = s.stade_regle_bloquante AND r.regle = s.regle_bloquante;

ANALYZE fact_indicateur;      -- les clés étrangères des tables suivantes la lisent

INSERT INTO fact_semis (id_point, id_culture, id_horizon, id_modele, jour_semis, score, proba_reussite, n_ok,
       n_risque, n_critique, n_letal, n_non_evaluable, id_stade_bloquant, id_regle_bloquante, recolte_moyenne)
SELECT s.id_point, c.id_culture, h.id_horizon, m.id_modele, s.jour_semis, s.score, s.proba_reussite, s.n_ok,
       s.n_risque, s.n_critique, s.n_letal, s.n_non_evaluable, st.id_stade, r.id_regle, s.recolte_moyenne
FROM stg_semis s
JOIN dim_culture c ON c.nom = s.culture
JOIN dim_horizon h ON h.libelle = s.horizon
JOIN map_modele m ON m.modele = s.modele
LEFT JOIN dim_stade st ON st.id_culture = c.id_culture AND st.ordre = s.stade_bloquant
LEFT JOIN map_regle r ON r.culture = s.culture AND r.stade = s.stade_regle_bloquante AND r.regle = s.regle_bloquante;

INSERT INTO fact_stade (id_point, id_culture, id_horizon, id_modele, jour_semis, id_stade, n_atteint, n_ok,
       n_risque, n_critique, n_letal, debut_moyen, fin_moyen, id_regle_principale, agregat_median)
SELECT s.id_point, c.id_culture, h.id_horizon, m.id_modele, s.jour_semis, st.id_stade, s.n_atteint, s.n_ok,
       s.n_risque, s.n_critique, s.n_letal, s.debut_moyen, s.fin_moyen, r.id_regle, s.agregat_median
FROM stg_stade s
JOIN dim_culture c ON c.nom = s.culture
JOIN dim_horizon h ON h.libelle = s.horizon
JOIN map_modele m ON m.modele = s.modele
JOIN dim_stade st ON st.id_culture = c.id_culture AND st.ordre = s.stade
LEFT JOIN map_regle r ON r.culture = s.culture AND r.stade = s.stade AND r.regle = s.regle_principale;

INSERT INTO completude (id_point, id_culture, id_horizon, id_modele, id_regle, taux, statut)
SELECT s.id_point, c.id_culture, h.id_horizon, m.id_modele, r.id_regle, s.taux, s.statut
FROM stg_completude s
JOIN dim_culture c ON c.nom = s.culture
JOIN dim_horizon h ON h.libelle = s.horizon
JOIN map_modele m ON m.modele = s.modele
JOIN map_regle r ON r.culture = s.culture AND r.stade = s.stade AND r.regle = s.regle;

INSERT INTO fact_resume_climat (id_point, id_horizon, id_modele, jours_gel, jours_chauds, precip_cumul, completude)
SELECT s.id_point, h.id_horizon, m.id_modele, s.jours_gel, s.jours_chauds, s.precip_cumul, s.completude
FROM stg_resume s
JOIN dim_horizon h ON h.libelle = s.horizon
JOIN map_modele m ON m.modele = s.modele;

-- contrôle : aucune ligne perdue dans les jointures
DO $$
DECLARE a BIGINT; b BIGINT;
BEGIN
    SELECT count(*) INTO a FROM stg_indicateur;
    SELECT count(*) INTO b FROM fact_indicateur WHERE id_modele IN (SELECT id_modele FROM map_modele);
    IF a <> b THEN RAISE EXCEPTION 'fact_indicateur : % lignes lues, % chargées', a, b; END IF;
    SELECT count(*) INTO a FROM stg_semis;
    SELECT count(*) INTO b FROM fact_semis WHERE id_modele IN (SELECT id_modele FROM map_modele);
    IF a <> b THEN RAISE EXCEPTION 'fact_semis : % lignes lues, % chargées', a, b; END IF;
    SELECT count(*) INTO a FROM stg_stade;
    SELECT count(*) INTO b FROM fact_stade WHERE id_modele IN (SELECT id_modele FROM map_modele);
    IF a <> b THEN RAISE EXCEPTION 'fact_stade : % lignes lues, % chargées', a, b; END IF;
    SELECT count(*) INTO a FROM stg_completude;
    SELECT count(*) INTO b FROM completude WHERE id_modele IN (SELECT id_modele FROM map_modele);
    IF a <> b THEN RAISE EXCEPTION 'completude : % lignes lues, % chargées', a, b; END IF;
END $$;

COMMIT;
REFRESH MATERIALIZED VIEW mv_verdict_commune;   -- verdicts lus par les pages
ANALYZE fact_indicateur; ANALYZE fact_semis; ANALYZE fact_stade; ANALYZE completude; ANALYZE fact_resume_climat;
