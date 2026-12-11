# Attendus des séries de test synthétiques

**Recalculé par :** ……………………………………………………, **le :** …… / …… / 2026

---

## 1. Synthèse des résultats attendus (lecture littérale du contrat)

| Fichier | Gel ($\le 0$) | Gel ($\le -2$) | Cumul pluie (mm) | Jours manquants | Jours incohérents | Erreurs détectées par le cas |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `serie_TEST_SYNTH_manquant.csv` | 2 | 1 | 1.50 | 1 | 0 | Remplacement de `t_min` vide par `0` ou `t_moy` ; conservation de `precip` sur une journée déclarée manquante (§8). |
| `serie_TEST_SYNTH_seuil.csv` | 6 | 3 | 0.00 | 0 | 0 | Comparaison stricte (`<` au lieu de `<=`) sur les seuils `0` et `-2` ; traitement de `-0.00` et des valeurs entières sans décimales (`-2`). |
| `serie_TEST_SYNTH_aberrant.csv` | 3 | 1 | 6.50 | 1 | 4 | Non-exclusion du jour manquant `t_min > t_max` (§8) ; détection des incohérences (§5 : Kelvin `273.15`, `precip < 0`, `precip > 500`, `t_moy` hors bornes) ; comptage par jour (`n_incoherences` = 4 et non 5). |
| `serie_TEST_SYNTH_sansgel.csv` | 0 | 0 | 0.00 | 0 | 0 | Arrondi prématuré avant comparaison au seuil (92 faux jours si arrondi au dixième, 365 si arrondi à l'entier). À coupler impérativement à un cas positif. |

---

## 2. Détail du calcul par fichier

### `serie_TEST_SYNTH_manquant.csv` (3 lignes)
* **Jours valides (2) :**
  * `2025-01-10` : `t_min = -1.00` ($\le 0$), `precip = 0.00`
  * `2025-01-12` : `t_min = -3.00` ($\le 0$ et $\le -2$), `precip = 1.50`
* **Jour manquant (1) :**
  * `2025-01-11` : `t_min` vide (`t_moy = -1.00`, `precip = 10.00`). La journée entière est exclue (§8).
* **Pièges testés :**
  * Imputation par `0` ou par `t_moy` (`-1.00`) $\rightarrow$ ferait passer le gel ($\le 0$) de `2` à `3`.
  * Exclusion partielle ne filtrant que les températures $\rightarrow$ ferait passer le cumul de pluie de `1.50` à `11.50`.

### `serie_TEST_SYNTH_seuil.csv` (7 lignes)
* **Jours comptabilisés au seuil $\le -2$ (3) :** `2025-02-01` (`-2.00`), `2025-02-02` (`-2.01`), `2025-02-04` (`-2`).
* **Jours comptabilisés au seuil $\le 0$ (6) :** les 3 précédents + `2025-02-03` (`-1.99`), `2025-02-05` (`0.00`), `2025-02-06` (`-0.00`).
* **Jour exclu des deux seuils (1) :** `2025-02-07` (`0.01`).
* **Pièges testés :**
  * Opérateur `<` strict au lieu de `<=` $\rightarrow$ donne `1` jour au seuil `-2` et `4` jours au seuil `0`.
  * Échec de parsing sur entier sans décimale (`-2`) ou gestion défaillante du zéro négatif (`-0.00`).

### `serie_TEST_SYNTH_aberrant.csv` (5 lignes)
Conformément au contrat (§5 et §8), seul `t_min > t_max` déclare un jour manquant parmi les cas d'incohérence testés ; les autres anomalies sont signalées dans `n_incoherences` sans réparation ni exclusion de calcul :
* **`2025-03-01`** (`t_min = -2.00`, `t_max = -5.00`, `precip = 1000.00`) : **1 jour manquant** (`t_min > t_max`, §8) et **1 jour incohérent** (cumul de 2 anomalies comptées pour 1 seul jour, §5). Exclu des indicateurs.
* **`2025-03-02`** (`t_min = -1.00`, `t_max = 2.00`, `precip = -0.50`) : **1 jour incohérent** (`precip < 0`). Conservé dans le calcul : gel $\le 0$ (+1), pluie (`-0.50`).
* **`2025-03-03`** (`t_min = 273.15`, `t_max = 275.15`, `precip = 0.00`) : **1 jour incohérent** (température hors $[-60 ; 60]$, erreur d'unité Kelvin). Conservé dans le calcul : pas de gel, pluie (`0.00`). *Note : qu'elle soit exclue ou non, cette ligne n'impacte ni le gel ni le cumul de pluie ; seul `n_incoherences` la détecte.*
* **`2025-03-04`** (`t_min = -3.00`, `t_max = 4.00`, `t_moy = 5.00`, `precip = 2.00`) : **1 jour incohérent** (`t_moy` hors de $[t_{min} ; t_{max}]$). Conservé dans le calcul : gel $\le 0$ (+1), gel $\le -2$ (+1), pluie (`2.00`).
* **`2025-03-05`** (`t_min = -1.00`, `t_max = 3.00`, `t_moy = 1.00`, `precip = 5.00`) : **1 jour valide**. Conservé dans le calcul : gel $\le 0$ (+1), pluie (`5.00`).
* **Totaux littéraux :** Gel $\le 0$ = `3` (`03-02`, `03-04`, `03-05`) ; Gel $\le -2$ = `1` (`03-04`) ; Cumul pluie = `-0.50 + 0.00 + 2.00 + 5.00 = 6.50` mm ; Jours manquants = `1` (`03-01`) ; Jours incohérents = `4` (`03-01` à `03-04`).

### `serie_TEST_SYNTH_sansgel.csv` (365 lignes)
* **Jours valides (365) :** du `2025-01-01` au `2025-12-31`, `t_min` alterne entre `0.01`, `0.05`, `0.10` et `0.20` (`precip = 0.00`).
* **Piège testé :** Arrondi prématuré avant comparaison au seuil $\le 0$ :
  * Un arrondi au dixième (`round(0.01, 1) == 0.0`) génère **92 faux jours de gel**.
  * Un arrondi à l'entier (`round(t_min) == 0`) génère **365 faux jours de gel**.

---

## 3. Points ouverts à valider

1. **Exclusion des jours incohérents (§5 vs §8) :** Le contrat distingue actuellement « jour incohérent » (§5) et « jour manquant » (§8). Si Lord décide que tout jour présentant une incohérence du §5 (`precip < 0`, température hors $[-60 ; 60]$, `t_moy` hors $[t_{min} ; t_{max}]$) doit également être exclu du calcul comme jour manquant, les attendus de `serie_TEST_SYNTH_aberrant.csv` deviennent : **Gel $\le 0$ = `1` / Gel $\le -2$ = `0` / Pluie = `5.00` / Manquants = `4` / Incohérents = `4`**.
2. **Identifiants hors contrat (`id_point`, `source`, `scenario`) :** Les fichiers synthétiques utilisent `id_point = TEST` (au lieu du format `P_{lat}_{lon}`), `source = SYNTHETIQUE` et des valeurs de `scenario` en minuscules (`manquant`, `seuil`, `aberrant`, `sansgel`, alors que les tests existants vérifient `[A-Z0-9]+`). À confirmer que les tests de calcul lisent directement les CSV sans passer par l'ingestion stricte en base ou la validation regex du jeu de référence.
3. **Fenêtre temporelle d'agrégation :** Confirmation que le moteur calcule l'indicateur annuel sur l'année civile (`01/01` au `31/12`) et non sur la campagne climatique (`01/07` au `30/06` évoquée au §3).
4. **Validation du format décimal à l'ingestion :** Rejet amont des valeurs à plus de 2 décimales (ex. `-1.995`) avant insertion en base `NUMERIC(5,2)` pour éviter tout écart d'arrondi entre Python et PostgreSQL.