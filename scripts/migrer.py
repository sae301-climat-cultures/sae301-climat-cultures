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
    """Fichiers sql/0*.sql dont le nom commence par deux chiffres, dans l'ordre (01_, 02_…)."""
    fichiers = []
    for chemin in (RACINE / "sql").glob("0*.sql"):
        if chemin.name[:2].isdigit():
            fichiers.append(chemin)
    return sorted(fichiers)


def empreinte(chemin):
    """SHA-256 du fichier. Les fins de ligne sont normalisées : même empreinte sous Windows et sous Linux."""
    contenu = chemin.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(contenu).hexdigest()


def lire_arguments():
    parseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    groupe = parseur.add_mutually_exclusive_group()
    groupe.add_argument("--verifier", action="store_true")
    groupe.add_argument("--marquer-tout", action="store_true")
    parseur.add_argument("--remplacer-si-vide", action="store_true",
                         help="schéma flora existant sans historique : le recréer s'il ne contient AUCUNE ligne")
    return parseur.parse_args()


def verifier_migrations_passees(faites):
    """Arrête tout (code 2) si une migration déjà appliquée a été modifiée depuis."""
    modifiees = []
    for chemin in migrations():
        if chemin.name in faites and faites[chemin.name] != empreinte(chemin):
            modifiees.append(chemin.name)
    if modifiees:
        print("ERREUR : migration(s) déjà appliquée(s) mais modifiée(s) depuis : " + ", ".join(modifiees))
        print("Ne pas modifier une migration passée : écrire un nouveau fichier sql/06_….sql.")
        sys.exit(2)


def proteger_schema_existant(base, remplacer_si_vide):
    """Schéma flora créé à la main, sans historique : 01_schema.sql l'effacerait.

    On s'arrête (code 3) s'il contient des lignes, ou si --remplacer-si-vide n'est pas donné.
    """
    tables = []
    requete = ("SELECT table_name FROM information_schema.tables WHERE table_schema = 'flora'"
               " AND table_type = 'BASE TABLE' ORDER BY 1")
    for (nom_table,) in base.execute(requete).fetchall():
        tables.append(nom_table)

    total = 0
    pleines = {}
    for nom_table in tables:
        n = base.execute(f'SELECT count(*) FROM flora."{nom_table}"').fetchone()[0]
        total += n
        if n:
            pleines[nom_table] = n

    print(f"Schéma flora existant sans historique de migrations : {len(tables)} table(s), {total} ligne(s) au total.")
    for nom_table, n in pleines.items():
        print(f"  {nom_table} : {n} ligne(s)")
    if pleines or not remplacer_si_vide:
        print("ERREUR : 01_schema.sql l'effacerait. Vérifier son contenu, puis --marquer-tout s'il est à jour,")
        print("ou le supprimer à la main (DROP SCHEMA flora CASCADE) s'il peut l'être.")
        sys.exit(3)
    print("Toutes ses tables sont vides : il est recréé par 01_schema.sql (--remplacer-si-vide).")


def afficher_etat(a_faire):
    for chemin in migrations():
        if chemin in a_faire:
            etat = "à appliquer"
        else:
            etat = "déjà faite "
        print(f"  {etat}  {chemin.name}")


def main():
    args = lire_arguments()
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL non défini")
    url = url.replace("postgresql+psycopg://", "postgresql://")

    with psycopg.connect(url, autocommit=True) as base:
        base.execute(TABLE)
        faites = dict(base.execute("SELECT fichier, empreinte FROM public.flora_migration").fetchall())
        verifier_migrations_passees(faites)

        a_faire = []
        for chemin in migrations():
            if chemin.name not in faites:
                a_faire.append(chemin)

        schema_existant = base.execute(
            "SELECT 1 FROM information_schema.schemata WHERE schema_name = 'flora'").fetchone()
        if not faites and schema_existant and not args.marquer_tout:
            proteger_schema_existant(base, args.remplacer_si_vide)

        afficher_etat(a_faire)
        if not a_faire:
            print("Rien à appliquer.")
            return
        if args.verifier:
            print(f"{len(a_faire)} migration(s) en attente.")
            return

        # Chaque fichier et sa ligne d'historique sont écrits dans la même transaction.
        for chemin in a_faire:
            with base.transaction():
                if not args.marquer_tout:
                    base.execute(chemin.read_text(encoding="utf-8"))
                base.execute("INSERT INTO public.flora_migration (fichier, empreinte) VALUES (%s, %s)",
                             (chemin.name, empreinte(chemin)))
            if args.marquer_tout:
                print(f"Marquée : {chemin.name}")
            else:
                print(f"Appliquée : {chemin.name}")


if __name__ == "__main__":
    main()
