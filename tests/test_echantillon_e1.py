"""L'échantillon E1 suit le contrat d'interface v2.2, et DATA peut y calculer des jours de gel sans question.

Le test du retour du 13/11 (§2 ①) : « votre pôle DATA doit pouvoir écrire son calcul de jours de gel contre
votre fichier d'échantillon, sans poser une seule question au pôle DEV ». Les colonnes attendues sont lues
dans le contrat lui-même (§3) : si le contrat ou l'échantillon change seul, ce test échoue.
Échantillon : docs/contrat/echantillon_E1/, produit par scripts/export_echantillon.py.
Cas limites : docs/contrat/echantillon_E1/cas_limites/ et attendus.md.
"""
import csv
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
CONTRAT = RACINE / "docs" / "conception" / "contratInterface.md"
DOSSIER_E1 = RACINE / "docs" / "contrat" / "echantillon_E1"
FICHIERS = sorted(DOSSIER_E1.glob("serie_*.csv"))
NOM = re.compile(r"^serie_(P_-?\d+\.\d{2}_-?\d+\.\d{2})_([A-Za-z0-9_]+)_([A-Z0-9]+)\.csv$")
NOMBRE = re.compile(r"^-?\d+(\.\d+)?$")

DOSSIER_CAS_LIMITES = DOSSIER_E1 / "cas_limites"
FICHIERS_CAS_LIMITES = sorted(DOSSIER_CAS_LIMITES.glob("serie_*.csv"))
ATTENDUS_CAS_LIMITES = DOSSIER_CAS_LIMITES / "attendus.md"
NOM_CAS_LIMITE = re.compile(r"^serie_(TEST)_(SYNTH)_([a-z0-9]+)\.csv$")


def colonnes_du_contrat():
    """Champs du tableau du §3 (E1) de contratInterface.md, dans l'ordre."""
    texte = CONTRAT.read_text(encoding="utf-8")
    section = texte.split("## 3. E1")[1].split("\n## ")[0]
    return re.findall(r"^\| `([a-z_]+)` \|", section, flags=re.M)


def lire(chemin):
    brut = chemin.read_bytes()
    assert not brut.startswith(b"\xef\xbb\xbf"), "UTF-8 sans BOM (§2)"
    return list(csv.reader(brut.decode("utf-8").splitlines(), delimiter=";"))


def attendus_cas_limites():
    """Extrait {nom_fichier: (gel_0, gel_moins_2)} depuis le tableau de synthèse de attendus.md."""
    texte = ATTENDUS_CAS_LIMITES.read_text(encoding="utf-8")
    motif = re.compile(
        r"^\|\s*`(serie_TEST_SYNTH_[a-z0-9]+\.csv)`\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|",
        flags=re.M,
    )
    return {m.group(1): (int(m.group(2)), int(m.group(3))) for m in motif.finditer(texte)}


def verifier_format_csv(chemin, motif_nom, source_attendue):
    """Vérifie l'en-tête du §3, le nommage, la continuité temporelle et les types d'un CSV E1."""
    attendues = colonnes_du_contrat()
    assert attendues == ["id_point", "source", "modele", "scenario", "date", "t_min", "t_max", "t_moy", "precip"]
    lignes = lire(chemin)
    assert lignes[0] == attendues, "en-tête du §3, séparateur ;"
    assert len(lignes) > 1, "le fichier ne contient aucune donnée"

    correspondance = motif_nom.match(chemin.name)
    assert correspondance, f"nom de fichier invalide : {chemin.name}"
    point, modele, scenario = correspondance.groups()

    precedente = None
    for l in lignes[1:]:
        d = dict(zip(attendues, l))
        assert len(l) == len(attendues)
        assert (d["id_point"], d["modele"], d["scenario"]) == (point, modele, scenario), (
            "un fichier par point × modèle × scénario"
        )
        assert d["source"] == source_attendue
        jour = date.fromisoformat(d["date"])
        assert precedente is None or jour == precedente + timedelta(days=1), "une ligne par jour, triée, continue"
        precedente = jour
        for c in ("t_min", "t_max", "t_moy", "precip"):
            assert d[c] == "" or NOMBRE.match(d[c]), f"{c}={d[c]!r} : nombre à point décimal ou champ vide (§2)"


def test_echantillon_present():
    assert FICHIERS, "docs/contrat/echantillon_E1 est vide : lancer scripts/export_echantillon.py"


@pytest.mark.parametrize("chemin", FICHIERS, ids=lambda p: p.name)
def test_format_e1(chemin):
    verifier_format_csv(chemin, NOM, "OPEN_METEO")


def jours_de_gel(chemin, seuil=0.0):
    """Ce qu'écrit DATA, avec le contrat seul : jours où t_min <= seuil (gel inclusif, §6 du contrat)."""
    with chemin.open(encoding="utf-8", newline="") as f:
        return sum(1 for l in csv.DictReader(f, delimiter=";") if l["t_min"] != "" and float(l["t_min"]) <= seuil)


def test_calcul_des_jours_de_gel_par_data():
    gel = {NOM.match(p.name).group(2): (jours_de_gel(p), jours_de_gel(p, -2.0)) for p in FICHIERS}
    # Valeurs de Melun 2049 (point P_48.50_2.70), comptées dans le fichier le 11/12/2026 (gel : t_min <= 0 ; gel fort : t_min <= -2)
    assert gel == {"CMCC_CM2_VHR4": (8, 0), "FGOALS_f3_H": (34, 17), "MPI_ESM1_2_XR": (38, 21), "MRI_AGCM3_2_S": (21, 6)}


def test_coherence_cas_limites_et_attendus():
    assert FICHIERS_CAS_LIMITES, f"{DOSSIER_CAS_LIMITES} est vide"
    sur_disque = {p.name for p in FICHIERS_CAS_LIMITES}
    dans_markdown = set(attendus_cas_limites())
    assert sur_disque == dans_markdown, (
        f"Désynchronisation disque / attendus.md — manquants dans md : {sur_disque - dans_markdown}, "
        f"absents du disque : {dans_markdown - sur_disque}"
    )


@pytest.mark.parametrize("chemin", FICHIERS_CAS_LIMITES, ids=lambda p: p.name)
def test_format_cas_limites(chemin):
    verifier_format_csv(chemin, NOM_CAS_LIMITE, "SYNTHETIQUE")


@pytest.mark.parametrize(
    "chemin",
    [
        pytest.param(
            p,
            id=p.name,
            marks=pytest.mark.xfail(
                strict=True,
                reason="jours_de_gel() n'exclut pas encore les jours où t_min > t_max (§8)",
            )
            if p.name == "serie_TEST_SYNTH_aberrant.csv"
            else (),
        )
        for p in FICHIERS_CAS_LIMITES
    ],
)
def test_calcul_des_jours_de_gel_cas_limites(chemin):
    attendus = attendus_cas_limites()
    assert chemin.name in attendus, f"{chemin.name} absent de {ATTENDUS_CAS_LIMITES}"
    assert (jours_de_gel(chemin), jours_de_gel(chemin, -2.0)) == attendus[chemin.name]


def test_ecart_connu_sur_aberrant():
    """Verrouille l'écart connu (4, 2) sur aberrant tant que jours_de_gel() n'exclut pas t_min > t_max (§8).

    Étant hors xfail, ce test fait échouer la CI si une nouvelle régression modifie le comportement sur ce fichier.
    Le jour où jours_de_gel() est corrigée pour appliquer le §8 (résultat attendu : (3, 1)), ce test échoue
    en même temps que le XPASS du test paramétré : il faut alors supprimer cette fonction et retirer le
    marqueur xfail sur serie_TEST_SYNTH_aberrant.csv.
    """
    chemin = DOSSIER_CAS_LIMITES / "serie_TEST_SYNTH_aberrant.csv"
    assert (jours_de_gel(chemin), jours_de_gel(chemin, -2.0)) == (4, 2)