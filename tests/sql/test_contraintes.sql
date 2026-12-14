-- =============================================================================
-- FLORA2050 · tests/sql/test_contraintes.sql
-- Vérifie que le schéma accepte les lignes valides et refuse les invalides.
-- Exécution, sur une base de TEST uniquement (le schéma est recréé) :
--   psql "$DATABASE_URL_TEST" -v ON_ERROR_STOP=1 -f sql/01_schema.sql -f sql/02_donnees_reference.sql -f tests/sql/test_contraintes.sql
-- Toutes les valeurs agronomiques ci-dessous sont FICTIVES (est_test = true).
-- =============================================================================
SET search_path TO flora;
SET client_min_messages TO notice;

-- Doit échouer : affiche OK si l'instruction est refusée, sinon lève une erreur.
CREATE OR REPLACE FUNCTION pg_temp.doit_echouer(nom TEXT, instruction TEXT) RETURNS void AS $$
BEGIN
    BEGIN
        EXECUTE instruction;
    EXCEPTION WHEN check_violation OR foreign_key_violation OR unique_violation OR not_null_violation THEN
        RAISE NOTICE 'OK refusé : %', nom;
        RETURN;
    END;
    RAISE EXCEPTION 'ÉCHEC : « % » aurait dû être refusé', nom;
END $$ LANGUAGE plpgsql;

-- ---------------------------------------------------------------- données valides
INSERT INTO dim_point_grille VALUES ('P_48.54_2.66', 48.54, 2.66, 60.0);
INSERT INTO dim_point_grille VALUES ('P_48.625_2.625', 48.625, 2.625, NULL, 'NEX_GDDP');
INSERT INTO dim_commune VALUES ('77288', 'Melun', '77', 48.5394, 2.6608);
INSERT INTO rattachement_commune VALUES ('77288', 'OPEN_METEO', 'P_48.54_2.66', 0.4), ('77288', 'NEX_GDDP', 'P_48.625_2.625', 9.6);

INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, semis_min, semis_max, duree_max_cycle, est_test)
VALUES ('Culture fictive A', 'ANNUELLE', 'HIVER', 'fictif', 0, 274, 320, 330, true);
INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, semis_min, semis_max, duree_max_cycle, est_test)
VALUES ('Culture fictive B', 'ANNUELLE', 'PRINTEMPS', 'fictif', 6, 100, 140, 200, true);

INSERT INTO dim_stade (id_culture, ordre, nom_stade, dj_passage, est_test) VALUES
 (1, 1, 'Levée',       150, true),
 (1, 2, 'Floraison',  1200, true),
 (2, 1, 'Levée',        80, true);

INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, est_test)
VALUES (2, 'CHALEUR', 'ECHAUDAGE', 't_max', '>', 25, 'nb_jours', 4, 'max_tolere', true, true);
INSERT INTO regle_stade (id_stade, famille, code, variable, agregat, seuil_stade, sens, eliminatoire, est_test)
VALUES (2, 'EAU', 'PLUIE_MIN', 'precip', 'cumul', 100, 'min_requis', false, true);
INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, seuil_jour_2, agregat, seuil_stade, sens, eliminatoire, est_test)
VALUES (1, 'FROID', 'VERNALISATION', 't_moy', 'ENTRE', 0, 10, 'nb_jours', 40, 'min_requis', true, true);
INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire,
                         type_marge, m_risque, m_critique, m_letal, est_test)
VALUES (2, 'FROID', 'GEL', 't_min', '<', -2, 'nb_jours', 0.5, 'max_tolere', true, 'ABSOLUE', 0, 0, 0, true);

INSERT INTO fact_indicateur (id_point, id_culture, id_horizon, id_modele, debut_fenetre_semis, fin_fenetre_semis,
       date_semis_max, score_max, proba_reussite_max, nb_annees_periode, n_cycles_evaluables,
       id_stade_bloquant, freq_stade_bloquant, id_regle_bloquante, recolte_moyenne, verdict, completude)
VALUES ('P_48.54_2.66', 1, 4, 4, 281, 302, 288, 82.0, 0.90, 10, 10, 2, 0.60, 1, 190, 'VIABLE', 100);
INSERT INTO fact_indicateur (id_point, id_culture, id_horizon, id_modele, nb_annees_periode, n_cycles_evaluables, verdict, completude)
VALUES ('P_48.54_2.66', 1, 4, 1, 10, 3, 'NON_EVALUABLE', 30);

INSERT INTO fact_semis (id_point, id_culture, id_horizon, id_modele, jour_semis, score, proba_reussite, n_ok, n_risque, n_critique, n_letal, id_stade_bloquant)
VALUES ('P_48.54_2.66', 1, 4, 4, 288, 82.0, 0.90, 6, 2, 1, 1, 2);
INSERT INTO fact_stade (id_point, id_culture, id_horizon, id_modele, jour_semis, id_stade, n_atteint, n_ok, n_risque, n_critique, n_letal, debut_moyen, fin_moyen, id_regle_principale, agregat_median)
VALUES ('P_48.54_2.66', 1, 4, 4, 288, 2, 10, 6, 2, 1, 1, 130, 175, 1, 3);
INSERT INTO completude VALUES ('P_48.54_2.66', 1, 4, 4, 1, 100, 'CALCULABLE');
INSERT INTO profil_score (id_culture, famille, poids, methode, periode_calibration, zone_calibration, date_calibration)
VALUES (1, 'EAU', 1.50, 'CALIBRE', '1991-2020', 'France métropolitaine', '2026-11-20');
DO $$ BEGIN RAISE NOTICE 'OK accepté : jeu de lignes valides'; END $$;

-- ---------------------------------------------------------------- refus attendus
SELECT pg_temp.doit_echouer('code INSEE entier sans zéro', $$INSERT INTO dim_commune VALUES ('1001', 'X', '01', 46, 5)$$);
SELECT pg_temp.doit_echouer('rattachement à un point inexistant', $$INSERT INTO rattachement_commune VALUES ('77288', 'DRIAS', 'P_inconnu', 1)$$);
SELECT pg_temp.doit_echouer('rattachement à un point d''une autre source', $$INSERT INTO rattachement_commune VALUES ('77288', 'DRIAS', 'P_48.625_2.625', 1)$$);
SELECT pg_temp.doit_echouer('deux points pour une commune et une source', $$INSERT INTO rattachement_commune VALUES ('77288', 'NEX_GDDP', 'P_48.625_2.625', 2)$$);
SELECT pg_temp.doit_echouer('rattachement d''une commune inconnue', $$INSERT INTO rattachement_commune VALUES ('77999', 'OPEN_METEO', 'P_48.54_2.66', 1)$$);
SELECT pg_temp.doit_echouer('source de point inconnue', $$INSERT INTO dim_point_grille VALUES ('P_1_1', 1, 1, NULL, 'AUTRE')$$);
SELECT pg_temp.doit_echouer('deux points aux mêmes coordonnées dans une source', $$INSERT INTO dim_point_grille VALUES ('P_bis', 48.54, 2.66, NULL, 'OPEN_METEO')$$);
SELECT pg_temp.doit_echouer('deuxième période de référence', $$INSERT INTO dim_horizon (libelle, annee_debut, annee_fin, type_periode, role) VALUES ('2001-2010', 2001, 2010, 'DECENNAL', 'REFERENCE')$$);
SELECT pg_temp.doit_echouer('période après 2100', $$INSERT INTO dim_horizon (libelle, annee_debut, annee_fin, type_periode, role) VALUES ('2101-2110', 2101, 2110, 'DECENNAL', 'HORIZON')$$);
SELECT pg_temp.doit_echouer('durée incohérente avec le type', $$INSERT INTO dim_horizon (libelle, annee_debut, annee_fin, type_periode, role) VALUES ('2051-2070', 2051, 2070, 'TRENTENAIRE', 'HORIZON')$$);
SELECT pg_temp.doit_echouer('règle sans famille', $$INSERT INTO regle_stade (id_stade, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'SANS_FAMILLE', 't_max', '>', 30, 'nb_jours', 5, 'max_tolere', true, true)$$);
SELECT pg_temp.doit_echouer('profil calibré sans période', $$INSERT INTO profil_score (id_culture, famille, poids, methode) VALUES (1, 'CHALEUR', 1.5, 'CALIBRE')$$);
SELECT pg_temp.doit_echouer('poids nul', $$INSERT INTO profil_score (id_culture, famille, poids) VALUES (1, 'CHALEUR', 0)$$);
SELECT pg_temp.doit_echouer('culture réelle sans source', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, semis_min, semis_max, duree_max_cycle) VALUES ('Sans source', 'ANNUELLE', 'HIVER', 'x', 0, 280, 320, 300)$$);
SELECT pg_temp.doit_echouer('culture réelle en source secondaire', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, semis_min, semis_max, duree_max_cycle, source_ref, source_url, source_type, methode_obtention, verifie_par, date_verif) VALUES ('Secondaire', 'ANNUELLE', 'HIVER', 'x', 0, 280, 320, 300, 'article', 'https://ex.fr', 'SECONDAIRE', 'LECTURE_MANUELLE', 'Lord', '2026-11-20')$$);
SELECT pg_temp.doit_echouer('culture réelle sans méthode de degrés-jours', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, semis_min, semis_max, duree_max_cycle, source_ref, source_url, source_type, methode_obtention, verifie_par, date_verif, est_test) VALUES ('M4', 'ANNUELLE', 'HIVER', 'x', 0, 280, 330, 300, 'src', 'http://x', 'PRIMAIRE', 'LECTURE_MANUELLE', 'toi', '2026-12-01', false)$$);
SELECT pg_temp.doit_echouer('t_plafond inférieur à t_base', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, t_plafond, semis_min, semis_max, duree_max_cycle, est_test) VALUES ('Plafond', 'ANNUELLE', 'HIVER', 'x', 6, 5, 280, 320, 300, true)$$);
SELECT pg_temp.doit_echouer('deux stades au même ordre', $$INSERT INTO dim_stade (id_culture, ordre, nom_stade, dj_passage, est_test) VALUES (1, 1, 'Doublon', 10, true)$$);
SELECT pg_temp.doit_echouer('dj_passage nul', $$INSERT INTO dim_stade (id_culture, ordre, nom_stade, dj_passage, est_test) VALUES (1, 9, 'Zéro', 0, true)$$);
SELECT pg_temp.doit_echouer('cumul avec seuil journalier', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'CHALEUR', 'R1', 'precip', '>', 5, 'cumul', 50, 'min_requis', false, true)$$);
SELECT pg_temp.doit_echouer('nb_jours sans seuil journalier', $$INSERT INTO regle_stade (id_stade, famille, code, variable, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'CHALEUR', 'R2', 't_min', 'nb_jours', 3, 'max_tolere', true, true)$$);
SELECT pg_temp.doit_echouer('ENTRE sans borne haute', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'CHALEUR', 'R3', 't_moy', 'ENTRE', 0, 'nb_jours', 40, 'min_requis', true, true)$$);
SELECT pg_temp.doit_echouer('ENTRE à bornes inversées', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, seuil_jour_2, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'CHALEUR', 'R4', 't_moy', 'ENTRE', 10, 0, 'nb_jours', 40, 'min_requis', true, true)$$);
SELECT pg_temp.doit_echouer('borne haute sans ENTRE', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, seuil_jour_2, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'CHALEUR', 'R5', 't_min', '<', 0, 5, 'nb_jours', 2, 'max_tolere', true, true)$$);
SELECT pg_temp.doit_echouer('seuil_stade nul (marge relative)', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, est_test) VALUES (1, 'CHALEUR', 'R6', 't_min', '<', -4, 'nb_jours', 0, 'max_tolere', true, true)$$);
SELECT pg_temp.doit_echouer('marges absolues incomplètes', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, type_marge, m_letal, est_test) VALUES (1, 'CHALEUR', 'R7', 't_min', '<', -4, 'nb_jours', 0.5, 'max_tolere', true, 'ABSOLUE', 1, true)$$);
SELECT pg_temp.doit_echouer('seuil_stade nul (marges absolues)', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, type_marge, m_risque, m_critique, m_letal, est_test) VALUES (1, 'CHALEUR', 'R9', 't_min', '<', -4, 'nb_jours', 0, 'max_tolere', true, 'ABSOLUE', 0, 0, 0, true)$$);
SELECT pg_temp.doit_echouer('méthode de degrés-jours inconnue', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, t_plafond, methode_dj, semis_min, semis_max, duree_max_cycle, est_test) VALUES ('M1', 'ANNUELLE', 'HIVER', 'x', 0, 25, 'AUTRE', 280, 330, 300, true)$$);
SELECT pg_temp.doit_echouer('PLAFOND sans t_plafond', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, methode_dj, semis_min, semis_max, duree_max_cycle, est_test) VALUES ('M2', 'ANNUELLE', 'HIVER', 'x', 0, 'PLAFOND', 280, 330, 300, true)$$);
SELECT pg_temp.doit_echouer('MIN_MAX sans t_plafond', $$INSERT INTO dim_culture (nom, type_cycle, saison, type_varietal, t_base, methode_dj, semis_min, semis_max, duree_max_cycle, est_test) VALUES ('M3', 'ANNUELLE', 'PRINTEMPS', 'x', 6, 'MIN_MAX', 100, 130, 200, true)$$);
SELECT pg_temp.doit_echouer('marge critique > létale', $$INSERT INTO regle_stade (id_stade, famille, code, variable, comparateur, seuil_jour, agregat, seuil_stade, sens, eliminatoire, m_critique, m_letal, est_test) VALUES (1, 'CHALEUR', 'R8', 't_max', '>', 30, 'nb_jours', 5, 'max_tolere', true, 0.6, 0.5, true)$$);
SELECT pg_temp.doit_echouer('fait avec stade d''une autre culture', $$INSERT INTO fact_indicateur (id_point, id_culture, id_horizon, id_modele, nb_annees_periode, n_cycles_evaluables, id_stade_bloquant, verdict, completude) VALUES ('P_48.54_2.66', 2, 4, 4, 10, 2, 2, 'NON_EVALUABLE', 20)$$);
SELECT pg_temp.doit_echouer('verdict VIABLE sans fenêtre', $$INSERT INTO fact_indicateur (id_point, id_culture, id_horizon, id_modele, score_max, nb_annees_periode, n_cycles_evaluables, verdict, completude) VALUES ('P_48.54_2.66', 2, 4, 4, 90, 10, 10, 'VIABLE', 100)$$);
SELECT pg_temp.doit_echouer('plus de cycles évaluables que d''années', $$INSERT INTO fact_indicateur (id_point, id_culture, id_horizon, id_modele, nb_annees_periode, n_cycles_evaluables, verdict, completude) VALUES ('P_48.54_2.66', 2, 4, 2, 10, 11, 'NON_EVALUABLE', 100)$$);
SELECT pg_temp.doit_echouer('score sur 120', $$UPDATE fact_indicateur SET score_max = 120 WHERE id_modele = 4$$);
SELECT pg_temp.doit_echouer('score sans cycle évaluable', $$INSERT INTO fact_semis (id_point, id_culture, id_horizon, id_modele, jour_semis, score) VALUES ('P_48.54_2.66', 1, 4, 4, 295, 50)$$);
SELECT pg_temp.doit_echouer('semis sans fait parent', $$INSERT INTO fact_semis (id_point, id_culture, id_horizon, id_modele, jour_semis) VALUES ('P_48.54_2.66', 2, 4, 4, 120)$$);
SELECT pg_temp.doit_echouer('niveaux > cycles ayant atteint le stade', $$INSERT INTO fact_stade (id_point, id_culture, id_horizon, id_modele, jour_semis, id_stade, n_atteint, n_ok) VALUES ('P_48.54_2.66', 1, 4, 4, 288, 1, 5, 6)$$);
SELECT pg_temp.doit_echouer('jour de l''année 366', $$UPDATE fact_semis SET recolte_moyenne = 366$$);

-- ---------------------------------------------------------------- cascade
DELETE FROM fact_indicateur WHERE id_modele = 4;
DO $$ BEGIN
    IF (SELECT count(*) FROM fact_semis) + (SELECT count(*) FROM fact_stade) + (SELECT count(*) FROM completude) <> 0 THEN
        RAISE EXCEPTION 'ÉCHEC : la suppression d''un fait doit supprimer son détail';
    END IF;
    RAISE NOTICE 'OK cascade : détail supprimé avec le fait';
END $$;

DO $$ BEGIN RAISE NOTICE 'Tous les tests de contraintes sont passés.'; END $$;
