-- =============================================================================
-- FLORA2050 · 05_comptes.sql : comptes et favoris (décision D19 du 04/12/2026, docs/conception/rgpd.md §9)
-- Seules ces tables sont écrites par l'application ; les faits restent en lecture seule.
-- =============================================================================
SET search_path TO flora;

CREATE TABLE utilisateur (
    id_utilisateur     SERIAL        PRIMARY KEY,
    email              VARCHAR(254)  NOT NULL UNIQUE CHECK (email = lower(email) AND email LIKE '%_@_%'),
    mdp_hash           TEXT          NOT NULL CHECK (mdp_hash LIKE '$argon2id$%'),   -- jamais le mot de passe
    date_creation      TIMESTAMP     NOT NULL DEFAULT now(),
    derniere_connexion TIMESTAMP
);

-- Résultat consulté, sans donnée personnelle : partagé entre utilisateurs, gardé quand un compte disparaît (§6).
CREATE TABLE vue_partagee (
    id_vue           SERIAL        PRIMARY KEY,
    code_insee       VARCHAR(5)    NOT NULL REFERENCES dim_commune (code_insee),
    id_culture       SMALLINT      NOT NULL REFERENCES dim_culture (id_culture),
    id_horizon       SMALLINT      NOT NULL REFERENCES dim_horizon (id_horizon),
    source_donnees   VARCHAR(20)   NOT NULL,
    scenario         VARCHAR(10)   NOT NULL,
    resultat         JSONB         NOT NULL,                 -- synthèse au moment de l'ajout (verdict, fourchette)
    date_calcul      TIMESTAMP     NOT NULL DEFAULT now(),
    UNIQUE (code_insee, id_culture, id_horizon, source_donnees, scenario)
);

CREATE TABLE favori (
    id_utilisateur   INTEGER       NOT NULL REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    id_vue           INTEGER       NOT NULL REFERENCES vue_partagee (id_vue),   -- pas de cascade : la vue reste
    nom              VARCHAR(80),
    date_ajout       TIMESTAMP     NOT NULL DEFAULT now(),
    PRIMARY KEY (id_utilisateur, id_vue)
);

CREATE TABLE reinitialisation (
    jeton_hash       CHAR(64)      PRIMARY KEY,              -- SHA-256 du jeton, jamais le jeton
    id_utilisateur   INTEGER       NOT NULL REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    expire_le        TIMESTAMP     NOT NULL
);

-- Échecs de connexion par e-mail (empreinte SHA-256 de l'adresse en minuscules : ni l'adresse ni l'IP ne sont
-- stockées). Au 6e essai raté consécutif, la connexion est refusée avant toute vérification du mot de passe,
-- pendant un délai qui double à chaque nouvel échec (rgpd.md §5, test 3).
CREATE TABLE echec_connexion (
    cle_hash         CHAR(64)      PRIMARY KEY,
    n_echecs         SMALLINT      NOT NULL DEFAULT 0,
    dernier_echec    TIMESTAMP     NOT NULL DEFAULT now()
);
