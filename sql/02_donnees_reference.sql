-- =============================================================================
-- FLORA2050 · 02_donnees_reference.sql
-- Paramètres du moteur, horizons et modèles climatiques.
-- Aucune valeur agronomique ici : le référentiel culture × stade × règle
-- est chargé à part, une fois sourcé en source primaire et relu.
-- =============================================================================
SET search_path TO flora;

-- Paramètres par défaut (noteConception §7). À recalibrer sur la période de référence (T19).
INSERT INTO param_calcul (cle, valeur, description) VALUES
 ('marge_rel_risque',     '0.10', 'Écart relatif à partir duquel une règle passe à RISQUE (noteConception §4)'),
 ('marge_rel_critique',   '0.25', 'Écart relatif au-delà duquel une règle passe à CRITIQUE'),
 ('marge_rel_letal',      '0.50', 'Écart relatif au-delà duquel une règle éliminatoire passe à LETAL'),
 ('penalite_risque',      '0.30', 'Pénalité de base d''une règle au niveau RISQUE (noteConception §5.1)'),
 ('penalite_critique',    '0.70', 'Pénalité de base d''une règle au niveau CRITIQUE ; LETAL = cycle à 0'),
 ('pas_semis',            '7',    'Écart en jours entre deux dates de semis testées'),
 ('tolerance_fenetre',    '10',   'Points de score sous le maximum acceptés dans la fenêtre de semis (noteConception §5.2)'),
 ('verdict_viable_min',   '80',   'Score maximal minimal pour VIABLE'),
 ('verdict_risque_min',   '50',   'Score maximal minimal pour A_RISQUE (en dessous : NON_VIABLE)'),
 ('evaluable_min_pct',    '70',   'Part minimale de cycles évaluables à la meilleure date, sinon NON_EVALUABLE'),
 ('stade_calculable_min', '93',   'Complétude minimale (%) pour un stade CALCULABLE (noteConception §6)'),
 ('stade_reserve_min',    '86',   'Complétude minimale (%) pour un stade AVEC_RESERVE'),
 ('methode_dj',           'A_SOURCER', 'SIMPLE ou PLAFOND : doit être celle de la source des dj_passage (noteConception §3)');

-- Périodes de lecture (noteConception §2). Les décennies sont insérées en premier (identifiants 1 à 4).
-- Limitées à 2050 tant que la source est Open-Meteo ; jusqu'à 2100 avec DRIAS ou NEX-GDDP-CMIP6.
-- À VÉRIFIER (T14) : si Open-Meteo ne sert pas l'année 2050, décaler les dernières périodes d'un an.
INSERT INTO dim_horizon (libelle, annee_debut, annee_fin, type_periode, role) VALUES
 ('2011-2020', 2011, 2020, 'DECENNAL',    'REFERENCE'),
 ('2021-2030', 2021, 2030, 'DECENNAL',    'HORIZON'),
 ('2031-2040', 2031, 2040, 'DECENNAL',    'HORIZON'),
 ('2041-2050', 2041, 2050, 'DECENNAL',    'HORIZON'),
 ('1991-2020', 1991, 2020, 'TRENTENAIRE', 'REFERENCE'),
 ('2021-2050', 2021, 2050, 'TRENTENAIRE', 'HORIZON');
INSERT INTO dim_horizon (libelle, annee_debut, annee_fin, type_periode, role)
SELECT a || '-' || (a + 4), a, a + 4, 'QUINQUENNAL', CASE WHEN a = 2016 THEN 'REFERENCE' ELSE 'HORIZON' END
FROM generate_series(2016, 2046, 5) AS a;

-- Les 7 modèles servis par l'API Open-Meteo Climate (documentation de l'API), scénario HighResMIP
-- (proche du RCP8.5). Objectif : les retenir tous ; "retenu" passe à true après la vérification T14.
INSERT INTO dim_modele (code_api, institut, resolution_km) VALUES
 ('CMCC_CM2_VHR4',  'CMCC (Italie)',                 30),
 ('FGOALS_f3_H',    'CAS (Chine)',                   28),
 ('HiRAM_SIT_HR',   'AS-RCEC (Taïwan)',              25),
 ('MRI_AGCM3_2_S',  'MRI (Japon)',                   20),
 ('EC_Earth3P_HR',  'Consortium EC-Earth (Europe)',  29),
 ('MPI_ESM1_2_XR',  'Max Planck Institute (Allemagne)', 51),
 ('NICAM16_8S',     'JAMSTEC (Japon)',               31);
