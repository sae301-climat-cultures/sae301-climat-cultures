#!/usr/bin/env python3
"""
Exporte la série Open-Meteo de Melun 2049 (rendu J1) au format E1 du contrat d'interface v2.2 (§3) :
un fichier `serie_{id_point}_{modele}_{scenario}.csv` par point × modèle × scénario, séparateur `;`,
décimale `.`, valeur absente = champ vide.

C'est l'échantillon de référence du contrat : le pôle DATA doit pouvoir y écrire son calcul de jours
de gel sans poser de question au pôle DEV (retour du 13/11, §2 ①). Le test
`tests/test_echantillon_e1.py` vérifie que les fichiers produits suivent bien le contrat.

    python scripts/export_echantillon.py
    python scripts/export_echantillon.py --entree <serie.json> --sortie <dossier> --id-point P_<lat>_<lon>

Première version (CSV aplati, une ligne par commune) : Arvin Gobalasamy, 09/12/2026.
"""

# Imports nécessaires
import argparse
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

# Constantes nécessaires (contrat v2.2, §2 et §3)
COLONNES = ["id_point", "source", "modele", "scenario", "date", "t_min", "t_max", "t_moy", "precip"]
NUMERIQUES = ["t_min", "t_max", "t_moy", "precip"]
SOURCE = "OPEN_METEO"
SCENARIO = "HIGHRESMIP"          # le seul scénario servi par Open-Meteo (proche du RCP 8.5)
ENTREE_DEFAUT = "docs/J1/dev/api/serieMelun2049_sae301_FA2.json"
ID_POINT_DEFAUT = "P_48.50_2.70"   # Melun (77288) dans le fichier E2 Open-Meteo de Jimmy-Data
SORTIE_DEFAUT = "docs/contrat/echantillon_E1"


# -- Fonctions utilitaires ------------------------------------------------------------------------
def lire_arguments():
    """Récupère les chemins du JSON d'entrée et du dossier de sortie."""
    parseur = argparse.ArgumentParser(description="Exporte le JSON de séries au format E1 du contrat.")
    parseur.add_argument("--entree", type=Path, default=Path(ENTREE_DEFAUT))
    parseur.add_argument("--sortie", type=Path, default=Path(SORTIE_DEFAUT))
    parseur.add_argument("--id-point", default=ID_POINT_DEFAUT, help="point de grille E2 de la commune")
    return parseur.parse_args()


def id_point(meta, impose=None):
    """
    Identifiant `P_{lat}_{lon}` du contrat (§2) : coordonnées **renvoyées par la source**, 2 décimales pour
    Open-Meteo. Le JSON du J1 ne garde que les coordonnées de l'appel (48.54, 2.66) ; le point réellement
    servi pour Melun est celui du fichier E2 de Jimmy-Data (`reference/OPEN_METEO/commune_point.csv`,
    77288 -> P_48.50_2.70, à 5,73 km). On le passe donc par `--id-point`.
    """
    if impose:
        return impose
    c = meta["commune"]
    print("ATTENTION : --id-point absent, coordonnées de l'appel utilisées (pas celles de la grille)")
    return f"P_{float(c['lat']):.2f}_{float(c['lon']):.2f}"


def valeur_csv(valeur):
    """Champ vide si la valeur est absente, sinon le nombre avec 2 décimales (NUMERIC(5,2) / (6,2))."""
    if valeur is None or valeur == "":
        return ""
    return f"{float(valeur):.2f}"


def aplatir(donnees, impose=None):
    """
    Regroupe les lignes par modèle : {modele: [lignes E1 triées par date]}.

    Entrées :
        donnees (dict) : JSON du J1 (meta + modeles.{modele}.serie).
    """
    point = id_point(donnees["meta"], impose)
    par_modele = {}
    for modele, bloc in donnees["modeles"].items():
        lignes = []
        for jour in bloc["serie"]:
            ligne = [point, SOURCE, modele, SCENARIO, jour["date"]]
            for colonne in NUMERIQUES:
                ligne.append(valeur_csv(jour.get(colonne)))
            lignes.append(ligne)
        par_modele[modele] = sorted(lignes, key=_date_de_la_ligne)
    return point, par_modele


def _date_de_la_ligne(ligne):
    """Clé de tri : la date, 5e colonne d'une ligne E1."""
    return ligne[4]


def ecrire_csv(chemin, lignes):
    """Écrit un fichier E1 : UTF-8 sans BOM, en-tête, séparateur `;`."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8", newline="") as f:
        ecrire = csv.writer(f, delimiter=";", lineterminator="\n")
        ecrire.writerow(COLONNES)
        ecrire.writerows(lignes)


def controler(chemin):
    """
    Relit le fichier écrit (et non la mémoire) et vérifie les garanties de DEV du contrat (§3) :
    une ligne par jour, sans doublon, triée, série continue. Les incohérences sont seulement comptées :
    DEV les signale (E3), il ne les corrige pas.

    Sorties :
        tuple : (nombre de lignes, valeurs vides, jours incohérents, liste des erreurs de garantie)
    """
    erreurs = []
    vides = 0
    incoherences = 0
    precedente = None
    with chemin.open(encoding="utf-8", newline="") as f:
        lecteur = csv.DictReader(f, delimiter=";")
        if lecteur.fieldnames != COLONNES:
            return 0, 0, 0, [f"en-tête {lecteur.fieldnames}"]
        n = 0
        for n, l in enumerate(lecteur, 1):
            jour = date.fromisoformat(l["date"])
            if precedente and jour != precedente + timedelta(days=1):
                erreurs.append(f"{l['date']} : attendu {precedente + timedelta(days=1)} (doublon, désordre ou trou)")
            precedente = jour
            for colonne in NUMERIQUES:
                if l[colonne] == "":
                    vides += 1
            if l["t_min"] and l["t_max"] and l["t_moy"]:
                tmin = float(l["t_min"])
                tmax = float(l["t_max"])
                tmoy = float(l["t_moy"])
                if tmin > tmax or not tmin <= tmoy <= tmax:
                    incoherences += 1
    return n, vides, incoherences, erreurs


# -- Fonction principale --------------------------------------------------------------------------
def main():
    args = lire_arguments()
    with args.entree.open(encoding="utf-8") as f:
        donnees = json.load(f)

    point, par_modele = aplatir(donnees, args.id_point)
    for ancien in args.sortie.glob("serie_*.csv"):
        ancien.unlink()
    erreur = False
    for modele in sorted(par_modele):
        chemin = args.sortie / f"serie_{point}_{modele}_{SCENARIO}.csv"
        ecrire_csv(chemin, par_modele[modele])
        n, vides, incoherences, erreurs = controler(chemin)
        print(f"{chemin.name} : {n} jours, {vides} valeur(s) vide(s), {incoherences} jour(s) incohérent(s)")
        for e in erreurs[:5]:
            print(f"  ERREUR {e}")
        erreur |= bool(erreurs)
    if erreur:
        sys.exit("ERREUR : au moins un fichier ne respecte pas les garanties du contrat (§3)")
    print("Garanties du contrat (§3) : OK")


# Boucle principale
if __name__ == "__main__":
    main()
