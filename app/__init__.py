from flask import Flask

from app.config import DevConfig


def create_app(config_class=DevConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    from app import db, affichage
    app.teardown_appcontext(db.fermer)
    affichage.enregistrer(app)

    from app.blueprints.main import main_bp
    app.register_blueprint(main_bp)
    return app
