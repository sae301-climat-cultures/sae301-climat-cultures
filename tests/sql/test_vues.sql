-- =============================================================================
-- FLORA2050 · tests/sql/test_vues.sql
-- Vérifie la synthèse entre modèles (v_verdict_commune) et le bilan
-- départemental (v_verdict_departement) sur des faits fictifs.
-- Base de TEST uniquement :
--   psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_vues.sql
-- =============================================================================
SET search_path TO flora;

CREATE OR REPLACE FUNCTION pg_temp.attendu(nom TEXT, obtenu TEXT, voulu TEXT) RETURNS void AS $$
BEGIN
    IF obtenu IS DISTINCT FROM voulu THEN
        RAISE EXCEPTION 'ÉCHEC % : obtenu « % », attendu « % »', nom, obtenu, voulu;
    END IF;
    RAISE NOTICE 'OK %', nom;
END $$ LANGUAGE plpgsql;

-- Modèles 1 à 4 retenus, modèle 5 non retenu
UPDATE dim_modele SET retenu = (id_modele <= 4);

INSERT INTO dim_point_grille VALUES ('P_48.54_2.66', 48.54, 2.66, 60), ('P_48.60_2.80', 48.60, 2.80, 70);
INSERT INTO dim_point_grille VALUES ('P_48.625_2.625', 48.625, 2.625, NULL, 'NEX_GDDP');
INSERT INTO dim_commune VALUES
 ('77288', 'Melun',          '77', 48.54, 2.66),
 ('77407', 'Saint-Fargeau',  '77', 48.53, 2.65),
 ('77100', 'Commune test',   '77', 48.61, 2.79);
INSERT INTO rattachement_commune VALUES
 ('77288', 'OPEN_METEO', 'P_48.54_2.66', 0.4),
 ('77407', 'OPEN_METEO', 'P_48.54_2.66', 1.2),
 ('77100', 'OPEN_METEO', 'P_48.60_2.80', 0.9),
 ('77288', 'NEX_GDDP',   'P_48.625_2.625', 9.6);
INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, semis_min, semis_max, duree_max_cycle, est_test)
VALUES ('Culture fictive A', 'ANNUELLE', 'HIVER', 'fictif', 0, 274, 320, 330, true);

-- Raccourci d'insertion d'un fait
CREATE OR REPLACE FUNCTION pg_temp.fait(p TEXT, m INT, v TEXT, sc NUMERIC, d INT, f INT) RETURNS void AS $$
    INSERT INTO flora.fact_indicateur (id_point, id_culture, id_horizon, id_modele, debut_fenetre_semis, fin_fenetre_semis,
           date_semis_max, score_max, proba_reussite_max, nb_annees_periode, n_cycles_evaluables, verdict, completude)
    VALUES (p, 1, 4, m,
            CASE WHEN v = 'NON_EVALUABLE' THEN NULL ELSE d END, CASE WHEN v = 'NON_EVALUABLE' THEN NULL ELSE f END,
            CASE WHEN v = 'NON_EVALUABLE' THEN NULL ELSE d END, CASE WHEN v = 'NON_EVALUABLE' THEN NULL ELSE sc END,
            CASE WHEN v = 'NON_EVALUABLE' THEN NULL ELSE 0.8 END, 10, CASE WHEN v = 'NON_EVALUABLE' THEN 3 ELSE 10 END,
            v, CASE WHEN v = 'NON_EVALUABLE' THEN 30 ELSE 100 END);
$$ LANGUAGE sql;

-- Point 1 : 4 modèles retenus en désaccord (V, V, AR, NV) + 1 non retenu (NV)
SELECT pg_temp.fait('P_48.54_2.66', 1, 'VIABLE',     85, 280, 300);
SELECT pg_temp.fait('P_48.54_2.66', 2, 'VIABLE',     90, 285, 305);
SELECT pg_temp.fait('P_48.54_2.66', 3, 'A_RISQUE',   60, 290, 300);
SELECT pg_temp.fait('P_48.54_2.66', 4, 'NON_VIABLE', 30, 295, 310);
SELECT pg_temp.fait('P_48.54_2.66', 5, 'NON_VIABLE', 10, 300, 310);
-- Point 2 : 3 modèles VIABLE + 1 NON_EVALUABLE
SELECT pg_temp.fait('P_48.60_2.80', 1, 'VIABLE',        82, 280, 295);
SELECT pg_temp.fait('P_48.60_2.80', 2, 'VIABLE',        88, 282, 300);
SELECT pg_temp.fait('P_48.60_2.80', 3, 'VIABLE',        80, 284, 298);
SELECT pg_temp.fait('P_48.60_2.80', 4, 'NON_EVALUABLE', NULL, NULL, NULL);

-- Médiane basse à égalité : V, V, AR, NV → A_RISQUE (le moins favorable des deux centraux)
SELECT pg_temp.attendu('médiane prudente', verdict, 'A_RISQUE') FROM v_verdict_commune WHERE code_insee = '77288';
SELECT pg_temp.attendu('modèle non retenu ignoré', n_modeles::text, '4') FROM v_verdict_commune WHERE code_insee = '77288';
SELECT pg_temp.attendu('accord', n_modeles_accord::text, '1') FROM v_verdict_commune WHERE code_insee = '77288';
SELECT pg_temp.attendu('fourchette de score', score_min || '-' || score_max, '30.0-90.0') FROM v_verdict_commune WHERE code_insee = '77288';
SELECT pg_temp.attendu('fourchette de fenêtre', fenetre_min_debut || '-' || fenetre_max_fin, '280-310') FROM v_verdict_commune WHERE code_insee = '77288';
SELECT pg_temp.attendu('deux communes, même point, même verdict', count(DISTINCT verdict)::text, '1')
  FROM v_verdict_commune WHERE code_insee IN ('77288', '77407');
-- Un NON_EVALUABLE ne vote pas mais compte dans n_modeles
SELECT pg_temp.attendu('NON_EVALUABLE ne vote pas', verdict, 'VIABLE') FROM v_verdict_commune WHERE code_insee = '77100';
SELECT pg_temp.attendu('accord sur 4', n_modeles_accord || '/' || n_modeles, '3/4') FROM v_verdict_commune WHERE code_insee = '77100';

-- Département : 2 communes A_RISQUE, 1 VIABLE
SELECT pg_temp.attendu('part A_RISQUE', part_communes::text, '0.667') FROM v_verdict_departement WHERE code_dept = '77' AND verdict = 'A_RISQUE';
SELECT pg_temp.attendu('part VIABLE',   part_communes::text, '0.333') FROM v_verdict_departement WHERE code_dept = '77' AND verdict = 'VIABLE';

-- Une autre source, sur sa propre grille, ne se mélange pas à la synthèse de la première
INSERT INTO dim_modele (source_donnees, code_api, scenario, institut, resolution_km, retenu)
VALUES ('NEX_GDDP', 'MRI-ESM2-0', 'SSP585', 'MRI (Japon)', 25, true);
SELECT pg_temp.fait('P_48.625_2.625', (SELECT id_modele FROM dim_modele WHERE source_donnees = 'NEX_GDDP'), 'NON_VIABLE', 10, 300, 310);
-- fait incohérent (modèle NEX sur un point Open-Meteo) : jamais rattaché à une commune
SELECT pg_temp.fait('P_48.54_2.66', (SELECT id_modele FROM dim_modele WHERE source_donnees = 'NEX_GDDP'), 'VIABLE', 99, 280, 290);
SELECT pg_temp.attendu('synthèse Open-Meteo inchangée', verdict || ' ' || n_modeles, 'A_RISQUE 4')
  FROM v_verdict_commune WHERE code_insee = '77288' AND source_donnees = 'OPEN_METEO';
SELECT pg_temp.attendu('NEX lu sur son propre point', verdict || ' ' || n_modeles, 'NON_VIABLE 1')
  FROM v_verdict_commune WHERE code_insee = '77288' AND source_donnees = 'NEX_GDDP';
SELECT pg_temp.attendu('synthèse séparée par source et scénario', count(*)::text, '2')
  FROM v_verdict_commune WHERE code_insee = '77288';
SELECT pg_temp.attendu('commune sans point NEX : pas de synthèse NEX', count(*)::text, '0')
  FROM v_verdict_commune WHERE code_insee = '77407' AND source_donnees = 'NEX_GDDP';
DELETE FROM fact_indicateur WHERE id_modele = (SELECT id_modele FROM dim_modele WHERE source_donnees = 'NEX_GDDP');

-- Tous les modèles NON_EVALUABLE → NON_EVALUABLE
DELETE FROM fact_indicateur WHERE id_point = 'P_48.60_2.80';
SELECT pg_temp.fait('P_48.60_2.80', m, 'NON_EVALUABLE', NULL, NULL, NULL) FROM generate_series(1, 4) AS m;
SELECT pg_temp.attendu('tout non évaluable', verdict, 'NON_EVALUABLE') FROM v_verdict_commune WHERE code_insee = '77100';

SELECT pg_temp.attendu('accord nul si personne ne vote', n_modeles_accord::text, '0') FROM v_verdict_commune WHERE code_insee = '77100';

-- La copie matérialisée lue par les pages donne exactement la vue, une fois rafraîchie
REFRESH MATERIALIZED VIEW mv_verdict_commune;
SELECT pg_temp.attendu('copie matérialisée identique à la vue', count(*)::text, '0')
  FROM ((SELECT * FROM v_verdict_commune EXCEPT SELECT * FROM mv_verdict_commune)
        UNION ALL (SELECT * FROM mv_verdict_commune EXCEPT SELECT * FROM v_verdict_commune)) d;

DO $$ BEGIN RAISE NOTICE 'Tous les tests de vues sont passés.'; END $$;
