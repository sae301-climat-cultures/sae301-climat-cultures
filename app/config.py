import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cle-secrete-dev")
    # postgresql://… (AlwaysData) ou postgresql+psycopg://… ; la base n'est que lue par l'application
    DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+psycopg://flora:flora@127.0.0.1:5432/flora")
    # Source et scénario affichés par défaut (décision C13 du 04/12/2026, règle R8 : nommés en clair)
    SOURCE = os.environ.get("FLORA_SOURCE", "OPEN_METEO")
    SCENARIO = os.environ.get("FLORA_SCENARIO", "HIGHRESMIP")


class DevConfig(Config):
    DEBUG = True


class ProdConfig(Config):
    DEBUG = False
