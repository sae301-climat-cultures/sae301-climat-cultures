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
    texte = FICHIER.read_text(encoding="utf-8")
    blocs = re.split(r"^-- name: (\w+)\s*$", texte, flags=re.M)
    return {blocs[i]: blocs[i + 1].strip().rstrip(";") for i in range(1, len(blocs), 2)}


def _url(url: str) -> str:
    # AlwaysData donne postgresql://… : on force le pilote psycopg 3
    return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)


def moteur():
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
    return [dict(r) for r in res.mappings()]


def un(nom: str, **params) -> dict | None:
    lignes = lire(nom, **params)
    return lignes[0] if lignes else None


def fermer(_exc=None) -> None:
    cnx = g.pop("flora_cnx", None)
    if cnx is not None:
        cnx.close()
