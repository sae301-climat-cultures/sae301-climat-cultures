import click
from flask import Flask
from flask_wtf.csrf import CSRFProtect

from app.config import DevConfig

csrf = CSRFProtect()


def create_app(config_class=DevConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get("DEBUG") and not app.config.get("TESTING") and app.config["SECRET_KEY"] == "cle-secrete-dev":
        from app.config import cle_production
        app.config["SECRET_KEY"] = cle_production()       # jamais la clé de dev en production
    csrf.init_app(app)                                    # jeton CSRF sur tout formulaire POST (rgpd.md §6)

    from app import db, affichage, comptes, maquette
    if app.config["MAQUETTE_EN_LIGNE"]:
        maquette.enregistrer(app)                         # la maquette remplace les pages du site
    app.teardown_appcontext(db.fermer)
    affichage.enregistrer(app)
    app.context_processor(lambda: {"utilisateur": comptes.utilisateur_courant()})

    from app.blueprints.main import main_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(comptes.bp)

    @app.cli.command("comptes-inactifs")
    @click.option("--annees", default=2, show_default=True)
    def comptes_inactifs(annees):
        """Supprime les comptes sans connexion depuis N ans (rgpd.md §8)."""
        click.echo(f"{comptes.supprimer_inactifs(annees)} compte(s) supprimé(s)")

    return app
