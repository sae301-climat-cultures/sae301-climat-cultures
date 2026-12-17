"""Client Jimmy-Data, sans réseau : requests.get est remplacé par une fausse API."""
import json

import pytest
import requests

from app.services import jimmy_data_client as jd


class Rep:
    def __init__(self, statut=200, corps=None, texte=None, entetes=None):
        self.status_code = statut
        self._corps = corps
        # Sans texte donné, le texte de la réponse est le corps écrit en JSON.
        if texte is None:
            texte = json.dumps(corps)
        self.text = texte
        self.headers = entetes or {}
        self.encoding = None

    def json(self):
        if self._corps is None:
            raise ValueError("pas du JSON")
        return self._corps


REPONSE = {
    "latitude": 48.5, "longitude": 2.7, "id_point": "P_48.50_2.70", "distance_km": 5.73,
    "source": "OPEN_METEO", "scenario": "HIGHRESMIP",
    "daily_units": {"time": "iso8601", "temperature_2m_min": "°C"},
    "daily": {"time": ["2049-01-01", "2049-01-02"],
              "temperature_2m_min": [-1.234, 2.0], "temperature_2m_max": [8.0, 9.0],
              "temperature_2m_mean": [3.0, None], "precipitation_sum": [0.0, 4.5]},
}


def ne_pas_attendre(secondes):
    """Remplace time.sleep : les nouvelles tentatives du client partent sans attendre."""
    return None


@pytest.fixture
def api(monkeypatch, tmp_path):
    """Fausse API : une file de réponses ; chaque appel est noté."""
    monkeypatch.chdir(tmp_path)                        # cache, sortie et journaux dans un dossier jetable
    monkeypatch.setattr(jd.time, "sleep", ne_pas_attendre)
    etat = {"reponses": [], "appels": []}

    def faux_get(url, params=None, headers=None, timeout=None):
        etat["appels"].append({"url": url, "params": params, "headers": headers})
        r = etat["reponses"].pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(jd.requests, "get", faux_get)
    return etat


def test_appel_comme_open_meteo_puis_cache(api):
    api["reponses"] = [Rep(corps=REPONSE)]
    data, cache, _, code = jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)
    assert (cache, code) == (False, 200)
    appel = api["appels"][0]
    assert appel["url"] == jd.ADRESSE + "/v1/climate"
    assert appel["params"]["models"] == "MRI_AGCM3_2_S" and appel["params"]["source"] == "OPEN_METEO"
    assert appel["params"]["daily"] == "temperature_2m_min,temperature_2m_max,temperature_2m_mean,precipitation_sum"
    data2, cache2, _, _ = jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)      # second appel : cache, pas de réseau
    assert cache2 and data2 == data and len(api["appels"]) == 1


def test_nettoyer_garde_la_commune_et_les_absences(api):
    commune = {"id_commune": "77186", "nom": "Fontainebleau", "lat": 48.4, "lon": 2.7}
    lignes = jd.nettoyer(REPONSE, "MRI_AGCM3_2_S", commune)
    assert lignes[0] == {"id_commune": "77186", "date": "2049-01-01", "t_min": -1.23, "t_max": 8.0,
                         "t_moy": 3.0, "precip": 0.0}
    assert lignes[1]["t_moy"] is None


def test_cles_suffixees_par_le_modele(api):
    d = {"time": ["2049-01-01"], "temperature_2m_min_FGOALS_f3_H": [1.0]}
    assert jd.serie(d, "temperature_2m_min", "FGOALS_f3_H") == [1.0]


def test_erreur_4xx_sans_nouvel_essai_et_raison_lisible(api):
    api["reponses"] = [Rep(400, {"error": True, "reason": "Unknown model 'X' for source OPEN_METEO."})]
    with pytest.raises(jd.ErreurParametres, match="Unknown model"):
        jd.appeler("X", jd.COMMUNE)
    assert len(api["appels"]) == 1


def test_429(api):
    api["reponses"] = [Rep(429, {"erreur": "Trop de requêtes"})]
    with pytest.raises(jd.ErreurQuota):
        jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)


def test_5xx_et_reseau_trois_essais(api):
    api["reponses"] = [Rep(503, None, "indisponible"), requests.ConnectionError(), Rep(corps=REPONSE)]
    data, cache, _, _ = jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)
    assert data == REPONSE and len(api["appels"]) == 3

    api["reponses"] = [Rep(500, None, "x")] * 3
    with pytest.raises(jd.ErreurJimmyData, match="HTTP 500"):
        jd.appeler("CMCC_CM2_VHR4", jd.COMMUNE)


def test_erreur_jamais_en_cache(api):
    api["reponses"] = [Rep(500, None, "x")] * 3 + [Rep(corps=REPONSE)]
    with pytest.raises(jd.ErreurJimmyData):
        jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)
    assert jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)[1] is False         # pas servi depuis le cache


def test_drias_envoie_source_et_scenario(api):
    api["reponses"] = [Rep(corps=REPONSE)]
    jd.appeler("CNRM-CERFACS-CNRM-CM5_CNRM-ALADIN63", jd.COMMUNE, "DRIAS", "RCP85")
    p = api["appels"][0]["params"]
    assert (p["source"], p["scenario"]) == ("DRIAS", "RCP85")


def test_cle_dans_l_en_tete(api, monkeypatch):
    monkeypatch.setenv("JIMMY_DATA_CLE", "secret")
    api["reponses"] = [Rep(corps=REPONSE)]
    jd.appeler("MRI_AGCM3_2_S", jd.COMMUNE)
    appel = api["appels"][0]
    assert appel["headers"] == {"X-Cle-API": "secret"} and "secret" not in json.dumps(appel["params"])


def test_faits_verifie_le_nombre_de_lignes(api):
    csv_ok = "id_point;culture;verdict\nP_48.50_2.70;Blé;VIABLE\nP_48.60_2.70;Blé;RISQUE\n"
    api["reponses"] = [Rep(texte=csv_ok, entetes={"X-Lignes": "2"})]
    texte, n = jd.faits("fact_indicateur", departement="77", culture="Blé")
    assert n == 2 and texte == csv_ok
    p = api["appels"][0]
    assert p["url"].endswith("/faits/fact_indicateur")
    assert p["params"] == {"source": "OPEN_METEO", "scenario": "HIGHRESMIP", "departement": "77", "culture": "Blé"}

    api["reponses"] = [Rep(texte=csv_ok, entetes={"X-Lignes": "5"})]               # réponse tronquée
    with pytest.raises(jd.ErreurJimmyData, match="tronquée"):
        jd.faits("fact_indicateur", departement="77")
    with pytest.raises(ValueError):
        jd.faits("fact_indicateur")                                                # ni zone ni point
    with pytest.raises(ValueError):
        jd.faits("pas_une_table", departement="77")


def test_main_produit_la_serie_et_le_journal(api):
    api["reponses"] = [Rep(corps=REPONSE), Rep(400, {"error": True, "reason": "Unknown model"})]
    propre, journal = jd.main("77288", modeles=["MRI_AGCM3_2_S", "INCONNU"])
    assert list(propre["modeles"]) == ["MRI_AGCM3_2_S"]
    assert journal["INCONNU"] == {"erreur": "HTTP 400 : Unknown model"}
    assert journal["MRI_AGCM3_2_S"]["point"]["id_point"] == "P_48.50_2.70"
    with pytest.raises(IndexError):
        jd.main("99999")


def test_communes_par_code_insee():
    """77000 est le code postal de trois communes : l'id est le code INSEE, unique."""
    ids = [c["id_commune"] for c in jd.COMMUNES]
    assert len(ids) == len(set(ids)) and len(ids) > 500
    assert jd.id_dans_communes("77389")["nom"] == "La Rochette"
    assert jd.id_dans_communes("77288")["nom"] == "Melun"
    assert jd.id_dans_communes("77487")["nom"] == "Vaux-le-Pénil"
    assert jd.id_dans_communes("77000") is None
