"""Maquette en ligne : tant que MAQUETTE_EN_LIGNE est vrai, le site sert la maquette cliquable à la place de ses pages.

La maquette est un seul fichier HTML (app/static/maquette-magensia.html) qui passe d'une vue à l'autre avec le
fragment d'adresse (#departement, #resultat...). Les adresses des anciennes pages renvoient vers la vue équivalente,
pour qu'un lien déjà partagé mène quelque part. Les API (/api/...) et les fichiers statiques restent servis.
Pour revenir aux pages calculées depuis la base : FLORA_MAQUETTE=0 dans les variables du site.
"""
from flask import redirect, request, send_from_directory

FICHIER = "maquette-magensia.html"

# Début de l'adresse d'une ancienne page : vue de la maquette qui la remplace
VUES = [
    ("/departement/", "#departement"),
    ("/commune/", "#resultat"),
    ("/culture/", "#fiche"),
    ("/compte", "#compte"),
    ("/sources", ""),
    ("/confidentialite", ""),
]


def vue_de(chemin):
    """Vue de la maquette qui remplace l'ancienne page, ou None si l'adresse n'était pas une page."""
    for debut, vue in VUES:
        if chemin.startswith(debut):
            return vue
    return None


def enregistrer(app):
    """Branche la maquette à la place des pages du site."""

    @app.before_request
    def servir_maquette():
        """Sert la maquette sur /, et renvoie chaque ancienne page vers sa vue dans la maquette."""
        if request.path == "/":
            return send_from_directory(app.static_folder, FICHIER)
        vue = vue_de(request.path)
        if vue is None:
            return None
        return redirect("/" + vue)
