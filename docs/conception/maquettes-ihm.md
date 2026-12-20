# Maquettes et écrans

Maquette : [`app/static/maquette-magensia.html`](../../app/static/maquette-magensia.html), à ouvrir dans un navigateur. C'est elle que le site en ligne affiche, à la place des pages calculées (voir `app/maquette.py`). Sa justification : [`maquette/justificationMaquette_Magensia.pdf`](maquette/justificationMaquette_Magensia.pdf).

C'est notre maquette cliquable du départ, reprise pour coller au MVP. Elle couvre les 507 communes de Seine-et-Marne et le blé tendre d'hiver, et une page Département montre la carte. On y choisit la période, puis la source et le scénario : Open-Meteo HighResMIP avec 7 modèles, ou DRIAS en RCP 4.5 ou RCP 8.5 avec un seul modèle. Les données passent par notre API Jimmy-Data. Tout est en HTML, CSS et JavaScript, sans framework, et les graphiques comme les verdicts sont des valeurs d'exemple.

## 1. Carte des écrans

| Code | Écran | Route | Rôle | Compte |
|---|---|---|---|---|
| E01 | Accueil et recherche | `/` | Chercher une commune (nom ou INSEE) ou partir d'une culture | Non |
| E01b | Résultats | `/?q=` | Choisir la commune ; un seul résultat mène directement à E03 | Non |
| E02 | Département | `/departement/<dept>` | Répartition des verdicts, carte, tableau des communes | Non |
| E03 | Fiche commune | `/commune/<insee>` | Verdict, fiabilité, fourchette entre modèles, courbe de semis, déroulé des stades, climat | Non |
| E04 | Fiche culture | `/culture/<id>` | Stades, règles, seuils et sources | Non |
| E05 | Sources et licences | `/sources` | Attribution des données | Non |
| E06 | Connexion, inscription, mot de passe oublié | `/compte/…` | Accès au compte | |
| E07 | Mon compte | `/compte/` | Favoris, export, changement d'e-mail ou de mot de passe, suppression | Oui |
| E08 | Confidentialité | `/confidentialite` | Information RGPD | Non |

Navigation : E01 → E01b → E02 ou E03 ; E02 → E03 ; E03 → E04, et favori → E07. L'en-tête mène partout à E01, E05,
E06 (ou E07) ; le pied de page à E05 et E08.

## 2. Formulaires

| Écran | Champs | Contrôles |
|---|---|---|
| E01 | Commune ou code INSEE | 2 caractères au moins ; recherche par préfixe, `%` et `_` neutralisés |
| E02, E03 | Culture (liste), période (liste) | Valeurs prises dans la base ; choix gardés dans l'URL (`?culture=&horizon=`) ; culture ou période inconnue → « aucun résultat », pas d'erreur |
| E03 | Date de semis (clic sur un point de la courbe) | `?semis=<jour>` |
| E06 | E-mail, mot de passe | CSRF ; même message pour e-mail inconnu et mauvais mot de passe ; 6ᵉ essai refusé |
| E06b | E-mail, mot de passe | 12 caractères variés ou 14 ; adresse déjà prise refusée sans le dire |
| E07 | Nouvel e-mail, mots de passe, suppression | Mot de passe actuel exigé pour chaque action sensible |

## 3. Restitution et incertitude

- Verdict : couleur + icône + mot (✔ Viable, ⚠ À risque, ✖ Non viable, ? Non évaluable). La couleur n'est jamais seule.
- Fourchette : « n modèles sur 7 », meilleur score « de … à … », part des saisons récoltées « de … à … % » ;
  sur la courbe, une bande du modèle le plus pessimiste au plus optimiste autour de la médiane.
- Fiabilité : badge selon la durée de la période (contrat §7.3) : Robuste (≥ 30 ans), Indicatif (10 à 29),
  Fragile (2 à 9), Illustration (1 an). Neutre en couleur ; la phrase d'accord entre modèles est au survol et en texte
  pour les lecteurs d'écran.
- Lecture en couches sur E03 : couche 0 bilan de toutes les cultures, couche 1 verdict, couche 2 déroulé des stades,
  détail par modèle replié.
- Avertissements : ce que le verdict ne prend pas en compte (eau, gel, chaleur sans seuil sourcé), point de grille
  éloigné de plus de 7 km.

## 4. Accessibilité (visée WCAG 2.1 AA)

Lien d'évitement ; `lang="fr"` ; titres hiérarchisés et sections nommées (`aria-labelledby`) ; libellés liés aux
champs ; tableaux avec `scope` ; graphiques SVG `role="img"` avec description, et toujours un tableau équivalent
(carte → tableau des communes) ; messages d'état `role="status"` ; focus visible au clavier ; mise en page fluide.
Les contrôles à la main sont dans le plan de tests (§10, M-5 à M-8).

## 5. MVP et projet complet

Pour le MVP ([`architecture.md`](architecture.md) §1) :
- E01, E02, E03 : la culture proposée est le blé, et le département est le 77 ;
- carte : elle garde la forme de la France ; seul le 77 est coloré et cliquable, les autres départements sont grisés avec la mention « pas encore calculé » ;
- E02, E03 : un choix de la source et du scénario, nommé en clair : « Open-Meteo, HighResMIP (7 modèles) », « DRIAS, RCP 4.5 », « DRIAS, RCP 8.5 ». Avec DRIAS, la fourchette « n modèles sur 7 » est remplacée par « un seul modèle » ;
- toutes les données affichées viennent de la base : aucune page n'appelle l'API Jimmy-Data ;
- pied de page et E05 : « Données climatiques : Open-Meteo.com, à partir du programme CMIP6, servies par notre API Jimmy-Data ». La mention d'Open-Meteo est l'attribution exigée par sa licence (CC BY 4.0) : elle reste. Quand DRIAS est affiché, sa mention s'ajoute : « DRIAS, données Météo-France, CERFACS, IPSL ».

Projet complet : choix parmi les 10 cultures du référentiel, toute la France (tous les départements actifs), toutes les sources et tous leurs modèles (NEX-GDDP en plus). Sur E03 s'ajoutent la courbe climatique de la commune, la période libre et la saison simulée jour par jour. Toutes les données des pages viennent alors de l'API Jimmy-Data, avec un message si elle ne répond pas ; seuls E06 et E07 lisent la base du site.

## 6. Évolutions prévues

- Carte du département : fond des contours communaux (aujourd'hui un point par commune).
- Comparaison de deux périodes côte à côte sur E03.
- Recherche avec suggestions pendant la saisie (`/api/communes` existe déjà).
