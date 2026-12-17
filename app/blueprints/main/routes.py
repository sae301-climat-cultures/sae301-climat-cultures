"""Pages du MVP (décision D18 du 04/12/2026) : accueil et recherche, carte du département, fiche commune
(couches 1 et 2), fiche culture avec ses sources, sources et licences.

Les routes ne font que lire la base et appeler le gabarit ; les petits calculs sont dans les fonctions
du haut du fichier.
"""
from flask import abort, current_app, jsonify, redirect, render_template, request, url_for

from app import affichage
from app.blueprints.main import main_bp
from app.db import lire, un

PERIODE_PAR_DEFAUT = "2021-2050"


# ------------------------------------------------------------------ fonctions utilisées par les routes
def _choix():
    """Culture et période demandées dans l'adresse, sinon les valeurs par défaut.

    Par défaut : la première culture de la liste et la période 2021-2050 (ou la première période).
    Retour : (cultures, horizons, culture, horizon).
    """
    cultures = lire("liste_cultures")
    horizons = lire("liste_horizons")

    culture = request.args.get("culture", type=int)
    if not culture and cultures:
        culture = cultures[0]["id_culture"]

    horizon = request.args.get("horizon", type=int)
    if not horizon:
        horizon = _horizon_par_defaut(horizons)
    return cultures, horizons, culture, horizon


def _horizon_par_defaut(horizons):
    """Identifiant de la période 2021-2050, sinon de la première période, sinon None."""
    for h in horizons:
        if h["libelle"] == PERIODE_PAR_DEFAUT:
            return h["id_horizon"]
    if horizons:
        return horizons[0]["id_horizon"]
    return None


def _recherche(texte):
    """Communes dont le nom commence par le texte ; rien en dessous de 2 lettres."""
    if len(texte) < 2:
        return []
    return lire("recherche_communes", debut_nom=texte)


def _nom_commune(verdict):
    """Clé de tri des communes : leur nom."""
    return verdict["nom"]


def _meilleur_jour(courbe):
    """Jour de semis au meilleur score médian ; le premier jour de la courbe si aucun score n'existe."""
    meilleur = None
    for point in courbe:
        if point["score_median"] is None:
            continue
        if meilleur is None or point["score_median"] > meilleur["score_median"]:
            meilleur = point
    if meilleur is None:
        meilleur = courbe[0]
    return meilleur["jour_semis"]


def _nom_culture(cultures, id_culture):
    """Nom de la culture choisie, chaîne vide si elle n'est pas dans la liste."""
    for c in cultures:
        if c["id_culture"] == id_culture:
            return c["nom"]
    return ""


def _stades_avec_regles(lignes):
    """Regroupe les lignes de fiche_culture par stade : un stade, puis la liste de ses règles.

    Les lignes arrivent triées par ordre de stade ; une ligne sans code est un stade sans règle.
    """
    stades = []
    for ligne in lignes:
        nouveau_stade = not stades or stades[-1]["ordre"] != ligne["ordre"]
        if nouveau_stade:
            stade = {
                "ordre": ligne["ordre"],
                "nom_stade": ligne["nom_stade"],
                "bbch_debut": ligne["bbch_debut"],
                "bbch_fin": ligne["bbch_fin"],
                "dj_passage": ligne["dj_passage"],
                "regles": [],
            }
            stades.append(stade)
        if ligne["code"]:
            stades[-1]["regles"].append(ligne)
    return stades


# ------------------------------------------------------------------ routes
@main_bp.route("/")
def accueil():
    q = (request.args.get("q") or "").strip()
    resultats = _recherche(q)
    # Une seule commune trouvée : on va directement à sa fiche.
    if len(resultats) == 1:
        return redirect(url_for("main.commune", code_insee=resultats[0]["code_insee"]))
    return render_template("main/index.html", q=q, resultats=resultats, cultures=lire("liste_cultures"))


@main_bp.route("/api/communes")
def api_communes():
    q = (request.args.get("q") or "").strip()
    return jsonify(_recherche(q))


@main_bp.route("/departement/<dept>")
def departement(dept):
    cultures, horizons, culture, horizon = _choix()
    communes = lire("points_departement", dept=dept)
    if not communes:
        abort(404)

    verdicts = {}
    for v in lire("carte_communes", dept=dept, culture=culture, horizon=horizon):
        verdicts[v["code_insee"]] = v
    lignes = sorted(verdicts.values(), key=_nom_commune)

    return render_template(
        "main/departement.html", dept=dept, cultures=cultures, horizons=horizons,
        culture=culture, horizon=horizon, carte=affichage.carte_svg(communes, verdicts), lignes=lignes,
        repartition=lire("repartition_departement", dept=dept, culture=culture, horizon=horizon))


@main_bp.route("/commune/<code_insee>")
def commune(code_insee):
    cultures, horizons, culture, horizon = _choix()
    c = un("commune", commune=code_insee)
    if c is None:
        abort(404)

    courbe = lire("courbe_semis", commune=code_insee, culture=culture, horizon=horizon)
    # Le déroulé par stades montre la date de semis demandée, sinon la meilleure.
    jour = request.args.get("semis", type=int)
    if jour is None and courbe:
        jour = _meilleur_jour(courbe)
    stades = []
    if jour:
        stades = lire("deroule_stades", jour_semis=jour, commune=code_insee, culture=culture, horizon=horizon)

    return render_template(
        "main/commune.html", c=c, cultures=cultures, horizons=horizons, culture=culture, horizon=horizon,
        bilan=lire("bilan_commune", commune=code_insee, horizon=horizon),
        detail=un("detail_commune", commune=code_insee, culture=culture, horizon=horizon),
        evolution=lire("evolution_reference", commune=code_insee, culture=culture, horizon=horizon),
        courbe=courbe, svg=affichage.courbe_svg(courbe), jour=jour, stades=stades,
        modeles=lire("detail_par_modele", commune=code_insee, culture=culture, horizon=horizon),
        climat=lire("resume_climat", commune=code_insee),
        precision=un("precision_culture", culture=culture),
        lieu=un("precision_commune", commune=code_insee, culture=culture),
        culture_nom=_nom_culture(cultures, culture))


@main_bp.route("/culture/<int:id_culture>")
def culture(id_culture):
    cu = un("culture", culture=id_culture)
    if cu is None:
        abort(404)
    stades = _stades_avec_regles(lire("fiche_culture", culture=id_culture))
    return render_template("main/culture.html", cu=cu, stades=stades,
                           precision=un("precision_culture", culture=id_culture))


@main_bp.route("/sources")
def sources():
    return render_template("main/sources.html", source=current_app.config["SOURCE"])


@main_bp.route("/confidentialite")
def confidentialite():
    return render_template("main/confidentialite.html")


@main_bp.route("/api/health")
def health():
    return jsonify({"status": "ok", "message": "API operationnelle"})
