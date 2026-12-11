"""Mise en forme des faits pour l'affichage (contratInterface §7.1) : libellés, périodes de l'année, fourchettes."""
from __future__ import annotations

from datetime import date, timedelta

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
# Jamais la couleur seule : libellé + icône + couleur (contrat §7.1)
VERDICTS = {
    "VIABLE": ("Viable", "✔", "viable"),
    "A_RISQUE": ("À risque", "⚠", "risque"),
    "NON_VIABLE": ("Non viable, même au meilleur moment", "✖", "non-viable"),
    "NON_EVALUABLE": ("Non évaluable (données insuffisantes)", "?", "non-evaluable"),
}
FAMILLES = {"FROID": "froid", "CHALEUR": "chaleur", "EAU": "eau", "CYCLE": "cycle trop long"}


def periode_annee(jour) -> str:
    """Jour de l'année (1..366) en « début / mi- / fin <mois> » : jamais une date seule."""
    if jour is None:
        return "—"
    d = date(2001, 1, 1) + timedelta(days=int(jour) - 1)
    partie = "début" if d.day <= 10 else "mi-" if d.day <= 20 else "fin"
    return f"{partie}{'' if partie == 'mi-' else ' '}{MOIS[d.month - 1]}"


def fenetre(debut, fin) -> str:
    if debut is None or fin is None:
        return "aucune"
    a, b = periode_annee(debut), periode_annee(fin)
    return a if a == b else f"de {a} à {b}"


def fourchette(a, b, unite="") -> str:
    if a is None:
        return "—"
    a, b = round(float(a)), round(float(b))
    return f"{a}{unite}" if a == b else f"{a} à {b}{unite}"


def verdict(code, champ=0):
    return VERDICTS.get(code or "NON_EVALUABLE", VERDICTS["NON_EVALUABLE"])[champ]


def enregistrer(app) -> None:
    app.jinja_env.filters.update(
        periode_annee=periode_annee, verdict_libelle=lambda c: verdict(c, 0),
        verdict_icone=lambda c: verdict(c, 1), verdict_classe=lambda c: verdict(c, 2),
        famille=lambda f: FAMILLES.get(f, f or ""))
    app.jinja_env.globals.update(fenetre=fenetre, fourchette=fourchette)


def courbe_svg(points: list[dict], largeur=640, hauteur=220, marge=36) -> dict:
    """Coordonnées SVG de la courbe score / date de semis : médiane (ligne) et fourchette (bande)."""
    pts = [p for p in points if p["score_median"] is not None]
    if not pts:
        return {}
    j0, j1 = pts[0]["jour_semis"], pts[-1]["jour_semis"]
    portee = max(1, j1 - j0)
    x = lambda j: marge + (j - j0) * (largeur - 2 * marge) / portee            # noqa: E731
    y = lambda s: hauteur - marge - float(s) * (hauteur - 2 * marge) / 100     # noqa: E731
    haut = [f"{x(p['jour_semis']):.1f},{y(p['score_max']):.1f}" for p in pts]
    bas = [f"{x(p['jour_semis']):.1f},{y(p['score_min']):.1f}" for p in reversed(pts)]
    return {
        "largeur": largeur, "hauteur": hauteur, "marge": marge,
        "bande": " ".join(haut + bas),
        "ligne": " ".join(f"{x(p['jour_semis']):.1f},{y(p['score_median']):.1f}" for p in pts),
        "points": [{"x": round(x(p["jour_semis"]), 1), "y": round(y(p["score_median"]), 1),
                    "jour": p["jour_semis"], "periode": periode_annee(p["jour_semis"]),
                    "median": round(float(p["score_median"])),
                    "min": round(float(p["score_min"])), "max": round(float(p["score_max"]))} for p in pts],
        "seuils": [{"y": round(y(s), 1), "s": s} for s in (50, 80)],
        "graduations": _graduations(pts, x),
    }


def _graduations(pts, x) -> list[dict]:
    """Une graduation par période de l'année (début, mi-, fin de mois), sans répéter la même."""
    out, vu = [], set()
    for p in pts:
        t = periode_annee(p["jour_semis"])
        if t not in vu:
            vu.add(t)
            out.append({"x": round(x(p["jour_semis"]), 1), "texte": t})
    pas = max(1, -(-len(out) // 6))          # au plus 6 libellés
    return out[::pas]


def carte_svg(communes: list[dict], verdicts: dict[str, dict], largeur=560, hauteur=520, marge=12) -> dict:
    """Projection simple (équirectangulaire corrigée de la latitude) des communes d'un département."""
    if not communes:
        return {}
    import math
    lats = [float(c["lat_centre"]) for c in communes]
    lons = [float(c["lon_centre"]) for c in communes]
    k = math.cos(math.radians(sum(lats) / len(lats)))
    w, h = (max(lons) - min(lons)) * k or 0.01, (max(lats) - min(lats)) or 0.01
    e = min((largeur - 2 * marge) / w, (hauteur - 2 * marge) / h)
    out = []
    for c in communes:
        v = verdicts.get(c["code_insee"], {})
        out.append({"code": c["code_insee"], "nom": c["nom"], "verdict": v.get("verdict", "NON_EVALUABLE"),
                    "x": round(marge + (float(c["lon_centre"]) - min(lons)) * k * e, 1),
                    "y": round(marge + (max(lats) - float(c["lat_centre"])) * e, 1)})
    return {"largeur": round(2 * marge + w * e), "hauteur": round(2 * marge + h * e), "communes": out}
