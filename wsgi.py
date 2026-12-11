"""Point d'entrée WSGI (AlwaysData, site « Python WSGI », décision D17 du 04/12/2026).

Site AlwaysData (Web > Sites, type « Python WSGI ») : application `www/sae301-climat-cultures/wsgi.py:app`,
répertoire de travail `www/sae301-climat-cultures/`, environnement virtuel `venv/`. Pourquoi ce fichier est hors
du dossier app/ : docs/conception/base-et-structure.md §2.
Variables d'environnement du site : DATABASE_URL, ou DB_HOST / DB_NAME / DB_USER / DB_PASSWORD.
SECRET_KEY facultative : à défaut, une clé est tirée au premier démarrage dans instance/secret_key.
"""
from app import create_app
from app.config import ProdConfig

application = create_app(ProdConfig)
app = application          # le site AlwaysData appelle « wsgi.py:app »
