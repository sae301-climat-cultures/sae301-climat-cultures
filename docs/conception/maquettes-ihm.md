# Maquettes et écrans

Maquette : [`app/static/maquette-magensia.html`](../../app/static/maquette-magensia.html), à ouvrir dans un navigateur. Le site en ligne affiche les pages calculées. La maquette reste consultable directement à l'adresse `/static/maquette-magensia.html` avec des valeurs d'exemple. Sa justification : [`maquette/justificationMaquette_Magensia.pdf`](maquette/justificationMaquette_Magensia.pdf).

C'est notre maquette cliquable du départ, reprise pour coller au MVP. Elle couvre les 507 communes de Seine-et-Marne et le blé tendre d'hiver, et une page Département montre la carte. On y choisit la période, puis la source et le scénario : Open-Meteo HighResMIP avec 7 modèles, ou DRIAS en RCP 4.5 ou RCP 8.5 avec un seul modèle. Les données passent par notre API Jimmy-Data. Tout tient dans un seul fichier HTML, avec du CSS et du JavaScript sans framework. Les graphiques et les verdicts sont des valeurs d'exemple ; seule la fiche culture montre des valeurs réelles, celles de notre référentiel de seuils.

## 1. Les écrans

Chaque écran est une vue du même fichier. On passe de l'une à l'autre par le menu, et l'adresse garde la vue (`#departement`, `#resultat`…), ce qui permet le bouton retour du navigateur et le partage d'un lien.

| Écran | Adresse | Rôle |
|---|---|---|
| Accueil | `/` ou `#accueil` | Choisir une commune de Seine-et-Marne et la culture, voir le principe en trois étapes, aller vers la carte, le bilan ou la fiche culture |
| Département | `#departement` | Seine-et-Marne et blé : répartition des 507 communes par verdict, carte de France (seul le 77 est calculé), carte des communes et tableau équivalent |
| Résultat | `#resultat` | Melun et blé : verdict de la période choisie, sa cause, l'accord des modèles, puis un graphique par indicateur |
| Bilan commune | `#bilan` | Melun et blé sur toutes les périodes : un résumé, puis un tableau par période |
| Fiche culture | `#fiche` | Blé tendre d'hiver : identité de la culture, seuils retenus avec leurs sources, façon de calculer, limites |
| Compte | `#compte` | Créer un compte, facultatif, pour garder des favoris ; ce que nous conservons |

L'en-tête, le menu et le pied de page sont les mêmes partout. Sous l'en-tête, les écrans Département, Résultat, Bilan commune et Fiche culture affichent un fil d'Ariane (« Accueil › Seine-et-Marne › Melun › Blé tendre d'hiver »).

Navigation : l'accueil mène au Résultat (bouton « Voir le résultat ») et, par ses trois cartes, au Département, au Bilan commune et à la Fiche culture. Depuis le Département, un clic sur un point mène au Résultat. Depuis le Résultat, le lien « Voir les seuils et leurs sources » mène à la Fiche culture. Chaque ligne du Bilan commune mène au Résultat. Le menu mène partout aux six écrans.

Les anciennes adresses du site renvoient vers l'écran qui les remplace : `/departement/…` vers Département, `/commune/…` vers Résultat, `/culture/…` vers Fiche culture, `/compte/…` vers Compte, `/sources` et `/confidentialite` vers l'accueil.

## 2. Formulaires

| Écran | Champs | Contrôles |
|---|---|---|
| Accueil | Commune (saisie avec suggestions), culture (boutons) | La liste se réduit à chaque lettre tapée. Une commune absente des 507 affiche un message rouge avec une icône, et le champ est marqué en erreur. Le blé est choisi par défaut, le bouton marche dès l'arrivée |
| Département | Période, source et scénario (bloc « Modifier la sélection », replié) | Le choix est partagé avec le Résultat |
| Résultat | Commune, culture, période, source et scénario, modèles climatiques (cases à cocher) | Changer de source remplace les cases par les modèles de cette source. Le dernier modèle coché ne peut pas être décoché. Deux sources ou deux scénarios ne sont jamais mélangés |
| Compte | E-mail, mot de passe, case « J'ai lu la politique de confidentialité » | E-mail valide ; mot de passe de 12 caractères au moins, avec une lettre et un chiffre, différent de l'e-mail ; case obligatoire. Chaque erreur s'affiche sous son champ. Dans la maquette, aucun compte n'est créé |

Les périodes proposées sont celles du MVP : 2021-2030, 2031-2040 et 2041-2050, comparées à 2011-2020, et 2021-2050, comparée à 1991-2020.

## 3. Restitution et incertitude

- Verdict : icône, mot et couleur (Viable, À risque, Non viable, Non évaluable). La couleur n'est jamais seule. « Non évaluable » est en gris hachuré : il veut dire qu'on manque de données sourcées, pas que le résultat est mauvais.
- Fourchette : l'écart entre la période de référence et la période choisie est donné de … à … selon les modèles, jamais par un chiffre unique. Avec DRIAS, il n'y a qu'un modèle et la synthèse le dit (« un seul modèle : pas de fourchette »).
- Accord des modèles : « 7 modèles sur 7 vont dans le même sens », sous le verdict et dans le Bilan commune.
- Graphiques : une barre par modèle, la référence en gris clair et la période choisie en gris foncé, une légende commune au-dessus. Chaque graphique a sa section « Voir les données », un tableau avec les mêmes valeurs.
- Rappel de la sélection : sous chaque titre, les périodes comparées, le nombre de modèles, la source et le scénario.
- Avertissements : un bloc rappelle que c'est une projection et pas une prévision, avec le scénario affiché et la taille de la grille. Un badge sous chaque graphique dit si l'indicateur est fiable sur les moyennes ou s'il porte sur des extrêmes, à lire avec prudence.

## 4. Accessibilité (visée WCAG 2.1 AA)

Lien d'évitement « Aller au contenu » ; `lang="fr"` ; titres hiérarchisés ; libellés liés aux champs et erreurs reliées à leur champ ; tableaux avec `scope` ; cartes en SVG `role="img"` avec une description, et toujours un tableau équivalent (graphiques → « Voir les données », carte → tableau des communes) ; messages d'état `role="status"` ; focus visible au clavier ; mise en page qui s'adapte jusqu'aux petits écrans (menu replié, tableaux qui défilent).

## 5. MVP et projet complet

La maquette montre le MVP ([`architecture.md`](architecture.md) §1) :
- la culture proposée est le blé tendre d'hiver, et le territoire est la Seine-et-Marne ;
- la carte de France garde sa forme : seul le 77 est coloré et cliquable, les autres départements sont grisés avec la mention « pas encore calculé » ;
- la source et le scénario sont nommés en clair : « Open-Meteo, HighResMIP (7 modèles) », « DRIAS, RCP 4.5 », « DRIAS, RCP 8.5 ». Avec DRIAS, la fourchette entre modèles est remplacée par « un seul modèle » ;
- crédit des données, à côté des résultats et dans le pied de page : « Données climatiques : Open-Meteo.com, à partir du programme CMIP6, servies par notre API Jimmy-Data ». La mention d'Open-Meteo est l'attribution exigée par sa licence (CC BY 4.0) : elle reste. Quand DRIAS est affiché, sa mention s'ajoute : « DRIAS, données Météo-France, CERFACS, IPSL ». Sous la carte figure le crédit des contours (ODbL).

Projet complet : choix parmi les cultures du référentiel, toute la France, toutes les sources et tous leurs modèles. Les boutons de culture de l'accueil s'allongent à mesure que des cultures sont calculées, et la fiche culture retrouve une rangée de boutons pour passer d'une culture à l'autre.

## 6. Évolutions prévues

- Accueil : une vraie page de présentation (projet, équipe, méthode), le choix de la commune passant sur l'écran Résultat.
- Compte : connexion à un compte existant, puis un espace Profil avec les favoris et la déconnexion.
- Graphiques : échelle qui s'adapte aux valeurs.
- Fiche culture : seuils critiques mis en avant, les autres repliés.
