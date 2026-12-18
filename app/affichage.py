"""Mise en forme des faits pour l'affichage (contratInterface §7.1) : libellés, périodes de l'année, fourchettes,
coordonnées des dessins SVG (courbe de semis, carte du département)."""
import math
from datetime import date, timedelta

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]

# Un verdict ne s'affiche jamais par la couleur seule : libellé, icône et couleur (contrat §7.1).
# Chaque entrée : (libellé, icône, classe CSS).
VERDICTS = {
    "VIABLE": ("Viable", "✔", "viable"),
    "A_RISQUE": ("À risque", "⚠", "risque"),
    "NON_VIABLE": ("Non viable, même au meilleur moment", "✖", "non-viable"),
    "NON_EVALUABLE": ("Non évaluable (données insuffisantes)", "?", "non-evaluable"),
}
FAMILLES = {"FROID": "froid", "CHALEUR": "chaleur", "EAU": "eau", "CYCLE": "cycle trop long"}

# Badge de fiabilité (contrat §7.3, calcul-indicateurs.md §6) : il ne dépend que de la durée de la période, en années.
# Chaque entrée : (durée minimale, code, libellé, explication). On les lit dans l'ordre.
FIABILITES = [
    (30, "robuste", "Robuste", "statistique sur au moins 30 campagnes : c'est le résultat de référence"),
    (10, "indicatif", "Indicatif", "statistique sur 10 à 29 campagnes : le hasard pèse"),
    (2, "fragile", "Fragile", "statistique sur 2 à 9 campagnes : à lire comme une tendance, pas comme un résultat"),
    (0, "illustration", "Illustration", "une saison simulée n'est pas une prévision de cette année-là"),
]
DUREES_TYPE = {"TRENTENAIRE": 30, "DECENNAL": 10, "QUINQUENNAL": 5}

# Ce qu'on affiche quand une valeur manque.
VIDE = "-"


# ------------------------------------------------------------------ libellés
def periode_annee(jour):
    """Jour de l'année (1 à 366) écrit « début mars », « mi-mars » ou « fin mars » : jamais une date seule."""
    if jour is None:
        return VIDE
    # 2001 n'est pas bissextile : le jour 60 est le 1er mars.
    d = date(2001, 1, 1) + timedelta(days=int(jour) - 1)
    mois = MOIS[d.month - 1]
    if d.day <= 10:
        return "début " + mois
    if d.day <= 20:
        return "mi-" + mois
    return "fin " + mois


def fenetre(debut, fin):
    """Fenêtre de semis en toutes lettres : « de début octobre à fin novembre »."""
    if debut is None or fin is None:
        return "aucune"
    texte_debut = periode_annee(debut)
    texte_fin = periode_annee(fin)
    if texte_debut == texte_fin:
        return texte_debut
    return "de " + texte_debut + " à " + texte_fin


def fourchette(a, b, unite=""):
    """Fourchette arrondie « 66 à 95 » ; une seule valeur si les deux bornes sont égales."""
    if a is None:
        return VIDE
    bas = round(float(a))
    haut = round(float(b))
    if bas == haut:
        return f"{bas}{unite}"
    return f"{bas} à {haut}{unite}"


def verdict(code, champ=0):
    """Un champ de VERDICTS (0 libellé, 1 icône, 2 classe) ; un code vide ou inconnu vaut NON_EVALUABLE."""
    if not code or code not in VERDICTS:
        code = "NON_EVALUABLE"
    return VERDICTS[code][champ]


def verdict_libelle(code):
    return verdict(code, 0)


def verdict_icone(code):
    return verdict(code, 1)


def verdict_classe(code):
    return verdict(code, 2)


def famille(code):
    """Nom lisible d'une famille de règles (froid, chaleur…) ; le code tel quel s'il est inconnu."""
    if code in FAMILLES:
        return FAMILLES[code]
    if code:
        return code
    return ""


def duree_annees(horizon):
    """Durée d'une période en années : bornes de dim_horizon, sinon son type. None si inconnue."""
    if not horizon:
        return None
    debut = horizon.get("annee_debut")
    fin = horizon.get("annee_fin")
    if debut is not None and fin is not None:
        return int(fin) - int(debut) + 1
    return DUREES_TYPE.get(horizon.get("type_periode"))


def fiabilite(horizon):
    """Badge de fiabilité d'une période (ligne de dim_horizon) : code, libellé, durée, explication."""
    annees = duree_annees(horizon)
    if annees is None:
        return None
    for minimum, code, libelle, explication in FIABILITES:
        if annees >= minimum:
            return {"code": code, "libelle": libelle, "annees": annees, "explication": explication}
    return None


def enregistrer(app):
    """Rend ces fonctions utilisables dans les gabarits Jinja (filtres et fonctions globales)."""
    app.jinja_env.filters["periode_annee"] = periode_annee
    app.jinja_env.filters["verdict_libelle"] = verdict_libelle
    app.jinja_env.filters["verdict_icone"] = verdict_icone
    app.jinja_env.filters["verdict_classe"] = verdict_classe
    app.jinja_env.filters["famille"] = famille
    app.jinja_env.globals["fenetre"] = fenetre
    app.jinja_env.globals["fourchette"] = fourchette
    app.jinja_env.globals["fiabilite"] = fiabilite


# ------------------------------------------------------------------ courbe score / date de semis
class _Repere:
    """Passe d'un jour de semis et d'un score (0 à 100) aux coordonnées du dessin."""

    def __init__(self, premier_jour, dernier_jour, largeur, hauteur, marge):
        self.premier_jour = premier_jour
        self.portee = max(1, dernier_jour - premier_jour)
        self.largeur = largeur
        self.hauteur = hauteur
        self.marge = marge

    def x(self, jour):
        return self.marge + (jour - self.premier_jour) * (self.largeur - 2 * self.marge) / self.portee

    def y(self, score):
        # Le score 100 est en haut : on part du bas du dessin.
        return self.hauteur - self.marge - float(score) * (self.hauteur - 2 * self.marge) / 100


def courbe_svg(points, largeur=640, hauteur=220, marge=36):
    """Coordonnées SVG de la courbe score / date de semis : médiane (ligne) et fourchette (bande).

    points : lignes de la requête courbe_semis (jour_semis, score_median, score_min, score_max).
    Retour : dictionnaire lu par le gabarit, vide s'il n'y a aucun score.
    """
    avec_score = []
    for p in points:
        if p["score_median"] is not None:
            avec_score.append(p)
    if not avec_score:
        return {}

    repere = _Repere(avec_score[0]["jour_semis"], avec_score[-1]["jour_semis"], largeur, hauteur, marge)

    # La bande : on suit le score max de gauche à droite, puis le score min de droite à gauche.
    contour = []
    for p in avec_score:
        contour.append(f"{repere.x(p['jour_semis']):.1f},{repere.y(p['score_max']):.1f}")
    for p in reversed(avec_score):
        contour.append(f"{repere.x(p['jour_semis']):.1f},{repere.y(p['score_min']):.1f}")

    ligne = []
    reperes_points = []
    for p in avec_score:
        ligne.append(f"{repere.x(p['jour_semis']):.1f},{repere.y(p['score_median']):.1f}")
        reperes_points.append({
            "x": round(repere.x(p["jour_semis"]), 1),
            "y": round(repere.y(p["score_median"]), 1),
            "jour": p["jour_semis"],
            "periode": periode_annee(p["jour_semis"]),
            "median": round(float(p["score_median"])),
            "min": round(float(p["score_min"])),
            "max": round(float(p["score_max"])),
        })

    # Lignes des seuils de verdict : 50 (à risque) et 80 (viable).
    seuils = []
    for score in (50, 80):
        seuils.append({"y": round(repere.y(score), 1), "s": score})

    return {
        "largeur": largeur,
        "hauteur": hauteur,
        "marge": marge,
        "bande": " ".join(contour),
        "ligne": " ".join(ligne),
        "points": reperes_points,
        "seuils": seuils,
        "graduations": _graduations(avec_score, repere),
    }


def _graduations(points, repere):
    """Une graduation par période de l'année (début, mi-, fin de mois), sans répéter la même, 6 au plus."""
    graduations = []
    deja_vues = set()
    for p in points:
        texte = periode_annee(p["jour_semis"])
        if texte not in deja_vues:
            deja_vues.add(texte)
            graduations.append({"x": round(repere.x(p["jour_semis"]), 1), "texte": texte})
    # Au-delà de 6, on n'en garde qu'une sur « pas » (division arrondie au-dessus).
    pas = max(1, math.ceil(len(graduations) / 6))
    gardees = []
    for i in range(0, len(graduations), pas):
        gardees.append(graduations[i])
    return gardees


# ------------------------------------------------------------------ carte du département
def carte_svg(communes, verdicts, largeur=560, hauteur=520, marge=12):
    """Place les communes d'un département sur un dessin, avec leur verdict.

    Projection simple : longitude et latitude en coordonnées, la longitude étant resserrée selon la
    latitude moyenne (cos), pour que le département ne soit pas étiré.
    communes : lignes de points_departement ; verdicts : {code_insee: ligne de carte_communes}.
    """
    if not communes:
        return {}
    lats = []
    lons = []
    for c in communes:
        lats.append(float(c["lat_centre"]))
        lons.append(float(c["lon_centre"]))
    resserrement = math.cos(math.radians(sum(lats) / len(lats)))

    # Taille du département en degrés ; 0,01 évite une division par zéro pour une seule commune.
    largeur_deg = (max(lons) - min(lons)) * resserrement
    if largeur_deg == 0:
        largeur_deg = 0.01
    hauteur_deg = max(lats) - min(lats)
    if hauteur_deg == 0:
        hauteur_deg = 0.01
    echelle = min((largeur - 2 * marge) / largeur_deg, (hauteur - 2 * marge) / hauteur_deg)

    places = []
    for c in communes:
        v = verdicts.get(c["code_insee"], {})
        places.append({
            "code": c["code_insee"],
            "nom": c["nom"],
            "verdict": v.get("verdict", "NON_EVALUABLE"),
            "x": round(marge + (float(c["lon_centre"]) - min(lons)) * resserrement * echelle, 1),
            # Le nord est en haut : on part de la latitude la plus haute.
            "y": round(marge + (max(lats) - float(c["lat_centre"])) * echelle, 1),
        })
    return {
        "largeur": round(2 * marge + largeur_deg * echelle),
        "hauteur": round(2 * marge + hauteur_deg * echelle),
        "communes": places,
    }
