# Décision de périmètre : le MVP sur AlwaysData, puis la version complète dans le cloud

> SAÉ 3.01 · FLORA2050 · groupe FA2 · décision **E6** du 14/12/2026, complétée le 15/12/2026 (Lord, dans la ligne de la réunion d'équipe)
> En cas d'écart sur le périmètre ou l'hébergement, ce document l'emporte sur les autres documents de conception.

## 1. La décision

1. **Phase MVP : tout sur AlwaysData**, dans l'offre gratuite (1 Go, fichiers et base ensemble). Le site, la base et les résultats sont au même endroit.
2. **Phase complète : les données dans le cloud, le site reste sur AlwaysData.** La base de la France et, plus tard, l'API FLORA-Data vont chez un fournisseur cloud gratuit. Le site, lui, ne bouge pas.
3. **Le code des pages ne change pas entre les deux.** Le département est un paramètre, et la base ne change que d'adresse (`DATABASE_URL`).

C'est ce que le document d'analyse annonçait au J1 : « on fait fonctionner la chaîne complète sur un seul département, le 77, puis on passe à l'échelle de la France ».

## 2. Phase MVP

| Sujet | Choix |
|---|---|
| Territoire promis | Toutes les communes du **77** |
| Territoire en ligne | Île-de-France et Gers, déjà chargés : 1 724 communes, 257 points. Le Gers est une grande région de tournesol. |
| Cultures | Blé, maïs, tournesol |
| Source climatique | **Open-Meteo seul**, 7 modèles gardés un par un |
| Scénario | Un seul, HighResMIP (proche du RCP8.5), **nommé à côté du verdict** |
| Périodes | 6, précalculées : 2011-2020, 2021-2030, 2031-2040, 2041-2050, 1991-2020, 2021-2050 |
| Hébergement | **Tout sur AlwaysData**, offre gratuite : application, base PostgreSQL, comptes |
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

**Écart avec le J1** : l'objectif « 2 cultures non cultivées aujourd'hui dans le 77 » sort du MVP. Il dépend de seuils sourcés et revient avec les autres cultures (§4).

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
- **Le site ne dépend pas du poste de l'équipe.** FLORA-Data ne sert qu'à préparer les résultats : poste éteint, le site marche.
- **Le détail par modèle est conservé**, car des fonctionnalités servent à comparer les modèles.

## 3. Phase complète

```mermaid
flowchart LR
    subgraph L["Poste de l'équipe"]
        P["Moteur et précalcul<br/>(FLORA-Data)"]
    end
    subgraph C["Cloud, offre gratuite"]
        B[("PostgreSQL<br/>France entière")]
        API["API FLORA-Data<br/>+ séries (palier 2)"]
    end
    subgraph A["AlwaysData"]
        W["Application Flask"]
    end
    P -- "résultats de la France" --> B
    W -- "SQL, chiffré" --> B
    W -. "période libre, saison simulée (palier 2)" .-> API
    W --> N["Navigateur"]
```

| Où | Quoi |
|---|---|
| **AlwaysData** | Le site seul : code Flask, pages, déploiement continu. Rien ne change pour lui. |
| **Cloud** | La base PostgreSQL de la France, comptes compris. Au palier 2, l'API FLORA-Data et ses séries Parquet (11 Go pour Open-Meteo), pour ce qui ne peut pas être précalculé. |
| **Poste de l'équipe** | Le précalcul, comme aujourd'hui. Le site ne l'appelle jamais. |

**Pourquoi le site lit la base directement, sans passer par l'API** : les pages sont déjà écrites en SQL et mesurées (63 ms pour le verdict de toute la France). Il suffit de changer `DATABASE_URL`. Passer par l'API obligerait à réécrire chaque page en appels HTTP.

**Paliers**

| Palier | Contenu | Base | Où |
|---|---|---|---|
| **0. MVP** | 77 promis, Île-de-France et Gers en ligne, 3 cultures | 171 Mo (mesuré) | tout sur AlwaysData |
| **1. France** | 34 746 communes, 3 cultures, mêmes pages | 3,9 Go (mesuré sur le poste de l'équipe) | site sur AlwaysData, base dans le cloud |
| **2. Plus de fonctions** | Animation an par an, curseur d'année, scénarios DRIAS, autres cultures, période libre, saison simulée | environ 10 Go avec 10 cultures (estimé, à 50 % près) | site sur AlwaysData, base et API dans le cloud |

**Fournisseur** (offres relevées le 15/12/2026, à revérifier à l'inscription) :

| Offre | Ce qu'elle donne | Limites |
|---|---|---|
| **Azure for Students** (premier choix pour la base) | PostgreSQL géré, 32 Go de stockage, 12 mois gratuits, sans carte bancaire | S'arrête après 12 mois ; une machine pour l'API est plus juste en mémoire |
| **Oracle Cloud Always Free** (pour l'API, ou en secours) | Machines virtuelles gratuites sans limite de durée, assez de disque pour les séries | Carte bancaire demandée ; limites revues à la baisse en 2026 ; une machine inactive 7 jours peut être reprise par Oracle |

La région doit être **en France ou dans l'Union européenne** : la base contient les comptes.

**On passe au palier 1 quand ces conditions sont réunies :**

1. le MVP est livré et sa recette est passée ;
2. l'enseignant accepte un hébergeur en plus d'AlwaysData, car l'énoncé demande un site déployable sur AlwaysData ;
3. **AlwaysData gratuit peut se connecter à une base extérieure** (port 5432 en sortie) : c'est le point bloquant, il est à tester en SSH ;
4. la France est chargée dans le cloud et le temps des pages est mesuré depuis AlwaysData ;
5. le document RGPD est mis à jour : nouveau sous-traitant, lieu d'hébergement.

**Sécurité de la base dans le cloud** : connexion chiffrée (TLS), port ouvert seulement à l'adresse d'AlwaysData et à celle de l'équipe, mot de passe dans les variables d'environnement, jamais dans le dépôt. Au palier 2, l'API demande une clé et limite le débit.

**Si la réponse est non** : le MVP reste livrable tel quel. Une base France réduite est possible, autour de 0,6 Go (essai de décembre 2026, tous les modèles gardés, détail par stade à une seule date de semis par commune). Elle demande de changer des tables et n'est pas développée.

**Au palier 2**, dans l'ordre : animation climat et curseur d'année ; scénarios DRIAS ; autres cultures, **une par une**, quand leurs seuils sont relus ; période libre et saison simulée, qui demandent les routes `/evaluation` et `/cycle` de FLORA-Data (elles répondent 501 aujourd'hui).

## 4. Ce qu'on ne fait pas

| Écarté | Raison |
|---|---|
| France entière dans le MVP | 3,9 Go : ne tient pas dans 1 Go |
| Le cloud dès le MVP | Inutile à 171 Mo, et un hébergeur de plus à maintenir avant la livraison |
| Le site appelle l'API sur un poste de l'équipe | Le site tomberait avec le poste (mise à jour, coupure, absence) ; le cloud règle ça |
| Le site hors d'AlwaysData | L'énoncé demande un site déployable sur AlwaysData, et le déploiement continu y est déjà en place |
| Animation de 2000 à 2050 dans le MVP | Hors document d'analyse |
| Comparaison de scénarios dans le MVP | Open-Meteo n'a qu'un scénario, et on ne compare jamais deux sources entre elles |
| Période libre, saison simulée dans le MVP | Demandent un calcul à la demande, donc FLORA-Data en ligne |
| Zoom sur 5 ans dans le MVP | Pas précalculé (décision C12) |

## 5. Décisions modifiées

| Décision | Avant | Maintenant |
|---|---|---|
| **C5** | Budget de 2 Go sur AlwaysData (hypothèse) | MVP : 1 Go en tout sur AlwaysData, 171 Mo utilisés par la base. Phase complète : base dans le cloud |
| **C11** | Précalcul de la France, base sur serveur local si AlwaysData ne suffit pas | Le précalcul France est gardé pour le palier 1, qui le publie dans le cloud ; seule la zone du MVP est publiée d'ici là |
| **C9** | Quota à comparer | Comparé : la France ne tient pas dans l'offre gratuite |
| **E1** (rectifiée le 10/12) | Application et base sur AlwaysData, seule l'API FLORA-Data en local | **Inchangée pour le MVP.** Phase complète : la base passe dans le cloud, le site reste sur AlwaysData |

Inchangées : C12 (6 périodes), C13 et D5 (Open-Meteo seul), D18 (pages du MVP).

## 6. Conséquences

**Ce qu'on gagne** : un MVP déjà en ligne et gratuit ; une France possible sans payer ; un site qui ne dépend jamais du poste de l'équipe.

**Ce qu'on accepte** : dans le MVP, une commune hors de la zone chargée n'a pas de verdict ; dans la phase complète, deux hébergeurs à suivre, et une offre Azure limitée à 12 mois.

**À surveiller** : dans le MVP, la base et les fichiers du site doivent rester ensemble sous 1 Go ; on relève la taille après chaque chargement.

## 7. Ce qu'il reste à faire

Pour le MVP :
- [ ] Faire valider cette décision par l'équipe.
- [ ] Décider du passage de `est_test` à `false` : le référentiel est relu, mais les seuils en base sont encore marqués comme valeurs de test (story 2.3).
- [ ] Finir la recette : points M-3, M-4 et M-6 du plan de tests.

Pour préparer la phase complète :
- [ ] Demander à l'enseignant son accord pour un hébergeur cloud en plus d'AlwaysData.
- [ ] Tester depuis AlwaysData, en SSH, la connexion à une base extérieure.
