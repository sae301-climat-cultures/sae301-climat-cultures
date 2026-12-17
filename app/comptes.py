"""Comptes et favoris (décision D19 du 04/12/2026), selon docs/conception/rgpd.md.

L'application reste entièrement utilisable sans compte ; le compte ne sert qu'à retrouver ses favoris.
Mot de passe : argon2id ; longueur selon la recommandation CNIL (délibération 2022-100, 80 bits d'entropie :
12 caractères avec majuscules, minuscules, chiffres et caractères spéciaux, ou 14 sans caractère spécial).
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import secrets
from datetime import timedelta
from functools import wraps

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for,
                   Response)
from sqlalchemy import text

from app.db import moteur, un

log = logging.getLogger(__name__)
bp = Blueprint("compte", __name__, url_prefix="/compte")
HACHEUR = PasswordHasher()                     # argon2id, paramètres par défaut de argon2-cffi (RFC 9106)
MESSAGE_ECHEC = "E-mail ou mot de passe incorrect."
ESSAIS_LIBRES = 5
DUREE_JETON = timedelta(hours=1)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ------------------------------------------------------------------ outils
def _sql(requete: str, **params):
    """Exécute une écriture (ou une lecture des tables du compte) dans sa propre transaction."""
    with moteur().begin() as c:
        c.execute(text("SET LOCAL search_path TO flora"))
        res = c.execute(text(requete), params)
        return [dict(r) for r in res.mappings()] if res.returns_rows else []


def _empreinte(valeur: str) -> str:
    return hashlib.sha256(valeur.encode("utf-8")).hexdigest()


def mot_de_passe_valide(mdp: str) -> bool:
    classes = [bool(re.search(p, mdp)) for p in (r"[a-z]", r"[A-Z]", r"[0-9]", r"[^a-zA-Z0-9]")]
    return (len(mdp) >= 12 and all(classes)) or (len(mdp) >= 14 and all(classes[:3]))


def utilisateur_courant():
    if "utilisateur" not in g:
        uid = session.get("uid")
        if uid is None:                            # visiteur sans compte : aucune requête, aucun cookie
            g.utilisateur = None
            return None
        g.utilisateur = _sql("SELECT id_utilisateur, email FROM utilisateur WHERE id_utilisateur = :u", u=uid)
        g.utilisateur = g.utilisateur[0] if g.utilisateur else None
        if uid and g.utilisateur is None:          # compte supprimé entre-temps
            session.clear()
    return g.utilisateur


def connexion_requise(vue):
    @wraps(vue)
    def enveloppe(*a, **k):
        if utilisateur_courant() is None:
            return redirect(url_for("compte.connexion", suite=request.path))
        return vue(*a, **k)
    return enveloppe


def _ouvrir_session(uid: int) -> None:
    session.clear()                                 # nouvel identifiant de session à la connexion
    session["uid"] = uid
    session.permanent = False


# ------------------------------------------------------------------ inscription, connexion
@bp.route("/inscription", methods=["GET", "POST"])
def inscription():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        mdp = request.form.get("mdp") or ""
        if not EMAIL.match(email) or len(email) > 254:
            flash("Adresse e-mail invalide.", "erreur")
        elif not mot_de_passe_valide(mdp):
            flash("Mot de passe trop faible : 12 caractères avec majuscules, minuscules, chiffres et caractères "
                  "spéciaux, ou 14 caractères avec majuscules, minuscules et chiffres.", "erreur")
        elif mdp != request.form.get("mdp2"):
            flash("Les deux mots de passe diffèrent.", "erreur")
        else:
            lignes = _sql("INSERT INTO utilisateur (email, mdp_hash) VALUES (:e, :h) ON CONFLICT (email) DO NOTHING "
                          "RETURNING id_utilisateur", e=email, h=HACHEUR.hash(mdp))
            if lignes:
                _ouvrir_session(lignes[0]["id_utilisateur"])
                return redirect(url_for("compte.tableau"))
            # même réponse qu'un succès apparent serait trompeuse ; on reste neutre sans confirmer l'existence
            flash("Impossible de créer ce compte avec cette adresse.", "erreur")
    return render_template("compte/inscription.html")


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    suite = request.values.get("suite") or url_for("compte.tableau")
    if not suite.startswith("/") or suite.startswith("//"):
        suite = url_for("compte.tableau")             # pas de redirection vers un autre site
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        cle = _empreinte(email)
        # heure comparée dans PostgreSQL (son now()), jamais avec l'heure locale de Python
        bloque = _sql("SELECT 1 FROM echec_connexion WHERE cle_hash = :c AND n_echecs >= :libres AND now() < "
                      "dernier_echec + make_interval(secs => 30 * power(2, least(n_echecs - :libres, 12)))",
                      c=cle, libres=ESSAIS_LIBRES)
        if bloque:
            _sql("UPDATE echec_connexion SET n_echecs = n_echecs + 1, dernier_echec = now() WHERE cle_hash = :c", c=cle)
            flash("Trop d'essais. Réessayez dans quelques minutes.", "erreur")
            return render_template("compte/connexion.html", suite=suite), 429
        u = _sql("SELECT id_utilisateur, mdp_hash FROM utilisateur WHERE email = :e", e=email)
        ok = False
        try:
            # e-mail inconnu : on vérifie quand même un hash, pour le même temps de réponse
            ok = HACHEUR.verify(u[0]["mdp_hash"] if u else _hash_leurre(), request.form.get("mdp") or "") and bool(u)
        except (VerificationError, InvalidHashError):
            ok = False
        if not ok:
            _sql("INSERT INTO echec_connexion (cle_hash, n_echecs) VALUES (:c, 1) ON CONFLICT (cle_hash) DO UPDATE "
                 "SET n_echecs = echec_connexion.n_echecs + 1, dernier_echec = now()", c=cle)
            flash(MESSAGE_ECHEC, "erreur")
            return render_template("compte/connexion.html", suite=suite), 401
        _sql("DELETE FROM echec_connexion WHERE cle_hash = :c", c=cle)
        _sql("UPDATE utilisateur SET derniere_connexion = now() WHERE id_utilisateur = :u", u=u[0]["id_utilisateur"])
        if HACHEUR.check_needs_rehash(u[0]["mdp_hash"]):
            _sql("UPDATE utilisateur SET mdp_hash = :h WHERE id_utilisateur = :u",
                 h=HACHEUR.hash(request.form["mdp"]), u=u[0]["id_utilisateur"])
        _ouvrir_session(u[0]["id_utilisateur"])
        return redirect(suite)
    return render_template("compte/connexion.html", suite=suite)


_LEURRE = []


def _hash_leurre() -> str:
    if not _LEURRE:
        _LEURRE.append(HACHEUR.hash(secrets.token_urlsafe(16)))
    return _LEURRE[0]


@bp.route("/deconnexion", methods=["POST"])
def deconnexion():
    session.clear()
    return redirect(url_for("main.accueil"))


# ------------------------------------------------------------------ mot de passe oublié
@bp.route("/mot-de-passe-oublie", methods=["GET", "POST"])
def oubli():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        u = _sql("SELECT id_utilisateur FROM utilisateur WHERE email = :e", e=email)
        if u:
            jeton = secrets.token_urlsafe(32)
            _sql("DELETE FROM reinitialisation WHERE id_utilisateur = :u OR expire_le < now()", u=u[0]["id_utilisateur"])
            _sql("INSERT INTO reinitialisation VALUES (:h, :u, now() + make_interval(secs => :d))",
                 h=_empreinte(jeton), u=u[0]["id_utilisateur"], d=DUREE_JETON.total_seconds())
            envoyer_lien(email, url_for("compte.reinitialiser", jeton=jeton, _external=True))
        flash("Si un compte existe pour cette adresse, un lien valable une heure vient d'être envoyé.", "info")
        return redirect(url_for("compte.connexion"))
    return render_template("compte/oubli.html")


def envoyer_lien(email: str, lien: str) -> None:
    """Envoi de l'e-mail de réinitialisation. Pas de serveur d'envoi branché : en développement, le lien est remis
    à la fonction `ENVOI_LIEN` de la configuration (les tests la remplacent), jamais journalisé en production."""
    envoi = current_app.config.get("ENVOI_LIEN")
    if envoi:
        envoi(email, lien)
    elif current_app.debug:
        log.warning("Lien de réinitialisation (développement seulement) : %s", lien)


@bp.route("/reinitialiser/<jeton>", methods=["GET", "POST"])
def reinitialiser(jeton):
    ligne = _sql("SELECT id_utilisateur FROM reinitialisation WHERE jeton_hash = :h AND expire_le > now()",
                 h=_empreinte(jeton))
    if not ligne:
        flash("Lien invalide ou expiré.", "erreur")
        return redirect(url_for("compte.oubli"))
    if request.method == "POST":
        mdp = request.form.get("mdp") or ""
        if not mot_de_passe_valide(mdp) or mdp != request.form.get("mdp2"):
            flash("Mot de passe trop faible ou différent de sa confirmation.", "erreur")
        else:
            uid = ligne[0]["id_utilisateur"]
            # usage unique : le jeton est supprimé dans la même transaction que le changement
            with moteur().begin() as c:
                c.execute(text("SET LOCAL search_path TO flora"))
                n = c.execute(text("DELETE FROM reinitialisation WHERE jeton_hash = :h"), {"h": _empreinte(jeton)})
                if n.rowcount != 1:
                    abort(400)
                c.execute(text("UPDATE utilisateur SET mdp_hash = :m WHERE id_utilisateur = :u"),
                          {"m": HACHEUR.hash(mdp), "u": uid})
            flash("Mot de passe changé. Vous pouvez vous connecter.", "info")
            return redirect(url_for("compte.connexion"))
    return render_template("compte/reinitialiser.html")


# ------------------------------------------------------------------ espace personnel
@bp.route("/")
@connexion_requise
def tableau():
    favoris = _sql("""SELECT v.id_vue, f.nom, f.date_ajout, v.code_insee, c.nom AS commune, cu.nom AS culture,
                             h.libelle AS periode, v.id_culture, v.id_horizon, v.resultat
                      FROM favori f JOIN vue_partagee v USING (id_vue)
                      JOIN dim_commune c USING (code_insee) JOIN dim_culture cu ON cu.id_culture = v.id_culture
                      JOIN dim_horizon h ON h.id_horizon = v.id_horizon
                      WHERE f.id_utilisateur = :u ORDER BY f.date_ajout DESC""",
                   u=utilisateur_courant()["id_utilisateur"])
    return render_template("compte/tableau.html", favoris=favoris)


@bp.route("/favori", methods=["POST"])
@connexion_requise
def ajouter_favori():
    code, culture, horizon = request.form.get("commune"), request.form.get("culture", type=int), \
        request.form.get("horizon", type=int)
    src, scen = current_app.config["SOURCE"], current_app.config["SCENARIO"]
    detail = un("detail_commune", commune=code, culture=culture, horizon=horizon)
    if detail is None:
        abort(404)
    resultat = {k: (float(v) if hasattr(v, "is_finite") else v) for k, v in detail.items()
                if k in ("verdict", "n_modeles_accord", "n_modeles", "score_min", "score_max", "fenetre_min_debut",
                         "fenetre_max_fin", "stade_bloquant", "famille_bloquante")}
    vue = _sql("""INSERT INTO vue_partagee (code_insee, id_culture, id_horizon, source_donnees, scenario, resultat)
                  VALUES (:c, :cu, :h, :s, :sc, CAST(:r AS jsonb))
                  ON CONFLICT (code_insee, id_culture, id_horizon, source_donnees, scenario)
                  DO UPDATE SET resultat = EXCLUDED.resultat, date_calcul = now()
                  RETURNING id_vue""", c=code, cu=culture, h=horizon, s=src, sc=scen, r=json.dumps(resultat))
    nom = (request.form.get("nom") or "").strip()[:80] or None
    _sql("INSERT INTO favori (id_utilisateur, id_vue, nom) VALUES (:u, :v, :n) ON CONFLICT DO NOTHING",
         u=utilisateur_courant()["id_utilisateur"], v=vue[0]["id_vue"], n=nom)
    flash("Ajouté à vos favoris.", "info")
    return redirect(url_for("main.commune", code_insee=code, culture=culture, horizon=horizon))


@bp.route("/favori/<int:id_vue>/supprimer", methods=["POST"])
@connexion_requise
def supprimer_favori(id_vue):
    _sql("DELETE FROM favori WHERE id_utilisateur = :u AND id_vue = :v", u=utilisateur_courant()["id_utilisateur"],
         v=id_vue)
    return redirect(url_for("compte.tableau"))


@bp.route("/export")
@connexion_requise
def export():
    """Droit d'accès et de portabilité (rgpd.md §6) : e-mail, dates et favoris ; ni empreinte ni jeton."""
    uid = utilisateur_courant()["id_utilisateur"]
    u = _sql("SELECT email, date_creation, derniere_connexion FROM utilisateur WHERE id_utilisateur = :u", u=uid)[0]
    fav = _sql("""SELECT f.nom, f.date_ajout, v.code_insee, c.nom AS commune, cu.nom AS culture, h.libelle AS periode,
                         v.source_donnees, v.scenario FROM favori f JOIN vue_partagee v USING (id_vue)
                  JOIN dim_commune c USING (code_insee)
                  JOIN dim_culture cu ON cu.id_culture = v.id_culture JOIN dim_horizon h ON h.id_horizon = v.id_horizon
                  WHERE f.id_utilisateur = :u ORDER BY f.date_ajout""", u=uid)
    donnees = {"email": u["email"], "date_creation": u["date_creation"], "derniere_connexion": u["derniere_connexion"],
               "favoris": fav}
    return Response(json.dumps(donnees, default=str, ensure_ascii=False, indent=2), mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=flora2050-mes-donnees.json"})


@bp.route("/email", methods=["POST"])
@connexion_requise
def changer_email():
    uid = utilisateur_courant()["id_utilisateur"]
    if not _mdp_correct(uid, request.form.get("mdp")):
        flash(MESSAGE_ECHEC, "erreur")
        return redirect(url_for("compte.tableau"))
    email = (request.form.get("email") or "").strip().lower()
    if not EMAIL.match(email):
        flash("Adresse e-mail invalide.", "erreur")
    elif _sql("UPDATE utilisateur SET email = :e WHERE id_utilisateur = :u AND NOT EXISTS "
              "(SELECT 1 FROM utilisateur WHERE email = :e) RETURNING 1", e=email, u=uid):
        flash("Adresse modifiée.", "info")
    else:
        flash("Impossible d'utiliser cette adresse.", "erreur")
    return redirect(url_for("compte.tableau"))


@bp.route("/mot-de-passe", methods=["POST"])
@connexion_requise
def changer_mdp():
    uid = utilisateur_courant()["id_utilisateur"]
    nouveau = request.form.get("nouveau") or ""
    if not _mdp_correct(uid, request.form.get("mdp")):
        flash(MESSAGE_ECHEC, "erreur")
    elif not mot_de_passe_valide(nouveau) or nouveau != request.form.get("nouveau2"):
        flash("Nouveau mot de passe trop faible ou différent de sa confirmation.", "erreur")
    else:
        _sql("UPDATE utilisateur SET mdp_hash = :h WHERE id_utilisateur = :u", h=HACHEUR.hash(nouveau), u=uid)
        _sql("DELETE FROM reinitialisation WHERE id_utilisateur = :u", u=uid)
        flash("Mot de passe modifié.", "info")
    return redirect(url_for("compte.tableau"))


@bp.route("/supprimer", methods=["POST"])
@connexion_requise
def supprimer():
    """Effacement immédiat et définitif : compte, favoris et jetons par cascade ; les vues partagées restent."""
    uid = utilisateur_courant()["id_utilisateur"]
    if not _mdp_correct(uid, request.form.get("mdp")):
        flash(MESSAGE_ECHEC, "erreur")
        return redirect(url_for("compte.tableau"))
    _sql("DELETE FROM utilisateur WHERE id_utilisateur = :u", u=uid)
    session.clear()
    flash("Votre compte et vos favoris sont supprimés.", "info")
    return redirect(url_for("main.accueil"))


def _mdp_correct(uid: int, mdp: str | None) -> bool:
    u = _sql("SELECT mdp_hash FROM utilisateur WHERE id_utilisateur = :u", u=uid)
    try:
        return bool(u) and HACHEUR.verify(u[0]["mdp_hash"], mdp or "")
    except (VerificationError, InvalidHashError):
        return False


def supprimer_inactifs(annees: int = 2) -> int:
    """Comptes sans connexion depuis `annees` ans (rgpd.md §7), à lancer à la main : flask --app ... comptes-inactifs.
    L'e-mail de prévenance 30 jours avant n'est pas branché (pas de serveur d'envoi)."""
    return len(_sql("DELETE FROM utilisateur WHERE coalesce(derniere_connexion, date_creation) "
                    "< now() - make_interval(years => :a) RETURNING 1", a=annees))
