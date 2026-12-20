import os
import secrets
from pathlib import Path
from urllib.parse import quote


def _url_base():
    """DATABASE_URL, sinon DB_HOST / DB_NAME / DB_USER / DB_PASSWORD (variables du site AlwaysData)."""
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if os.environ.get("DB_HOST"):
        e = os.environ
        return (f"postgresql+psycopg://{quote(e.get('DB_USER', ''), safe='')}:{quote(e.get('DB_PASSWORD', ''), safe='')}"
                f"@{e['DB_HOST']}:{e.get('DB_PORT', '5432')}/{quote(e.get('DB_NAME', ''), safe='')}")
    return "postgresql+psycopg://flora:flora@127.0.0.1:5432/flora"


def cle_production():
    """SECRET_KEY, sinon une clé tirée au hasard une fois et gardée dans instance/secret_key (jamais dans Git)."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    fichier = Path(__file__).resolve().parent.parent / "instance" / "secret_key"
    if not fichier.exists():
        fichier.parent.mkdir(exist_ok=True)
        fichier.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        fichier.chmod(0o600)
    return fichier.read_text(encoding="utf-8").strip()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cle-secrete-dev")
    # postgresql://… (AlwaysData) ou postgresql+psycopg://… ; la base n'est que lue par l'application
    DATABASE_URL = _url_base()
    # Source et scénario affichés par défaut (décision C13 du 04/12/2026, règle R8 : nommés en clair)
    SOURCE = os.environ.get("FLORA_SOURCE", "OPEN_METEO")
    SCENARIO = os.environ.get("FLORA_SCENARIO", "HIGHRESMIP")
    # Le site sert la maquette cliquable à la place de ses pages (app/maquette.py) ; FLORA_MAQUETTE=0 pour revenir
    # aux pages calculées depuis la base
    MAQUETTE_EN_LIGNE = os.environ.get("FLORA_MAQUETTE", "1") == "1"
    # Cookie de session : seul cookie déposé, et seulement après une connexion ou un formulaire (rgpd.md §5, §6)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    WTF_CSRF_TIME_LIMIT = None                # le jeton vit autant que la session


class DevConfig(Config):
    DEBUG = True


class ProdConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True              # HTTPS uniquement
