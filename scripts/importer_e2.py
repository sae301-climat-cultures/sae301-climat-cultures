"""Plan d'action 3.3 · Charge les rattachements E2 de Jimmy-Data dans la base (contratInterface §4).

Usage :
  python scripts/importer_e2.py --reference F:/jimmy-data/reference                 toutes les sources présentes
  python scripts/importer_e2.py --reference F:/jimmy-data/reference --sources NEX_GDDP DRIAS
  python scripts/importer_e2.py --reference F:/jimmy-data/reference --verifier       contrôle sans rien écrire
La base est lue dans DATABASE_URL (postgresql+psycopg://… ou postgresql://…).
Entrée, pour chaque source : <reference>/<SOURCE>/point_grille.csv et commune_point.csv (E2, séparateur ;).
Tables remplies : dim_point_grille, dim_commune, rattachement_commune.
Rejouable : une ligne déjà présente est mise à jour, jamais dupliquée. Tout est chargé dans une seule
transaction : en cas d'erreur, la base reste inchangée.
Dépendance : psycopg 3 (requirements-donnees.txt).
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from pathlib import Path

SOURCES = ("OPEN_METEO", "NEX_GDDP", "DRIAS")
COLONNES_POINTS = ["id_point", "source", "lat_api", "lon_api", "altitude_m"]
COLONNES_COMMUNES = ["code_insee", "nom", "code_dept", "lat_centre", "lon_centre", "source", "id_point", "distance_km"]
INSEE = re.compile(r"^([0-9]{2}|2A|2B)[0-9]{3}$")
LONGUEUR_ID_POINT = 20                                 # dim_point_grille.id_point VARCHAR(20)


class ErreurE2(ValueError):
    """Fichier E2 non conforme au contrat : rien n'est chargé."""


def _lire(chemin: Path, colonnes: list[str]) -> list[dict]:
    if not chemin.exists():
        raise ErreurE2(f"Fichier absent : {chemin}")
    with open(chemin, encoding="utf-8", newline="") as f:
        lecteur = csv.DictReader(f, delimiter=";")
        manquantes = set(colonnes) - set(lecteur.fieldnames or [])
        if manquantes:
            raise ErreurE2(f"{chemin.name} : colonnes manquantes {sorted(manquantes)}")
        return list(lecteur)


def _nombre(v: str) -> float | None:
    """Nombre d'une case CSV, None si elle est vide."""
    if v is None or v == "":
        return None
    return float(v)


def lire_source(reference: Path, source: str) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """Lit et contrôle les deux fichiers E2 d'une source ; renvoie (points, communes, rattachements)."""
    dossier = reference / source
    points = _lire(dossier / "point_grille.csv", COLONNES_POINTS)
    communes = _lire(dossier / "commune_point.csv", COLONNES_COMMUNES)

    ids = set()
    lignes_points = []
    for p in points:
        if p["source"] != source:
            raise ErreurE2(f"{source} : le point {p['id_point']} est déclaré pour la source {p['source']}")
        if len(p["id_point"]) > LONGUEUR_ID_POINT:
            raise ErreurE2(f"{source} : id_point trop long pour la base ({p['id_point']})")
        ids.add(p["id_point"])
        lignes_points.append((p["id_point"], float(p["lat_api"]), float(p["lon_api"]), _nombre(p["altitude_m"]), source))

    lignes_communes, lignes_ratt = [], []
    for c in communes:
        if c["source"] != source:
            raise ErreurE2(f"{source} : la commune {c['code_insee']} est rattachée pour la source {c['source']}")
        if not INSEE.match(c["code_insee"]):
            raise ErreurE2(f"{source} : code INSEE invalide ({c['code_insee']})")
        if c["id_point"] not in ids:
            raise ErreurE2(f"{source} : la commune {c['code_insee']} pointe vers {c['id_point']}, absent de point_grille.csv")
        lignes_communes.append((c["code_insee"], c["nom"], c["code_dept"], float(c["lat_centre"]), float(c["lon_centre"])))
        lignes_ratt.append((c["code_insee"], source, c["id_point"], float(c["distance_km"])))
    return lignes_points, lignes_communes, lignes_ratt


SQL_POINT = """
INSERT INTO dim_point_grille (id_point, lat_api, lon_api, altitude_m, source_donnees) VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (id_point) DO UPDATE SET lat_api = EXCLUDED.lat_api, lon_api = EXCLUDED.lon_api,
    altitude_m = EXCLUDED.altitude_m
WHERE dim_point_grille.source_donnees = EXCLUDED.source_donnees
"""
SQL_COMMUNE = """
INSERT INTO dim_commune (code_insee, nom, code_dept, lat_centre, lon_centre) VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (code_insee) DO UPDATE SET nom = EXCLUDED.nom, code_dept = EXCLUDED.code_dept,
    lat_centre = EXCLUDED.lat_centre, lon_centre = EXCLUDED.lon_centre
"""
SQL_RATTACHEMENT = """
INSERT INTO rattachement_commune (code_insee, source_donnees, id_point, distance_km) VALUES (%s, %s, %s, %s)
ON CONFLICT (code_insee, source_donnees) DO UPDATE SET id_point = EXCLUDED.id_point,
    distance_km = EXCLUDED.distance_km
"""


def charger(conn, reference: Path, sources: list[str]) -> dict[str, tuple[int, int]]:
    """Charge les sources dans une transaction ; renvoie {source: (points, communes)}."""
    # Toutes les sources sont lues et contrôlées avant la première écriture.
    lus = {}
    for source in sources:
        lus[source] = lire_source(reference, source)
    bilan = {}
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute("SET LOCAL search_path TO flora")
            for source, (points, communes, ratt) in lus.items():
                # Un id_point appartient à une seule source : refuser plutôt que de rattacher au mauvais point
                ids = []
                for point in points:
                    ids.append(point[0])
                cur.execute("SELECT id_point, source_donnees FROM dim_point_grille "
                            "WHERE id_point = ANY(%s) AND source_donnees <> %s", (ids, source))
                conflits = cur.fetchall()
                if conflits:
                    exemples = []
                    for id_point, autre_source in conflits[:5]:
                        exemples.append(f"{id_point} ({autre_source})")
                    raise ErreurE2(f"{source} : id_point déjà utilisé par une autre source : " + ", ".join(exemples))
                cur.executemany(SQL_POINT, points)
                cur.executemany(SQL_COMMUNE, communes)
                cur.executemany(SQL_RATTACHEMENT, ratt)
                bilan[source] = (len(points), len(communes))
    return bilan


def sources_presentes(reference: Path) -> list[str]:
    """Sources qui ont leur fichier commune_point.csv dans le dossier de référence."""
    presentes = []
    for source in SOURCES:
        if (reference / source / "commune_point.csv").exists():
            presentes.append(source)
    return presentes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reference", required=True, help="dossier reference/ de Jimmy-Data")
    ap.add_argument("--sources", nargs="*", choices=SOURCES, help="défaut : toutes celles présentes")
    ap.add_argument("--verifier", action="store_true", help="contrôle les fichiers sans écrire dans la base")
    args = ap.parse_args(argv)
    reference = Path(args.reference)
    sources = args.sources or sources_presentes(reference)
    if not sources:
        print(f"Aucun fichier E2 dans {reference}", file=sys.stderr)
        return 1
    try:
        if args.verifier:
            for s in sources:
                points, communes, _ = lire_source(reference, s)
                print(f"{s} : {len(points)} points, {len(communes)} communes, conformes")
            return 0
        import psycopg
        url = os.environ.get("DATABASE_URL", "").replace("postgresql+psycopg://", "postgresql://")
        if not url:
            print("DATABASE_URL non défini", file=sys.stderr)
            return 1
        with psycopg.connect(url) as conn:
            for s, (n_points, n_communes) in charger(conn, reference, sources).items():
                print(f"{s} : {n_points} points, {n_communes} communes rattachées")
    except ErreurE2 as e:
        print(f"Refusé, rien n'est chargé : {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
