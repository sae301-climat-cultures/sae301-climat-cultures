"""Charge une archive de données (communes E2 + faits précalculés) dans la base DATABASE_URL.

    DATABASE_URL=… python scripts/charger_donnees.py --dossier <archive dézippée>

L'archive contient `reference/OPEN_METEO/{commune_point,point_grille}.csv` et `precalcul/<table>/<modele>.csv`
(sorties de `flora_data.precalcul`, éventuellement réduites à une zone). Utilisé par le workflow
« Charger les données » (.github/workflows/charger-donnees.yml) ; rejouable.

1. scripts/migrer.py (schéma 01 à 05, une seule fois) ;
2. scripts/importer_e2.py (communes et points de grille, une transaction) ;
3. sql/20_charger_faits.sql complété par un \\copy par fichier, exécuté par psql (faits remplacés par simulation).
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
TABLES = {"fact_indicateur": "stg_indicateur", "fact_semis": "stg_semis", "fact_stade": "stg_stade",
          "completude": "stg_completude", "fact_resume_climat": "stg_resume"}


def script_faits(faits: Path, source: str, scenario: str) -> str:
    """Même assemblage que flora_data.outils.charger_faits (dépôt data), sans dépendre de ce dépôt."""
    sql = (RACINE / "sql" / "20_charger_faits.sql").read_text(encoding="utf-8")
    copies = [f"\\copy {stg} FROM '{f.resolve().as_posix()}' WITH (FORMAT csv, HEADER true, DELIMITER ';')"
              for table, stg in TABLES.items() for f in sorted((faits / table).glob("*.csv"))]
    if not copies:
        raise FileNotFoundError(f"aucun CSV dans {faits}")
    return f"\\set source '{source}'\n\\set scenario '{scenario}'\n" + sql.replace("-- @@COPY@@", "\n".join(copies))


def lancer(titre, cmd):
    print(f"\n== {titre}", flush=True)
    if subprocess.run(cmd, cwd=RACINE).returncode:
        sys.exit(f"ÉCHEC : {titre}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dossier", type=Path, required=True)
    ap.add_argument("--source", default="OPEN_METEO")
    ap.add_argument("--scenario", default="HIGHRESMIP")
    ap.add_argument("--psql", default="psql")
    a = ap.parse_args()
    url = os.environ.get("DATABASE_URL", "").replace("postgresql+psycopg://", "postgresql://")
    if not url:
        sys.exit("DATABASE_URL non défini")

    lancer("1/3 Migrations", [sys.executable, "scripts/migrer.py", "--remplacer-si-vide"])
    lancer("2/3 Communes et points (E2)", [sys.executable, "scripts/importer_e2.py", "--reference",
                                            str(a.dossier / "reference"), "--sources", a.source])
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "charger.sql"
        script.write_text(script_faits(a.dossier / "precalcul", a.source, a.scenario), encoding="utf-8", newline="\n")
        lancer("3/3 Faits précalculés", [a.psql, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", url, "-f", str(script)])
    print("\nTerminé.")


if __name__ == "__main__":
    main()
