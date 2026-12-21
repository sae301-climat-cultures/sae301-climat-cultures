# Rôles de l'équipe

Chacun a un rôle. Le référent d'une partie ne la fait pas tout seul, il vérifie qu'elle est faite et bien faite. Le travail lui-même reste réparti par les issues. Quand le référent est absent, son suppléant prend le relais.

Proposition à valider en séance au début du J3 (issue #159). Le plan de continuité (#139) repart de ces binômes.

## En bref

| Rôle | Référent | Suppléant | Ce qu'il garantit |
|---|---|---|---|
| Chef de projet | Ethan (@Lord8814) | Manoah (@Manoah007) | Les sprints avancent et le travail est bien réparti |
| Référent BDD | Manoah (@Manoah007) | Simon (@simon-jamain) | La base reste cohérente, les migrations passent dans l'ordre |
| Référent intégration | Nina (@Ninagupec) | Arvin (@AG7dev) | Le site et Jimmy-Data se parlent, `dev` marche |
| Référent qualité | Arvin (@AG7dev) | Minh-Tam (@Nguyen9Minh-Tam) | Rien n'est fusionné sans tests ni relecture |
| Référent déploiement | Simon (@simon-jamain) | Ethan (@Lord8814) | Le site en ligne marche, les secrets restent secrets |
| Scribe | Minh-Tam (@Nguyen9Minh-Tam) | Nina (@Ninagupec) | Ce qu'on décide et ce qu'on rend est écrit quelque part |

## Le détail

### Chef de projet : Ethan, suppléant Manoah

Il prépare les milestones (un sprint = une semaine d'IUT) et répartit les issues, trois ou quatre par personne. Quand deux personnes ne sont pas d'accord ou qu'une issue déborde, c'est lui qui tranche, et la décision part dans `decisions.md`.

C'est aussi le seul administrateur de l'organisation. En cas d'urgence il peut passer outre la règle d'approbation, à condition d'écrire pourquoi dans la PR. Il ne s'en sert pas pour faire à la place des autres.

### Référent BDD : Manoah, suppléant Simon

- Relit les PR qui touchent au schéma ou ajoutent une migration `sql/0*.sql`.
- Veille à ce qu'on ne modifie jamais une migration déjà appliquée, et que deux PR ne prennent pas le même numéro.
- Garde un œil sur les chargements dans AlwaysData : la place qui reste, le temps que ça prend, les données qui manquent.

### Référent intégration : Nina, suppléant Arvin

Tout changement du contrat entre le site et Jimmy-Data (routes, formats, versions) passe par le référent intégration. Après une grosse fusion, il vérifie que `dev` se lance toujours. En fin de sprint, il prépare la PR de `dev` vers `main` et s'assure que tout ce qu'elle embarque a été relu.

### Référent qualité : Arvin, suppléant Minh-Tam

- Surveille la CI des deux dépôts. Si `dev` passe au rouge, on répare avant d'ajouter quoi que ce soit.
- Relance quand une demande de relecture attend depuis plus de 48 h.
- Vérifie, quand une issue se ferme, que ses critères d'acceptation sont vraiment cochés.

### Référent déploiement : Simon, suppléant Ethan

Il gère le compte AlwaysData et la mise en ligne depuis `main`. Les secrets (mots de passe, clés d'API, clé de déploiement) vont dans les secrets GitHub ou les variables d'environnement, jamais dans le dépôt. Si une mise en ligne casse le site, il sait remettre la version d'avant.

### Scribe : Minh-Tam, suppléante Nina

- Écrit le compte rendu de chaque séance : ce qui a été décidé, qui fait quoi.
- Remplit avec l'équipe la fiche de revue de sprint à la fin de chaque jalon, et reporte les décisions dans `decisions.md`.
- Avant le tag d'un jalon, vérifie que l'archive contient tout ce que l'énoncé demande.

## Qui porte quoi

| Membre | Référent de | Suppléant de |
|---|---|---|
| Ethan | Chef de projet | Déploiement |
| Manoah | BDD | Chef de projet |
| Simon | Déploiement | BDD |
| Nina | Intégration | Scribe |
| Arvin | Qualité | Intégration |
| Minh-Tam | Scribe | Qualité |

## Quand le suppléant prend le relais

Dès que le référent annonce une absence, ou dès qu'on la constate, le suppléant prend la main. Il prévient l'équipe et reprend là où ça en était, sans refaire ce qui est déjà fait. Au retour du référent, il lui raconte ce qui a bougé.

Pour les accès et la conduite à tenir en cas de panne, voir le plan de continuité (#139). Aucun mot de passe n'est écrit ici.

## Changer de rôle

C'est possible en cours de route : on en parle en séance, on modifie ce fichier par une PR et on note le changement dans `decisions.md`.
