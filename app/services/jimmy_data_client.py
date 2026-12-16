"""Client de l'API Jimmy-Data (ex-FLORA-Data), sur le modèle du client Open-Meteo de la PR #104.

Jimmy-Data répond comme l'API Climate d'Open-Meteo (route /v1/climate) : mêmes paramètres, même
réponse. Le client garde donc la même logique (appel, cache, nettoyage, analyse) ; seule l'adresse
change, et les données viennent de nos fichiers, sans quota.

Il sait aussi lire les résultats précalculés (route /faits/<table>), qu'ils soient en fichiers ou,
plus tard, en base côté Jimmy-Data : pour le client, rien ne change.

Réglages (variables d'environnement) :
    JIMMY_DATA_URL   adresse de l'API (défaut : http://127.0.0.1:8200, l'API sur le poste)
    JIMMY_DATA_CLE   clé d'accès, envoyée dans l'en-tête X-Cle-API (vide : API ouverte)

Lancer : python -m app.services.jimmy_data_client 77288        (code INSEE de la commune)
"""
import csv
import hashlib
import io
import json
import os
import sys
import time
from datetime import datetime

import requests

ADRESSE = os.environ.get("JIMMY_DATA_URL", "http://127.0.0.1:8200").rstrip("/")
URL = ADRESSE + "/v1/climate"
DELAI = (3, 30)               # secondes : connexion, lecture
ESSAIS = 3                    # nouvel essai seulement sur 5xx ou réseau

COMMUNE = {"id_commune": "77288", "nom": "Melun", "lat": 48.54, "lon": 2.66}   # id_commune = code INSEE


class ErreurJimmyData(Exception):
    """L'API a refusé ou n'a pas répondu ; le message dit pourquoi."""


class ErreurParametres(ErreurJimmyData):
    """HTTP 4xx : la demande est fausse, la refaire ne sert à rien."""


class ErreurQuota(ErreurJimmyData):
    """HTTP 429 : trop de requêtes, attendre une minute."""


def lire_communes():
    COMMUNES = []
    script_dir = os.path.dirname(__file__)  # Script directory
    fichier_csv = os.path.join(script_dir, '../../ressources/communes.csv')
    with open(fichier_csv, newline='', encoding='utf-8') as csvfile:
        liste_communes = csv.DictReader(csvfile, delimiter=',', quotechar='|') #DictReader tansforme les lignes en dictionnaires, c'est plus pratique pour accéder à code_commune etc
        deja_vues = set()
        for ligne in liste_communes:
            #On ne s'intéresse actuellement qu'aux communes du 77
            if ligne['code_departement'] != '77':
                continue
            # Code INSEE (celui de la base) : un code postal peut couvrir plusieurs communes.
            # Le fichier perd le zéro de tête (Ain : 1001) et répète une commune par code postal.
            code_insee = ligne['code_commune_INSEE'].zfill(5)
            if code_insee in deja_vues:
                continue
            deja_vues.add(code_insee)
            nouv_commune={"id_commune": code_insee, "nom": ligne['nom_commune_complet'],
                          "lat": float(ligne['latitude']), "lon": float(ligne['longitude'])}
            COMMUNES.append(nouv_commune)
    return COMMUNES

COMMUNES = lire_communes()


def id_dans_communes(commune_id):
    """
    Prend en paramètre l'id d'une commune (son code INSEE, ex. 77288 pour Melun)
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
SOURCE, SCENARIO = "OPEN_METEO", None      # DRIAS : modèle CNRM-CERFACS-CNRM-CM5_CNRM-ALADIN63, RCP45 ou RCP85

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


def _entetes():
    cle = os.environ.get("JIMMY_DATA_CLE", "")
    return {"X-Cle-API": cle} if cle else {}


def _raison(rep):
    """Message d'erreur de l'API : {"reason"} (route /v1/climate, comme Open-Meteo) ou {"erreur"}."""
    try:
        corps = rep.json()
        return corps.get("reason") or corps.get("erreur") or rep.text[:200]
    except ValueError:
        return rep.text[:200]


def _get(url, params):
    """GET avec la gestion d'erreurs de la PR #104 : 4xx sans nouvel essai, 5xx et réseau 3 fois."""
    derniere = None
    for essai in range(1, ESSAIS + 1):
        try:
            rep = requests.get(url, params=params, headers=_entetes(), timeout=DELAI)
        except (requests.ConnectionError, requests.Timeout) as e:
            derniere = ErreurJimmyData(f"Jimmy-Data ne répond pas ({ADRESSE}) : {e.__class__.__name__}")
        else:
            if rep.status_code == 429:
                raise ErreurQuota("HTTP 429 : trop de requêtes, réessayez dans une minute.")
            if 400 <= rep.status_code < 500:
                raise ErreurParametres(f"HTTP {rep.status_code} : {_raison(rep)}")
            if rep.status_code < 400:
                return rep
            derniere = ErreurJimmyData(f"HTTP {rep.status_code} : {_raison(rep)}")
        if essai < ESSAIS:
            time.sleep(2 ** essai)      # attente deux fois plus longue pour chaque nouvel essai
    raise derniere


def appeler(modele, commune=COMMUNE, source=SOURCE, scenario=SCENARIO):
    """Retourne (data, depuis_cache, temps_s, code_http)."""
    params = {
        "latitude": commune["lat"],
        "longitude": commune["lon"],
        "start_date": DEBUT,
        "end_date": FIN,
        "models": modele,
        "daily": ",".join(VARIABLES_APPEL),
        "timezone": "Europe/Paris",
        "source": source,
    }
    if scenario:
        params["scenario"] = scenario
    chemin = os.path.join(CACHE_DIR, empreinte({"url": URL, **params}) + ".json")
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as f:
            return json.load(f), True, 0.0, None

    t0 = time.time()
    rep = _get(URL, params)
    duree = time.time() - t0
    data = rep.json()
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:     # jamais d'erreur en cache : seulement un 200
        json.dump(data, f)
    return data, False, duree, rep.status_code


def serie(daily, nom, modele):
    """Les cles peuvent etre suffixees par le modele selon la forme de la requete."""
    return daily.get(nom) or daily.get(f"{nom}_{modele}") or []


def nettoyer(data, modele, commune=COMMUNE):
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
        "point": {k: data.get(k) for k in ("id_point", "distance_km", "source", "scenario")},
    }


# ------------------------------------------------------------- précalculs et référentiel
TABLES_FAITS = ("fact_indicateur", "fact_semis", "fact_stade", "fact_resume_climat", "completude")


def sante():
    """{"statut": "ok", "simulations": n} si l'API répond."""
    return _get(ADRESSE + "/sante", {}).json()


def communes(source=SOURCE, departement="77"):
    """Rattachement commune → point de la source (E2) : liste de dictionnaires."""
    rep = _get(ADRESSE + "/communes", {"source": source, "departement": departement, "format": "json"})
    return rep.json()


def faits(table, source=SOURCE, scenario="HIGHRESMIP", departement=None, id_points=None,
          culture=None, modeles=None, horizon=None):
    """Résultats précalculés d'une table : (texte CSV, nombre de lignes).

    Le CSV est rendu tel que le précalcul l'a écrit (séparateur ;). Le nombre de lignes annoncé
    par l'API (en-tête X-Lignes) est vérifié : une réponse tronquée est refusée.
    """
    if table not in TABLES_FAITS:
        raise ValueError(f"Table inconnue : {table}")
    if not departement and not id_points:
        raise ValueError("Préciser departement ou id_points.")
    params = {"source": source, "scenario": scenario}
    if departement:
        params["departement"] = departement
    if id_points:
        params["id_point"] = ",".join(id_points)
    if culture:
        params["culture"] = culture
    if modeles:
        params["modele"] = ",".join(modeles)
    if horizon:
        params["horizon"] = horizon
    rep = _get(f"{ADRESSE}/faits/{table}", params)
    rep.encoding = "utf-8"
    texte = rep.text
    lignes = list(csv.reader(io.StringIO(texte), delimiter=";"))
    annonce = rep.headers.get("X-Lignes")
    if annonce is None or int(annonce) != len(lignes) - 1:
        raise ErreurJimmyData(f"Réponse tronquée : {len(lignes) - 1} lignes reçues, {annonce} annoncées.")
    return texte, len(lignes) - 1


def main(commune_id, source=SOURCE, scenario=SCENARIO, modeles=None):
    os.makedirs(CACHE_DIR, exist_ok=True)
    os.makedirs(SORTIE_DIR, exist_ok=True)
    os.makedirs(ERREUR_DIR, exist_ok=True)
    commune = id_dans_communes(commune_id)
    if commune is None:
        raise IndexError("Cet id est invalide : Cette commune ne fait pas partie des communes traitées dans cette version de l'application.")
    resultats, series, meta_appels = {}, {}, {}
    modeles = modeles or MODELES
    for modele in modeles:
        famille = MODELES.get(modele, "")
        print(f"-> {modele} ({famille}) ...", end=" ", flush=True)
        try:
            data, cache, duree, code = appeler(modele, commune, source, scenario)
        except ErreurJimmyData as e:
            print(f"ERREUR : {e}")
            resultats[modele] = {"erreur": str(e)}     # on journalise l'erreur de ce modèle
            continue
        lignes = nettoyer(data, modele, commune)
        series[modele] = {"famille": famille, "serie": lignes}
        resultats[modele] = analyser(data, modele, lignes)
        meta_appels[modele] = "cache" if cache else f"HTTP {code} en {duree:.2f}s"
        print(meta_appels[modele])

    # ---------- JSON propre ----------
    propre = {
        "meta": {
            "commune": commune,
            "source": f"{source} servi par l'API Jimmy-Data ({ADRESSE})",
            "scenario": scenario,
            "licence": "Open-Meteo : CC BY 4.0 - https://open-meteo.com/ ; DRIAS : Licence Ouverte (Météo-France)",
            "periode": {"debut": DEBUT, "fin": FIN},
            "variables_api": {cle: nom for cle, nom in CONTRAT.items()},
            "unites": {"t_min": "degC", "t_max": "degC", "t_moy": "degC", "precip": "mm"},
            "correction_biais": "celle de la source",
            "genere_le": datetime.now().isoformat(timespec="seconds"),
            "avertissement": "Projection, pas prevision. Valeurs brutes de modeles : "
                             "utiliser la tendance, pas le chiffre absolu.",
        },
        "modeles": series,
    }
    nom = f"serie_{commune['id_commune']}_{source}_{DEBUT[:4]}.json"
    with open(os.path.join(SORTIE_DIR, nom), "w", encoding="utf-8") as f:
        json.dump(propre, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ERREUR_DIR, f"journal_{commune['id_commune']}.json"), "w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2)

    print(f"\nFichier genere dans ./{SORTIE_DIR}/ : {nom}")
    return propre, resultats


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "77288")
