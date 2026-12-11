# Attendus des séries de test synthétiques

Cas écrits par Arvin Gobalasamy ; attendus recalculés à la main lors de la revue de la PR #98, le 11/12/2026.

Les fichiers suivent le format E1 du contrat v2.2 (§3) : point fictif `P_00.00_00.00`, `source = SYNTHETIQUE` (jamais une donnée réelle), `modele = SYNTH`, un scénario par cas en majuscules. Le test les vérifie avec la même règle de nommage que l'échantillon de Melun.

---

## 1. Synthèse des résultats attendus (lecture littérale du contrat)

| Fichier | Gel (≤ 0) | Gel (≤ -2) | Cumul pluie (mm) | Jours manquants | Jours incohérents | Erreurs détectées par le cas |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `serie_P_00.00_00.00_SYNTH_MANQUANT.csv` | 2 | 1 | 1.50 | 2 | 0 | Remplacement de `t_min` vide par `0` ou `t_moy` ; jour sans `t_max` compté quand même ; conservation de `precip` sur une journée déclarée manquante (§8). |
| `serie_P_00.00_00.00_SYNTH_SEUIL.csv` | 6 | 3 | 0.00 | 0 | 0 | Comparaison stricte (`<` au lieu de `<=`) sur les seuils `0` et `-2` ; traitement de `-0.00` et des valeurs entières sans décimales (`-2`). |
| `serie_P_00.00_00.00_SYNTH_ABERRANT.csv` | 3 | 1 | 6.50 | 1 | 4 | Non-exclusion du jour manquant `t_min > t_max` (§8) ; détection des incohérences (§5 : Kelvin `273.15`, `precip < 0`, `precip > 500`, `t_moy` hors bornes) ; comptage par jour (`n_incoherences` = 4 et non 5). |
| `serie_P_00.00_00.00_SYNTH_SANSGEL.csv` | 0 | 0 | 0.00 | 0 | 0 | Arrondi prématuré avant comparaison au seuil (92 faux jours si arrondi au dixième, 366 si arrondi à l'entier) ; continuité au 29 février (année bissextile 2048). À coupler impérativement à un cas positif. |

---

## 2. Détail du calcul par fichier

### `serie_P_00.00_00.00_SYNTH_MANQUANT.csv` (4 lignes)
* **Jours valides (2) :**
  * `2025-01-10` : `t_min = -1.00` (≤ 0), `precip = 0.00`
  * `2025-01-12` : `t_min = -3.00` (≤ 0 et ≤ -2), `precip = 1.50`
* **Jours manquants (2) :**
  * `2025-01-11` : `t_min` vide (`t_moy = -1.00`, `precip = 10.00`). La journée entière est exclue (§8).
  * `2025-01-13` : `t_max` vide (`t_min = -1.00`, `precip = 0.00`). Exclue aussi (§8 : un jour sans `t_min` **ou** sans `t_max` est manquant).
* **Pièges testés :**
  * Imputation par `0` ou par `t_moy` (`-1.00`) → ferait passer le gel (≤ 0) de `2` à `3`.
  * Exclusion partielle ne filtrant que les températures → ferait passer le cumul de pluie de `1.50` à `11.50`.
  * Test de `t_min` seul, sans regarder `t_max` → compte le `2025-01-13` et fait passer le gel (≤ 0) de `2` à `3`.

### `serie_P_00.00_00.00_SYNTH_SEUIL.csv` (7 lignes)
* **Jours comptabilisés au seuil ≤ -2 (3) :** `2025-02-01` (`-2.00`), `2025-02-02` (`-2.01`), `2025-02-04` (`-2`).
* **Jours comptabilisés au seuil ≤ 0 (6) :** les 3 précédents + `2025-02-03` (`-1.99`), `2025-02-05` (`0.00`), `2025-02-06` (`-0.00`).
* **Jour exclu des deux seuils (1) :** `2025-02-07` (`0.01`).
* **Pièges testés :**
  * Opérateur `<` strict au lieu de `<=` → donne `1` jour au seuil `-2` et `4` jours au seuil `0`.
  * Échec de parsing sur entier sans décimale (`-2`) ou gestion défaillante du zéro négatif (`-0.00`).

### `serie_P_00.00_00.00_SYNTH_ABERRANT.csv` (5 lignes)
Conformément au contrat (§5 et §8), seul `t_min > t_max` déclare un jour manquant parmi les cas d'incohérence testés ; les autres anomalies sont signalées dans `n_incoherences` sans réparation ni exclusion de calcul :
* **`2025-03-01`** (`t_min = -2.00`, `t_max = -5.00`, `precip = 1000.00`) : **1 jour manquant** (`t_min > t_max`, §8) et **1 jour incohérent** (cumul de 2 anomalies comptées pour 1 seul jour, §5). Exclu des indicateurs.
* **`2025-03-02`** (`t_min = -1.00`, `t_max = 2.00`, `precip = -0.50`) : **1 jour incohérent** (`precip < 0`). Conservé dans le calcul : gel ≤ 0 (+1), pluie (`-0.50`).
* **`2025-03-03`** (`t_min = 273.15`, `t_max = 275.15`, `precip = 0.00`) : **1 jour incohérent** (température hors [-60 ; 60], erreur d'unité Kelvin). Conservé dans le calcul : pas de gel, pluie (`0.00`). *Note : qu'elle soit exclue ou non, cette ligne n'impacte ni le gel ni le cumul de pluie ; seul `n_incoherences` la détecte.*
* **`2025-03-04`** (`t_min = -3.00`, `t_max = 4.00`, `t_moy = 5.00`, `precip = 2.00`) : **1 jour incohérent** (`t_moy` hors de [t_min ; t_max]). Conservé dans le calcul : gel ≤ 0 (+1), gel ≤ -2 (+1), pluie (`2.00`).
* **`2025-03-05`** (`t_min = -1.00`, `t_max = 3.00`, `t_moy = 1.00`, `precip = 5.00`) : **1 jour valide**. Conservé dans le calcul : gel ≤ 0 (+1), pluie (`5.00`).
* **Totaux littéraux :** Gel ≤ 0 = `3` (`03-02`, `03-04`, `03-05`) ; Gel ≤ -2 = `1` (`03-04`) ; Cumul pluie = `-0.50 + 0.00 + 2.00 + 5.00 = 6.50` mm ; Jours manquants = `1` (`03-01`) ; Jours incohérents = `4` (`03-01` à `03-04`).

### `serie_P_00.00_00.00_SYNTH_SANSGEL.csv` (366 lignes)
* **Jours valides (366) :** du `2048-01-01` au `2048-12-31`, 29 février compris (année bissextile), `t_min` alterne entre `0.01`, `0.05`, `0.10` et `0.20` (`precip = 0.00`).
* **Piège testé :** Arrondi prématuré avant comparaison au seuil ≤ 0 :
  * Un arrondi au dixième (`round(0.01, 1) == 0.0`) génère **92 faux jours de gel**.
  * Un arrondi à l'entier (`round(t_min) == 0`) génère **366 faux jours de gel**.

---

## 3. Points ouverts à valider

1. **Exclusion des jours incohérents (§5 vs §8) :** Le contrat distingue actuellement « jour incohérent » (§5) et « jour manquant » (§8). Si les pôles DEV et DATA décident que tout jour présentant une incohérence du §5 (`precip < 0`, température hors [-60 ; 60], `t_moy` hors [t_min ; t_max]) doit également être exclu du calcul comme jour manquant, les attendus de `serie_P_00.00_00.00_SYNTH_ABERRANT.csv` deviennent : **Gel ≤ 0 = `1` / Gel ≤ -2 = `0` / Pluie = `5.00` / Manquants = `4` / Incohérents = `4`**.
2. ~~**Identifiants hors contrat**~~ : réglé en revue (11/12/2026), les fichiers suivent maintenant le nommage du contrat. Les tests du dépôt data (`flora_data/tests/test_seuil_jour.py`) construisent leurs séries en mémoire et ne lisent pas ces CSV.
3. **Fenêtre temporelle d'agrégation :** Confirmation que le moteur calcule l'indicateur annuel sur l'année civile (`01/01` au `31/12`) et non sur la campagne climatique (`01/07` au `30/06` évoquée au §3).
4. **Validation du format décimal à l'ingestion :** Rejet amont des valeurs à plus de 2 décimales (ex. `-1.995`) avant insertion en base `NUMERIC(5,2)` pour éviter tout écart d'arrondi entre Python et PostgreSQL.
