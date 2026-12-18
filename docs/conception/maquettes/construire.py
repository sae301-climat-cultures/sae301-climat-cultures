"""Construit les maquettes IHM (HTML) à partir du site en ligne, puis les annote.

    python docs/conception/maquettes/construire.py [URL du site]

Chaque écran est la page réelle servie par l'application (même gabarit Jinja, même feuille de style), enregistrée
telle quelle : la maquette est donc réalisable avec l'architecture retenue, puisqu'elle en sort. Le script remplace
les liens internes par les fichiers de maquette, retire les jetons CSRF, ajoute des repères numérotés et un panneau
de notes (rôle de l'écran, données, navigation, accessibilité, évolutions prévues).
L'écran « Mon compte » demande une connexion : il est rendu depuis son gabarit avec un compte fictif.
"""
import re
import shutil
import sys
import urllib.request
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[2]
# Le site à copier : celui donné en argument, sinon le site déployé.
SITE = "https://sae301-climat.alwaysdata.net"
if len(sys.argv) > 1:
    SITE = sys.argv[1]
SITE = SITE.rstrip("/")

# (fichier, chemin sur le site, code écran, titre)
ECRANS = [
    ("E01-accueil.html", "/", "E01", "Accueil et recherche"),
    ("E01b-resultats.html", "/?q=Mel", "E01b", "Résultats de recherche"),
    ("E02-departement.html", "/departement/77?culture=1&horizon=6", "E02", "Département"),
    ("E03-commune.html", "/commune/77288?culture=1&horizon=6&semis=288", "E03", "Fiche commune"),
    ("E04-culture.html", "/culture/1", "E04", "Fiche culture"),
    ("E05-sources.html", "/sources", "E05", "Sources et licences"),
    ("E06-connexion.html", "/compte/connexion", "E06", "Connexion"),
    ("E06b-inscription.html", "/compte/inscription", "E06b", "Inscription"),
    ("E06c-oubli.html", "/compte/mot-de-passe-oublie", "E06c", "Mot de passe oublié"),
    ("E07-compte.html", None, "E07", "Mon compte"),
    ("E08-confidentialite.html", "/confidentialite", "E08", "Confidentialité"),
]

LIENS = [  # (motif du chemin, fichier de maquette)
    (r"^/\?q=", "E01b-resultats.html"), (r"^/$", "E01-accueil.html"), (r"^/departement/", "E02-departement.html"),
    (r"^/commune/", "E03-commune.html"), (r"^/culture/", "E04-culture.html"), (r"^/sources", "E05-sources.html"),
    (r"^/compte/connexion", "E06-connexion.html"), (r"^/compte/inscription", "E06b-inscription.html"),
    (r"^/compte/mot-de-passe-oublie", "E06c-oubli.html"), (r"^/compte/?$", "E07-compte.html"),
    (r"^/confidentialite", "E08-confidentialite.html"), (r"^\?culture=", "E03-commune.html#t-stades"),
]

# Repères : (texte juste avant lequel le numéro est posé, numéro). Notes : (numéro, titre, texte).
NOTES = {
    "E01": ([('<form class="recherche"', 1), ('<h2>Cultures étudiées', 2), ('<a class="evitement"', 3)], [
        (1, "Recherche", "Un seul champ : nom ou code INSEE, 2 caractères au moins. Requête <code>recherche_commune</code> "
            "(préfixe, sans joker). Un seul résultat mène directement à la fiche commune (redirection 302)."),
        (2, "Entrée par la culture", "Les cultures du référentiel, avec la saison de semis. Une culture dont les seuils "
            "sont en relecture porte l'étiquette « référentiel en relecture »."),
        (3, "Accessibilité", "Lien d'évitement « Aller au contenu » (visible au clavier), libellé lié au champ, "
            "<code>role=\"search\"</code>, langue <code>fr</code>."),
        (None, "Navigation", "En-tête commun à tous les écrans : Rechercher une commune · Sources et licences · Se connecter "
            "(ou Mon compte). Pied de page : « projection, pas prévision », licence Open-Meteo, lien Confidentialité."),
    ]),
    "E01b": ([('<ul class="resultats"', 1)], [
        (1, "Résultats", "Nom, département et code INSEE ; deux sorties par ligne : la fiche commune ou la carte du "
            "département. Aucun résultat : message annoncé aux lecteurs d'écran (<code>role=\"status\"</code>)."),
    ]),
    "E02": ([('<form class="choix"', 1), ('<span class="fiabilite', 2), ('<h2 id="t-rep"', 3), ('<h2 id="t-carte"', 4),
             ('<h2 id="t-tab"', 5)], [
        (1, "Formulaire culture / période", "Deux listes et un bouton. Les choix restent dans l'URL "
            "(<code>?culture=1&amp;horizon=6</code>) : la vue se partage et se met en favori."),
        (2, "Badge de fiabilité", "Selon la durée de la période (contrat §7.3) : Robuste, Indicatif, Fragile, "
            "Illustration. Neutre en couleur pour ne pas se confondre avec le verdict ; le trait double le libellé."),
        (3, "Répartition", "Part des communes par verdict. Pas de moyenne de scores : chaque commune garde le verdict "
            "voté par les modèles."),
        (4, "Carte", "Un point par commune, coloré par verdict, lien vers la fiche. Couleur jamais seule : le libellé "
            "est au survol et dans le tableau qui suit, qui porte le même contenu."),
        (5, "Tableau des communes", "Verdict, modèles d'accord, <strong>fourchette</strong> du meilleur score entre "
            "modèles. Alternative textuelle complète à la carte."),
    ]),
    "E03": ([('<p class="fil"', 1), ('<form class="choix"', 2), ('<h2 id="t-bilan"', 3), ('<p class="grand"', 4),
             ('<ul class="faits"', 5), ('<h2 id="t-evol"', 6), ('<h2 id="t-courbe"', 7), ('<h2 id="t-stades"', 8),
             ('<details>', 9), ('<h2 id="t-climat"', 10)], [
        (1, "Fil d'Ariane", "Retour au département avec la même culture et la même période."),
        (2, "Choix", "Culture et période, comme sur E02 ; l'URL garde les choix."),
        (3, "Bilan toutes cultures", "Couche 0 : un coup d'œil sur toutes les cultures de la commune."),
        (4, "Verdict + fiabilité", "Couche 1 : le verdict (couleur, icône et mot) et le badge de fiabilité. La phrase "
            "d'accord entre modèles est au survol et en texte masqué pour les lecteurs d'écran."),
        (5, "La fourchette (incertitude)", "Accord des modèles (n sur 7), meilleur score <strong>de … à …</strong> "
            "selon le modèle, fenêtre de semis, part des saisons récoltées, ce qui bloque. On montre une fourchette, "
            "jamais un chiffre seul."),
        (6, "Évolution", "Même lecture pour chaque période, la référence en premier."),
        (7, "Courbe score / date de semis", "Ligne = médiane des modèles ; bande = du plus pessimiste au plus "
            "optimiste ; pointillés = seuils 50 et 80. Chaque point est un lien vers le déroulé de ce semis. "
            "<code>role=\"img\"</code> + description textuelle."),
        (8, "Déroulé phase par phase", "Couche 2 : chaque stade, sa période, les saisons OK / à risque / critiques / "
            "mortes et la contrainte principale avec son seuil."),
        (9, "Détail par modèle", "Replié par défaut : le résultat de chacun des 7 modèles, pour qui veut vérifier."),
        (10, "Climat de la commune", "Gel, chaleur, pluie : médiane et fourchette entre modèles."),
        (None, "Compte", "Connecté : bouton « Ajouter à mes favoris ». Sinon : lien « Connectez-vous », qui revient ici."),
    ]),
    "E04": ([('<h1>', 1), ('<section class="stade"', 2)], [
        (1, "Fiche culture", "Saison de semis, fenêtre, base et plafond des degrés-jours, source. Bandeau si le "
            "référentiel est en relecture."),
        (2, "Règles par stade", "Chaque contrainte : seuil, tolérance par stade, effet (tue ou pénalise) et lien vers "
            "sa source. C'est la transparence du verdict."),
    ]),
    "E05": ([('<h1>', 1)], [
        (1, "Sources et licences", "Chaque jeu de données, son producteur, sa licence et son usage (CC BY 4.0 pour "
            "Open-Meteo, ODbL pour les contours communaux…). Répond à l'obligation d'attribution."),
    ]),
    "E06": ([('<form', 1)], [
        (1, "Connexion", "E-mail et mot de passe. Même message pour un e-mail inconnu et un mauvais mot de passe ; "
            "6ᵉ essai raté refusé. Jeton CSRF. Lien vers l'inscription et le mot de passe oublié."),
    ]),
    "E06b": ([('<form', 1)], [
        (1, "Inscription", "E-mail et mot de passe, rien d'autre (RGPD : minimisation). Règle du mot de passe affichée "
            "sous le champ (12 caractères variés, ou 14). Rappel : tout le site reste utilisable sans compte."),
    ]),
    "E06c": ([('<form', 1)], [
        (1, "Mot de passe oublié", "Même réponse que l'adresse existe ou non. Lien à usage unique, valable 1 heure."),
    ]),
    "E07": ([('<h2 id="t-fav"', 1), ('<h2 id="t-donnees"', 2)], [
        (1, "Mes favoris", "Chaque favori rouvre la fiche commune avec sa culture et sa période ; verdict au moment de "
            "l'ajout ; bouton Retirer."),
        (2, "Mes données (RGPD)", "Export JSON (droit d'accès et de portabilité), changement d'e-mail et de mot de "
            "passe, suppression immédiate du compte (droit à l'effacement). Actions sensibles repliées et protégées "
            "par le mot de passe actuel."),
    ]),
    "E08": ([('<h1>', 1)], [
        (1, "Confidentialité", "Ce qui est collecté, pourquoi, combien de temps, où (AlwaysData, hébergeur français), et "
            "comment exercer ses droits. Un seul cookie, de session, à la connexion : pas de bandeau."),
    ]),
}

COMPTE_FICTIF = """
<h1>Mon compte</h1>
<p class="discret">exemple@exemple.fr</p>
<section aria-labelledby="t-fav">
  <h2 id="t-fav">Mes favoris</h2>
  <table>
    <thead><tr><th scope="col">Favori</th><th scope="col">Verdict à l'ajout</th><th scope="col">Ajouté le</th><th scope="col"></th></tr></thead>
    <tbody>
      <tr><td><a href="/commune/77288">Melun · Blé tendre d'hiver · 2021-2050</a></td><td><span class="verdict viable"><span aria-hidden="true">✔</span> Viable</span></td><td>11/12/2026</td><td><button class="secondaire" type="button">Retirer</button></td></tr>
      <tr><td><a href="/commune/77288">Melun · Maïs grain · 2041-2070</a></td><td><span class="verdict risque"><span aria-hidden="true">⚠</span> À risque</span></td><td>11/12/2026</td><td><button class="secondaire" type="button">Retirer</button></td></tr>
    </tbody>
  </table>
</section>
<section aria-labelledby="t-donnees">
  <h2 id="t-donnees">Mes données</h2>
  <p><a href="#">Télécharger mes données (JSON)</a> : e-mail, dates et favoris.</p>
  <details><summary>Changer d'adresse e-mail</summary><form class="formulaire"><label>Nouvelle adresse <input type="email"></label><label>Mot de passe actuel <input type="password"></label><button type="button">Changer l'adresse</button></form></details>
  <details><summary>Changer de mot de passe</summary><form class="formulaire"><label>Mot de passe actuel <input type="password"></label><label>Nouveau mot de passe <input type="password" minlength="12"></label><label>Confirmer <input type="password"></label><button type="button">Changer le mot de passe</button></form></details>
  <details open><summary>Supprimer mon compte</summary><form class="formulaire"><p>Suppression immédiate et définitive du compte et des favoris.</p><label>Mot de passe <input type="password"></label><button class="danger" type="button">Supprimer définitivement</button></form></details>
</section>
"""


def lire(chemin):
    with urllib.request.urlopen(SITE + chemin, timeout=60) as r:
        return r.read().decode("utf-8")


def relier(m):
    attr, url = m.group(1), m.group(2).replace("&amp;", "&")
    for motif, fichier in LIENS:
        if re.search(motif, url):
            return f'{attr}="{fichier}"'
    return m.group(0)


def position_ecran(code):
    """Rang de l'écran dans ECRANS (E01 est au rang 0)."""
    for i, ecran in enumerate(ECRANS):
        if ecran[2] == code:
            return i
    raise ValueError("Écran inconnu : " + code)


def annoter(html, code, titre, fichier):
    """Page copiée du site, rendue autonome (liens locaux, sans jeton CSRF) avec le bandeau et les notes."""
    html = html.replace('href="/static/style.css"', 'href="style.css"')
    html = re.sub(r'(href|action)="(/[^"]*|\?[^"]*)"', relier, html)
    html = re.sub(r'<input type="hidden" name="csrf_token" value="[^"]*">', "", html)
    reperes, notes = NOTES[code]
    for avant, n in reperes:
        if avant in html:
            html = html.replace(avant, f'<span class="repere" aria-hidden="true">{n}</span>{avant}', 1)
    # Panneau de notes : une note avec un numéro renvoie au repère du même numéro dans l'écran.
    items = ""
    for n, t, x in notes:
        if n:
            items += f'<li><span class="repere">{n}</span> <strong>{t}</strong><br>{x}</li>'
        else:
            items += f"<li><strong>{t}</strong><br>{x}</li>"

    # Liens vers l'écran précédent et le suivant, sauf au début et à la fin de la liste.
    i = position_ecran(code)
    prec = ""
    if i > 0:
        prec = f'<a href="{ECRANS[i - 1][0]}">← {ECRANS[i - 1][2]}</a>'
    suiv = ""
    if i + 1 < len(ECRANS):
        suiv = f'<a href="{ECRANS[i + 1][0]}">{ECRANS[i + 1][2]} →</a>'
    bandeau = (f'<div class="bandeau-maquette"><a href="index.html">Maquettes IHM</a> · <strong>{code} · {titre}</strong>'
               f'<span>{prec} {suiv}</span></div>')
    panneau = f'<aside class="notes-maquette" aria-label="Notes de maquette"><h2>{code} · {titre}</h2><ol>{items}</ol></aside>'
    html = html.replace('</head>', '<link rel="stylesheet" href="maquette.css">\n</head>', 1)
    html = re.sub(r"<body>", f'<body class="maquette">\n{bandeau}', html, count=1)
    return html.replace("</body>", f"{panneau}\n</body>", 1)


def main():
    shutil.copy(RACINE / "app" / "static" / "style.css", ICI / "style.css")
    accueil = lire("/")
    for fichier, chemin, code, titre in ECRANS:
        if chemin:
            html = lire(chemin)
        else:  # Mon compte : gabarit de l'accueil, contenu fictif
            html = re.sub(r"<main id=\"contenu\">.*</main>", f'<main id="contenu">{COMPTE_FICTIF}</main>', accueil, flags=re.S)
            html = re.sub(r"<title>[^<]*</title>", "<title>Mon compte · FLORA2050</title>", html)
            html = html.replace('href="/compte/connexion">Se connecter</a>', 'href="/compte/">Mon compte</a>')
        (ICI / fichier).write_text(annoter(html, code, titre, fichier), encoding="utf-8", newline="\n")
        print(f"{code:5} {fichier}")


if __name__ == "__main__":
    main()
