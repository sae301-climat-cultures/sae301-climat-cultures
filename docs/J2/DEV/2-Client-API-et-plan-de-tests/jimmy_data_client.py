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
    """Lit ressources/communes.csv et renvoie les communes du 77, une seule fois chacune.

    Retour : liste de dictionnaires {id_commune, nom, lat, lon}, id_commune étant le code INSEE.
    """
    communes_lues = []
    dossier = os.path.dirname(__file__)
    fichier_csv = os.path.join(dossier, "../../ressources/communes.csv")
    with open(fichier_csv, newline="", encoding="utf-8") as fichier:
        # DictReader donne chaque ligne en dictionnaire : on lit les colonnes par leur nom.
        lecteur = csv.DictReader(fichier, delimiter=",", quotechar="|")
        deja_vues = set()
        for ligne in lecteur:
            # Le MVP ne traite que le 77.
            if ligne["code_departement"] != "77":
                continue
            # On identifie une commune par son code INSEE, pas par son code postal (un code postal
            # couvre parfois plusieurs communes). Le fichier perd le zéro de tête (Ain : 1001) et
            # répète une commune pour chacun de ses codes postaux.
            code_insee = ligne["code_commune_INSEE"].zfill(5)
            if code_insee in deja_vues:
                continue
            deja_vues.add(code_insee)
            commune = {
                "id_commune": code_insee,
                "nom": ligne["nom_commune_complet"],
                "lat": float(ligne["latitude"]),
                "lon": float(ligne["longitude"]),
            }
            communes_lues.append(commune)
    return communes_lues

COMMUNES = lire_communes()


def id_dans_communes(commune_id):
    """Cherche une commune par son code INSEE (77288 pour Melun).

    Retour : la commune (même forme que COMMUNE), ou None si elle n'est pas dans la liste ;
    main() transforme ce None en erreur.
    """
    for commune in COMMUNES:
        if commune["id_commune"] == commune_id:
            return commune
    return None


# 2 modeles couples + 2 atmosphere seule (diversite des familles)
MODELES = {
    "MRI_AGCM3_2_S": "atmosphere seule",
    "CMCC_CM2_VHR4": "couple",
    "MPI_ESM1_2_XR": "couple",
    "FGOALS_f3_H": "atmosphere seule",
}
# Pour DRIAS : modèle CNRM-CERFACS-CNRM-CM5_CNRM-ALADIN63, scénario RCP45 ou RCP85.
SOURCE = "OPEN_METEO"
SCENARIO = None

DEBUT = "2049-01-01"
FIN = "2049-12-31"

# Variables du contrat d'interface (t_min, t_max, t_moy, precip)
CONTRAT = {
    "t_min": "temperature_2m_min",
    "t_max": "temperature_2m_max",
    "t_moy": "temperature_2m_mean",
    "precip": "precipitation_sum",
}

VARIABLES_APPEL = []
for _nom_api in CONTRAT.values():
    VARIABLES_APPEL.append(_nom_api)

CACHE_DIR = os.path.join("data", "cache")
SORTIE_DIR = "sortie"
ERREUR_DIR = os.path.join("data", "erreurs")


def empreinte(params):
    """Nom de fichier du cache : 16 caractères tirés des paramètres de l'appel (mêmes paramètres, même nom)."""
    texte = json.dumps(params, sort_keys=True)
    return hashlib.sha256(texte.encode()).hexdigest()[:16]


def _entetes():
    """En-têtes HTTP : la clé d'accès si JIMMY_DATA_CLE est réglée, sinon rien."""
    cle = os.environ.get("JIMMY_DATA_CLE", "")
    if cle:
        return {"X-Cle-API": cle}
    return {}


def _raison(rep):
    """Message d'erreur de l'API : {"reason"} (route /v1/climate, comme Open-Meteo) ou {"erreur"}."""
    try:
        corps = rep.json()
    except ValueError:
        return rep.text[:200]
    if corps.get("reason"):
        return corps["reason"]
    if corps.get("erreur"):
        return corps["erreur"]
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
    """Demande la série d'un modèle pour une commune, en passant par le cache disque.

    Retour : (data, depuis_cache, temps_s, code_http).
    """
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
    cle_cache = dict(params)
    cle_cache["url"] = URL
    chemin = os.path.join(CACHE_DIR, empreinte(cle_cache) + ".json")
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
    """Valeurs d'une variable. Selon la requête, la clé est « nom » ou « nom_modèle »."""
    if daily.get(nom):
        return daily[nom]
    if daily.get(nom + "_" + modele):
        return daily[nom + "_" + modele]
    return []


def nettoyer(data, modele, commune=COMMUNE):
    """JSON propre : une ligne par jour, noms du contrat."""
    d = data["daily"]
    colonnes = {}
    for cle, nom in CONTRAT.items():
        colonnes[cle] = serie(d, nom, modele)
    lignes = []
    for i, jour in enumerate(d["time"]):
        ligne = {"id_commune": commune["id_commune"], "date": jour}
        for cle, valeurs in colonnes.items():
            # Une série plus courte que les dates, ou une valeur nulle, donne une case vide.
            valeur = None
            if i < len(valeurs) and valeurs[i] is not None:
                valeur = round(valeurs[i], 2)
            ligne[cle] = valeur
        lignes.append(ligne)
    return lignes


def _valides(lignes, cle):
    """Valeurs non nulles d'une colonne."""
    valeurs = []
    for ligne in lignes:
        if ligne[cle] is not None:
            valeurs.append(ligne[cle])
    return valeurs


def _moyenne(valeurs):
    """Moyenne arrondie à 2 décimales, None pour une liste vide."""
    if not valeurs:
        return None
    return round(sum(valeurs) / len(valeurs), 2)


def _compter(valeurs, est_compte):
    """Nombre de valeurs pour lesquelles est_compte(valeur) est vrai."""
    total = 0
    for valeur in valeurs:
        if est_compte(valeur):
            total += 1
    return total


def _gele(t):
    """Jour de gel : t_min sous 0 °C."""
    return t < 0


def _depasse_30(t):
    """Jour chaud : t_max au-dessus de 30 °C."""
    return t > 30


def _incoherente(ligne):
    """Vrai si les trois températures existent et que t_moy n'est pas entre t_min et t_max."""
    if ligne["t_min"] is None or ligne["t_moy"] is None or ligne["t_max"] is None:
        return False
    return not (ligne["t_min"] <= ligne["t_moy"] <= ligne["t_max"])


def analyser(data, modele, lignes):
    """Bilan d'une série pour le journal : valeurs absentes, jours incohérents, quelques moyennes."""
    d = data["daily"]
    absentes = {}
    for nom in VARIABLES_APPEL:
        valeurs = serie(d, nom, modele)
        if valeurs:
            nb_nulles = valeurs.count(None)
            absentes[nom] = str(nb_nulles) + "/" + str(len(valeurs))
        else:
            absentes[nom] = "absente"

    tmin = _valides(lignes, "t_min")
    tmax = _valides(lignes, "t_max")
    precip = _valides(lignes, "precip")

    precip_total = None
    if precip:
        precip_total = round(sum(precip), 1)

    point = {}
    for cle in ("id_point", "distance_km", "source", "scenario"):
        point[cle] = data.get(cle)

    return {
        "cles": sorted(d.keys()),
        "unites": data.get("daily_units", {}),
        "nb_jours": len(d["time"]),
        "premier": d["time"][0],
        "dernier": d["time"][-1],
        "nulls": absentes,
        "incoherences": _compter(lignes, _incoherente),
        "tmin_moy": _moyenne(tmin),
        "tmax_moy": _moyenne(tmax),
        "precip_total": precip_total,
        "jours_gel": _compter(tmin, _gele),
        "jours_sup30": _compter(tmax, _depasse_30),
        "point": point,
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
    rep = _get(ADRESSE + "/faits/" + table, params)
    rep.encoding = "utf-8"
    texte = rep.text
    # On compte les lignes avec le lecteur CSV (un champ peut contenir un retour à la ligne).
    nb_lignes = 0
    for _ligne in csv.reader(io.StringIO(texte), delimiter=";"):
        nb_lignes += 1
    nb_donnees = nb_lignes - 1          # sans l'en-tête
    annonce = rep.headers.get("X-Lignes")
    if annonce is None or int(annonce) != nb_donnees:
        raise ErreurJimmyData(f"Réponse tronquée : {nb_donnees} lignes reçues, {annonce} annoncées.")
    return texte, nb_donnees


def main(commune_id, source=SOURCE, scenario=SCENARIO, modeles=None):
    """Télécharge la série de chaque modèle pour une commune, écrit la série propre et le journal.

    Retour : (série propre, journal par modèle). Un modèle en erreur est noté dans le journal,
    les autres continuent.
    """
    os.makedirs(CACHE_DIR, exist_ok=True)
    os.makedirs(SORTIE_DIR, exist_ok=True)
    os.makedirs(ERREUR_DIR, exist_ok=True)
    commune = id_dans_communes(commune_id)
    if commune is None:
        raise IndexError("Cet id est invalide : Cette commune ne fait pas partie des communes traitées dans cette version de l'application.")
    resultats = {}
    series = {}
    meta_appels = {}
    if not modeles:
        modeles = MODELES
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
        if cache:
            meta_appels[modele] = "cache"
        else:
            meta_appels[modele] = f"HTTP {code} en {duree:.2f}s"
        print(meta_appels[modele])

    # ---------- JSON propre ----------
    propre = {
        "meta": {
            "commune": commune,
            "source": f"{source} servi par l'API Jimmy-Data ({ADRESSE})",
            "scenario": scenario,
            "licence": "Open-Meteo : CC BY 4.0 - https://open-meteo.com/ ; DRIAS : Licence Ouverte (Météo-France)",
            "periode": {"debut": DEBUT, "fin": FIN},
            "variables_api": dict(CONTRAT),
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
    code = "77288"
    if len(sys.argv) > 1:
        code = sys.argv[1]
    main(code)
