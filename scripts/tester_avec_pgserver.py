"""Lance les tests de l'application sur un PostgreSQL jetable (paquet pgserver), sans toucher à aucune base.

    pip install pgserver
    python scripts/tester_avec_pgserver.py [arguments de pytest]
Le serveur est créé dans un dossier temporaire, donné à pytest par DATABASE_URL_TEST, puis supprimé.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pgserver

dossier = Path(tempfile.mkdtemp(prefix="flora_pg_"))
serveur = pgserver.get_server(dossier, cleanup_mode="stop")
try:
    env = dict(os.environ, PYTHONUTF8="1",
               DATABASE_URL_TEST=serveur.get_uri().replace("postgresql://", "postgresql+psycopg://"))
    code = subprocess.run([sys.executable, "-m", "pytest", "-q", *(sys.argv[1:] or ["tests"])], env=env).returncode
finally:
    serveur.cleanup()
    shutil.rmtree(dossier, ignore_errors=True)
sys.exit(code)
