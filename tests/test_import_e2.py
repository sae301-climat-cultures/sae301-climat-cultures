"""Import E2 → base (scripts/importer_e2.py, plan d'action 3.3).

Les contrôles des fichiers tournent toujours ; le chargement demande une base de TEST :
    DATABASE_URL_TEST=postgresql://utilisateur:mdp@hote:5432/base_test pytest tests/test_import_e2.py
"""
import importlib.util
import os
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("importer_e2", RACINE / "scripts" / "importer_e2.py")
ie = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ie)

ENTETE_P = "id_point;source;lat_api;lon_api;altitude_m\n"
ENTETE_C = "code_insee;nom;code_dept;lat_centre;lon_centre;source;id_point;distance_km\n"


def ecrire(dossier: Path, source: str, points: str, communes: str) -> None:
    (dossier / source).mkdir(parents=True, exist_ok=True)
    (dossier / source / "point_grille.csv").write_text(ENTETE_P + points, encoding="utf-8")
    (dossier / source / "commune_point.csv").write_text(ENTETE_C + communes, encoding="utf-8")


@pytest.fixture
def reference(tmp_path):
    ecrire(tmp_path, "OPEN_METEO", "P_48.54_2.66;OPEN_METEO;48.54;2.66;60.0\n",
           "77288;Melun;77;48.5394;2.6608;OPEN_METEO;P_48.54_2.66;0.12\n"
           "77407;Saint-Fargeau-Ponthierry;77;48.5333;2.5447;OPEN_METEO;P_48.54_2.66;8.5\n")
    ecrire(tmp_path, "NEX_GDDP", "P_48.625_2.625;NEX_GDDP;48.625;2.625;\n",
           "77288;Melun;77;48.5394;2.6608;NEX_GDDP;P_48.625_2.625;10.0\n"
           "77407;Saint-Fargeau-Ponthierry;77;48.5333;2.5447;NEX_GDDP;P_48.625_2.625;11.2\n")
    return tmp_path


def test_lecture_conforme(reference):
    points, communes, ratt = ie.lire_source(reference, "NEX_GDDP")
    assert points == [("P_48.625_2.625", 48.625, 2.625, None, "NEX_GDDP")]      # altitude inconnue → NULL
    assert len(communes) == 2 and ratt[0] == ("77288", "NEX_GDDP", "P_48.625_2.625", 10.0)


def test_point_absent_refuse(reference):
    ecrire(reference, "DRIAS", "P_48.320_2.606;DRIAS;48.32;2.606;\n",
           "77001;Achères-la-Forêt;77;48.3476;2.5653;DRIAS;P_48.999_2.999;4.33\n")
    with pytest.raises(ie.ErreurE2, match="absent de point_grille"):
        ie.lire_source(reference, "DRIAS")


def test_source_melangee_refusee(reference):
    ecrire(reference, "DRIAS", "P_48.320_2.606;NEX_GDDP;48.32;2.606;\n", "")
    with pytest.raises(ie.ErreurE2, match="déclaré pour la source NEX_GDDP"):
        ie.lire_source(reference, "DRIAS")


def test_insee_corse_et_invalide(reference):
    ecrire(reference, "DRIAS", "P_41.900_8.700;DRIAS;41.9;8.7;\n",
           "2A004;Ajaccio;2A;41.92;8.73;DRIAS;P_41.900_8.700;3.0\n")
    assert len(ie.lire_source(reference, "DRIAS")[1]) == 1
    ecrire(reference, "DRIAS", "P_41.900_8.700;DRIAS;41.9;8.7;\n", "7728;Melun;77;48.5;2.6;DRIAS;P_41.900_8.700;1\n")
    with pytest.raises(ie.ErreurE2, match="INSEE"):
        ie.lire_source(reference, "DRIAS")


def test_verifier_sans_base(reference, capsys):
    assert ie.main(["--reference", str(reference), "--verifier"]) == 0
    assert "NEX_GDDP : 1 points, 2 communes, conformes" in capsys.readouterr().out


URL = os.environ.get("DATABASE_URL_TEST", "").replace("postgresql+psycopg://", "postgresql://")


@pytest.fixture
def base():
    if not URL:
        pytest.skip("DATABASE_URL_TEST non défini")
    psycopg = pytest.importorskip("psycopg")
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS flora CASCADE")
        for f in ("01_schema.sql", "02_donnees_reference.sql", "03_modeles_nex_drias.sql"):
            conn.execute((RACINE / "sql" / f).read_text(encoding="utf-8"))
        yield conn


def compter(conn, table: str, where: str = "") -> int:
    return conn.execute(f"SELECT count(*) FROM flora.{table} {where}").fetchone()[0]


def test_chargement_rejouable(base, reference):
    for _ in range(2):                                            # deux fois : aucun doublon
        assert ie.charger(base, reference, ["OPEN_METEO", "NEX_GDDP"]) == {"OPEN_METEO": (1, 2), "NEX_GDDP": (1, 2)}
    assert compter(base, "dim_point_grille") == 2 and compter(base, "dim_commune") == 2
    assert compter(base, "rattachement_commune") == 4
    assert compter(base, "rattachement_commune", "WHERE source_donnees = 'NEX_GDDP' AND id_point = 'P_48.625_2.625'") == 2


def test_collision_id_point_entre_sources_refusee(base, reference):
    ie.charger(base, reference, ["NEX_GDDP"])
    ecrire(reference, "DRIAS", "P_48.625_2.625;DRIAS;48.625;2.625;\n",
           "77288;Melun;77;48.5394;2.6608;DRIAS;P_48.625_2.625;10.0\n")
    with pytest.raises(ie.ErreurE2, match="déjà utilisé par une autre source"):
        ie.charger(base, reference, ["DRIAS"])
    assert compter(base, "rattachement_commune", "WHERE source_donnees = 'DRIAS'") == 0     # transaction annulée


def test_modeles_nex_drias(base):
    assert compter(base, "dim_modele", "WHERE source_donnees = 'NEX_GDDP'") == 10
    assert compter(base, "dim_modele", "WHERE source_donnees = 'DRIAS'") == 2
    base.execute((RACINE / "sql" / "03_modeles_nex_drias.sql").read_text(encoding="utf-8"))     # rejouable
    assert compter(base, "dim_modele") == 7 + 12
