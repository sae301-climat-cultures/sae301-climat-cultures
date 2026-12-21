# Décision : socle d'indicateurs, verdict naïf et verdict par stade

Date : 21/12/2026. Statut : décidé en discussion, rien n'est encore codé.

Sources : `15-comment-coder-un-indicateur.pdf`, `20-idees-indicateurs-sprint2.pdf`, `21-aller-plus-loin-analyse-par-zone.pdf` (docs du prof) ; module `sae301-flora-data/jimmy_data/` (moteur, précalcul) ; `sae301-climat-cultures/docs/J2/DATA/3-Referentiel-cultures-seuils/referentiel/seuils_retenus.csv`.

## 1. Structure : les indicateurs du prof sont les parents

- Les 6 indicateurs du prof (calcul **par année**) sont les **catégories parentes** :
  jours de gel, stress thermique, jours en T° optimale, GDD, pluie, bilan P − ET0.
- Nos indicateurs **par stade** (codés ou sourcés) se **rattachent** à un parent : ils en sont la version précise
  (ex. ÉCHAUDAGE = stress thermique, stade 3 du blé, t_max > 25 °C).
- Un indicateur sans parent possible devient **son propre parent** (ex. VERNALISATION du blé, besoin de froid).
  Chaque ajout doit être sourcé.
- Là où on n'a pas d'indicateur par stade, on prend **l'indicateur annuel du prof**, puis on regarde si on peut le
  transformer en indicateur de stade.

## 2. Rattachement actuel (✅ codé · 📄 sourcé non codé · 📅 repli annuel)

### Blé tendre d'hiver
| Parent | Par stade |
|---|---|
| Jours de gel | ✅ GEL, GEL_LETAL, GEL_MONTAISON, GEL_FLORAISON · 📄 dernière feuille -2, floraison 0, froid méiose < 2 |
| Stress thermique | ✅ ECHAUDAGE · 📄 méiose 32, floraison 30 |
| T° optimale | 📄 végétatif 15-20 (transformable en stade) |
| GDD | ✅ horloge des stades, CYCLE_LONG |
| Pluie | 📅 annuel |
| P − ET0 | 📄 déficit montaison-floraison 40 mm et Kc (transformable en stade, ETR/ETM) |
| VERNALISATION (propre parent) | 📄 45-60 jours à t_moy entre 3 et 10 °C |

### Maïs grain
| Parent | Par stade |
|---|---|
| Jours de gel | ✅ GEL, GEL_AUTOMNE · 📄 levée-végétatif 0 |
| Stress thermique | ✅ CHALEUR_FLORAISON, ARRET_REMPLISSAGE · 📄 végétatif 36, floraison grave 38 (niveau CRITIQUE) |
| T° optimale | 📄 seuil du cycle seul, 28-30 °C (valeur suspecte, à relire) |
| GDD | ✅ horloge, CYCLE_LONG |
| Pluie | 📅 annuel |
| P − ET0 | 📄 Kc sur 3 stades, pas de seuil de stress sourcé (9 mm/j est un besoin) |

### Tournesol
| Parent | Par stade |
|---|---|
| Jours de gel | ✅ GEL, GEL_FLORAISON · 📄 végétatif -6, remplissage 0 |
| Stress thermique | ✅ CHALEUR (t_moy > 28) · 📄 floraison t_max > 33 |
| T° optimale | 📄 végétatif 18-25 (transformable en stade) |
| GDD | ✅ horloge, CYCLE_LONG |
| Pluie | 📅 annuel |
| P − ET0 | ✅ EAU_VEGETATIVE · 📄 floraison 70 % |

Impossible avec nos 4 variables (t_min, t_max, t_moy, precip) : température du sol, effet desséchant (vent),
risque maladie (humidité).

## 3. Règles de construction

- **Phases → stades** : une table de correspondance par culture (les phases de la littérature ne sont pas nos
  stades). C'est le vrai travail, à vérifier culture par culture.
- **Plusieurs seuils pour un indicateur** : ils fixent les niveaux (ex. maïs chaleur floraison 36 → RISQUE,
  38 → CRITIQUE ; blé gel hiver -12 → RISQUE, -20/-25 → LETAL) au lieu des marges +25 % / +50 %.
- **Repli sur le seuil du cycle** quand un stade n'a pas de seuil : autorisé, mais **signalé** (il est souvent
  moins sévère que celui d'un stade sensible).

## 4. Deux verdicts côte à côte

Les 6 indicateurs annuels du prof sont **calculés pour toutes les cultures**, même quand on a mieux par stade.
Ils donnent gratuitement un **verdict naïf**, comparé au **verdict par stade**.

| | Verdict naïf | Verdict par stade |
|---|---|---|
| Règles | les 6 indicateurs annuels | nos règles par stade |
| Fenêtre | **année civile** (1 cycle = 1 an, 10 par période) | stades, pour chaque date de semis |
| Seuil | 1 par culture et par indicateur : seuil « CYCLE », sinon stade le plus sensible (signalé) | seuil du stade |
| Moteur | le même : `niveaux()`, pénalités 0,7 / 0,3, `verdict_simulation()` (80 / 50) | idem |

- Les indicateurs annuels comptent **seulement** dans le verdict naïf, pas dans le verdict par stade.
- Stockage : une colonne `methode` (`NAIF` / `STADE`) dans la table des faits.
- Les écarts entre les deux verdicts sont la démonstration de soutenance (ex. jours > 36 °C hors floraison :
  A_RISQUE en naïf, VIABLE par stade ; gel tardif pile à la floraison : l'inverse). Garder ces cas exemples.

### Règles du verdict naïf
| Parent | Règle | Seuil |
|---|---|---|
| Jours de gel | nb jours t_min ≤ seuil > nombre toléré | seuil sourcé, toléré = P90 |
| Stress thermique | nb jours t_max > seuil > nombre toléré | idem |
| T° optimale | part des jours dans [t_opt_min ; t_opt_max] < minimum requis | bornes sourcées, minimum = **P10** |
| GDD | GDD annuels < somme des `dj_passage` | référentiel (version naïve de NON_BOUCLE) |
| Pluie | cumul annuel < besoin en eau | `BESOIN_EAU.CYCLE` : blé 400, maïs 650, tournesol 800 mm |
| P − ET0 | affiché, **hors score** | aucun seuil sourcé |

### Calibration du naïf
- P90 (maximums tolérés) et **P10** (T° optimale) sur **SAFRAN 1991-2020**, pondérés par les départements où la
  culture est cultivée, comme `preparer_referentiel.py`.
- **Recalibrer sur des années civiles** : ne pas reprendre les P90 actuels, calculés sur la tranche semis → fin de
  cycle.
- Par construction, la référence sort presque toujours VIABLE : le naïf mesure l'écart du futur au climat récent,
  pas une viabilité absolue. À dire en soutenance.

## 5. À faire / à vérifier

Suivi dans les issues #191 (table phase → stade), #192 (corrections du référentiel), #193 (fenêtre annuelle), #194 (migration 06), #143, #144, #145, #195, #196 (indicateurs), #33 (calibration), #197 (verdict naïf), #198 (affichage), #199 (cas exemples).

- [ ] Table phase → stade pour blé, maïs, tournesol.
- [ ] Relire la T° optimale du maïs (28-30 °C en t_moy, suspecte).
- [ ] Revérifier `utilise_application` dans le xlsx (le CSV a des colonnes mal découpées).
- [ ] Trouver un seuil de stress hydrique pour le maïs.
- [ ] Coder : fenêtre annuelle à côté de `moteur.simuler()`, colonne `methode`, recalibration annuelle,
      faire suivre base et application.

## 6. Risques et limites

- **Charge.** Le moteur (fenêtre annuelle), la migration, la recalibration, les vues et le site ne tiennent pas dans la seule semaine du 8 février. Le travail est étalé sur J4.1 (référentiel, moteur, indicateurs, migration) et J4.2 (calibration, verdict naïf, affichage).
- **Migrations.** La colonne `methode` passe par une nouvelle migration `sql/06_*.sql`. On ne modifie jamais une migration déjà appliquée : `migrer.py` vérifie leur empreinte et le déploiement s'arrête si elle change.
- **SAFRAN.** La calibration P90 / P10 dépend de l'accès à SAFRAN, à vérifier dès le début de J4.1. Repli s'il n'est pas là à temps : seuils sourcés seuls, sans tolérance calibrée, et c'est dit dans le site et dans ce document.
- **Année civile.** Le verdict naïf compte par année civile. Pour une culture d'hiver comme le blé, semé en octobre, l'année civile coupe le cycle en deux. C'est voulu (c'est ce que fait un calcul annuel simple), mais c'est une limite à dire, et c'est aussi ce qui rend la comparaison avec le verdict par stade parlante.
- **Autres cultures.** Chaque culture ajoutée au J4 (orge, colza, betterave…) a besoin de sa propre table phase → stade et de ses 6 indicateurs annuels. C'est un critère de chaque issue de culture (#14, #163 à #170).
- **Référence.** Par construction, le naïf calibré sur 1991-2020 sort presque toujours VIABLE sur la référence : il mesure l'écart du futur au climat récent, pas une viabilité absolue.
