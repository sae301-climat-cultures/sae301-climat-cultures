"""La maquette en ligne : servie sur /, anciennes pages renvoyées vers leur vue, API toujours servies."""
import pytest

from app import create_app
from app.config import Config


class ConfigMaquette(Config):
    """Réglage de production : la maquette remplace les pages."""
    MAQUETTE_EN_LIGNE = True
    TESTING = True


@pytest.fixture
def client():
    """Client de test sur l'application avec la maquette en ligne (sans base : la maquette n'en lit aucune)."""
    return create_app(ConfigMaquette).test_client()


def test_accueil_sert_la_maquette(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "Magensia" in reponse.text
    assert 'id="vue-departement"' in reponse.text


@pytest.mark.parametrize("ancienne, vue", [
    ("/departement/77", "/#departement"),
    ("/commune/77288", "/#resultat"),
    ("/culture/1", "/#fiche"),
    ("/compte/connexion", "/#compte"),
    ("/sources", "/"),
    ("/confidentialite", "/"),
])
def test_anciennes_pages_menent_a_leur_vue(client, ancienne, vue):
    reponse = client.get(ancienne)
    assert reponse.status_code == 302
    assert reponse.headers["Location"] == vue


def test_api_toujours_servie(client):
    assert client.get("/api/health").json["status"] == "ok"


def test_reglage_par_defaut_met_la_maquette_en_ligne():
    assert Config.MAQUETTE_EN_LIGNE is True
