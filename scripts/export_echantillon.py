#!/usr/bin/venv python3
"""
Aplatit les données JSON de prévisions météorologiques Open-Meteo pour Melun
en un fichier CSV contenant une ligne par commune, modèle météorologique et jour.
"""

# Imports nécessaires
import argparse
import csv
import json
import sys
from pathlib import Path

# Constantes nécessaires
COLONNES = ["id_commune", "modele", "date", "t_min", "t_max", "t_moy", "precip"]
NUMERIQUES = ["t_min", "t_max", "t_moy", "precip"]
ENTREE_DEFAUT = "docs/J1/dev/api/serieMelun2049_sae301_FA2.json"
SORTIE_DEFAUT = "docs/J1/dev/api/echantillon_melun.csv"


# -- Fonction utilitaires ------------------------------------------------------------------------- 
def lire_arguments():
    """
    Récupère les arguments fournis en ligne de commande.

    Sorties :
        argparse.Namespace : Arguments contenant les chemins du fichier JSON
                            d'entrée et du fichier CSV de sortie.
    """
    parseur = argparse.ArgumentParser(description="Exporte le JSON de séries en CSV applatit.")
    parseur.add_argument("--entree", type=Path, default=Path(ENTREE_DEFAUT))
    parseur.add_argument("--sortie", type=Path, default=Path(SORTIE_DEFAUT))

    return parseur.parse_args()


def valeur_csv(valeur):
    """
    Convertit les valeurs absentes ou nulles en chaînes vides pour le CSV.

    Entrées :
        valeur : Valeur à convertir.

    Sorties :
        str ou valeur d'origine : Chaîne vide si la valeur est None ou vide,
                                sinon la valeur initiale.
    """
    # Si la valeur est None, absente ou chaîne vide -> champ vide ; sinon la valeur telle quelle.
    return "" if valeur is None or valeur == "" else valeur


def aplatir(donnees):
    """
    Aplatit les données JSON en une liste de lignes CSV triées par modèle et date.

    Entrées :
        donnees (dict) : Données météorologiques structurées au format JSON.

    Sorties :
        list : Liste des lignes contenant l'identifiant de commune, le modèle,
            la date et les valeurs météorologiques.
    """
    id_meta = str(donnees["meta"]["commune"]["id_commune"])
    lignes = []

    for modele, bloc in donnees["modeles"].items():
        for ligne in bloc["serie"]:
            id_commune = str(ligne.get("id_commune") or id_meta)
            lignes.append(
                [id_commune, modele, ligne["date"]]
                + [valeur_csv(ligne.get(c)) for c in NUMERIQUES]
            )

    # On trie par modèle puis par date
    lignes.sort(key=lambda l: (l[1], l[2]))
    return lignes

def ecrire_csv(chemin, lignes):
    """
    Écrit les données aplaties dans un fichier CSV avec les colonnes définies.

    Entrées :
        chemin (Path) : Chemin du fichier CSV à créer.
        lignes (list) : Liste des lignes de données à écrire.
    """
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", encoding="utf-8", newline="") as f:
        ecrire = csv.writer(f, delimiter=",", lineterminator="\n")
        ecrire.writerow(COLONNES)
        ecrire.writerows(lignes)


def controler(chemin):
    """
    Contrôle le CSV produit en recherchant les valeurs vides, les incohérences
    de températures et les doublons de clés.

    Entrées :
        chemin (Path) : Chemin du fichier CSV à contrôler.

    Sorties :
        tuple : Contient le nombre de lignes par modèle, le nombre de valeurs
                vides, le nombre d'incohérences de températures et la liste
                des clés en doublon.

    Exceptions :
        FileNotFoundError : Si le fichier CSV n'existe pas.
    """
    # Relit le CSV écrit (et non la mémoire) pour contrôler le fichier réellement produit
    par_modele, vides, cles, doublons = {}, 0, set(), []
    incoherences = 0
    with chemin.open(encoding="utf-8", newline="") as f:
        for l in csv.DictReader(f):
            cle = (l["id_commune"], l["modele"], l["date"])
            if cle in cles:
                doublons.append(cle)
            cles.add(cle)

            par_modele[l["modele"]] = par_modele.get(l["modele"], 0) + 1
            vides += sum(1 for c in NUMERIQUES if l[c] == "")

            if l["t_min"] and l["t_moy"] and l["t_max"]:
                tmin, tmoy, tmax = float(l["t_min"]),float(l["t_moy"]), float(l["t_max"])
                if tmoy > tmax or tmin > tmoy:
                    incoherences += 1

        return par_modele, vides, incoherences, doublons


# -- Fonction principale --------------------------------------------------------------------------
def main():
    """
    Exécute le traitement complet : lecture du JSON, aplatissement des données,
    écriture du CSV, contrôle du fichier et affichage du bilan.

    Exceptions :
        FileNotFoundError : Si le fichier JSON d'entrée ou le fichier CSV
                            à contrôler est introuvable.
        json.JSONDecodeError : Si le fichier JSON est invalide.
        SystemExit : Si des doublons sont détectés dans le CSV.
    """
    args = lire_arguments()
    with args.entree.open(encoding="utf-8") as f:
        donnees = json.load(f)

    lignes = aplatir(donnees)
    ecrire_csv(args.sortie, lignes)
    par_modele, vides, incoherences, doublons = controler(args.sortie)

    print(f"Fichier écrit : {args.sortie} ({len(lignes)} lignes).")
    for modele in sorted(par_modele):
        print(f"  {modele} : {par_modele[modele]} lignes")

    print(f"Valeurs vides : {vides}")
    print(f"Jours incohérents (t_min > t_max OU t_min > t_moy) : {incoherences}.")

    if doublons:
        sys.exit(f"ERREUR : {len(doublons)} doublon(s) sur (id_commune, modele, date), ex. {doublons[0]}")
    print("Clé (id_commune, modele, date) unique : OK")


# Boucle principale
if __name__ == "__main__":
    main()