"""Point d'entrée WSGI (AlwaysData, site « Python WSGI », décision D17 du 04/12/2026).

Dans l'administration AlwaysData : Web > Sites > type « Python WSGI », chemin de l'application
`~/flora2050/wsgi.py`, répertoire de travail `~/flora2050`, environnement virtuel `~/flora2050/.venv`.
Variables d'environnement du site : DATABASE_URL, SECRET_KEY (jamais dans le dépôt).
"""
from app import create_app
from app.config import ProdConfig

application = create_app(ProdConfig)
