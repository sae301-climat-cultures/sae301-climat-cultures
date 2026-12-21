# Guide GitHub de l'équipe

Ce guide explique, pas à pas, comment on travaille sur GitHub pour Magensia : trouver son issue, se désigner relecteur, créer sa branche, ouvrir sa PR, relire celle d'un autre et fusionner. Les règles elles-mêmes (sprints, répartition, contenu des archives) sont dans [`organisation-j3-j4.md`](organisation-j3-j4.md).

## Le cycle en bref

```
Issue assignée  →  /relis (un autre membre)  →  branche depuis dev  →  commits
      →  PR vers dev avec « Closes #N »  →  relecture et approbation  →  fusion
      →  l'issue se ferme  →  la milestone avance
```

Une issue = une branche = une PR. Une PR ne ferme qu'une issue.

## 1. Trouver son travail

- **Ses issues** : onglet *Issues*, filtre `is:open assignee:@me`.
- **Le sprint en cours** : onglet *Issues* > *Milestones*. Un sprint = une semaine d'IUT (J3.1, J3.2, ...). La barre de progression avance à chaque issue fermée.
- **Ce qui bloque** : dans la colonne de droite d'une issue, la rubrique *Relationships* montre « Blocked by ». On ne commence pas une issue bloquée tant que celle qui la bloque n'est pas fusionnée, sauf pour préparer.
- **Échanger une issue** : c'est permis, en le disant dans un commentaire de l'issue et en changeant l'assigné.

## 2. Lire une issue

Toutes les issues ont le même plan :

| Rubrique | À quoi elle sert |
|---|---|
| Objectif | Pourquoi on fait ce travail |
| Attendu de l'énoncé | Ce que le prof attend derrière |
| Critères d'acceptation | Les cases à cocher. L'issue est finie quand toutes sont cochées |
| Dépend de | Ce qui doit être fusionné avant |
| Hors périmètre | Ce qu'on ne fait pas ici (ne pas déborder) |
| Liens | Fichiers et docs à lire |
| Relecture | Le relecteur désigné |

Si une issue paraît trop grosse pour un ou deux jours, on la découpe : on le dit dans un commentaire et on crée la seconde issue avec le même plan (bouton *New issue*, modèle « Tâche ou story »).

## 3. Se désigner relecteur : `/relis`

Chaque PR doit être approuvée par une autre personne que son auteur. Pour s'en charger :

**Sur une issue** (le plus simple, avant que la PR existe) : écrire un commentaire qui contient seulement

```
/relis
```

Le bot ajoute « Relecteur : @ton-login » dans l'issue et répond « @ton-login relira la PR de cette issue ». Quand la PR sera ouverte avec `Closes #N`, la relecture te sera demandée toute seule.

**Sur une PR déjà ouverte** : même commentaire `/relis` dans la PR. Tu es ajouté aux relecteurs.

La commande refuse :
- la personne assignée à l'issue (on ne relit pas son propre travail) ;
- l'auteur de la PR ;
- un second relecteur si l'issue en a déjà un. Pour céder sa place, on efface la ligne « Relecteur » dans l'issue (*...* > *Edit*).

Une réaction 👍 sur ton commentaire veut dire que la commande est passée. Sinon, regarder l'onglet *Actions*, workflow « Relecteur ».

Règles de l'équipe : un DATA relit au moins une PR DEV par sprint et inversement, et on répond à une demande de relecture sous 48 h.

## 4. Créer sa branche

Le plus simple : dans l'issue, colonne de droite, *Development* > *Create a branch*. GitHub propose un nom tiré du titre de l'issue, avec ses accents : **le remplacer** par un nom au format ci-dessous (par exemple `feat/131-jours-de-gel`). Vérifier que la branche part de `dev`, puis la récupérer :

```bash
git fetch origin
git switch feat/131-jours-de-gel
```

Ou à la main, depuis un `dev` à jour :

```bash
git switch dev
git pull
git switch -c feat/131-jours-de-gel
```

Nom de branche : `type/numero-sujet`, en minuscules et sans accents.

| Type | Pour |
|---|---|
| `feat` | une fonctionnalité |
| `fix` | une correction de bug |
| `docs` | de la documentation |
| `data` | référentiel, seuils, données |
| `test` | des tests seuls |
| `chore` | outillage, CI, organisation |

## 5. Travailler et commiter

```bash
git add chemin/du/fichier
git commit -m "Jours de gel : calcul par point de grille"
git push -u origin feat/131-jours-de-gel     # la première fois, ensuite : git push
```

- Des commits petits, avec un message qui dit ce qui change.
- Jamais de secret dans le dépôt : mots de passe, `.env`, clés d'API. Ils vont dans les variables d'environnement ou les secrets GitHub.
- On ne modifie jamais une migration déjà appliquée (`sql/0*.sql`) : on en ajoute une nouvelle. Une migration par PR ; si deux PR visent le même numéro, la seconde prend le suivant juste avant de fusionner.
- Les tests se lancent en local avec `pytest -q`.

## 6. Ouvrir la PR

1. Après le premier `git push`, GitHub propose *Compare & pull request*.
2. **Base : `dev`** (c'est la valeur par défaut). Jamais `main` directement.
3. Le modèle de PR s'affiche. Si la branche a été créée depuis l'issue (*Create a branch*), le bot complète tout seul, quelques secondes après l'ouverture :
   - `Closes #131` en première ligne ;
   - la milestone, les labels et la personne assignée, recopiés depuis l'issue ;
   - la ligne « Relecteur » de la section Relecture, si un relecteur est noté dans l'issue.

   Si la branche a été créée à la main, la PR n'est pas reliée à l'issue : écrire soi-même en première ligne
   ```
   Closes #131
   ```
   Le bot complète alors le reste dès que la description est enregistrée. `Closes #N` est ce qui fermera l'issue à la fusion et fera avancer la milestone.
4. Remplir « Ce qui change » et cocher « Comment c'est vérifié ». Les consignes entre `<!--` et `-->` ne s'affichent pas : écrire en dessous. Une PR ouverte sans issue liée ou sans « Ce qui change » reçoit un commentaire du bot.
5. Recharger la page et vérifier que milestone, labels et relecteur sont bien là. Sinon, regarder l'onglet *Actions*, workflow « Relecteur ».

Si le travail n'est pas fini mais qu'on veut un avis : ouvrir la PR en *Draft* (*Create draft pull request*), puis *Ready for review* quand c'est prêt.

Si un relecteur est noté dans l'issue, il est demandé tout seul à l'ouverture. Sinon, demander à quelqu'un de commenter `/relis` sur la PR.

## 7. Relire une PR

1. Onglet *Files changed* : lire le code, commenter une ligne avec le **+** qui apparaît au survol.
2. Vérifier les critères d'acceptation de l'issue un par un. Lancer le code ou les tests si besoin :
   ```bash
   git fetch origin
   git switch feat/131-jours-de-gel
   pytest -q
   ```
3. *Review changes* (en haut à droite), puis :
   - **Approve** si tout est bon ;
   - **Request changes** s'il faut corriger, en disant quoi ;
   - **Comment** pour une question sans bloquer.

Copilot peut relire en plus, mais son avis ne compte pas comme approbation.

**Important** : l'approbation doit venir après le dernier push. Si l'auteur pousse un commit après ton approbation, la PR se rebloque et il faut approuver à nouveau.

## 8. Fusionner

La fusion se fait par **l'auteur de la PR**, quand :
- une approbation d'une autre personne est là ;
- la CI est verte (« All checks have passed ») ;
- il n'y a pas de conflit.

Bouton *Merge pull request*, puis *Delete branch*. L'issue se ferme toute seule grâce à `Closes #N`.

Si `dev` a avancé et que GitHub signale un conflit :

```bash
git switch feat/131-jours-de-gel
git fetch origin
git merge origin/dev        # régler les conflits, puis :
git add .
git commit
git push
```

Ce nouveau push demande une nouvelle approbation.

**`dev` vers `main`** : le site est déployé depuis `main`. Le passage de `dev` à `main` se fait par une PR `dev` → `main`, relue comme les autres, en fin de sprint ou quand une version est prête à être mise en ligne.

## 9. Le dépôt `jimmy-data`

Le code de l'API et du moteur est dans le dépôt `sae301-climat-cultures/jimmy-data`. Les issues, elles, restent toutes dans le dépôt principal.

- La branche part de `main` (pas de `dev` dans `jimmy-data`) et la PR vise `main`.
- Pour fermer l'issue du dépôt principal, écrire le nom complet :
  ```
  Closes sae301-climat-cultures/sae301-climat-cultures#202
  ```
- `/relis` fonctionne seulement dans les PR de `jimmy-data`. Si tu t'es désigné sur l'issue avant l'ouverture de la PR, la relecture t'est demandée toute seule ; sinon, commente aussi `/relis` dans la PR.
- Une issue qui touche les deux dépôts se fait en deux PR. L'issue se ferme avec la seconde : seule celle-là contient `Closes`.

## 10. Labels et milestones

| Label | Sens |
|---|---|
| `DATA` / `DEV` / `Transverse` | Pôle concerné |
| `tâche` / `story` | Travail technique / fonctionnalité vue par l'utilisateur |
| `MVP` / `après MVP` | Nécessaire au MVP ou non |
| `rendu` | Produit une pièce de l'archive à rendre |
| `F1` à `F11` | Fonctionnalité du cahier des charges |
| `documentation`, `accessibility`, `bug` | Nature du travail |

Les milestones J3.1 à J5.3 sont les sprints, calés sur les semaines d'IUT. La milestone « Bonus » n'a pas de date : on y pioche seulement si un sprint finit en avance.

## 11. Un bug

Bouton *New issue*, modèle « Défaut » : ce qui se passe, ce qui devrait se passer, comment le reproduire. On le rattache au sprint en cours si on le corrige tout de suite.

## 12. Quand ça bloque

| Message ou situation | Ce qu'il faut faire |
|---|---|
| « Review required » | Il manque une approbation : demander à quelqu'un de commenter `/relis` sur la PR |
| « New changes require approval from someone other than the last pusher » | Un commit a été poussé après l'approbation : le relecteur doit approuver à nouveau |
| « Some checks were not successful » | Ouvrir *Details* sur le contrôle rouge, corriger, repousser |
| « The head ref may contain hidden characters » | La branche a des accents (nom proposé par GitHub) : recréer la branche avec un nom sans accent |
| Milestone, labels ou relecteur absents de la PR | La PR n'est pas reliée à l'issue : ajouter `Closes #N` en première ligne et enregistrer |
| L'issue ne s'est pas fermée après la fusion | La PR ne visait pas `dev`, ou `Closes #N` manquait : fermer l'issue à la main en citant la PR |
| `/relis` ne répond pas | Vérifier que le commentaire commence par `/relis`, puis regarder l'onglet *Actions* |
| « tu es assigné·e à cette issue » | Normal : la relecture revient à quelqu'un d'autre |
| Urgence, personne pour relire | Le chef de projet (seul administrateur) peut contourner la règle ; la raison est écrite dans la PR |

## 13. Rappels

- Le journal IA est individuel : chacun tient le sien, il n'y a pas d'issue pour ça.
- La fiche de revue de sprint se remplit à la fin de chaque jalon (modèle dans [`organisation-j3-j4.md`](organisation-j3-j4.md) §7).
- Une décision prise en équipe s'écrit dans [`decisions.md`](decisions.md).
