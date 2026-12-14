# Décision de périmètre : un MVP simple et léger, puis la France

> SAÉ 3.01 · FLORA2050 · groupe FA2 · décision **E6** du 14/12/2026 (Lord, dans la ligne de la réunion d'équipe)
> En cas d'écart sur le périmètre ou l'hébergement, ce document l'emporte sur les autres documents de conception.

## 1. La décision

1. **On livre d'abord un MVP simple, qui tient dans l'offre gratuite d'AlwaysData** (1 Go, fichiers et base ensemble).
2. **La France vient ensuite, avec une offre plus grande.** On ne complique pas le MVP pour faire entrer la France dans 1 Go.
3. **Le code ne change pas entre les deux.** Le département est un paramètre : passer à l'échelle, c'est charger plus de données.

C'est ce que le document d'analyse annonçait au J1 : « on fait fonctionner la chaîne complète sur un seul département, le 77, puis on passe à l'échelle de la France ».

## 2. Le MVP

| Sujet | Choix |
|---|---|
| Territoire promis | Toutes les communes du **77** |
| Territoire en ligne | Île-de-France et Gers, déjà chargés : 1 724 communes, 257 points. Le Gers est une grande région de tournesol. |
| Cultures | Blé, maïs, tournesol |
| Source climatique | **Open-Meteo seul**, 7 modèles gardés un par un |
| Scénario | Un seul, HighResMIP (proche du RCP8.5), **nommé à côté du verdict** |
| Périodes | 6, précalculées : 2011-2020, 2021-2030, 2031-2040, 2041-2050, 1991-2020, 2021-2050 |
| Hébergement | Application et base PostgreSQL sur AlwaysData, offre gratuite |
| Taille de la base | **171 Mo** mesurés le 11/12/2026 |

**Fonctionnalités du MVP** : F1 à F5, comme au J1.

| | Fonctionnalité | Stories |
|---|---|---|
| F1 | Carte de viabilité | 1.1, 1.2, 1.3 |
| F2 | Fiche culture, seuils et sources | 2.1, 2.2, 2.3 |
| F3 | Données climatiques, précalcul, résumé | 3.1, 3.2, 3.3 |
| F4 | Calcul du verdict | 4.1, 4.2 |
| F5 | Rattachement commune et point de grille | 5.1 |

Ce qui est déjà fait au-delà (recherche de commune, comptes et favoris, accord entre modèles) **reste en ligne**. Ce sont des plus, pas des conditions de livraison.

**Écart avec le J1** : l'objectif « 2 cultures non cultivées aujourd'hui dans le 77 » sort du MVP. Il dépend de seuils sourcés et reviendra avec les autres cultures (§4).

## 3. Comment le MVP fonctionne

```mermaid
flowchart LR
    subgraph L["Poste de l'équipe"]
        S[("Séries Open-Meteo")] --> P["Moteur et précalcul<br/>(FLORA-Data)"]
    end
    P -- "résultats de la zone" --> B
    subgraph A["AlwaysData, offre gratuite"]
        B[("PostgreSQL<br/>171 Mo")] --> W["Application Flask"]
    end
    W --> N["Navigateur"]
```

- **Tout est précalculé.** Une page ne fait que lire la base : ni appel à Open-Meteo, ni appel à FLORA-Data, ni simulation.
- **Le site en ligne ne dépend pas du poste de l'équipe.** FLORA-Data ne sert qu'à préparer les résultats.
- **Le détail par modèle est conservé**, car des fonctionnalités servent à comparer les modèles.

## 4. Le passage à l'échelle

| Palier | Contenu | Base | Hébergement |
|---|---|---|---|
| **0. MVP** | 77 promis, Île-de-France et Gers en ligne, 3 cultures | 171 Mo (mesuré) | AlwaysData gratuit, 1 Go |
| **1. France** | 34 746 communes, 3 cultures, mêmes pages | 3,9 Go (mesuré en local) | offre plus grande |
| **2. Plus de fonctions** | Animation an par an, curseur d'année, scénarios DRIAS, autres cultures, période libre, saison simulée | environ 10 Go avec 10 cultures (estimé, à 50 % près) | offre plus grande |

Offre envisagée : AlwaysData 50 Go, environ 5 € HT par mois en paiement annuel (prix relevé en décembre 2026, à revérifier). On reste chez le même hébergeur, donc le déploiement ne change pas.

**On passe au palier 1 quand ces quatre conditions sont réunies :**

1. le MVP est livré et sa recette est passée ;
2. l'enseignant accepte une offre payante, car l'énoncé demande un site déployable sur le compte gratuit ;
3. l'équipe sait qui paie ;
4. le chargement de la France a été essayé sur la nouvelle offre, et le temps des pages mesuré.

**Si la réponse est non** : le MVP reste livrable tel quel. Une base France réduite est possible, autour de 0,6 Go (essai de décembre 2026, tous les modèles gardés, détail par stade à une seule date de semis par commune). Elle demande de changer des tables et n'est pas développée.

**Au palier 2**, dans l'ordre : animation climat et curseur d'année ; scénarios DRIAS ; autres cultures, **une par une**, quand leurs seuils sont relus ; période libre et saison simulée, qui demandent les routes `/evaluation` et `/cycle` de FLORA-Data (elles répondent 501 aujourd'hui).

## 5. Ce qu'on ne fait pas dans le MVP

| Écarté | Raison |
|---|---|
| France entière en ligne | 3,9 Go : ne tient pas dans 1 Go |
| Animation de 2000 à 2050 | Hors document d'analyse |
| Comparaison de scénarios (DRIAS, NEX) | Open-Meteo n'a qu'un scénario, et on ne compare jamais deux sources entre elles |
| Période libre, saison simulée | Demandent un calcul à la demande, donc FLORA-Data en ligne |
| Zoom sur 5 ans | Pas précalculé (décision C12) |
| Autres cultures | Seuils à brancher sur le moteur, une culture à la fois |
| Azure, Google Cloud, Oracle | Un deuxième hébergeur à apprendre, sans besoin à 171 Mo |

## 6. Décisions modifiées

| Décision | Avant | Maintenant |
|---|---|---|
| **C5** | Budget de 2 Go sur AlwaysData (hypothèse) | 1 Go en tout, 171 Mo utilisés par la base |
| **C11** | Précalcul de la France, base sur serveur local si AlwaysData ne suffit pas | Le précalcul France est gardé pour le palier 1 ; seule la zone du MVP est publiée |
| **C9** | Quota à comparer | Comparé : la France ne tient pas dans l'offre gratuite |

Inchangées : C12 (6 périodes), C13 et D5 (Open-Meteo seul), D18 (pages du MVP), E1 rectifiée (application et base sur AlwaysData, seule l'API FLORA-Data en local).

## 7. Conséquences

**Ce qu'on gagne** : rien à payer, un site déjà en ligne, des chiffres mesurés, et un périmètre égal à celui promis au J1.

**Ce qu'on accepte** : une commune hors de la zone chargée n'a pas de verdict, et les démonstrations se font sur l'Île-de-France et le Gers.

**À surveiller** : la base et les fichiers du site doivent rester ensemble sous 1 Go. Si on ajoute un département, on relève la taille après le chargement.

## 8. Ce qu'il reste à faire pour le MVP

- [ ] Faire valider cette décision par l'équipe.
- [ ] Demander à l'enseignant son avis sur une offre payante pour le palier 1.
- [ ] Décider du passage de `est_test` à `false` : le référentiel est relu, mais les seuils en base sont encore marqués comme valeurs de test (story 2.3).
- [ ] Finir la recette : points M-3, M-4 et M-6 du plan de tests.
