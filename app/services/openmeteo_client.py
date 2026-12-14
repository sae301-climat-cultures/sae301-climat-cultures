import hashlib
import json
import os
import time
from datetime import datetime
import csv
import pathlib as p
import requests

URL = "https://climate-api.open-meteo.com/v1/climate"

COMMUNE = {"id_commune": "77000", "nom": "Melun", "lat": 48.54, "lon": 2.66}

def lire_communes():
    COMMUNES = []
    script_dir = os.path.dirname(__file__)  # Script directory
    fichier_csv = os.path.join(script_dir, '../../ressources/communes.csv')
    with open(fichier_csv, newline='') as csvfile:
        liste_communes = csv.DictReader(csvfile, delimiter=',', quotechar='|') #DictReader tansforme les lignes en dictionnaires, c'est plus pratique pour accéder à code_commune etc
        for ligne in liste_communes:
            #On ne s'intéresse actuellement qu'aux communes du 77
            if ligne['code_postal']>='77000' and ligne['code_postal']<'78000':
                nouv_commune={"id_commune": ligne['code_postal'], "nom": ligne['nom_commune'], "lat": ligne['latitude'], "lon": ligne['longitude']}
                COMMUNES.append(nouv_commune)
    return COMMUNES

COMMUNES = lire_communes();
def id_dans_communes(commune_id):
    """
    Prend en paramètre l'id d'une commune (son code postal)
    Renvoie la commune (voir COMMUNE pour l'exemple) si l'id correspond à une des communes de la liste
    Ne renvoie rien si la commune n'est pas trouvée (erreur gérée dans main)
    """
    for commune in COMMUNES:
        if commune['id_commune']==commune_id:
            return commune
    return None

    

    
# 2 modeles couples + 2 atmosphere seule (diversite des familles)
MODELES = {
    "MRI_AGCM3_2_S": "atmosphere seule",
    "CMCC_CM2_VHR4": "couple",
    "MPI_ESM1_2_XR": "couple",
    "FGOALS_f3_H": "atmosphere seule",
}

DEBUT, FIN = "2049-01-01", "2049-12-31"

# Variables du contrat d'interface (t_min, t_max, t_moy, precip)
CONTRAT = {
    "t_min": "temperature_2m_min",
    "t_max": "temperature_2m_max",
    "t_moy": "temperature_2m_mean",
    "precip": "precipitation_sum",
}

VARIABLES_APPEL = list(CONTRAT.values())

CACHE_DIR = os.path.join("data", "cache")
SORTIE_DIR = "sortie"
ERREUR_DIR = os.path.join("data", "erreurs")


def empreinte(params):
    return hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]


def appeler(modele, commune=COMMUNE):
    """Retourne (data, depuis_cache, temps_s, code_http)."""
    essais=0
    succes=False
    params = {
        "latitude": commune["lat"],
        "longitude": commune["lon"],
        "start_date": DEBUT,
        "end_date": FIN,
        "models": modele,
        "daily": ",".join(VARIABLES_APPEL),
        "timezone": "Europe/Paris",
        "cell_selection":"land",
        "disable_bias_correction":False 
    }
    chemin = os.path.join(CACHE_DIR, empreinte(params) + ".json")
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as f:
            return json.load(f), True, 0.0, None

    t0 = time.time()
    while essais<3 and succes==False:
        essais+=1
        rep = requests.get(URL, params=params, timeout=30)
        duree = time.time() - t0
        if duree>30:
            break
        if rep.status_code == 429:
            raise SystemExit("HTTP 429 : quota journalier atteint. Arretez, reessayez demain.")
        elif rep.status_code>400 and rep.status_code<500  :
            raise SystemExit("Erreur 400")
        if rep.status_code==200 :
            succes=True
        time.sleep(2**essais) #attente deux fois plus longue pour chaque nouvel essai (max 3)

    rep.raise_for_status()
    data = rep.json()
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return data, False, duree, rep.status_code


def serie(daily, nom, modele):
    """Les cles peuvent etre suffixees par le modele selon la forme de la requete."""
    return daily.get(nom) or daily.get(f"{nom}_{modele}") or []


def nettoyer(data, modele,commune=COMMUNE):
    """JSON propre : une ligne par jour, noms du contrat."""
    d = data["daily"]
    temps = d["time"]
    cols = {cle: serie(d, nom, modele) for cle, nom in CONTRAT.items()}
    lignes = []
    for i, jour in enumerate(temps):
        ligne = {"id_commune": commune["id_commune"], "date": jour}
        for cle, valeurs in cols.items():
            v = valeurs[i] if i < len(valeurs) else None
            ligne[cle] = None if v is None else round(v, 2)
        lignes.append(ligne)
    return lignes


def analyser(data, modele, lignes):
    d = data["daily"]
    nulls = {}
    for nom in VARIABLES_APPEL:
        vals = serie(d, nom, modele)
        nulls[nom] = f"{sum(v is None for v in vals)}/{len(vals)}" if vals else "absente"

    def valides(cle):
        return [l[cle] for l in lignes if l[cle] is not None]

    tmin, tmax, precip = valides("t_min"), valides("t_max"), valides("precip")
    incoherences = sum(
        1 for l in lignes
        if None not in (l["t_min"], l["t_moy"], l["t_max"])
        and not (l["t_min"] <= l["t_moy"] <= l["t_max"])
    )
    return {
        "cles": sorted(k for k in d.keys()),
        "unites": data.get("daily_units", {}),
        "nb_jours": len(d["time"]),
        "premier": d["time"][0],
        "dernier": d["time"][-1],
        "nulls": nulls,
        "incoherences": incoherences,
        "tmin_moy": round(sum(tmin) / len(tmin), 2) if tmin else None,
        "tmax_moy": round(sum(tmax) / len(tmax), 2) if tmax else None,
        "precip_total": round(sum(precip), 1) if precip else None,
        "jours_gel": sum(1 for t in tmin if t < 0),
        "jours_sup30": sum(1 for t in tmax if t > 30),
    }


def main(commune_id):
    os.makedirs(CACHE_DIR, exist_ok=True)
    os.makedirs(SORTIE_DIR, exist_ok=True)
    os.makedirs(ERREUR_DIR, exist_ok=True)
    erreur=None
    if id_dans_communes(commune_id) == None:
        raise IndexError("Cet id est invalide : Cette commune ne fait pas partie des communes traitées dans cette version de l'application.")
    resultats, series, meta_appels = {}, {}, {}
    commune=id_dans_communes(commune_id)
    for modele, famille in MODELES.items():
        print(f"-> {modele} ({famille}) ...", end=" ", flush=True)
        try:
            data, cache, duree, code = appeler(modele,commune)
        except Exception as e:
            print(f"ERREUR : {e}")
            erreur=e
            continue
        lignes = nettoyer(data, modele)
        series[modele] = {"famille": famille, "serie": lignes}
        resultats[modele] = analyser(data, modele, lignes)
        if erreur : resultats[modele]["erreur"] = erreur # s'il y a une erreur on la journalise
        meta_appels[modele] = "cache" if cache else f"HTTP {code} en {duree:.2f}s"
        print(meta_appels[modele])
        if not cache:
            time.sleep(2) 

    # ---------- JSON propre ----------
    propre = {
        "meta": {
            "commune": commune,
            "source": "Open-Meteo Climate API (CMIP6, ~10 km)",
            "licence": "CC BY 4.0 - https://open-meteo.com/",
            "periode": {"debut": DEBUT, "fin": FIN},
            "variables_api": {cle: nom for cle, nom in CONTRAT.items()},
            "unites": {"t_min": "degC", "t_max": "degC", "t_moy": "degC", "precip": "mm"},
            "correction_biais": "par defaut (non desactivee)",
            "genere_le": datetime.now().isoformat(timespec="seconds"),
            "avertissement": "Projection, pas prevision. Valeurs brutes de modeles : "
                             "utiliser la tendance, pas le chiffre absolu.",
        },
        "modeles": series,
    }
    with open(os.path.join(SORTIE_DIR, "serie_melun_2049.json"), "w", encoding="utf-8") as f:
        json.dump(propre, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ERREUR_DIR, "test_ereur"), "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2)
        print("ça marche")


    print("\nFichier genere dans ./sortie/ :")
    print(" - serie_melun_2049.json")


if __name__ == "__main__":
    main("77000");