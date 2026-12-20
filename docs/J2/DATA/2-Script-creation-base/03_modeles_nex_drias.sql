-- =============================================================================
-- FLORA2050 · 03_modeles_nex_drias.sql  (plan d'action 3.4)
-- Simulations NEX-GDDP-CMIP6 et DRIAS-2020 réellement importées par FLORA-Data
-- (GET /simulations du service, 28/11/2026). Une ligne = source × modèle × scénario (R8).
-- code_api = code exact de la source, tel que FLORA-Data le sert dans E1 (colonne modele).
-- retenu reste à false : DATA décide des simulations de la fourchette (docs/transmission-data.md
-- du dépôt sae301-flora-data, en particulier NEX EC-Earth3).
-- Rejouable : une simulation déjà présente n'est pas modifiée.
-- =============================================================================
SET search_path TO flora;

-- NEX-GDDP-CMIP6 (NASA) : grille commune de 0,25° (~25 km), correction de biais BCSD.
INSERT INTO dim_modele (source_donnees, code_api, scenario, institut, resolution_km) VALUES
 ('NEX_GDDP', 'CNRM-CM6-1',    'SSP245', 'CNRM-CERFACS (France)',            25),
 ('NEX_GDDP', 'CNRM-CM6-1',    'SSP585', 'CNRM-CERFACS (France)',            25),
 ('NEX_GDDP', 'EC-Earth3',     'SSP245', 'Consortium EC-Earth (Europe)',     25),
 ('NEX_GDDP', 'EC-Earth3',     'SSP585', 'Consortium EC-Earth (Europe)',     25),
 ('NEX_GDDP', 'IPSL-CM6A-LR',  'SSP245', 'IPSL (France)',                    25),
 ('NEX_GDDP', 'IPSL-CM6A-LR',  'SSP585', 'IPSL (France)',                    25),
 ('NEX_GDDP', 'MPI-ESM1-2-HR', 'SSP245', 'Max Planck Institute (Allemagne)', 25),
 ('NEX_GDDP', 'MPI-ESM1-2-HR', 'SSP585', 'Max Planck Institute (Allemagne)', 25),
 ('NEX_GDDP', 'MRI-ESM2-0',    'SSP245', 'MRI (Japon)',                      25),
 ('NEX_GDDP', 'MRI-ESM2-0',    'SSP585', 'MRI (Japon)',                      25)
ON CONFLICT (source_donnees, code_api, scenario) DO NOTHING;

-- DRIAS-2020 (Météo-France) : modèle global CNRM-CM5 descendu par ALADIN63, corrigé (ADAMONT)
-- sur la grille SAFRAN de 8 km.
INSERT INTO dim_modele (source_donnees, code_api, scenario, institut, resolution_km) VALUES
 ('DRIAS', 'CNRM-CERFACS-CNRM-CM5_CNRM-ALADIN63', 'RCP45', 'CNRM / Météo-France (France)', 8),
 ('DRIAS', 'CNRM-CERFACS-CNRM-CM5_CNRM-ALADIN63', 'RCP85', 'CNRM / Météo-France (France)', 8)
ON CONFLICT (source_donnees, code_api, scenario) DO NOTHING;
