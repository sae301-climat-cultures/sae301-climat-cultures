-- =============================================================================
-- FLORA2050 · SAÉ 3.01 · Groupe FA2
-- 01_schema.sql : création du schéma en étoile (PostgreSQL 14+)
-- Référence : contratInterface.md, noteConception.md et dictionnaire des données v2
--
-- Exécution : psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/01_schema.sql
-- Le script est rejouable : il supprime puis recrée le schéma "flora".
-- =============================================================================

DROP SCHEMA IF EXISTS flora CASCADE;
CREATE SCHEMA flora;
SET search_path TO flora;

-- -----------------------------------------------------------------------------
-- Paramètres du moteur (noteConception §7). Aucune constante en dur dans le code.
-- -----------------------------------------------------------------------------
CREATE TABLE param_calcul (
    cle          VARCHAR(40)  PRIMARY KEY,
    valeur       VARCHAR(40)  NOT NULL,
    description  TEXT         NOT NULL
);

-- =============================================================================
-- DIMENSIONS SPATIALES
-- =============================================================================

-- Point de grille : unité de calcul (contratInterface §4). Chaque source a sa propre grille :
-- un point appartient à une seule source (P_48.54_2.66 Open-Meteo, P_48.375_2.625 NEX-GDDP...).
CREATE TABLE dim_point_grille (
    id_point       VARCHAR(20)   PRIMARY KEY,
    lat_api        NUMERIC(7,4)  NOT NULL CHECK (lat_api BETWEEN -90 AND 90),
    lon_api        NUMERIC(7,4)  NOT NULL CHECK (lon_api BETWEEN -180 AND 180),
    altitude_m     NUMERIC(6,1),
    source_donnees VARCHAR(20)   NOT NULL DEFAULT 'OPEN_METEO'
                   CHECK (source_donnees IN ('OPEN_METEO', 'NEX_GDDP', 'DRIAS')),
    UNIQUE (source_donnees, lat_api, lon_api),
    UNIQUE (id_point, source_donnees)                      -- cible de la clé étrangère du rattachement
);

-- Commune : unité de restitution
CREATE TABLE dim_commune (
    code_insee   VARCHAR(5)    PRIMARY KEY
                 CHECK (code_insee ~ '^([0-9]{2}|2A|2B)[0-9]{3}$'),   -- zéros en tête, Corse
    nom          VARCHAR(100)  NOT NULL,
    code_dept    VARCHAR(3)    NOT NULL,
    lat_centre   NUMERIC(7,4)  NOT NULL CHECK (lat_centre BETWEEN -90 AND 90),
    lon_centre   NUMERIC(7,4)  NOT NULL CHECK (lon_centre BETWEEN -180 AND 180)
);
CREATE INDEX ix_commune_dept  ON dim_commune (code_dept);

-- Rattachement commune × source → point (E2, commune_point.csv de chaque source).
-- Une commune a un point par source ; le point doit appartenir à cette source.
CREATE TABLE rattachement_commune (
    code_insee     VARCHAR(5)    NOT NULL REFERENCES dim_commune (code_insee) ON DELETE CASCADE,
    source_donnees VARCHAR(20)   NOT NULL,
    id_point       VARCHAR(20)   NOT NULL,
    distance_km    NUMERIC(5,2)  NOT NULL CHECK (distance_km >= 0),
    PRIMARY KEY (code_insee, source_donnees),
    FOREIGN KEY (id_point, source_donnees) REFERENCES dim_point_grille (id_point, source_donnees)
);
CREATE INDEX ix_rattachement_point ON rattachement_commune (id_point);

-- =============================================================================
-- DIMENSIONS TEMPORELLE ET MODÈLE
-- =============================================================================

-- Périodes de lecture précalculées (noteConception §2) : 30 ans = niveau scientifique affiché
-- par défaut ; 10 et 5 ans = niveaux de détail. Les périodes libres sont calculées à la demande
-- par le service de calcul et ne sont pas stockées ici.
CREATE TABLE dim_horizon (
    id_horizon   SMALLSERIAL   PRIMARY KEY,
    libelle      VARCHAR(20)   NOT NULL UNIQUE,            -- ex. 2021-2050
    annee_debut  SMALLINT      NOT NULL CHECK (annee_debut >= 1951),
    annee_fin    SMALLINT      NOT NULL CHECK (annee_fin <= 2100),
    type_periode VARCHAR(12)   NOT NULL CHECK (type_periode IN ('TRENTENAIRE', 'DECENNAL', 'QUINQUENNAL')),
    role         VARCHAR(10)   NOT NULL CHECK (role IN ('REFERENCE', 'HORIZON')),
    CHECK (annee_fin >= annee_debut),
    -- la durée correspond au type
    CHECK ((type_periode = 'TRENTENAIRE' AND annee_fin - annee_debut = 29) OR
           (type_periode = 'DECENNAL'    AND annee_fin - annee_debut = 9)  OR
           (type_periode = 'QUINQUENNAL' AND annee_fin - annee_debut = 4)),
    UNIQUE (annee_debut, annee_fin)
);
-- Une seule période de référence par type de période
CREATE UNIQUE INDEX ux_horizon_reference ON dim_horizon (type_periode) WHERE role = 'REFERENCE';

-- Une ligne = une simulation : source de données × modèle × scénario.
-- Permet d'ajouter d'autres fournisseurs (DRIAS, NEX-GDDP-CMIP6...) et scénarios sans changer les faits.
CREATE TABLE dim_modele (
    id_modele      SMALLSERIAL  PRIMARY KEY,
    source_donnees VARCHAR(20)  NOT NULL DEFAULT 'OPEN_METEO',
    code_api       VARCHAR(60)  NOT NULL,                  -- code exact de la source (DRIAS : GCM_RCM, > 30 car.)
    scenario       VARCHAR(10)  NOT NULL DEFAULT 'HIGHRESMIP',
    institut       VARCHAR(80)  NOT NULL,
    resolution_km  SMALLINT     NOT NULL CHECK (resolution_km > 0),
    retenu         BOOLEAN      NOT NULL DEFAULT false,    -- simulations utilisées dans la fourchette
    UNIQUE (source_donnees, code_api, scenario)
);

-- =============================================================================
-- RÉFÉRENTIEL PHÉNOLOGIQUE (contratInterface §6)
-- Règle de traçabilité appliquée par la base : une ligne réelle (est_test = false)
-- n'est acceptée qu'avec une source PRIMAIRE, un lien et un relecteur.
-- Les lignes est_test = true servent au développement et ne sont jamais affichées
-- comme sourcées.
-- =============================================================================

CREATE TABLE dim_culture (
    id_culture        SMALLSERIAL   PRIMARY KEY,
    nom               VARCHAR(80)   NOT NULL UNIQUE,
    type_cycle        VARCHAR(10)   NOT NULL CHECK (type_cycle IN ('ANNUELLE', 'PERENNE')),
    saison            VARCHAR(10)   NOT NULL CHECK (saison IN ('HIVER', 'PRINTEMPS')),
    type_varietal     VARCHAR(40)   NOT NULL,
    t_base            NUMERIC(4,1)  NOT NULL,
    t_plafond         NUMERIC(4,1)  CHECK (t_plafond IS NULL OR t_plafond > t_base),
    -- méthode des degrés-jours de la SOURCE des dj_passage (noteConception §4) ; NULL = à renseigner par DATA
    methode_dj        VARCHAR(10)   CHECK (methode_dj IN ('SIMPLE', 'PLAFOND', 'MIN_MAX')),
    semis_min         SMALLINT      NOT NULL CHECK (semis_min BETWEEN 1 AND 365),  -- jour de l'année
    semis_max         SMALLINT      NOT NULL CHECK (semis_max BETWEEN 1 AND 365),  -- < semis_min : passe le 31/12
    -- indicatif depuis la décision A5 (04/12/2026) : le moteur ne coupe plus le cycle à cette durée
    duree_max_cycle   SMALLINT      NOT NULL CHECK (duree_max_cycle BETWEEN 30 AND 400),
    -- traçabilité
    source_ref        TEXT,
    source_url        TEXT,
    source_type       VARCHAR(10)   CHECK (source_type IN ('PRIMAIRE', 'SECONDAIRE')),
    methode_obtention VARCHAR(20)   CHECK (methode_obtention IN ('FICHIER_MODELE', 'LECTURE_MANUELLE', 'EXTRACTION_IA')),
    verifie_par       VARCHAR(50),
    date_verif        DATE,
    est_test          BOOLEAN       NOT NULL DEFAULT false,
    CONSTRAINT ck_culture_plafond_methode CHECK (methode_dj IS NULL OR methode_dj = 'SIMPLE' OR t_plafond IS NOT NULL),
    CONSTRAINT ck_culture_tracabilite CHECK (
        est_test OR (source_type = 'PRIMAIRE' AND source_ref IS NOT NULL AND source_url IS NOT NULL
                     AND methode_obtention IS NOT NULL AND verifie_par IS NOT NULL AND date_verif IS NOT NULL AND methode_dj IS NOT NULL))
);

CREATE TABLE dim_stade (
    id_stade          SERIAL        PRIMARY KEY,
    id_culture        SMALLINT      NOT NULL REFERENCES dim_culture (id_culture) ON DELETE CASCADE,
    ordre             SMALLINT      NOT NULL CHECK (ordre > 0),
    nom_stade         VARCHAR(40)   NOT NULL,
    bbch_debut        SMALLINT      CHECK (bbch_debut BETWEEN 0 AND 99),
    bbch_fin          SMALLINT      CHECK (bbch_fin BETWEEN 0 AND 99),
    dj_passage        NUMERIC(6,1)  NOT NULL CHECK (dj_passage > 0),   -- depuis le début du stade
    source_ref        TEXT,
    source_url        TEXT,
    source_type       VARCHAR(10)   CHECK (source_type IN ('PRIMAIRE', 'SECONDAIRE')),
    methode_obtention VARCHAR(20)   CHECK (methode_obtention IN ('FICHIER_MODELE', 'LECTURE_MANUELLE', 'EXTRACTION_IA')),
    verifie_par       VARCHAR(50),
    date_verif        DATE,
    est_test          BOOLEAN       NOT NULL DEFAULT false,
    UNIQUE (id_culture, ordre),
    UNIQUE (id_stade, id_culture),           -- cible des clés étrangères composites des faits
    CHECK (bbch_fin IS NULL OR bbch_debut IS NULL OR bbch_fin >= bbch_debut),
    CONSTRAINT ck_stade_tracabilite CHECK (
        est_test OR (source_type = 'PRIMAIRE' AND source_ref IS NOT NULL AND source_url IS NOT NULL
                     AND methode_obtention IS NOT NULL AND verifie_par IS NOT NULL AND date_verif IS NOT NULL))
);

-- Règle à deux niveaux : test du jour, puis agrégat comparé à seuil_stade (noteConception §4)
CREATE TABLE regle_stade (
    id_regle          SERIAL        PRIMARY KEY,
    id_stade          INTEGER       NOT NULL REFERENCES dim_stade (id_stade) ON DELETE CASCADE,
    code              VARCHAR(30)   NOT NULL,                  -- GEL, ECHAUDAGE, VERNALISATION...
    famille           VARCHAR(10)   NOT NULL CHECK (famille IN ('FROID', 'CHALEUR', 'EAU', 'CYCLE')),  -- profil de score
    -- NULL seulement pour duree_cycle (jours du semis à la fin du stade : décision A5 du 04/12/2026)
    variable          VARCHAR(10)   CHECK (variable IN ('t_min', 't_max', 't_moy', 'precip')),
    comparateur       VARCHAR(6)    CHECK (comparateur IN ('<', '<=', '>', '>=', 'ENTRE')),
    seuil_jour        NUMERIC(5,1),
    seuil_jour_2      NUMERIC(5,1),
    agregat           VARCHAR(20)   NOT NULL CHECK (agregat IN ('nb_jours', 'max_consecutifs', 'cumul', 'duree_cycle', 'satisfaction_eau')),
    seuil_stade       NUMERIC(6,1)  NOT NULL CHECK (seuil_stade > 0),   -- 0 interdit : « zéro jour toléré » s'écrit 0,5 (noteConception §5.1)
    sens              VARCHAR(12)   NOT NULL CHECK (sens IN ('max_tolere', 'min_requis')),
    eliminatoire      BOOLEAN       NOT NULL,
    type_marge        VARCHAR(10)   NOT NULL DEFAULT 'RELATIVE' CHECK (type_marge IN ('RELATIVE', 'ABSOLUE')),
    m_risque          NUMERIC(6,2)  CHECK (m_risque >= 0),
    m_critique        NUMERIC(6,2)  CHECK (m_critique >= 0),
    m_letal           NUMERIC(6,2)  CHECK (m_letal >= 0),
    statut_source     VARCHAR(15)   NOT NULL DEFAULT 'NON_TROUVEE'
                      CHECK (statut_source IN ('VERIFIEE', 'UNIQUE', 'CONTRADICTOIRE', 'NON_TROUVEE')),
    source_ref        TEXT,
    source_url        TEXT,
    source_type       VARCHAR(10)   CHECK (source_type IN ('PRIMAIRE', 'SECONDAIRE')),
    methode_obtention VARCHAR(20)   CHECK (methode_obtention IN ('FICHIER_MODELE', 'LECTURE_MANUELLE', 'EXTRACTION_IA')),
    verifie_par       VARCHAR(50),
    date_verif        DATE,
    est_test          BOOLEAN       NOT NULL DEFAULT false,
    UNIQUE (id_stade, code),
    -- cumul : somme de la variable, sans test journalier ; sinon test journalier obligatoire
    -- duree_cycle : nombre de jours du semis à la fin du stade, sans variable ni test journalier (décision A5)
    CONSTRAINT ck_regle_agregat CHECK (
        (agregat = 'cumul'  AND variable IS NOT NULL AND comparateur IS NULL AND seuil_jour IS NULL
                            AND seuil_jour_2 IS NULL) OR
        -- satisfaction_eau : ETR/ETM du stade (0 à 1) par le bilan hydrique FAO-56 (décision B8 du 04/12/2026)
        (agregat = 'satisfaction_eau' AND variable IS NULL AND comparateur IS NULL AND seuil_jour IS NULL
                            AND seuil_jour_2 IS NULL) OR
        (agregat = 'duree_cycle' AND variable IS NULL AND comparateur IS NULL AND seuil_jour IS NULL
                            AND seuil_jour_2 IS NULL) OR
        (agregat IN ('nb_jours', 'max_consecutifs') AND variable IS NOT NULL AND comparateur IS NOT NULL
                            AND seuil_jour IS NOT NULL)),
    -- ENTRE exige une borne haute strictement supérieure, et elle seulement.
    -- (IS NOT NULL explicite : un CHECK évalué à NULL est considéré comme satisfait)
    CONSTRAINT ck_regle_entre CHECK (
        (comparateur = 'ENTRE' AND seuil_jour_2 IS NOT NULL AND seuil_jour_2 > seuil_jour) OR
        (comparateur IS DISTINCT FROM 'ENTRE' AND seuil_jour_2 IS NULL)),
    -- en marges absolues, les trois marges doivent être renseignées (noteConception §5.1)
    CONSTRAINT ck_regle_marges_absolues CHECK (
        type_marge = 'RELATIVE' OR (m_risque IS NOT NULL AND m_critique IS NOT NULL AND m_letal IS NOT NULL)),
    CONSTRAINT ck_regle_ordre_marges CHECK (m_critique IS NULL OR m_letal IS NULL OR m_critique <= m_letal),
    CONSTRAINT ck_regle_tracabilite CHECK (
        est_test OR (source_type = 'PRIMAIRE' AND source_ref IS NOT NULL AND source_url IS NOT NULL
                     AND methode_obtention IS NOT NULL AND verifie_par IS NOT NULL AND date_verif IS NOT NULL))
);

-- Profil de score : sensibilité d'une culture à chaque famille de stress (noteConception §5).
-- Poids obtenus par calibration sur les rendements passés ; absent = poids 1.
-- Attention : la pénalité d'une règle est plafonnée à 1 (facteur 0 = score 0). Un CRITIQUE (0,70) atteint ce plafond dès poids > 1,43, un RISQUE (0,30) dès poids > 3,34 (noteConception §5.2).
CREATE TABLE profil_score (
    id_culture        SMALLINT      NOT NULL REFERENCES dim_culture (id_culture) ON DELETE CASCADE,
    famille           VARCHAR(10)   NOT NULL CHECK (famille IN ('FROID', 'CHALEUR', 'EAU', 'CYCLE')),
    poids             NUMERIC(4,2)  NOT NULL CHECK (poids > 0 AND poids <= 5),
    methode           VARCHAR(10)   NOT NULL DEFAULT 'DEFAUT' CHECK (methode IN ('DEFAUT', 'CALIBRE')),
    periode_calibration VARCHAR(20),                           -- ex. 1991-2020
    zone_calibration  VARCHAR(40),                             -- ex. France métropolitaine
    date_calibration  DATE,
    PRIMARY KEY (id_culture, famille),
    CHECK (methode = 'DEFAUT' OR (periode_calibration IS NOT NULL AND zone_calibration IS NOT NULL AND date_calibration IS NOT NULL))
);

-- =============================================================================
-- FAITS (contratInterface §7). Grain : point × culture × période × modèle, puis détail.
-- Les dates sont des jours de l'année (1-365).
-- =============================================================================

CREATE TABLE fact_indicateur (
    id_point             VARCHAR(20)   NOT NULL REFERENCES dim_point_grille (id_point),
    id_culture           SMALLINT      NOT NULL REFERENCES dim_culture (id_culture),
    id_horizon           SMALLINT      NOT NULL REFERENCES dim_horizon (id_horizon),
    id_modele            SMALLINT      NOT NULL REFERENCES dim_modele (id_modele),
    debut_fenetre_semis  SMALLINT      CHECK (debut_fenetre_semis BETWEEN 1 AND 365),
    fin_fenetre_semis    SMALLINT      CHECK (fin_fenetre_semis BETWEEN 1 AND 365),
    date_semis_max       SMALLINT      CHECK (date_semis_max BETWEEN 1 AND 365),
    score_max            NUMERIC(5,1)  CHECK (score_max BETWEEN 0 AND 100),
    proba_reussite_max   NUMERIC(3,2)  CHECK (proba_reussite_max BETWEEN 0 AND 1),
    nb_annees_periode    SMALLINT      NOT NULL CHECK (nb_annees_periode > 0),
    n_cycles_evaluables  SMALLINT      NOT NULL CHECK (n_cycles_evaluables >= 0),
    id_stade_bloquant    INTEGER,
    freq_stade_bloquant  NUMERIC(3,2)  CHECK (freq_stade_bloquant BETWEEN 0 AND 1),
    id_regle_bloquante   INTEGER       REFERENCES regle_stade (id_regle),
    recolte_moyenne      SMALLINT      CHECK (recolte_moyenne BETWEEN 1 AND 365),
    verdict              VARCHAR(15)   NOT NULL
                         CHECK (verdict IN ('VIABLE', 'A_RISQUE', 'NON_VIABLE', 'NON_EVALUABLE')),
    completude           NUMERIC(5,1)  NOT NULL CHECK (completude BETWEEN 0 AND 100),
    date_calcul          TIMESTAMP     NOT NULL DEFAULT now(),
    PRIMARY KEY (id_point, id_culture, id_horizon, id_modele),
    -- le stade bloquant appartient forcément à la culture évaluée
    FOREIGN KEY (id_stade_bloquant, id_culture) REFERENCES dim_stade (id_stade, id_culture),
    CHECK (n_cycles_evaluables <= nb_annees_periode),
    -- un verdict évalué a forcément un score et une fenêtre
    CHECK (verdict = 'NON_EVALUABLE' OR
           (score_max IS NOT NULL AND debut_fenetre_semis IS NOT NULL AND fin_fenetre_semis IS NOT NULL
            AND date_semis_max IS NOT NULL AND proba_reussite_max IS NOT NULL))
);
-- requête de la carte : une culture, un horizon, tous les points, tous les modèles retenus
CREATE INDEX ix_fact_ind_carte ON fact_indicateur (id_culture, id_horizon, id_modele);

CREATE TABLE fact_semis (
    id_point             VARCHAR(20)   NOT NULL,
    id_culture           SMALLINT      NOT NULL,
    id_horizon           SMALLINT      NOT NULL,
    id_modele            SMALLINT      NOT NULL,
    jour_semis           SMALLINT      NOT NULL CHECK (jour_semis BETWEEN 1 AND 365),
    score                NUMERIC(5,1)  CHECK (score BETWEEN 0 AND 100),
    proba_reussite       NUMERIC(3,2)  CHECK (proba_reussite BETWEEN 0 AND 1),
    n_ok                 SMALLINT      NOT NULL DEFAULT 0 CHECK (n_ok >= 0),
    n_risque             SMALLINT      NOT NULL DEFAULT 0 CHECK (n_risque >= 0),
    n_critique           SMALLINT      NOT NULL DEFAULT 0 CHECK (n_critique >= 0),
    n_letal              SMALLINT      NOT NULL DEFAULT 0 CHECK (n_letal >= 0),
    n_non_evaluable      SMALLINT      NOT NULL DEFAULT 0 CHECK (n_non_evaluable >= 0),
    id_stade_bloquant    INTEGER,
    id_regle_bloquante   INTEGER       REFERENCES regle_stade (id_regle),
    recolte_moyenne      SMALLINT      CHECK (recolte_moyenne BETWEEN 1 AND 365),
    PRIMARY KEY (id_point, id_culture, id_horizon, id_modele, jour_semis),
    FOREIGN KEY (id_point, id_culture, id_horizon, id_modele)
        REFERENCES fact_indicateur (id_point, id_culture, id_horizon, id_modele) ON DELETE CASCADE,
    FOREIGN KEY (id_stade_bloquant, id_culture) REFERENCES dim_stade (id_stade, id_culture),
    -- un score n'existe que s'il y a au moins un cycle évaluable
    CHECK ((score IS NULL) = (n_ok + n_risque + n_critique + n_letal = 0))
);

CREATE TABLE fact_stade (
    id_point             VARCHAR(20)   NOT NULL,
    id_culture           SMALLINT      NOT NULL,
    id_horizon           SMALLINT      NOT NULL,
    id_modele            SMALLINT      NOT NULL,
    jour_semis           SMALLINT      NOT NULL,
    id_stade             INTEGER       NOT NULL,
    n_atteint            SMALLINT      NOT NULL CHECK (n_atteint >= 0),
    n_ok                 SMALLINT      NOT NULL DEFAULT 0 CHECK (n_ok >= 0),
    n_risque             SMALLINT      NOT NULL DEFAULT 0 CHECK (n_risque >= 0),
    n_critique           SMALLINT      NOT NULL DEFAULT 0 CHECK (n_critique >= 0),
    n_letal              SMALLINT      NOT NULL DEFAULT 0 CHECK (n_letal >= 0),
    debut_moyen          SMALLINT      CHECK (debut_moyen BETWEEN 1 AND 365),
    fin_moyen            SMALLINT      CHECK (fin_moyen BETWEEN 1 AND 365),
    id_regle_principale  INTEGER       REFERENCES regle_stade (id_regle),
    agregat_median       NUMERIC(7,2),
    PRIMARY KEY (id_point, id_culture, id_horizon, id_modele, jour_semis, id_stade),
    FOREIGN KEY (id_point, id_culture, id_horizon, id_modele, jour_semis)
        REFERENCES fact_semis (id_point, id_culture, id_horizon, id_modele, jour_semis) ON DELETE CASCADE,
    FOREIGN KEY (id_stade, id_culture) REFERENCES dim_stade (id_stade, id_culture),
    -- chaque cycle qui atteint le stade y reçoit un niveau (ou n'est pas évaluable)
    CHECK (n_ok + n_risque + n_critique + n_letal <= n_atteint)
);

-- Complétude par règle, pour chaque ligne de fact_indicateur (noteConception §6)
CREATE TABLE completude (
    id_point             VARCHAR(20)   NOT NULL,
    id_culture           SMALLINT      NOT NULL,
    id_horizon           SMALLINT      NOT NULL,
    id_modele            SMALLINT      NOT NULL,
    id_regle             INTEGER       NOT NULL REFERENCES regle_stade (id_regle),
    taux                 NUMERIC(5,1)  NOT NULL CHECK (taux BETWEEN 0 AND 100),
    statut               VARCHAR(15)   NOT NULL CHECK (statut IN ('CALCULABLE', 'AVEC_RESERVE', 'INSUFFISANT')),
    PRIMARY KEY (id_point, id_culture, id_horizon, id_modele, id_regle),
    FOREIGN KEY (id_point, id_culture, id_horizon, id_modele)
        REFERENCES fact_indicateur (id_point, id_culture, id_horizon, id_modele) ON DELETE CASCADE
);

-- Résumé climatique d'une simulation sur une période (story 3.3, décision C14 du 04/12/2026), rempli par le
-- précalcul : moyennes annuelles sur les années civiles de la période. Indicateurs DRIAS : jours de gel
-- (t_min < 0, « TNFD »), jours chauds (t_max > 25, « SD »), cumul de pluie.
CREATE TABLE fact_resume_climat (
    id_point             VARCHAR(20)   NOT NULL REFERENCES dim_point_grille (id_point),
    id_horizon           SMALLINT      NOT NULL REFERENCES dim_horizon (id_horizon),
    id_modele            SMALLINT      NOT NULL REFERENCES dim_modele (id_modele),
    jours_gel            NUMERIC(5,1)  NOT NULL CHECK (jours_gel BETWEEN 0 AND 366),
    jours_chauds         NUMERIC(5,1)  NOT NULL CHECK (jours_chauds BETWEEN 0 AND 366),
    precip_cumul         NUMERIC(6,1)  NOT NULL CHECK (precip_cumul >= 0),
    completude           NUMERIC(5,1)  NOT NULL CHECK (completude BETWEEN 0 AND 100),
    PRIMARY KEY (id_point, id_horizon, id_modele)
);

-- =============================================================================
-- VUES DE RESTITUTION (contrat d'interface §7.2)
-- Synthèse entre modèles : verdict médian ; à égalité, le moins favorable
-- (percentile_disc(0.5) sur un rang croissant renvoie la valeur basse).
-- Seuls les modèles retenus comptent. Les NON_EVALUABLE ne votent pas.
-- Une synthèse ne mélange jamais deux sources ni deux scénarios (noteConception R8) :
-- ils font partie de la clé de regroupement.
-- =============================================================================
CREATE VIEW v_verdict_commune AS
WITH f AS (
    SELECT r.code_insee, fi.id_culture, fi.id_horizon, m.source_donnees, m.scenario,
           fi.id_modele, fi.verdict, fi.score_max,
           fi.debut_fenetre_semis, fi.fin_fenetre_semis,
           CASE fi.verdict WHEN 'NON_VIABLE' THEN 1 WHEN 'A_RISQUE' THEN 2 WHEN 'VIABLE' THEN 3 END AS rang
    FROM rattachement_commune r
    JOIN fact_indicateur fi ON fi.id_point = r.id_point
    -- le point de la commune pour la source du modèle (jamais un point d'une autre grille)
    JOIN dim_modele m       ON m.id_modele = fi.id_modele AND m.retenu AND m.source_donnees = r.source_donnees
),
s AS (
    SELECT code_insee, id_culture, id_horizon, source_donnees, scenario,
           count(*)                                                   AS n_modeles,
           count(rang)                                                AS n_evalues,
           percentile_disc(0.5) WITHIN GROUP (ORDER BY rang)          AS rang_median,
           -- votes par rang, pour l'accord : f n'est lue qu'une fois, PostgreSQL l'intègre alors à la requête
           -- et y pousse le filtre (une commune), au lieu de la calculer pour toute la France
           count(*) FILTER (WHERE rang = 1) AS n1, count(*) FILTER (WHERE rang = 2) AS n2,
           count(*) FILTER (WHERE rang = 3) AS n3,
           min(score_max) AS score_min, max(score_max) AS score_max,
           min(debut_fenetre_semis) AS fenetre_min_debut,
           max(fin_fenetre_semis)   AS fenetre_max_fin
    FROM f
    GROUP BY code_insee, id_culture, id_horizon, source_donnees, scenario
)
SELECT s.code_insee, s.id_culture, s.id_horizon, s.source_donnees, s.scenario,
       CASE s.rang_median WHEN 1 THEN 'NON_VIABLE' WHEN 2 THEN 'A_RISQUE' WHEN 3 THEN 'VIABLE'
                          ELSE 'NON_EVALUABLE' END                    AS verdict,
       s.n_modeles,
       CASE s.rang_median WHEN 1 THEN s.n1 WHEN 2 THEN s.n2 WHEN 3 THEN s.n3
                          ELSE 0 END                                  AS n_modeles_accord,
       s.score_min, s.score_max, s.fenetre_min_debut, s.fenetre_max_fin
FROM s;

-- Copie matérialisée de v_verdict_commune, lue par les pages (sql/10_requetes_pages.sql) : les faits ne changent
-- qu'au chargement, qui la rafraîchit (sql/20_charger_faits.sql). Sur la France (800 000 faits), la vue seule
-- demande plusieurs secondes par département.
CREATE MATERIALIZED VIEW mv_verdict_commune AS SELECT * FROM v_verdict_commune WITH NO DATA;
CREATE UNIQUE INDEX ux_mv_verdict ON mv_verdict_commune (code_insee, id_culture, id_horizon, source_donnees, scenario);
CREATE INDEX ix_mv_verdict_carte ON mv_verdict_commune (id_culture, id_horizon, source_donnees, scenario);

-- Bilan départemental : répartition des communes par verdict (pas de moyenne de scores)
CREATE VIEW v_verdict_departement AS
SELECT c.code_dept, v.id_culture, v.id_horizon, v.source_donnees, v.scenario, v.verdict,
       count(*)                                                                      AS n_communes,
       round(count(*)::numeric / sum(count(*)) OVER (PARTITION BY c.code_dept, v.id_culture, v.id_horizon,
                                                         v.source_donnees, v.scenario), 3)
                                                                                     AS part_communes
FROM v_verdict_commune v
JOIN dim_commune c ON c.code_insee = v.code_insee
GROUP BY c.code_dept, v.id_culture, v.id_horizon, v.source_donnees, v.scenario, v.verdict;

-- =============================================================================
-- Droits (à adapter sur AlwaysData si un second utilisateur est créé) :
-- l'application web n'a besoin que de lire.
--   CREATE ROLE flora_web LOGIN PASSWORD '...';   -- mot de passe dans .env, jamais ici
--   GRANT USAGE ON SCHEMA flora TO flora_web;
--   GRANT SELECT ON ALL TABLES IN SCHEMA flora TO flora_web;   -- inclut les vues
-- =============================================================================
