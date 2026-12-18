"""Accès en lecture à la base : requêtes nommées de sql/10_requetes_pages.sql, exécutées avec SQLAlchemy."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from flask import current_app, g
from sqlalchemy import create_engine, text

FICHIER = Path(__file__).resolve().parents[1] / "sql" / "10_requetes_pages.sql"


@lru_cache(maxsize=1)
def requetes() -> dict[str, str]:
    """Requêtes du fichier SQL, par nom. Chaque requête commence par une ligne « -- name: nom ».

    Lu une seule fois (lru_cache).
    """
    texte = FICHIER.read_text(encoding="utf-8")
    # re.split avec un groupe renvoie [avant, nom1, requête1, nom2, requête2, ...].
    blocs = re.split(r"^-- name: (\w+)\s*$", texte, flags=re.M)
    par_nom = {}
    for i in range(1, len(blocs), 2):
        nom = blocs[i]
        requete = blocs[i + 1].strip().rstrip(";")
        par_nom[nom] = requete
    return par_nom


def _url(url: str) -> str:
    """Adresse de la base avec le pilote psycopg 3 (AlwaysData donne une adresse postgresql://…)."""
    return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)


def moteur():
    """Moteur SQLAlchemy de l'application, créé au premier appel."""
    app = current_app
    if "flora_moteur" not in app.extensions:
        app.extensions["flora_moteur"] = create_engine(_url(app.config["DATABASE_URL"]), pool_pre_ping=True,
                                                       pool_size=3, max_overflow=2)
    return app.extensions["flora_moteur"]


def lire(nom: str, **params) -> list[dict]:
    """Toutes les lignes de la requête `nom`, en dictionnaires. Source et scénario par défaut ajoutés."""
    params.setdefault("source", current_app.config["SOURCE"])
    params.setdefault("scenario", current_app.config["SCENARIO"])
    if "flora_cnx" not in g:
        g.flora_cnx = moteur().connect()
    res = g.flora_cnx.execute(text(requetes()[nom]), params)
    lignes = []
    for r in res.mappings():
        lignes.append(dict(r))
    return lignes


def un(nom: str, **params) -> dict | None:
    """Première ligne de la requête `nom`, ou None si elle ne renvoie rien."""
    lignes = lire(nom, **params)
    if lignes:
        return lignes[0]
    return None


def fermer(_exc=None) -> None:
    """Rend la connexion de la requête (appelé par Flask à la fin de chaque requête)."""
    cnx = g.pop("flora_cnx", None)
    if cnx is not None:
        cnx.close()
