"""Comptes et favoris : les cas R-1 à R-11 de docs/conception/plan-de-tests.md §9, sur une base PostgreSQL de TEST.

    DATABASE_URL_TEST=postgresql+psycopg://…/base_test pytest tests/test_comptes.py
Le schéma « flora » y est supprimé puis recréé. Sans DATABASE_URL_TEST, ces tests sont ignorés.
"""
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path

import pytest

URL = os.environ.get("DATABASE_URL_TEST")
pytestmark = pytest.mark.skipif(not URL, reason="DATABASE_URL_TEST non défini")
RACINE = Path(__file__).resolve().parents[1]
MDP = "Tournesol-2050!"                  # 15 caractères, 4 classes
DETAIL = {"verdict": "VIABLE", "n_modeles_accord": 6, "n_modeles": 7, "score_min": 80, "score_max": 97,
          "fenetre_min_debut": 274, "fenetre_max_fin": 302, "stade_bloquant": None, "famille_bloquante": None}


@pytest.fixture(scope="module")
def base():
    from sqlalchemy import create_engine
    moteur = create_engine(URL)
    with moteur.begin() as c:
        cur = c.connection.dbapi_connection.cursor()
        cur.execute("DROP SCHEMA IF EXISTS flora CASCADE")
        for f in ("01_schema.sql", "02_donnees_reference.sql", "05_comptes.sql"):
            cur.execute((RACINE / "sql" / f).read_text(encoding="utf-8"))
        cur.execute("""SET search_path TO flora;
            INSERT INTO dim_commune VALUES ('77288','Melun','77',48.54,2.66);
            INSERT INTO dim_culture (nom,type_cycle,saison,type_varietal,t_base,semis_min,semis_max,duree_max_cycle,est_test)
            VALUES ('Culture fictive','ANNUELLE','HIVER','fictif',0,274,320,330,true);""")
    yield moteur
    moteur.dispose()


@pytest.fixture
def app(base, monkeypatch):
    from app import comptes, create_app
    from app.config import Config
    liens = []

    def garder_lien(email, lien):
        """Remplace l'envoi d'e-mail : le lien est gardé pour que le test le suive."""
        liens.append(lien)

    def detail_fixe(nom, **params):
        """Remplace la lecture du résultat d'une commune par un résultat connu."""
        return dict(DETAIL)

    class C(Config):
        DATABASE_URL = URL
        TESTING = True
        ENVOI_LIEN = staticmethod(garder_lien)
        MAQUETTE_EN_LIGNE = False             # les comptes sont testés sans la maquette par-dessus
    monkeypatch.setattr(comptes, "un", detail_fixe)
    a = create_app(C)
    a.liens = liens
    with base.begin() as c:
        c.exec_driver_sql("DELETE FROM flora.utilisateur; DELETE FROM flora.echec_connexion; "
                          "DELETE FROM flora.favori; DELETE FROM flora.vue_partagee")
    return a


def jeton(client, url):
    return re.search(r'name="csrf_token" value="([^"]+)"', client.get(url).text).group(1)


def poster(client, url, page, **donnees):
    return client.post(url, data={"csrf_token": jeton(client, page), **donnees})


def inscrire(client, email="a@exemple.fr", mdp=MDP):
    return poster(client, "/compte/inscription", "/compte/inscription", email=email, mdp=mdp, mdp2=mdp)


def ligne(base, sql, **p):
    from sqlalchemy import text
    with base.connect() as c:
        return c.execute(text(sql), p).mappings().first()


def test_1_inscription_hache_en_argon2id(app, base, caplog):
    with app.test_client() as cl:
        assert inscrire(cl).status_code == 302
    u = ligne(base, "SELECT * FROM flora.utilisateur")
    assert u["mdp_hash"].startswith("$argon2id$") and MDP not in u["mdp_hash"] and MDP not in caplog.text


def test_mot_de_passe_trop_faible_refuse(app, base):
    with app.test_client() as cl:
        inscrire(cl, mdp="tournesol2050")             # 13 caractères, sans majuscule ni caractère spécial
    assert ligne(base, "SELECT count(*) AS n FROM flora.utilisateur")["n"] == 0


def test_2_email_inconnu_meme_reponse(app):
    with app.test_client() as cl:
        inscrire(cl)
        cl.post("/compte/deconnexion", data={"csrf_token": jeton(cl, "/compte/")})
        a = poster(cl, "/compte/connexion", "/compte/connexion", email="a@exemple.fr", mdp="Mauvais-mdp-2050!")
        b = poster(cl, "/compte/connexion", "/compte/connexion", email="inconnu@exemple.fr", mdp="Mauvais-mdp-2050!")
    assert a.status_code == b.status_code == 401 and "E-mail ou mot de passe incorrect" in a.text and \
        "E-mail ou mot de passe incorrect" in b.text


def test_3_sixieme_essai_refuse_avant_verification(app, monkeypatch):
    from app import comptes
    with app.test_client() as cl:
        inscrire(cl)
        cl.post("/compte/deconnexion", data={"csrf_token": jeton(cl, "/compte/")})
        for _ in range(5):
            poster(cl, "/compte/connexion", "/compte/connexion", email="a@exemple.fr", mdp="Faux-mot-de-passe-1")
        appels = []
        class Espion:
            def verify(self, *a):
                appels.append(a)
                return True
        monkeypatch.setattr(comptes, "HACHEUR", Espion())
        r = poster(cl, "/compte/connexion", "/compte/connexion", email="a@exemple.fr", mdp=MDP)
    assert r.status_code == 429 and not appels


def test_4_export_sans_empreinte_ni_jeton(app):
    with app.test_client() as cl:
        inscrire(cl)
        poster(cl, "/compte/favori", "/compte/", commune="77288", culture=1, horizon=6)
        poster(cl, "/compte/mot-de-passe-oublie", "/compte/mot-de-passe-oublie", email="a@exemple.fr")
        d = json.loads(cl.get("/compte/export").data)
    texte = json.dumps(d)
    assert d["email"] == "a@exemple.fr" and len(d["favoris"]) == 1 and d["date_creation"]
    assert d["favoris"][0]["code_insee"] == "77288" and d["favoris"][0]["commune"]
    assert "argon2" not in texte and "jeton" not in texte and "mdp" not in texte


def test_5_suppression_garde_la_vue_partagee(app, base):
    with app.test_client() as cl:
        inscrire(cl)
        poster(cl, "/compte/favori", "/compte/", commune="77288", culture=1, horizon=6)
        poster(cl, "/compte/mot-de-passe-oublie", "/compte/mot-de-passe-oublie", email="a@exemple.fr")
        inscrire(cl, "b@exemple.fr")      # nouvelle session : b
        cl.post("/compte/deconnexion", data={"csrf_token": jeton(cl, "/compte/")})
        poster(cl, "/compte/connexion", "/compte/connexion", email="a@exemple.fr", mdp=MDP)
        poster(cl, "/compte/supprimer", "/compte/", mdp=MDP)
    n = ligne(base, """SELECT (SELECT count(*) FROM flora.utilisateur WHERE email='a@exemple.fr') AS u,
                              (SELECT count(*) FROM flora.favori) AS f, (SELECT count(*) FROM flora.reinitialisation) AS r,
                              (SELECT count(*) FROM flora.vue_partagee) AS v""")
    assert (n["u"], n["f"], n["r"], n["v"]) == (0, 0, 0, 1)


def test_6_jeton_a_usage_unique(app):
    with app.test_client() as cl:
        inscrire(cl)
        poster(cl, "/compte/mot-de-passe-oublie", "/compte/mot-de-passe-oublie", email="a@exemple.fr")
        lien = app.liens[-1].replace("http://localhost", "")
        nouveau = "Nouveau-mdp-2050!"
        assert poster(cl, lien, lien, mdp=nouveau, mdp2=nouveau).headers["Location"].endswith("/compte/connexion")
        r = cl.get(lien)
    assert r.status_code == 302 and r.headers["Location"].endswith("/compte/mot-de-passe-oublie")


def test_7_jeton_expire(app, base):
    with app.test_client() as cl:
        inscrire(cl)
        poster(cl, "/compte/mot-de-passe-oublie", "/compte/mot-de-passe-oublie", email="a@exemple.fr")
        with base.begin() as c:
            c.exec_driver_sql("UPDATE flora.reinitialisation SET expire_le = now() - interval '1 minute'")
        r = cl.get(app.liens[-1].replace("http://localhost", ""))
    assert r.status_code == 302 and r.headers["Location"].endswith("/compte/mot-de-passe-oublie")


def test_8_formulaire_sans_csrf_refuse(app):
    with app.test_client() as cl:
        r = cl.post("/compte/inscription", data={"email": "a@exemple.fr", "mdp": MDP, "mdp2": MDP})
    assert r.status_code == 400


def test_9_aucun_cookie_sans_connexion(app):
    with app.test_client() as cl:
        r = cl.get("/sources")
        assert "Set-Cookie" not in r.headers


def test_10_inscription_reutilise_pas_une_adresse(app, base):
    with app.test_client() as cl:
        inscrire(cl)
    with app.test_client() as cl:
        inscrire(cl)
    assert ligne(base, "SELECT count(*) AS n FROM flora.utilisateur")["n"] == 1


def test_comptes_inactifs(app, base):
    from app import comptes
    with app.test_client() as cl:
        inscrire(cl)
    with base.begin() as c:
        c.exec_driver_sql("UPDATE flora.utilisateur SET date_creation = now() - interval '3 years'")
    with app.app_context():
        assert comptes.supprimer_inactifs(2) == 1
