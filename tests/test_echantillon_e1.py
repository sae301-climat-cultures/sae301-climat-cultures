"""L'échantillon E1 suit le contrat d'interface v2.2, et DATA peut y calculer des jours de gel sans question.

Le test du retour du 13/11 (§2 ①) : « votre pôle DATA doit pouvoir écrire son calcul de jours de gel contre
votre fichier d'échantillon, sans poser une seule question au pôle DEV ». Les colonnes attendues sont lues
dans le contrat lui-même (§3) : si le contrat ou l'échantillon change seul, ce test échoue.
Échantillon : docs/contrat/echantillon_E1/, produit par scripts/export_echantillon.py.
"""
import csv
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
CONTRAT = RACINE / "docs" / "conception" / "contratInterface.md"
FICHIERS = sorted((RACINE / "docs" / "contrat" / "echantillon_E1").glob("serie_*.csv"))
NOM = re.compile(r"^serie_(P_-?\d+\.\d{2}_-?\d+\.\d{2})_([A-Za-z0-9_]+)_([A-Z0-9]+)\.csv$")
NOMBRE = re.compile(r"^-?\d+(\.\d+)?$")


def colonnes_du_contrat():
    """Champs du tableau du §3 (E1) de contratInterface.md, dans l'ordre."""
    texte = CONTRAT.read_text(encoding="utf-8")
    section = texte.split("## 3. E1")[1].split("\n## ")[0]
    return re.findall(r"^\| `([a-z_]+)` \|", section, flags=re.M)


def lire(chemin):
    brut = chemin.read_bytes()
    assert not brut.startswith(b"\xef\xbb\xbf"), "UTF-8 sans BOM (§2)"
    return list(csv.reader(brut.decode("utf-8").splitlines(), delimiter=";"))


def test_echantillon_present():
    assert FICHIERS, "docs/contrat/echantillon_E1 est vide : lancer scripts/export_echantillon.py"


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.name)
def test_format_e1(chemin):
    attendues = colonnes_du_contrat()
    assert attendues == ["id_point", "source", "modele", "scenario", "date", "t_min", "t_max", "t_moy", "precip"]
    lignes = lire(chemin)
    assert lignes[0] == attendues, "en-tête du §3, séparateur ;"

    point, modele, scenario = NOM.match(chemin.name).groups()
    precedente = None
    for l in lignes[1:]:
        d = dict(zip(attendues, l))
        assert len(l) == len(attendues)
        assert (d["id_point"], d["modele"], d["scenario"]) == (point, modele, scenario), "un fichier par point × modèle × scénario"
        assert d["source"] == "OPEN_METEO"
        jour = date.fromisoformat(d["date"])
        assert precedente is None or jour == precedente + timedelta(days=1), "une ligne par jour, triée, continue"
        precedente = jour
        for c in ("t_min", "t_max", "t_moy", "precip"):
            assert d[c] == "" or NOMBRE.match(d[c]), f"{c}={d[c]!r} : nombre à point décimal ou champ vide (§2)"


def jours_de_gel(chemin, seuil=0.0):
    """Ce qu'écrit DATA, avec le contrat seul : jours où t_min <= seuil (gel inclusif, §6 du contrat)."""
    with chemin.open(encoding="utf-8", newline="") as f:
        return sum(1 for l in csv.DictReader(f, delimiter=";") if l["t_min"] != "" and float(l["t_min"]) <= seuil)


def test_calcul_des_jours_de_gel_par_data():
    gel = {NOM.match(p.name).group(2): (jours_de_gel(p), jours_de_gel(p, -2.0)) for p in FICHIERS}
    # Valeurs de Melun 2049 (point P_48.50_2.70), comptées dans le fichier le 11/12/2026 (gel : t_min <= 0 ; gel fort : t_min <= -2)
    assert gel == {"CMCC_CM2_VHR4": (8, 0), "FGOALS_f3_H": (34, 17), "MPI_ESM1_2_XR": (38, 21), "MRI_AGCM3_2_S": (21, 6)}
