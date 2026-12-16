# Référentiel de cultures en base : ce qu'il y a, ce qu'on peut en faire

FLORA2050 (SAÉ 3.01, groupe FA2). Du pôle DATA au pôle DEV, le 01/12/2026.

## En bref

- `sql/04_referentiel_candidat.sql` charge **3 cultures, 11 stades et 11 règles** dans `dim_culture`,
  `dim_stade` et `regle_stade`. C'est ce que le moteur de verdict interroge.
- **Tout est `est_test = true`** : seuls la culture maïs, ses quatre stades et neuf règles ont été relus par une
  personne. Le schéma l'impose : une ligne
  `est_test = false` est refusée tant que `verifie_par` et `date_verif` sont vides (`ck_*_tracabilite`).
- Affichez ces lignes comme **provisoires**, jamais comme sourcées. Les noms de culture portent « (candidat) ».

## Charger

Après `01_schema.sql` et `02_donnees_reference.sql` :

```
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f sql/04_referentiel_candidat.sql
```

Le fichier est dans une transaction (`BEGIN … COMMIT`) et s'écrit dans le schéma `flora`.
**Il n'est pas rejouable** : un second chargement échoue sur `dim_culture.nom` (UNIQUE). Pour le refaire,
supprimer d'abord les trois cultures : `DELETE FROM flora.dim_culture WHERE nom LIKE '%(candidat)'`
(les stades et les règles partent en cascade).

Contrôlé le 01/12/2026 sur un PostgreSQL 16 jetable : schéma + données de référence + ce fichier se chargent sans
erreur, toutes les contraintes `CHECK` passent, et une ligne `est_test = false` sans relecteur est bien refusée.
Non encore chargé dans la base partagée du groupe.

## Ce que contient chaque table

| Table | Lignes | Ce qu'on y lit |
|---|---|---|
| `dim_culture` | 3 | blé tendre d'hiver, maïs grain, tournesol : température de base et plafond, plage de semis (jour de l'année), durée maximale du cycle |
| `dim_stade` | 11 | stades dans l'ordre (`ordre`), bornes BBCH, `dj_passage` = degrés-jours **depuis le début du stade** |
| `regle_stade` | 11 | test du jour (`variable`, `comparateur`, `seuil_jour`), puis agrégat comparé à `seuil_stade` |

Exemple, les règles du maïs :

```sql
SET search_path TO flora;
SELECT c.nom, s.ordre, s.nom_stade, r.code, r.variable, r.comparateur, r.seuil_jour,
       r.seuil_stade, r.statut_source
FROM dim_culture c JOIN dim_stade s USING (id_culture) JOIN regle_stade r USING (id_stade)
WHERE c.nom LIKE 'Maïs%' ORDER BY s.ordre, r.code;
```

| Stade | Règle | Un jour compte si | `statut_source` |
|---|---|---|---|
| Levée à début floraison | GEL | `t_min <= 0` | UNIQUE |
| Floraison | CHALEUR_FLORAISON | `t_max >= 36` | VERIFIEE |
| Remplissage à maturité | ARRET_REMPLISSAGE | `t_max > 40` | CONTRADICTOIRE |

Les onze règles sont listées avec leurs sources, désaccords et suppositions dans
`regles_candidates.csv` (dépôt Jimmy-Data, `reference/referentiel/candidat/`).

Les seuils recherchés pour les 10 cultures, avec leurs sources, sont dans `docs/data/seuils-toutes-cultures/`.
Ils ne sont pas chargés en base.

## À lire avant de s'en servir

1. **`seuil_stade` est calculé, pas sourcé.** C'est la valeur dépassée par un cycle sur dix en 1991-2020 (climat
   SAFRAN). Il dit « combien de jours sont normaux », pas « combien la plante tolère ». Ne pas l'afficher comme un
   seuil agronomique.
2. **`statut_source = VERIFIEE` ne veut pas dire relu.** C'est l'état de la **source** (plusieurs pages concordantes
   lues pendant la recherche). La culture maïs, ses quatre stades et neuf règles ont un relecteur
   (`verifie_par`, 03/12/2026) : les cinq règles de gel du blé, les trois règles du
   maïs et `CHALEUR` du tournesol. Ces lignes sont en `source_type = 'PRIMAIRE'` (`SECONDAIRE` pour le tournesol) mais
   restent `est_test = true`. Les cultures et les stades du blé et du tournesol ne sont pas relus.
3. **Seuil à zéro jour toléré.** Avec `seuil_stade = 0` et la formule du contrat (`OK` si `e < -m_risque`), un
   stade sans aucun jour de stress serait classé `RISQUE`. **La base refuse `seuil_stade = 0`** (contrainte
   `> 0`) : on écrit `seuil_stade = 0,5` avec des marges absolues (`type_marge = 'ABSOLUE'`).
4. **Degrés-jours du maïs** : la source calcule `(Tmin + min(Tmax, 30)) / 2 - 6`. `methode_dj` était un paramètre global à deux valeurs ; il est maintenant une colonne de `dim_culture` à trois valeurs (`SIMPLE`, `PLAFOND`, `MIN_MAX`) : blé `PLAFOND`, maïs `MIN_MAX`, tournesol `SIMPLE`.

## D'où viennent les seuils de gel

Les seuils de gel par phase (blé, maïs, tournesol) viennent des fichiers plante du modèle STICS 10.5.0,
distribution officielle (modèle sous licence CeCILL-C v2.1), extraits par `flora_data.outils.extraire_stics`.
Maïs `corn` et blé sont confirmés par le livre Quae (Beaudoin et al., 2023, CC BY-NC-ND 4.0). Le tournesol est
un **prototype** du modèle ; le colza a ses fichiers STICS extraits mais pas de règle en base. Détail dans
`docs/verification-referentiel-cultures.md` (dépôt Jimmy-Data), §3 bis et 3 ter.

Les tables brutes de l'extraction (`stics_seuils_phase.csv`, `stics_parametres.csv`, `stics_varietes.csv`) n'ont
pas de table en base : elles servent à la relecture, pas aux requêtes de l'application.

## Passer de « candidat » à « réel »

Pour chaque ligne : une personne relit la source, renseigne `verifie_par` et `date_verif`, passe `source_type` à
`PRIMAIRE` si la source l'est, puis `est_test` à `false`. La base refuse la bascule tant que la traçabilité est
incomplète. Retirer « (candidat) » du nom à ce moment-là.
