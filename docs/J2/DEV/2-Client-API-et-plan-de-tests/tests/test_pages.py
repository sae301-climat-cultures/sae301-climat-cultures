"""Pages du MVP sans base : les requêtes nommées sont remplacées par des réponses fixes."""
import pytest

from app import affichage, create_app
from app.blueprints.main import routes
from app.config import Config

CULTURES = [{"id_culture": 1, "nom": "Blé tendre d'hiver (candidat)", "saison": "HIVER", "est_test": True}]
HORIZONS = [{"id_horizon": 5, "libelle": "1991-2020", "type_periode": "TRENTENAIRE", "role": "REFERENCE"},
            {"id_horizon": 6, "libelle": "2021-2050", "type_periode": "TRENTENAIRE", "role": "HORIZON"}]
COURBE = [{"jour_semis": j, "score_median": s, "score_min": s - 10, "score_max": min(100, s + 5),
           "proba_min": 0.8, "proba_max": 1, "n_modeles": 7} for j, s in [(274, 70), (281, 90), (288, 85)]]
REPONSES = {
    "liste_cultures": CULTURES, "liste_horizons": HORIZONS,
    "recherche_communes": [{"code_insee": "77288", "nom": "Melun", "code_dept": "77"},
                           {"code_insee": "77289", "nom": "Melz-sur-Seine", "code_dept": "77"}],
    "commune": [{"code_insee": "77288", "nom": "Melun", "code_dept": "77", "lat_centre": 48.54, "lon_centre": 2.66,
                 "id_point": "P_48.54_2.66", "distance_km": 0.4}],
    "bilan_commune": [{"culture": "Blé tendre d'hiver (candidat)", "verdict": "VIABLE", "n_modeles_accord": 6,
                       "n_modeles": 7, "score_min": 80, "score_max": 97, "fenetre_min_debut": 274,
                       "fenetre_max_fin": 302}],
    "detail_commune": [{"code_insee": "77288", "commune": "Melun", "culture": "Blé", "periode": "2021-2050",
                        "type_periode": "TRENTENAIRE", "verdict": "A_RISQUE", "n_modeles_accord": 4, "n_modeles": 7,
                        "score_min": 55, "score_max": 88, "fenetre_min_debut": 274, "fenetre_max_fin": 302,
                        "proba_min": 0.8, "proba_max": 1, "saisons_simulees": 210, "stade_bloquant": "Remplissage",
                        "regle_bloquante": "ECHAUDAGE", "famille_bloquante": "CHALEUR", "n_modeles_stade_bloquant": 5}],
    "evolution_reference": [], "courbe_semis": COURBE,
    "deroule_stades": [{"ordre": 1, "nom_stade": "Levée", "n_atteint": 210, "n_ok": 210, "n_risque": 0,
                        "n_critique": 0, "n_letal": 0, "debut_moyen": 282, "fin_moyen": 295,
                        "regle_principale": None, "famille": None, "seuil_stade": None, "agregat_median": None}],
    "detail_par_modele": [], "resume_climat": [],
    "points_departement": [{"code_insee": "77288", "nom": "Melun", "lat_centre": 48.54, "lon_centre": 2.66},
                           {"code_insee": "77001", "nom": "Achères", "lat_centre": 48.29, "lon_centre": 2.57}],
    "carte_communes": [{"code_insee": "77288", "nom": "Melun", "verdict": "VIABLE", "n_modeles_accord": 6,
                        "n_modeles": 7, "score_min": 80, "score_max": 97}],
    "repartition_departement": [{"verdict": "VIABLE", "n_communes": 1, "part_communes": 0.5}],
    "precision_culture": [{"eau": False, "froid": True, "chaleur": True}],
    "precision_commune": [{"distance_km": 2.1, "eau_evaluee": False}],
    "culture": [{"id_culture": 1, "nom": "Blé tendre d'hiver (candidat)", "type_cycle": "ANNUELLE",
                 "saison": "HIVER", "type_varietal": "x", "t_base": 0, "t_plafond": 25, "methode_dj": "PLAFOND",
                 "semis_min": 274, "semis_max": 334, "source_ref": "ARVALIS", "source_url": "https://www.arvalis.fr/",
                 "source_type": None, "verifie_par": None, "date_verif": None, "est_test": True}],
    "fiche_culture": [{"ordre": 1, "nom_stade": "Levée", "bbch_debut": 0, "bbch_fin": 9, "dj_passage": 150,
                       "code": "GEL", "famille": "FROID", "variable": "t_min", "comparateur": "<=", "seuil_jour": -4,
                       "seuil_jour_2": None, "agregat": "nb_jours", "seuil_stade": 2, "sens": "max_tolere",
                       "eliminatoire": True, "statut_source": "VERIFIEE", "source_ref": "ARVALIS",
                       "source_url": "https://www.arvalis.fr/", "verifie_par": None, "date_verif": None,
                       "est_test": True}],
}


class ConfigPages(Config):
    """Les pages calculées depuis la base, sans la maquette par-dessus."""
    MAQUETTE_EN_LIGNE = False


@pytest.fixture
def client(monkeypatch):
    def lire(nom, **params):
        """Remplace la base : renvoie une copie des lignes prévues dans REPONSES."""
        lignes = []
        for ligne in REPONSES[nom]:
            lignes.append(dict(ligne))
        return lignes

    def un(nom, **params):
        lignes = lire(nom, **params)
        if lignes:
            return lignes[0]
        return None

    monkeypatch.setattr(routes, "lire", lire)
    monkeypatch.setattr(routes, "un", un)
    app = create_app(ConfigPages)
    app.config["TESTING"] = True
    return app.test_client()


def test_sante(client):
    assert client.get("/api/health").json["status"] == "ok"


def test_accueil_et_recherche(client):
    r = client.get("/?q=mel")
    assert r.status_code == 200 and "Melun" in r.text and "Melz-sur-Seine" in r.text


def test_commune(client):
    t = client.get("/commune/77288").text
    assert "Melun" in t and "À risque" in t and "4 modèles sur 7" in t
    assert "de début octobre à fin octobre" in t        # fenêtre en périodes, jamais une date seule
    assert "<polyline" in t and "semis mi-octobre" not in t
    assert "Projection, pas prévision" in t


def test_departement(client):
    t = client.get("/departement/77").text
    assert "<circle" in t and "Achères" in t and "Non évaluable" in t


def test_culture(client):
    t = client.get("/culture/1").text
    assert "Référentiel en relecture" in t and "en relecture" in t and "t_min &lt;= -4" in t


def test_sources(client):
    assert "Open-Meteo.com" in client.get("/sources").text


@pytest.mark.parametrize("jour, attendu", [(1, "début janvier"), (15, "mi-janvier"), (288, "mi-octobre"),
                                           (365, "fin décembre")])
def test_periode_annee(jour, attendu):
    assert affichage.periode_annee(jour) == attendu


def test_fenetre_et_fourchette():
    assert affichage.fenetre(274, 302) == "de début octobre à fin octobre"
    assert affichage.fenetre(280, 283) == "début octobre"
    assert affichage.fourchette(55.4, 88.2, " / 100") == "55 à 88 / 100"
    assert affichage.fourchette(None, None) == "-"


def test_requetes_appelees_existent():
    """Chaque nom de requête utilisé par les pages existe dans sql/10_requetes_pages.sql."""
    import re
    from pathlib import Path
    from app.db import requetes
    code = Path(routes.__file__).read_text(encoding="utf-8")
    noms = set(re.findall(r'(?:lire|un)\("(\w+)"', code))
    assert noms and noms <= set(requetes()) and noms <= set(REPONSES)


def test_graduations_sans_doublon():
    pts = []
    for jour in range(105, 136, 7):
        pts.append({"jour_semis": jour, "score_median": 50, "score_min": 40, "score_max": 60})
    textes = []
    for graduation in affichage.courbe_svg(pts)["graduations"]:
        textes.append(graduation["texte"])
    assert len(textes) == len(set(textes))


def test_avertissement_eau_manquante(client):
    """Blé : pas de seuil d'eau sourcé, la fiche le dit (décision du 04/12/2026)."""
    for url in ("/commune/77288?culture=1&horizon=6", "/culture/1"):
        r = client.get(url)
        assert "Moins précis" in r.text and "manque d&#39;eau" in r.text


def test_pas_d_avertissement_si_eau_evaluee(client, monkeypatch):
    """Tournesol : règle d'eau présente, pas d'encadré « Moins précis » (bug du 04/12 : macro et variable homonymes)."""
    from app.blueprints.main import routes
    un_normal = routes.un

    def un(nom, **params):
        # Seule la précision de la culture change : elle a une règle d'eau.
        if nom == "precision_culture":
            return {"eau": True, "froid": True, "chaleur": True}
        return un_normal(nom, **params)

    monkeypatch.setattr(routes, "un", un)
    r = client.get("/culture/1")
    assert "Moins précis" not in r.text and "bilan hydrique simplifié" in r.text


def test_eau_non_evaluee_faute_de_reserve_utile(client, monkeypatch):
    """C7 : culture avec règle d'eau, mais réserve utile inconnue au point (Corse) : la page le dit."""
    from app.blueprints.main import routes
    un_normal = routes.un
    faux = {"precision_culture": {"eau": True, "froid": True, "chaleur": True},
            "precision_commune": {"distance_km": 9.4, "eau_evaluee": False}}

    def un(nom, **params):
        if nom in faux:
            return faux[nom]
        return un_normal(nom, **params)

    monkeypatch.setattr(routes, "un", un)
    r = client.get("/commune/77288?culture=1&horizon=6")
    assert "réserve en eau du sol est inconnue" in r.text and "9.4 km" in r.text


def test_reglages_provisoires_annonces(client):
    """R9 : la page Sources dit que pénalités, marges et seuil de complétude ne sont pas calibrés."""
    r = client.get("/sources")
    assert "provisoires" in r.text and "non calibrés" in r.text


# --- Badge de fiabilité (contrat §7.3) : selon la durée seulement --------------------------------------------
@pytest.mark.parametrize("debut, fin, attendu", [
    (1991, 2020, "Robuste"), (1981, 2020, "Robuste"),          # 30 ans, et plus
    (2011, 2039, "Indicatif"), (2011, 2020, "Indicatif"),      # 29 ans, 10 ans
    (2016, 2024, "Fragile"), (2016, 2020, "Fragile"), (2019, 2020, "Fragile"),   # 9, 5, 2 ans
    (2049, 2049, "Illustration"),                              # une saison simulée
])
def test_fiabilite_selon_la_duree(debut, fin, attendu):
    assert affichage.fiabilite({"annee_debut": debut, "annee_fin": fin})["libelle"] == attendu


def test_fiabilite_par_type_sans_bornes():
    assert affichage.fiabilite({"type_periode": "DECENNAL"})["libelle"] == "Indicatif"
    assert affichage.fiabilite({"type_periode": "QUINQUENNAL"})["libelle"] == "Fragile"
    assert affichage.fiabilite(None) is None and affichage.fiabilite({}) is None


def test_badge_fiabilite_sur_la_commune(client):
    t = client.get("/commune/77288?culture=1&horizon=6").text
    assert "Fiabilité : Robuste" in t and "210 saisons simulées" in t
    # l'accord entre modèles est dans la phrase du badge, il ne change pas le niveau
    assert "4 modèles sur 7 donnent ce verdict ; sur 30 ans" in t


def test_badge_fiabilite_suit_la_periode(client, monkeypatch):
    decennie = {"id_horizon": 7, "libelle": "2041-2050", "type_periode": "DECENNAL", "role": "HORIZON",
                "annee_debut": 2041, "annee_fin": 2050}
    monkeypatch.setitem(REPONSES, "liste_horizons", HORIZONS + [decennie])
    t = client.get("/departement/77?culture=1&horizon=7").text
    assert "Fiabilité : Indicatif" in t and "Robuste" not in t


def test_lien_open_meteo_a_cote_des_donnees(client):
    # licence Open-Meteo : un lien vers open-meteo.com à côté de chaque endroit où les données s'affichent
    for url in ["/commune/77288", "/departement/77", "/sources"]:
        t = client.get(url).text
        assert 'href="https://open-meteo.com/"' in t and "CC BY 4.0" in t


def test_sources_citent_les_contours_odbl_et_la_reserve_utile(client):
    t = client.get("/sources").text
    assert "ODbL" in t and "10.15454/9IRARJ" in t and "CeCILL-C" in t
    assert "n'est pas encore pris en compte" not in t
