# Organisation des jalons J3, J4 et J5

> Mise à jour du 21/12/2026, avant la reprise du lundi 4 janvier 2027.

Ce document dit comment on travaille pendant J3 et J4 : les sprints, les issues, les relectures et ce qu'on met dans chaque archive. Tout ce qu'on produit vit dans ce dépôt ou dans celui de Jimmy-Data. L'archive rendue n'est qu'un extrait.

## 1. Ce qu'on doit rendre

### J3 (MVP)

| Pôle | Attendu de l'énoncé | Où on en est au 21/12 | Issues |
|---|---|---|---|
| DATA | Dimensions peuplées en base | Migrations `sql/01` à `05`, base de démonstration IdF + Gers en ligne | #125, #126, #137 |
| DATA | Une requête qui joint dimensions et séries de l'API | Requêtes en étoile sur les faits (`tests/sql`) | #127 |
| DATA | Un indicateur calculé (jours de gel) | Le moteur compte déjà le gel par stade | #131, #132 |
| DATA | Une restitution simple | Fiche commune (pages calculées) | #134 |
| DATA | Le jeu d'essais | `tests/jeu_test_moteur`, échantillon E1 et cas limites | #133 |
| DEV | Application MVP communicante | Pages calculées derrière `FLORA_MAQUETTE=0` ; en ligne, c'est la maquette | #129 |
| DEV | Client API opérationnel (le back-end récupère les séries Open-Meteo) | `app/services/jimmy_data_client.py`, 12 tests | #128 |
| DEV | Navigation de base | Accueil, département, commune, culture | #129, #135, #87 |
| Ensemble | MVP déployé avec l'indicateur de DATA intégré par DEV | Déploiement depuis `main` en place | #158, #136, #137, #138 |
| Ensemble | Plan de continuité de l'équipe, rôles tracés | Rien | #139, #159 |
| Ensemble | Fiche de revue de sprint | Rien | #140 |

### J4

| Pôle | Attendu de l'énoncé | Issues |
|---|---|---|
| DATA | Plusieurs indicateurs : degrés-jours, gel, stress thermique, bilan hydrique (P − ET0, ET0 par Hargreaves) | #143, #144, #145 |
| DATA | Restitution avancée : cartes, courbes d'évolution | #148, #149, #61 |
| DATA | Décalage des zones de culture d'ici 2050, sur la France entière | #142, #152, #57 |
| DATA | Mesures RGPD : anonymisation, consentement | #153, #76, #77 |
| DATA | Contrôle qualité des données | #150 |
| DEV | Ergonomie et accessibilité | #151 |
| DEV | Incertitude : au moins deux modèles, une fourchette | #85, #58, #60 |
| DEV | Sécurité : authentification, validation des entrées | #147 |
| DEV | Erreurs fines de l'API et cache | #146, #81, #82 |
| Ensemble | Indicateurs et verdict justifié affichés en ligne | #154 |
| Ensemble | Fiche de revue de sprint, archive | #155, #156 |

## 2. Calendrier

Calé sur le calendrier d'alternance 2026-2027 (B2 INFO AGED). Un sprint = une semaine à l'IUT : un sprint n'avance que sur une semaine de cours. Chaque jalon utilise trois semaines de cours.

| Jalon | Semaines de cours | Fin |
|---|---|---|
| J3 (MVP) | 4 janv., 18 janv., 25 janv. | 29 janvier |
| J4 (sprint 2) | 8 fév., 1er mars, 8 mars | 12 mars |
| J5 (clôture et soutenance) | 22 mars, 30 mars, 19 avr. | 23 avril |

| Sprint | Semaine IUT | Échéance | Objectif | Fin de sprint |
|---|---|---|---|---|
| J3.1 Brancher | 4 au 8 janv. | 08/01 | Base du MVP chargée, client qui ramène de vraies séries, pages réelles en ligne | De vraies données arrivent dans le site |
| J3.2 Premier indicateur | 18 au 22 janv. | 22/01 | Jours de gel calculés, écrits en base, affichés, vérifiés à la main | Un chiffre juste qu'on sait expliquer |
| J3.3 Intégration et rendu | 25 au 29 janv. | 29/01 | Bout en bout en ligne, plan de continuité, revue de sprint, archive | On choisit une commune, on voit l'indicateur, en ligne |
| J4.1 Enrichir et passer à la France | 8 au 12 fév. | 12/02 | France entière, plusieurs indicateurs, erreurs API, cache, sécurité | Le site ne plante pas quand l'API répond mal |
| J4.2 Restituer | 1er au 5 mars | 05/03 | Carte, courbes, fourchette entre modèles, accessibilité, contrôle qualité | Les graphiques se lisent sans explication |
| J4.3 Waouh et RGPD | 8 au 12 mars | 12/03 | Décalage des zones, RGPD, finitions, revue de sprint, archive | L'appli tient une démo sans filet |
| J5.1 Mise en production | 22 au 26 mars | 26/03 | Déploiement final testé depuis une autre machine, code documenté, jeux d'essais | Une URL publique qui marche |
| J5.2 Rapport, guide, journal | 30 mars au 2 avr. | 02/04 | Rapport final, guide d'utilisation, journal IA et empreinte CO2e | Rapport relu par un autre que son auteur, démo répétée |
| J5.3 Soutenance | 19 au 23 avr. | 23/04 | Présentation, démo en direct, questions | Rendu J5 |

Les échéances des milestones suivent ce tableau.

Règles tirées de la feuille de route :

- on garde les deux derniers jours de J3.3 pour l'intégration ;
- en cas de retard, on coupe en largeur (moins d'indicateurs, moins de cultures), jamais l'intégration, les tests, le RGPD ou le déploiement ;
- un retard se dit en revue de sprint.

## 3. GitHub : comment on s'en sert

Le pas à pas (commandes git, `/relis`, relecture, fusion, erreurs fréquentes) est dans [`guide-github.md`](guide-github.md).

### Milestones

- Une milestone par sprint, avec son échéance. Chaque issue du sprint y est rattachée.
- La barre de progression ne bouge que quand une issue se ferme, donc quand sa PR est fusionnée dans `dev`.
- Les milestones J2.1 à J2.4 sont fermées. Les issues J2 faites ont été fermées et attribuées à ceux qui les ont faites (d'après les commits et les PR) ; les autres sont passées en J3 ou J4.

### Labels

Pôle (`DATA`, `DEV`), nature (`story`, `tâche`), périmètre (`MVP`, `après MVP`), fonctionnalité (`F1` à `F11`, `Transverse`), et `rendu` : l'issue produit une pièce de l'archive du jalon.

### Une issue

Une issue = un livrable qu'une personne finit en un ou deux jours. Si c'est plus gros, on découpe. Chaque issue suit le même plan : Objectif, Attendu de l'énoncé, Critères d'acceptation, Dépend de, Hors périmètre, Liens, Relecture. Le journal IA est individuel : chacun tient le sien, sans issue. Elle suit le modèle « Tâche ou story » : contexte, critères d'acceptation, liens, relecteur.

### Le cycle d'une issue

1. **Attribution** : une seule personne assignée. Les issues de J3 sont déjà attribuées (section 4) ; on peut échanger, en le disant sur l'issue.
2. **Relecteur** : un autre membre commente `/relis` sur l'issue. Le dépôt écrit « Relecteur : @login » dans l'issue. La personne assignée ne peut pas se désigner, et il n'y a qu'un relecteur par issue.
3. **Branche** : créée depuis l'issue (`Development` > `Create a branch`), nommée `type/numero-sujet`, par exemple `feat/131-jours-de-gel`.
4. **PR** : une seule par issue, vers `dev`, avec `Closes #131` en première ligne (le modèle de PR la prévoit). À l'ouverture, le relecteur noté dans l'issue est demandé tout seul. On peut aussi commenter `/relis` directement sur une PR.
5. **Relecture** : le relecteur vérifie les critères d'acceptation, lance les tests si besoin, approuve ou demande des changements. Copilot peut relire en plus, il ne compte pas.
6. **Fusion** : par l'auteur, après l'approbation et la CI verte. L'issue se ferme, la milestone avance.

Migrations : une migration par PR, jamais de modification d'une migration déjà appliquée. Deux PR du même sprint peuvent viser le même numéro (par exemple `06`) : on vérifie le numéro juste avant de fusionner, et la seconde prend le suivant.

Code de Jimmy-Data : les issues restent dans ce dépôt, la PR s'ouvre dans `jimmy-data` vers `main` avec `Closes sae301-climat-cultures/sae301-climat-cultures#N`. Si le relecteur s'est désigné après l'ouverture de la PR, il commente aussi `/relis` sur la PR.

Règles de relecture : pas de relecture de son propre travail ; un DATA relit au moins une PR DEV par sprint et inversement, pour que chacun connaisse l'autre moitié (ça compte en soutenance) ; on répond à une demande de relecture sous 48 h.

### Réglages du dépôt (faits le 21/12/2026)

- Branche par défaut : `dev`. `Closes #N` ferme donc l'issue dès la fusion dans `dev`. Le déploiement reste déclenché par `main`.
- Règle `protection-main` sur `main`, `dev` et `features/*` : PR obligatoire, une approbation d'une autre personne, approbation après le dernier push. Seul l'administrateur de l'organisation (le chef de projet, Lord8814) peut contourner la règle, pour débloquer une PR urgente ; chaque contournement se justifie dans la PR.
- Modèles d'issue et de PR dans `.github/`, commande `/relis` dans `.github/workflows/relis.yml`.
- Dépôt `jimmy-data` : même règle sur `main` (une approbation, contournement réservé au chef de projet), commande `/relis` sur les PR. La CI des tests du moteur arrive avec #201.
- Dépendances : chaque « Dépend de » est aussi un lien « bloquée par » de GitHub, visible dans la colonne de droite de l'issue.

## 4. Répartition

| Membre | Compte GitHub | Pôle | Issues J3 |
|---|---|---|---|
| Ethan Scelles (Lord) | Lord8814 | DATA | #126, #130, #141, #159 (relit #203) |
| Simon Jamain | simon-jamain | DATA | #13, #127, #132, #139, #203, #205 |
| Manoah Gille | Manoah007 | DATA | #45, #131, #134, #171, #202 |
| Arvin Gobalasamy | AG7dev | DEV | #125, #133, #137, #158, #201 |
| Minh-Tam Nguyen | Nguyen9Minh-Tam | DEV | #129, #136, #140, #172, #204 |
| Nina Gimenez | Ninagupec | DEV | #128, #135, #87, #138 |

Les issues de J4 seront attribuées au lancement du jalon, sur le même principe : trois ou quatre issues chacun, dont au moins une qui produit une pièce de l'archive.

## 5. Backlog

### J3.1 Brancher (semaine du 4 janvier, échéance 08/01)

| Issue | Pôle | Assigné |
|---|---|---|
| #201 CI de Jimmy-Data (à faire en premier) | DATA | Arvin |
| #202 Précalcul : semis toute l'année et campagne = année du semis | DATA | Manoah |
| #203 Moteur : cycles hors série sortis des comptes | DATA | Simon |
| #204 Jour avec t_min > t_max : toutes les variables manquantes | DATA | Minh-Tam |
| #125 Charger la base du MVP depuis Jimmy-Data | DEV + DATA | Arvin |
| #126 Précalculer le blé dans le 77 pour Open-Meteo : semis toute l'année (après #202, #203, #204) | DATA | Ethan |
| #127 Requête qui joint les dimensions et les séries de l'API | DATA | Simon |
| #128 Client back-end : récupérer les séries Open-Meteo | DEV | Nina |
| #129 Pages réelles en ligne à la place de la maquette | DEV | Minh-Tam |
| #130 Organisation du dépôt | Transverse | Ethan |
| #159 Rôles de l'équipe attribués et tracés | Transverse | Ethan |

### J3.2 Premier indicateur (semaine du 18 janvier, échéance 22/01)

| Issue | Pôle | Assigné |
|---|---|---|
| #131 Indicateur jours de gel : calcul et écriture dans la table de faits | DATA | Manoah |
| #132 Fiche de calcul à la main des jours de gel | DATA | Simon |
| #133 Jeu d'essais de l'indicateur | DATA | Arvin |
| #134 Restitution simple des jours de gel | DATA | Manoah |
| #135 Sélection commune × culture × source × scénario | DEV | Nina |
| #136 Afficher l'indicateur dans la fiche commune | DEV | Minh-Tam |
| #87 Détail d'une commune : fenêtre de semis et stade bloquant | DEV | Nina |
| #13 Référentiel blé relu par une deuxième personne | DATA | Simon |
| #45 Règle de vernalisation du blé | DATA | Manoah |
| #171 Précalculer le blé dans le 77 pour DRIAS (RCP 4.5 et 8.5) | DATA | Manoah |
| #172 Navigation de base : accueil, département, commune, culture | DEV | Minh-Tam |

### J3.3 Intégration et rendu (semaine du 25 janvier, échéance 29/01)

| Issue | Pôle | Assigné |
|---|---|---|
| #158 Précalcul en cache permanent et calcul direct par l'API (`/evaluation`) pour le reste | DEV + DATA | Arvin |
| #137 Base du MVP en ligne à la place de la démonstration | DEV + DATA | Arvin |
| #138 Recette depuis une autre machine | DEV | Nina |
| #139 Plan de continuité de l'équipe | Transverse | Simon |
| #140 Fiche de revue de sprint J3 | Transverse | Minh-Tam |
| #141 Archive J3 et tag | Transverse | Ethan |
| #205 Remettre la doc d'accord avec le code | DATA | Simon |

### J4 (à attribuer au lancement)

Les indicateurs suivent la décision « socle d'indicateurs » (`docs/conception/socle-indicateurs.md`, PR #200) : les 6 indicateurs du prof sont les parents, nos indicateurs par stade s'y rattachent, et deux verdicts sont montrés côte à côte. Ses risques et limites y sont écrits.

J3 = le MVP (blé, 77). J4 = la France entière et les 10 cultures de `docs/data/seuils-toutes-cultures/seuils_toutes_cultures.csv` (blé, maïs, tournesol, orge, colza, betterave, pomme de terre, soja, vigne, olivier). J5 = la clôture (mise en production, rapport, soutenance). Une issue par culture, traitées dans l'ordre des milestones ; si le temps manque, on s'arrête sans laisser une culture à moitié faite.

- J4.1 (semaine du 8 février) : socle d'indicateurs (#190 décision, #191 table phase → stade, #192 référentiel, #193 fenêtre annuelle, #194 migration 06, #195 T° optimale, #196 pluie, #206 verdict lu sur la fenêtre de semis, #207 contrôles du vote et du chargement), #142 précalcul France, #173 précalcul stocké et servi par Jimmy-Data (à partir du J4, les faits ne sont plus chargés dans la base AlwaysData, donc plus de limite de 1 Go ; pour le moment Jimmy-Data tourne sur une machine locale exposée), #174 performances, #143 degrés-jours, #144 stress thermique, #145 bilan hydrique, #146 erreurs de l'API, #147 sécurité, #81 et #82 cache, #14 maïs, #33 déplacée en J4.2, #162 qualité du code ; cultures : #14 maïs, #163 tournesol, #164 orge.
- J4.2 (semaine du 1er mars) : #33 calibration du verdict naïf, #197 verdict naïf, #198 deux verdicts côte à côte, #148 carte, #149 courbes, #150 contrôle qualité, #151 accessibilité, #208 cultures pérennes dans le moteur (vigne, olivier), #85, #58, #60, #61 incertitude et comparaison des modèles ; ajouts de l'équipe : #63 scénarios, #64 sources ; cultures : #165 colza, #166 betterave, #167 pomme de terre.
- J4.3 (semaine du 8 mars) : #199 cas exemples de soutenance, #152 décalage des zones, #153 RGPD, #154 verdict justifié, #155 revue de sprint, #156 archive, #160 isolation par utilisateur, #57, #76, #77 ; ajouts de l'équipe : #67 projection et limites, #69 cultures de substitution, #70 leviers humains, #71 sensibilisation ; cultures : #168 soja, #169 vigne, #170 olivier.

### J5 (à détailler en mars)

- J5.1 (semaine du 22 mars) : mise en production finale, code documenté, jeux d'essais.
- J5.2 (semaine du 30 mars) : rapport final (avec #7, positionnement concurrentiel), guide d'utilisation (avec #65, page démarche), journal IA et empreinte CO2e.
- J5.3 (semaine du 19 avril) : soutenance, tag du jalon 5.

Issues : J5.1 #175 production, #176 code documenté, #177 essais applicatifs, #178 doc des données, #179 essais des données ; J5.2 #183 rapport (avec #7), #184 guide (avec #65), #185 synthèse RGPD, #186 visualisations, #187 démo ; J5.3 #188 soutenance, #189 archive.

### Bonus (sans date)

Idées du cahier des charges, prises seulement si un sprint finit en avance : #41, #42, #55, #59, #62, #66, #83, #84.

## 6. Plan de continuité de l'équipe (squelette, rempli dans #139)

But : si quelqu'un est absent une semaine, le travail continue.

- **Binômes** : chaque membre a un suppléant qui relit ses PR et peut reprendre ses issues.
- **Accès** : qui détient quoi (compte AlwaysData, ouvert au nom de Simon ; secrets GitHub ; clé de déploiement ; machine qui fait tourner Jimmy-Data pour le précalcul). Au moins deux personnes par accès, sans jamais écrire un mot de passe dans le dépôt.
- **Savoir** : chaque partie critique (moteur, chargement de la base, déploiement, client API) est documentée et relue par au moins deux personnes.
- **Absence** : on prévient sur le canal d'équipe ; une issue sans activité depuis 3 jours repasse au suppléant.
- **Panne** : AlwaysData indisponible, Jimmy-Data injoignable, Open-Meteo qui change : ce qu'on fait dans chaque cas.

## 7. Fiche de revue de sprint (modèle)

Une fiche par jalon dans `docs/suivi/sprints/`, qui reprend ses trois sprints.

- Objectif de chaque sprint et s'il est atteint.
- Issues fermées (avec PR et relecteur), issues reportées et pourquoi.
- Démo : ce qu'on a montré.
- Retards et risques, dits clairement.
- Ce qu'on garde, ce qu'on change pour le jalon suivant.
- Heures passées par membre (budget de 7 h 30 par semaine en autonomie).

## 8. Contenu des archives

Chaque archive contient au minimum ce que l'énoncé demande, plus ce qu'on juge utile. Le reste est dans les dépôts, avec un lien. Même forme que l'archive du J2.

### J3

- `README.md` : URL du site, tags des deux dépôts, comment lire l'archive.
- DATA : requête dimensions × séries, code et fiche de calcul de l'indicateur, restitution, jeu d'essais et ses résultats.
- DEV : client API et ses tests, captures de la navigation, preuve d'un appel réel.
- Ensemble : plan de continuité, rôles, fiche de revue de sprint J3, journaux IA (un par membre).

### J4

- Mêmes rubriques, plus : indicateurs et leur vérification, visualisations, décalage des zones, mesures RGPD, contrôle qualité, comparaison des modèles, sécurité, fiche de revue de sprint J4.

## 9. Questions ouvertes

1. Fin des jalons fixée : J3 le 29 janvier, J4 le 12 mars, J5 le 23 avril.
2. Tag `J3` comme pour J1 et J2, ou `jalon-3` comme dans la feuille de route (on peut poser les deux).
