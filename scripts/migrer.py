"""Applique les scripts SQL du schéma (sql/0*.sql) une seule fois chacun, dans l'ordre.

    python scripts/migrer.py                  applique ce qui manque (DATABASE_URL)
    python scripts/migrer.py --verifier       liste l'état, n'écrit rien
    python scripts/migrer.py --marquer-tout   base déjà créée à la main : enregistre les fichiers sans les exécuter

Pourquoi : 01_schema.sql commence par DROP SCHEMA flora CASCADE. Rejoué à chaque déploiement, il
effacerait la base d'AlwaysData (faits, comptes). Chaque fichier appliqué est donc noté dans
public.flora_migration avec son empreinte SHA-256, et n'est plus jamais rejoué.

Un fichier déjà appliqué qui a changé arrête tout (code 2) : on ne modifie pas une migration passée,
on en écrit une nouvelle (sql/06_….sql). Les fichiers 10_ (requêtes des pages) et 20_ (chargement
des faits, psql) ne sont pas des migrations.
"""
import argparse
import hashlib
import os
import sys
from pathlib import Path

import psycopg

RACINE = Path(__file__).resolve().parent.parent
TABLE = """CREATE TABLE IF NOT EXISTS public.flora_migration (
    fichier     VARCHAR(100) PRIMARY KEY,
    empreinte   CHAR(64)     NOT NULL,
    applique_le TIMESTAMPTZ  NOT NULL DEFAULT now()
)"""


def migrations():
    return sorted(p for p in (RACINE / "sql").glob("0*.sql") if p.name[:2].isdigit())


def empreinte(chemin):
    # Fins de ligne normalisées : la même migration a la même empreinte sous Windows et sous Linux
    return hashlib.sha256(chemin.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main():
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    groupe = parseur.add_mutually_exclusive_group()
    groupe.add_argument("--verifier", action="store_true")
    groupe.add_argument("--marquer-tout", action="store_true")
    parseur.add_argument("--remplacer-si-vide", action="store_true",
                         help="schéma flora existant sans historique : le recréer s'il ne contient AUCUNE ligne")
    args = parseur.parse_args()

    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL non défini")
    url = url.replace("postgresql+psycopg://", "postgresql://")

    with psycopg.connect(url, autocommit=True) as base:
        base.execute(TABLE)
        faites = dict(base.execute("SELECT fichier, empreinte FROM public.flora_migration").fetchall())

        modifiees = [p.name for p in migrations() if p.name in faites and faites[p.name] != empreinte(p)]
        if modifiees:
            print("ERREUR : migration(s) déjà appliquée(s) mais modifiée(s) depuis : " + ", ".join(modifiees))
            print("Ne pas modifier une migration passée : écrire un nouveau fichier sql/06_….sql.")
            sys.exit(2)

        a_faire = [p for p in migrations() if p.name not in faites]
        schema_existant = base.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name = 'flora'").fetchone()
        if not faites and schema_existant and not args.marquer_tout:
            tables = [t for (t,) in base.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'flora'"
                                                 " AND table_type = 'BASE TABLE' ORDER BY 1").fetchall()]
            lignes = {t: base.execute(f'SELECT count(*) FROM flora."{t}"').fetchone()[0] for t in tables}
            pleines = {t: n for t, n in lignes.items() if n}
            print(f"Schéma flora existant sans historique de migrations : {len(tables)} table(s), "
                  f"{sum(lignes.values())} ligne(s) au total.")
            for t, n in pleines.items():
                print(f"  {t} : {n} ligne(s)")
            if pleines or not args.remplacer_si_vide:
                print("ERREUR : 01_schema.sql l'effacerait. Vérifier son contenu, puis --marquer-tout s'il est à jour,")
                print("ou le supprimer à la main (DROP SCHEMA flora CASCADE) s'il peut l'être.")
                sys.exit(3)
            print("Toutes ses tables sont vides : il est recréé par 01_schema.sql (--remplacer-si-vide).")
        for p in migrations():
            print(f"  {'à appliquer' if p in a_faire else 'déjà faite '}  {p.name}")
        if args.verifier or not a_faire:
            print("Rien à appliquer." if not a_faire else f"{len(a_faire)} migration(s) en attente.")
            return

        for p in a_faire:
            with base.transaction():
                if not args.marquer_tout:
                    base.execute(p.read_text(encoding="utf-8"))
                base.execute("INSERT INTO public.flora_migration (fichier, empreinte) VALUES (%s, %s)",
                             (p.name, empreinte(p)))
            print(f"{'Marquée' if args.marquer_tout else 'Appliquée'} : {p.name}")


if __name__ == "__main__":
    main()
