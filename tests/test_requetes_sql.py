"""Exécute les requêtes des pages (sql/10_requetes_pages.sql) avec SQLAlchemy, comme l'application.

Base de TEST uniquement : le schéma « flora » y est supprimé puis recréé.
    DATABASE_URL_TEST=postgresql+psycopg://utilisateur:mdp@hote:5432/base_test pytest tests/test_requetes_sql.py
Sans DATABASE_URL_TEST, ces tests sont ignorés.
"""
import os
import re
from pathlib import Path

import pytest

URL = os.environ.get("DATABASE_URL_TEST")
pytestmark = pytest.mark.skipif(not URL, reason="DATABASE_URL_TEST non défini")
RACINE = Path(__file__).resolve().parents[1]
PARAMS = {"dept": "77", "commune": "77288", "culture": 1, "horizon": 6, "source": "OPEN_METEO",
          "scenario": "HIGHRESMIP", "jour_semis": 288, "debut_nom": "mel"}


def requetes() -> dict[str, str]:
    texte = (RACINE / "sql" / "10_requetes_pages.sql").read_text(encoding="utf-8")
    blocs = re.split(r"^-- name: (\w+)\s*$", texte, flags=re.M)
    par_nom = {}
    for i in range(1, len(blocs), 2):
        par_nom[blocs[i]] = blocs[i + 1].strip().rstrip(";")
    return par_nom


JEU = """
SET search_path TO flora;
UPDATE dim_modele SET retenu = (id_modele <= 3);
INSERT INTO dim_point_grille VALUES ('P_48.54_2.66', 48.54, 2.66, 60), ('P_48.60_2.80', 48.60, 2.80, 70);
INSERT INTO dim_commune VALUES ('77288','Melun','77',48.54,2.66),
                               ('77407','Saint-Fargeau-Ponthierry','77',48.53,2.55),
                               ('77100','Commune_test','77',48.61,2.79);
INSERT INTO rattachement_commune VALUES ('77288','OPEN_METEO','P_48.54_2.66',0.4),
                                        ('77407','OPEN_METEO','P_48.54_2.66',3.1),
                                        ('77100','OPEN_METEO','P_48.60_2.80',0.9);
INSERT INTO dim_culture (nom,type_cycle,saison,type_varietal,t_base,semis_min,semis_max,duree_max_cycle,est_test)
VALUES ('Culture fictive','ANNUELLE','HIVER','fictif',0,274,320,330,true);
INSERT INTO dim_stade (id_culture,ordre,nom_stade,dj_passage,est_test) VALUES (1,1,'Levée',150,true),(1,2,'Remplissage',900,true);
INSERT INTO regle_stade (id_stade,famille,code,variable,comparateur,seuil_jour,agregat,seuil_stade,sens,eliminatoire,est_test)
VALUES (2,'CHALEUR','ECHAUDAGE','t_max','>',25,'nb_jours',4,'max_tolere',true,true);
"""


def fait(point, modele, horizon, verdict, score):
    return (f"INSERT INTO fact_indicateur (id_point,id_culture,id_horizon,id_modele,debut_fenetre_semis,"
            f"fin_fenetre_semis,date_semis_max,score_max,proba_reussite_max,nb_annees_periode,n_cycles_evaluables,"
            f"id_stade_bloquant,id_regle_bloquante,verdict,completude) VALUES ('{point}',1,{horizon},{modele},"
            f"281,302,288,{score},0.80,30,30,2,1,'{verdict}',100);")


def brut(c, sql: str) -> None:
    """Exécute un script SQL tel quel (sans interprétation des % par le pilote)."""
    with c.connection.dbapi_connection.cursor() as cur:
        cur.execute(sql)


@pytest.fixture(scope="module")
def connexion():
    sqlalchemy = pytest.importorskip("sqlalchemy")
    moteur = sqlalchemy.create_engine(URL)
    with moteur.begin() as c:
        for f in ("01_schema.sql", "02_donnees_reference.sql"):
            brut(c, (RACINE / "sql" / f).read_text(encoding="utf-8"))
        brut(c, JEU)
        for m, v, s in [(1, "VIABLE", 85), (2, "VIABLE", 90), (3, "A_RISQUE", 60), (4, "NON_VIABLE", 10)]:
            brut(c, fait("P_48.54_2.66", m, 6, v, s))      # modèle 4 non retenu
        for m in (1, 2, 3):
            brut(c, fait("P_48.54_2.66", m, 5, "VIABLE", 95))   # référence 1991-2020
            brut(c, fait("P_48.60_2.80", m, 6, "NON_VIABLE", 30))
            for j, sc in [(281, 70), (288, 80 + m), (295, 75)]:
                brut(c, 
                    "INSERT INTO fact_semis (id_point,id_culture,id_horizon,id_modele,jour_semis,score,proba_reussite,n_ok,n_risque)"
                    f" VALUES ('P_48.54_2.66',1,6,{m},{j},{sc},0.9,20,10);")
            brut(c, 
                "INSERT INTO fact_stade (id_point,id_culture,id_horizon,id_modele,jour_semis,id_stade,n_atteint,n_ok,n_risque,"
                f"debut_moyen,fin_moyen,id_regle_principale,agregat_median) VALUES ('P_48.54_2.66',1,6,{m},288,2,30,20,10,140,180,1,{3 + m});")
        brut(c, "REFRESH MATERIALIZED VIEW flora.mv_verdict_commune;")   # verdicts lus par les pages
    with moteur.connect() as c:
        yield c
    moteur.dispose()


def lancer(connexion, nom, **autres):
    """Lance la requête `nom` avec les paramètres du jeu de test ; `autres` en remplace certains."""
    from sqlalchemy import text
    params = dict(PARAMS)
    params.update(autres)
    # Point de sauvegarde : une requête en erreur n'empêche pas les suivantes.
    with connexion.begin_nested():
        return connexion.execute(text(requetes()[nom]), params).mappings().all()


def colonne(lignes, nom):
    """Valeurs d'une colonne, dans l'ordre des lignes."""
    valeurs = []
    for ligne in lignes:
        valeurs.append(ligne[nom])
    return valeurs


def test_toutes_les_requetes_s_executent(connexion):
    for nom in requetes():
        lancer(connexion, nom)


def test_carte(connexion):
    lignes = {}
    for ligne in lancer(connexion, "carte_communes"):
        lignes[ligne["code_insee"]] = ligne
    assert lignes["77288"]["verdict"] == "VIABLE" and lignes["77288"]["n_modeles"] == 3   # modèle 4 ignoré
    assert lignes["77100"]["verdict"] == "NON_VIABLE"


def test_detail_commune(connexion):
    (d,) = lancer(connexion, "detail_commune")
    assert d["verdict"] == "VIABLE" and d["n_modeles_accord"] == 2
    assert d["stade_bloquant"] == "Remplissage" and d["regle_bloquante"] == "ECHAUDAGE"
    assert d["saisons_simulees"] == 90                                   # 30 campagnes × 3 modèles


def test_evolution_reference(connexion):
    lignes = lancer(connexion, "evolution_reference")
    assert colonne(lignes, "periode") == ["1991-2020", "2021-2050"]


def test_courbe_semis(connexion):
    lignes = lancer(connexion, "courbe_semis")
    assert colonne(lignes, "jour_semis") == [281, 288, 295]
    assert lignes[1]["score_min"] == 81 and lignes[1]["score_max"] == 83 and lignes[1]["n_modeles"] == 3


def test_deroule_stades(connexion):
    (st,) = lancer(connexion, "deroule_stades")
    assert st["nom_stade"] == "Remplissage" and st["n_atteint"] == 90 and st["regle_principale"] == "ECHAUDAGE"


def test_repartition_departement(connexion):
    parts = {}
    for ligne in lancer(connexion, "repartition_departement"):
        parts[ligne["verdict"]] = float(ligne["part_communes"])
    assert parts == {"VIABLE": 0.667, "NON_VIABLE": 0.333}


def test_fiche_culture_signale_les_lignes_de_test(connexion):
    lignes = lancer(connexion, "fiche_culture")
    assert len(lignes) == 2
    for ligne in lignes:
        assert ligne["est_test"]


def test_recherche_commune_neutralise_les_jokers(connexion):
    assert colonne(lancer(connexion, "liste_communes"), "nom") == ["Melun"]
    assert lancer(connexion, "liste_communes", debut_nom="%") == []       # % n'est pas un joker
    assert colonne(lancer(connexion, "liste_communes", debut_nom="commune_"), "nom") == ["Commune_test"]
    assert lancer(connexion, "liste_communes", debut_nom="commune_x") == []


def test_source_inconnue_ne_renvoie_rien(connexion):
    assert lancer(connexion, "carte_communes", source="DRIAS") == []
