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
    ("decision-perimetre-mvp.md", "Périmètre : le MVP sur AlwaysData, puis le cloud"),
    ("architecture.md", "Architecture applicative"),
    ("noteConception.md", "Moteur phénologique, lecture multi-échelle et scoring"),
    ("contratInterface.md", "Contrat d'interface DEV ↔ DATA"),
    ("maquettes-ihm.md", "Maquettes IHM et spécification des écrans"),
    ("rgpd.md", "Données personnelles (RGPD)"),
    ("plan-de-tests.md", "Plan de tests"),
    ("sources-licences.md", "Sources et licences"),
    ("clientApi.md", "Annexe A · Client de l'API Open-Meteo"),
    ("avancement-j2.md", "Annexe B · État d'avancement"),
    ("points-ouverts.md", "Annexe C · Décisions et points ouverts"),
]
SORTIE = DOSSIER / "docConception_sae301_FA2.md"


def ancre(titre: str) -> str:
    return "partie-" + str([f for f, _ in PARTIES].index(titre) + 1)


def partie(i: int, fichier: str, titre: str) -> str:
    texte = (DOSSIER / fichier).read_text(encoding="utf-8")
    lignes, dans_code = [], False
    for l in texte.splitlines():
        if l.startswith("```"):
            dans_code = not dans_code
        if not dans_code and re.match(r"^# ", l):
            continue                                   # le titre du document est remplacé par celui de la partie
        if not dans_code and re.match(r"^#{2,5} ", l):
            l = "#" + l
        lignes.append(l)
    corps = "\n".join(lignes).strip("\n")
    noms = {f for f, _ in PARTIES}
    corps = re.sub(r"\]\(([\w.-]+\.md)(#[^)]*)?\)",
                   lambda m: f"](#{ancre(m.group(1))})" if m.group(1) in noms else m.group(0), corps)
    return f'<a id="partie-{i}"></a>\n\n# {i}. {titre}\n\n*Source : `docs/conception/{fichier}`*\n\n{corps}\n'


def main() -> None:
    try:
        version = subprocess.run(["git", "-C", str(DOSSIER), "log", "-1", "--format=%h"], capture_output=True,
                                 text=True).stdout.strip()
    except OSError:
        version = "?"
    tete = [f"# Document de conception · FLORA2050 · SAÉ 3.01 · Groupe FA2 · Jalon J2",
            "",
            f"> Assemblé le {date.today():%d/%m/%Y} depuis le commit `{version}` par `scripts/assembler_conception.py`.",
            "> Ne pas modifier ce fichier : corriger les documents de `docs/conception/`, puis relancer le script.",
            "",
            "## Sommaire",
            ""]
    tete += [f"{i}. [{t}](#partie-{i})" for i, (_, t) in enumerate(PARTIES, 1)]
    corps = [partie(i, f, t) for i, (f, t) in enumerate(PARTIES, 1)]
    SORTIE.write_text("\n".join(tete) + "\n\n---\n\n" + "\n---\n\n".join(corps), encoding="utf-8", newline="\n")
    print(f"{SORTIE} : {sum(1 for _ in SORTIE.open(encoding='utf-8'))} lignes")


if __name__ == "__main__":
    main()
