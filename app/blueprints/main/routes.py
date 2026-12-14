"""Pages du MVP (décision D18 du 04/12/2026) : accueil et recherche, carte du département, fiche commune
(couches 1 et 2), fiche culture avec ses sources, sources et licences."""
from flask import abort, current_app, jsonify, redirect, render_template, request, url_for

from app import affichage
from app.blueprints.main import main_bp
from app.db import lire, un


def _choix():
    """Culture et période demandées, sinon les premières proposées (période par défaut : 2021-2050)."""
    cultures = lire("liste_cultures")
    horizons = lire("liste_horizons")
    culture = request.args.get("culture", type=int) or (cultures[0]["id_culture"] if cultures else None)
    defaut = next((h["id_horizon"] for h in horizons if h["libelle"] == "2021-2050"),
                  horizons[0]["id_horizon"] if horizons else None)
    horizon = request.args.get("horizon", type=int) or defaut
    return cultures, horizons, culture, horizon


@main_bp.route("/")
def accueil():
    q = (request.args.get("q") or "").strip()
    resultats = lire("recherche_communes", debut_nom=q) if len(q) >= 2 else []
    if len(resultats) == 1:
        return redirect(url_for("main.commune", code_insee=resultats[0]["code_insee"]))
    return render_template("main/index.html", q=q, resultats=resultats, cultures=lire("liste_cultures"))


@main_bp.route("/api/communes")
def api_communes():
    q = (request.args.get("q") or "").strip()
    return jsonify(lire("recherche_communes", debut_nom=q) if len(q) >= 2 else [])


@main_bp.route("/departement/<dept>")
def departement(dept):
    cultures, horizons, culture, horizon = _choix()
    communes = lire("points_departement", dept=dept)
    if not communes:
        abort(404)
    verdicts = {v["code_insee"]: v for v in lire("carte_communes", dept=dept, culture=culture, horizon=horizon)}
    return render_template("main/departement.html", dept=dept, cultures=cultures, horizons=horizons,
                           culture=culture, horizon=horizon, carte=affichage.carte_svg(communes, verdicts),
                           lignes=sorted(verdicts.values(), key=lambda v: v["nom"]),
                           repartition=lire("repartition_departement", dept=dept, culture=culture, horizon=horizon))


@main_bp.route("/commune/<code_insee>")
def commune(code_insee):
    cultures, horizons, culture, horizon = _choix()
    c = un("commune", commune=code_insee)
    if c is None:
        abort(404)
    p = dict(commune=code_insee, culture=culture, horizon=horizon)
    courbe = lire("courbe_semis", **p)
    jour = request.args.get("semis", type=int)
    if jour is None and courbe:
        jour = max((x for x in courbe if x["score_median"] is not None),
                   key=lambda x: x["score_median"], default=courbe[0])["jour_semis"]
    return render_template(
        "main/commune.html", c=c, cultures=cultures, horizons=horizons, culture=culture, horizon=horizon,
        bilan=lire("bilan_commune", commune=code_insee, horizon=horizon),
        detail=un("detail_commune", **p), evolution=lire("evolution_reference", **p),
        courbe=courbe, svg=affichage.courbe_svg(courbe), jour=jour,
        stades=lire("deroule_stades", jour_semis=jour, **p) if jour else [],
        modeles=lire("detail_par_modele", **p), climat=lire("resume_climat", commune=code_insee),
        precision=un("precision_culture", culture=culture),
        lieu=un("precision_commune", commune=code_insee, culture=culture),
        culture_nom=next((x["nom"] for x in cultures if x["id_culture"] == culture), ""))


@main_bp.route("/culture/<int:id_culture>")
def culture(id_culture):
    cu = un("culture", culture=id_culture)
    if cu is None:
        abort(404)
    lignes = lire("fiche_culture", culture=id_culture)
    stades = []
    for l in lignes:
        if not stades or stades[-1]["ordre"] != l["ordre"]:
            stades.append({k: l[k] for k in ("ordre", "nom_stade", "bbch_debut", "bbch_fin", "dj_passage")} |
                          {"regles": []})
        if l["code"]:
            stades[-1]["regles"].append(l)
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
