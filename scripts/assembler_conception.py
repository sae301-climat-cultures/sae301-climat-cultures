"""Assemble le document de conception du J2 (T23) à partir des documents de docs/conception/.

    python scripts/assembler_conception.py
Sortie : docs/conception/docConception_sae301_FA2.md (fichier GÉNÉRÉ : on corrige les documents sources, puis on
relance ce script). Chaque document devient une partie ; ses titres descendent d'un niveau ; les liens vers un
autre document assemblé pointent vers sa partie.

PDF (Calibre, faute de pandoc) : copier le .md en .txt, puis
    ebook-convert doc.txt docConception_sae301_FA2.pdf --formatting-type markdown --paragraph-type off
        --pdf-page-numbers --paper-size a4 --pdf-default-font-size 11 --margin-left 50 --margin-right 50
Les tableaux sortent en vrais tableaux (vérifié le 04/12/2026 par extraction du texte) ; relire le rendu avant
de rendre le PDF.
"""
import re
import subprocess
from datetime import date
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[1] / "docs" / "conception"
PARTIES = [  # (fichier, titre de la partie)
    ("architecture.md", "Architecture applicative"),
    ("noteConception.md", "Moteur phénologique, lecture multi-échelle et scoring"),
    ("contratInterface.md", "Contrat d'interface DEV ↔ DATA"),
    ("maquettes-ihm.md", "Maquettes IHM et spécification des écrans"),
    ("rgpd.md", "Données personnelles (RGPD)"),
    ("plan-de-tests.md", "Plan de tests"),
    ("sources-licences.md", "Sources et licences"),
    ("clientApi.md", "Annexe A · Client de l'API Jimmy-Data"),
    ("avancement-j2.md", "Annexe B · État d'avancement"),
    ("points-ouverts.md", "Annexe C · Décisions et points ouverts"),
]
SORTIE = DOSSIER / "docConception_sae301_FA2.md"


def ancre(fichier: str) -> str:
    """Ancre de la partie qui reprend ce fichier : « partie-3 » pour le 3e fichier de PARTIES."""
    for numero, (nom, _titre) in enumerate(PARTIES, 1):
        if nom == fichier:
            return "partie-" + str(numero)
    raise ValueError("Fichier absent de PARTIES : " + fichier)


def _noms_fichiers() -> set:
    noms = set()
    for nom, _titre in PARTIES:
        noms.add(nom)
    return noms


def _corriger_lien(m) -> str:
    """Un lien vers un autre fichier assemblé devient un lien vers sa partie ; les autres liens ne changent pas."""
    if m.group(1) in _noms_fichiers():
        return "](#" + ancre(m.group(1)) + ")"
    return m.group(0)


def partie(i: int, fichier: str, titre: str) -> str:
    """Texte d'une partie : le titre du fichier est remplacé par « i. titre » et ses sous-titres descendent d'un niveau."""
    texte = (DOSSIER / fichier).read_text(encoding="utf-8")
    lignes = []
    dans_code = False
    for ligne in texte.splitlines():
        if ligne.startswith("```"):
            dans_code = not dans_code
        if not dans_code and re.match(r"^# ", ligne):
            continue
        if not dans_code and re.match(r"^#{2,5} ", ligne):
            ligne = "#" + ligne
        lignes.append(ligne)
    corps = "\n".join(lignes).strip("\n")
    corps = re.sub(r"\]\(([\w.-]+\.md)(#[^)]*)?\)", _corriger_lien, corps)
    return f'<a id="partie-{i}"></a>\n\n# {i}. {titre}\n\n*Source : `docs/conception/{fichier}`*\n\n{corps}\n'


def main() -> None:
    """Écrit docConception_sae301_FA2.md : un en-tête, le sommaire, puis chaque partie."""
    try:
        resultat = subprocess.run(["git", "-C", str(DOSSIER), "log", "-1", "--format=%h"], capture_output=True,
                                  text=True)
        version = resultat.stdout.strip()
    except OSError:
        version = "?"
    tete = ["# Document de conception · FLORA2050 · SAÉ 3.01 · Groupe FA2 · Jalon J2",
            "",
            f"> Assemblé le {date.today():%d/%m/%Y} depuis le commit `{version}` par `scripts/assembler_conception.py`.",
            "> Ne pas modifier ce fichier : corriger les documents de `docs/conception/`, puis relancer le script.",
            "",
            "## Sommaire",
            ""]
    parties = []
    for numero, (fichier, titre) in enumerate(PARTIES, 1):
        tete.append(f"{numero}. [{titre}](#partie-{numero})")
        parties.append(partie(numero, fichier, titre))
    SORTIE.write_text("\n".join(tete) + "\n\n---\n\n" + "\n---\n\n".join(parties), encoding="utf-8", newline="\n")

    nb_lignes = len(SORTIE.read_text(encoding="utf-8").splitlines())
    print(f"{SORTIE} : {nb_lignes} lignes")


if __name__ == "__main__":
    main()
