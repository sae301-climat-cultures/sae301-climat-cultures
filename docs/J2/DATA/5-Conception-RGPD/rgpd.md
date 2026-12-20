# Conception RGPD

Ce document couvre tout ce que Magensia conserve sur une personne : le compte, les favoris et les traces techniques. Les tables sont dans `sql/05_comptes.sql`, le code dans `app/comptes.py`.

## 1. Principe

Le site est entièrement utilisable sans compte. Le compte ne sert qu'à retrouver ses favoris, donc on ne collecte que ce qu'il faut pour ça.

## 2. Données traitées

| Donnée | Pourquoi | Où | Durée |
|---|---|---|---|
| Adresse e-mail | Identifiant, réinitialisation du mot de passe | `utilisateur.email` | Tant que le compte existe |
| Empreinte du mot de passe (argon2id) | Connexion | `utilisateur.mdp_hash` | Tant que le compte existe |
| Favoris (commune, culture, période, nom donné) | Le service demandé | `favori` | Tant que le compte existe |
| Dates de création et de dernière connexion | Purge des comptes inactifs | `utilisateur` | Tant que le compte existe |
| Empreinte du jeton de réinitialisation | Mot de passe oublié | `reinitialisation` | 1 heure |
| Empreinte de l'adresse après un échec de connexion | Freiner la force brute | `echec_connexion` | Jusqu'à la connexion réussie ; sans elle, aucune suppression automatique (§12) |
| Cookie de session | Rester connecté | Navigateur | Fin de session ou déconnexion |
| Journaux de l'hébergeur (IP, date, page) | Sécurité, diagnostic | AlwaysData | Tant que le compte AlwaysData existe (réglage par défaut) ; une durée peut être fixée dans l'administration, menu Avancé > Logs (§12) |

Le site ne collecte ni nom, ni téléphone, ni adresse, ni localisation de l'appareil, ni mesure d'audience. La commune d'un favori peut dire où se trouve une exploitation : elle est traitée comme une donnée personnelle.

## 3. Finalités et base légale

| Traitement | Finalité | Base légale (art. 6) |
|---|---|---|
| Compte et favoris | Retrouver ses vues | Exécution du service demandé (6.1.b) |
| Réinitialisation du mot de passe | Récupérer l'accès | Exécution du service (6.1.b) |
| Journaux techniques | Sécurité du site | Intérêt légitime (6.1.f) |

Il n'y a ni usage commercial, ni revente, ni profilage, ni transfert hors de l'Union européenne.

## 4. Acteurs

| Rôle | Qui |
|---|---|
| Responsables de traitement | Simon Jamain, Ethan Scelles et Manoah Gille (équipe Magensia) |
| Contact pour toutes les demandes | magensia.enterprise@gmail.com, affiché sur la page Confidentialité |
| Référents RGPD | Le pôle DATA (Ethan Scelles, Simon Jamain et Manoah Gille) : ils vérifient que le site respecte ce document et répondent aux demandes |
| Délégué à la protection des données | Aucun. L'article 37 ne l'impose qu'aux organismes publics et aux traitements à grande échelle ou de données sensibles |
| Sous-traitant | AlwaysData : site, base, comptes et favoris, aux deux paliers. Serveurs en France, en région parisienne (datacenters Equinix, secours Digital Realty) : [architecture matérielle](https://help.alwaysdata.com/fr/docs/caracteristiques-techniques/architecture/). Clauses de sous-traitance (article 28) : [conditions générales de prestation de service](https://www.alwaysdata.com/fr/contrat/34/#page=16), article 17.2. Consulté le 20/12/2026 |

L'API Jimmy-Data ne reçoit aucune donnée d'internaute. Au MVP, seul le chargement l'appelle. Au projet complet, le site l'appelle à la place du visiteur : elle ne voit que l'adresse IP du serveur, la garde une minute en mémoire pour limiter le débit, et n'écrit aucun journal de requêtes.

## 5. Cookies

- Un seul cookie : la session Flask, déposée seulement à la connexion. Il est strictement nécessaire, donc exempté de consentement : pas de bandeau.
- Aucun outil de mesure d'audience ni traceur tiers.
- Les polices sont servies par le site, et la carte est un dessin SVG sans tuiles extérieures : aucun service tiers ne voit l'IP du visiteur.

## 6. Sécurité

| Mesure | Détail |
|---|---|
| Mot de passe | Haché avec argon2id, jamais stocké ni journalisé en clair. 12 caractères avec majuscules, minuscules, chiffres et caractères spéciaux, ou 14 avec majuscules, minuscules et chiffres (environ 80 bits, recommandation CNIL, délibération 2022-100) |
| Messages | Toujours « e-mail ou mot de passe incorrect », pour ne pas révéler quels e-mails sont inscrits. Même règle à l'inscription et pour « mot de passe oublié » |
| Tentatives | Au 6e échec de suite, connexion refusée pendant un délai qui double à chaque nouvel échec. On garde l'empreinte de l'adresse, ni l'adresse ni l'IP.  L'empreinte est un SHA-256 sans sel : une donnée pseudonymisée, donc toujours personnelle (elle peut être reliée à une adresse connue). |
| Jeton de réinitialisation | Aléatoire (`secrets.token_urlsafe`), à usage unique, valable 1 heure, seule son empreinte SHA-256 est stockée |
| Cookie de session | `HttpOnly`, `SameSite=Lax`, `Secure` en production ; nouvel identifiant à la connexion |
| Formulaires | Jeton CSRF (Flask-WTF) sur tous les formulaires qui modifient des données |
| Transport | HTTPS uniquement |
| Secrets | `SECRET_KEY`, `DATABASE_URL` et la clé de l'API dans `.env` et les secrets GitHub, jamais dans le dépôt |
| Base | Le rôle `flora_web` n'écrit que dans les tables du compte ; requêtes à paramètres liés |

## 7. Droits des personnes

| Droit | Mise en œuvre |
|---|---|
| Information | Page Confidentialité, liée dans le pied de page et sur le formulaire d'inscription |
| Accès et portabilité | Bouton « Télécharger mes données » : JSON avec l'e-mail, les dates et les favoris (avec le nom de la commune) |
| Rectification | Changer son e-mail et son mot de passe |
| Effacement | Bouton « Supprimer mon compte », confirmé par le mot de passe : compte, favoris et jetons supprimés tout de suite |
| Opposition, limitation | Il suffit de supprimer son compte ; contact indiqué sur la page Confidentialité |

Un favori pointe vers une vue partagée (`vue_partagee`) : le résultat d'un calcul pour une commune, une culture et une période. Elle ne contient aucune donnée personnelle et n'est reliée à personne. Supprimer un compte supprime ses favoris, mais pas la vue, qui sert aux autres.

## 8. Comptes inactifs

Un compte sans connexion depuis 2 ans est supprimé par la commande `flask --app "app:create_app()" comptes-inactifs`. Elle n'est pas encore planifiée : elle doit être lancée à la main (§12). Un e-mail prévient 30 jours avant, dès que l'envoi d'e-mails est branché.

## 9. Information des utilisateurs

La page Confidentialité indique :
- les responsables et le contact ;
- les données, leur but et leur durée ;
- l'hébergeur ;
- l'absence de cookie autre que la session ;
- comment exercer ses droits ;
- la possibilité de saisir la CNIL.

Le formulaire d'inscription le rappelle en une ligne : « Seuls votre e-mail et vos favoris sont conservés. Vous pouvez supprimer votre compte à tout moment. »

## 10. Registre des traitements

| Rubrique | Contenu |
|---|---|
| Traitement | Comptes utilisateurs et favoris de Magensia |
| Responsables | Simon Jamain, Ethan Scelles et Manoah Gille |
| Contact | magensia.enterprise@gmail.com |
| Finalité | Permettre à un utilisateur de retrouver ses vues favorites |
| Personnes concernées | Utilisateurs qui créent un compte |
| Données | E-mail, empreinte du mot de passe, favoris, dates de création et de dernière connexion, empreinte de l'adresse après un échec de connexion |
| Destinataires | L'équipe projet ; sous-traitant AlwaysData (hébergement) |
| Transferts hors UE | Aucun prévu : serveurs d'AlwaysData en France (§4) |
| Durée | Jusqu'à la suppression du compte, ou 2 ans d'inactivité |
| Sécurité | §6 |

## 11. Tests

Les règles de ce document sont testées par `tests/test_comptes.py` (cas R-1 à R-13 du [plan de tests](../../DEV/2-Client-API-et-plan-de-tests/plan-de-tests.md) §9). Ils passent sur un PostgreSQL jetable (`python scripts/tester_avec_pgserver.py`).

## 12. Limites connues

| Limite | Conséquence | En attendant |
|---|---|---|
| Aucun envoi d'e-mail branché | En production, le lien « Mot de passe oublié » et l'e-mail de prévenance avant purge (§8) ne partent pas | Les pages « Mot de passe oublié » et Confidentialité le disent ; les demandes passent par le contact (§4) |
| Les empreintes de `echec_connexion` ne sont effacées qu'après une connexion réussie | Une adresse qui ne se reconnecte jamais reste en base sans limite de durée | Purge à ajouter à la commande `comptes-inactifs` (prochaine version) |
| La commande `comptes-inactifs` n'est pas planifiée | Un compte inactif n'est supprimé que si quelqu'un lance la commande | Lancement à la main ; tâche planifiée sur AlwaysData à mettre en place (prochaine version) |
| Journaux d'accès d'AlwaysData gardés tant que le compte existe (réglage par défaut) | Adresses IP et pages consultées conservées sans limite de durée | Fixer une durée dans Avancé > Logs, à faire par le titulaire du compte AlwaysData, puis mettre à jour le §2 et la page Confidentialité |