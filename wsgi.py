"""Point d'entrée WSGI (AlwaysData, site « Python WSGI », décision D17 du 04/12/2026).

Dans l'administration AlwaysData : Web > Sites > type « Python WSGI », chemin de l'application
`~/flora2050/wsgi.py`, répertoire de travail `~/flora2050`, environnement virtuel `~/flora2050/.venv`.
Variables d'environnement du site : DATABASE_URL, ou DB_HOST / DB_NAME / DB_USER / DB_PASSWORD.
SECRET_KEY facultative : à défaut, une clé est tirée au premier démarrage dans instance/secret_key.
"""
from app import create_app
from app.config import ProdConfig

application = create_app(ProdConfig)
app = application          # le site AlwaysData appelle « wsgi.py:app »
