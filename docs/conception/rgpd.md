# Conception RGPD : Magensia

> SAÉ 3.01 · Groupe FA2 · J2 · Tâche T21
> Périmètre : le compte utilisateur et les favoris (F9, après MVP), et tout ce que l'application conserve sur un visiteur. Ce document est à valider en équipe avant le développement de F9.

## 1. Principe directeur

**L'application est entièrement utilisable sans compte.** Le compte ne sert qu'à retrouver ses favoris. On collecte donc le strict minimum pour ce service, et rien d'autre.

## 2. Données personnelles traitées

| Donnée | Pourquoi | Obligatoire | Où | Durée de conservation |
|---|---|---|---|---|
| Adresse e-mail | Identifiant de connexion, réinitialisation du mot de passe | Oui (pour un compte) | `utilisateur.email` | Tant que le compte existe |
| Empreinte du mot de passe | Authentification | Oui | `utilisateur.mdp_hash` (argon2id) | Tant que le compte existe |
| Favoris (commune, culture, période, nom donné) | Le service demandé | Non | `favori` | Tant que le compte existe |
| Date de création, date de dernière connexion | Gérer les comptes inactifs | Oui | `utilisateur` | Tant que le compte existe |
| Jeton de réinitialisation du mot de passe | Mot de passe oublié | Temporaire | `reinitialisation` (empreinte du jeton seulement) | 1 heure, puis supprimé |
| Cookie de session | Rester connecté | Si connecté | Navigateur | Fin de session ou déconnexion |
| Journaux techniques de l'hébergeur (adresse IP, date, page) | Sécurité, diagnostic | Automatique | AlwaysData | Selon l'hébergeur, à vérifier |

**Ce qu'on ne collecte pas** : nom, prénom, téléphone, adresse, profession, localisation de l'appareil, données de navigation à des fins de mesure d'audience ou de publicité.

> La commune et la culture d'un favori ne sont pas des données sensibles, mais elles disent quelque chose de l'utilisateur (par exemple l'emplacement probable de son exploitation). Elles sont donc traitées comme des données personnelles.

## 3. Base légale et finalités

| Traitement | Finalité | Base légale (art. 6 RGPD) |
|---|---|---|
| Compte et favoris | Permettre à l'utilisateur de retrouver ses vues | Exécution du service demandé par l'utilisateur (6.1.b) |
| Réinitialisation du mot de passe | Récupérer l'accès au compte | Exécution du service (6.1.b) |
| Journaux techniques | Sécurité de l'application | Intérêt légitime (6.1.f) |

Il n'y a aucune finalité commerciale, aucune revente, aucun profilage et aucun transfert hors de l'Union européenne prévus. AlwaysData, hébergeur français, est le sous-traitant de l'hébergement : localisation des données à vérifier et à mentionner.

**À compléter avant la mise en ligne (article 28 du RGPD)** : (1) ~~le responsable de traitement~~ : nommé le 18/12/2026, voir ci-dessous ; (2) le contrat ou les conditions de sous-traitance d'AlwaysData à référencer (les conditions générales du service, à relire) ; (3) la durée de conservation des journaux techniques de l'hébergeur ; (4) ~~la longueur minimale du mot de passe~~ : fixée, voir §5.

**Délégué à la protection des données (DPO) : aucun, décidé le 17/12/2026.** L'article 37 du RGPD ne l'impose qu'aux organismes publics, aux traitements qui suivent des personnes à grande échelle et aux données sensibles à grande échelle ; un site qui ne garde qu'un e-mail et des favoris n'entre dans aucun de ces cas. Référents RGPD : le pôle DATA (Ethan Scelles, Simon Jamain et Manoah Gille), décidé le 17/12/2026 : ils vérifient que le site reste conforme à ce document et répondent aux demandes des utilisateurs.

**Responsables de traitement : Simon Jamain, Ethan Scelles et Manoah Gille**, décidé le 18/12/2026. Une seule adresse de contact pour toutes les demandes (accès, rectification, suppression, question) : `magensia.enterprise@gmail.com`. Elle est affichée sur la page Confidentialité.

**API Jimmy-Data** : au MVP, seule la commande de chargement l'appelle ; elle ne reçoit aucune donnée d'internaute. Au projet complet, le site l'appellera : elle garde l'adresse IP de l'appelant (le site) une minute en mémoire pour limiter le débit, puis l'oublie, et n'écrit aucun journal de requêtes.

**Projet complet (décision E6, [`architecture.md` §0](architecture.md))** : la base, comptes compris, passera chez un fournisseur cloud. Avant ce passage : région en France ou dans l'Union européenne, conditions de sous-traitance du fournisseur référencées, registre (§11) et page Confidentialité mis à jour.

**Décision E1 rectifiée le 10/12/2026** : AlwaysData reste l'hébergeur de l'application et de la base (comptes, favoris, faits précalculés, seuils). Seule l'API Jimmy-Data tourne en local, et elle ne traite aucune donnée personnelle. La page Confidentialité de l'application le dit.

## 4. Cookies

- Un seul cookie : le cookie de session Flask, strictement nécessaire à la connexion. Il est exempté de consentement : pas de bandeau cookies.
- Aucun outil de mesure d'audience, aucun traceur tiers. Si l'équipe en ajoute un plus tard, la question du consentement se repose.
- Cartes et polices. Les tuiles OpenStreetMap et les polices doivent être servies sans dépôt de traceur. Les polices sont auto-hébergées (Inter), plutôt que chargées depuis un service tiers qui verrait l'adresse IP des visiteurs.

## 5. Sécurité

| Mesure | Détail |
|---|---|
| Mot de passe | Haché avec argon2id (paquet `argon2-cffi`), jamais stocké ni journalisé en clair. Longueur (fixée le 04/12/2026, `app/comptes.py`) : 12 caractères avec majuscules, minuscules, chiffres et caractères spéciaux, ou 14 caractères avec majuscules, minuscules et chiffres, soit environ 80 bits d'entropie, d'après la recommandation de la CNIL (délibération 2022-100, <https://www.cnil.fr/fr/mots-de-passe-une-nouvelle-recommandation-pour-maitriser-sa-securite>, lien testé le 04/12). |
| Messages de connexion | Toujours « e-mail ou mot de passe incorrect », jamais « ce compte n'existe pas », pour ne pas révéler quels e-mails sont inscrits. Même règle pour « mot de passe oublié ». |
| Tentatives de connexion | Limitées (par exemple 5 essais, puis attente croissante), pour freiner la force brute. |
| Jeton de réinitialisation | Aléatoire (`secrets.token_urlsafe`), à usage unique, valable 1 heure. Seule son empreinte est stockée. |
| Cookie de session | `HttpOnly`, `Secure`, `SameSite=Lax`. Nouvel identifiant de session à la connexion. |
| Formulaires | Jeton CSRF (Flask-WTF) sur tous les formulaires qui modifient des données. |
| Transport | HTTPS uniquement (certificat AlwaysData). |
| Secrets | `SECRET_KEY`, `DATABASE_URL` et la clé API dans `.env`, hors Git. |
| Droits en base | L'application ne lit et n'écrit que les tables du compte. Les tables de résultats sont en lecture seule pour elle (rôle `flora_web`). |
| Requêtes | SQLAlchemy, paramètres liés uniquement. |

## 6. Droits des personnes

| Droit | Mise en œuvre | Story |
|---|---|---|
| Information | Page « Confidentialité » liée dans le pied de page et sur le formulaire d'inscription (§8) | 9.1 |
| Accès et portabilité | Bouton « Télécharger mes données » : un fichier JSON avec l'e-mail, les dates et les favoris | 9.6 |
| Rectification | Modifier son e-mail et son mot de passe | 9.4 |
| Effacement | Bouton « Supprimer mon compte », avec confirmation par mot de passe. Suppression immédiate et définitive du compte, de ses favoris et de ses jetons, par cascade. | 9.5 |
| Opposition, limitation | Sans objet en pratique : il suffit de supprimer son compte. Contact de l'équipe indiqué dans la page Confidentialité. | – |

**Vues partagées et effacement.** Le résultat d'une vue mise en favori est stocké une seule fois dans `vue_partagee`. Ce résultat ne contient aucune donnée personnelle : c'est un calcul pour une commune, une culture et une période. Il n'est relié à personne. Supprimer un compte supprime les favoris, qui sont les pointeurs, mais pas la vue partagée. Elle reste utile aux autres et ne permet pas de retrouver qui l'a consultée.

## 7. Comptes inactifs

Un compte sans connexion depuis 2 ans (choix de l'équipe, à valider) est supprimé. Un e-mail de prévenance est envoyé 30 jours avant. Cette règle passe par une tâche planifiée ; pour la SAÉ, un script lancé à la main suffit.

## 8. Information des utilisateurs

Il faut une page Confidentialité, accessible depuis le pied de page, qui indique :
- qui est responsable du traitement : Simon Jamain, Ethan Scelles et Manoah Gille, contact `magensia.enterprise@gmail.com` ;
- les données collectées, pourquoi, et combien de temps (§2, §3) ;
- l'hébergeur et le lieu d'hébergement ;
- l'absence de cookie autre que la session (§4) ;
- comment exercer ses droits (§6) et la possibilité de saisir la CNIL.

Le formulaire d'inscription rappelle en une ligne : « Seuls votre e-mail et vos favoris sont conservés. Vous pouvez supprimer votre compte à tout moment. »

## 9. Tables du compte (proposition)

```sql
CREATE TABLE utilisateur (
    id_utilisateur   SERIAL       PRIMARY KEY,
    email            VARCHAR(254) NOT NULL UNIQUE,
    mdp_hash         TEXT         NOT NULL,                 -- argon2id
    date_creation    TIMESTAMP    NOT NULL DEFAULT now(),
    derniere_connexion TIMESTAMP
);
CREATE TABLE vue_partagee (                                   -- aucune donnée personnelle
    id_vue           SERIAL       PRIMARY KEY,
    code_insee       VARCHAR(5)   NOT NULL REFERENCES dim_commune (code_insee),
    id_culture       SMALLINT     NOT NULL REFERENCES dim_culture (id_culture),
    id_horizon       SMALLINT     NOT NULL REFERENCES dim_horizon (id_horizon),
    source_donnees   VARCHAR(20)  NOT NULL,                  -- une synthèse = une source × un scénario
    scenario         VARCHAR(10)  NOT NULL,
    resultat         JSONB        NOT NULL,
    date_calcul      TIMESTAMP    NOT NULL DEFAULT now(),
    UNIQUE (code_insee, id_culture, id_horizon, source_donnees, scenario)
);
CREATE TABLE favori (
    id_utilisateur   INTEGER      NOT NULL REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    id_vue           INTEGER      NOT NULL REFERENCES vue_partagee (id_vue),   -- pas de cascade : la vue reste
    nom              VARCHAR(80),
    date_ajout       TIMESTAMP    NOT NULL DEFAULT now(),
    PRIMARY KEY (id_utilisateur, id_vue)
);
CREATE TABLE reinitialisation (
    jeton_hash       CHAR(64)     PRIMARY KEY,               -- SHA-256 du jeton, jamais le jeton
    id_utilisateur   INTEGER      NOT NULL REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE,
    expire_le        TIMESTAMP    NOT NULL
);
```

## 10. Tests RGPD (résultats attendus)

| # | Cas | Attendu |
|---|---|---|
| 1 | Inscription | `mdp_hash` commence par `$argon2id$`, le mot de passe n'apparaît ni en base ni dans les logs |
| 2 | Connexion avec un e-mail inconnu | Même message et même code HTTP qu'avec un mauvais mot de passe |
| 3 | 6 tentatives ratées de suite | La 6ᵉ est refusée avant même la vérification du mot de passe |
| 4 | Export de mes données | Le JSON contient l'e-mail, les dates et les favoris, et aucune empreinte de mot de passe ni jeton |
| 5 | Suppression du compte | Plus aucune ligne dans `utilisateur`, `favori` ni `reinitialisation` pour cet utilisateur. La `vue_partagee` existe toujours. |
| 6 | Jeton de réinitialisation utilisé deux fois | Le 2ᵉ usage est refusé |
| 7 | Jeton de plus d'une heure | Refusé |
| 8 | Formulaire sans jeton CSRF | Refusé (HTTP 400) |
| 9 | Cookies déposés à la première visite, sans connexion | Aucun cookie autre que celui de session |
| 10 | Navigation complète sans compte | Toutes les pages du MVP fonctionnent |

## 11. Registre des traitements (fiche)

| Rubrique | Contenu |
|---|---|
| Traitement | Comptes utilisateurs et favoris de Magensia |
| Responsables | Simon Jamain, Ethan Scelles et Manoah Gille (équipe FA2, projet pédagogique SAÉ 3.01, IUT de Créteil-Vitry) |
| Contact | magensia.enterprise@gmail.com |
| Finalité | Permettre à un utilisateur de retrouver ses vues favorites |
| Personnes concernées | Utilisateurs qui créent un compte |
| Données | E-mail, empreinte du mot de passe, favoris, dates de création et de dernière connexion |
| Destinataires | L'équipe projet. Sous-traitant : AlwaysData (hébergement). |
| Transferts hors UE | Aucun (à confirmer avec l'hébergeur) |
| Durée | Jusqu'à la suppression du compte, ou 2 ans d'inactivité |
| Sécurité | §5 |

## 11. Mise en œuvre (04/12/2026)

Branche `dev` du dépôt application (fusion `696aaf1`). Fichiers : `sql/05_comptes.sql`, `app/comptes.py`, `app/templates/compte/`, `app/templates/main/confidentialite.html`. Les tests 1 à 10 du §10 sont dans `tests/test_comptes.py`. Ils passent sur un PostgreSQL jetable (`python scripts/tester_avec_pgserver.py`).

| Point | État |
|---|---|
| argon2id, message générique, 6e essai refusé (attente qui double), jeton haché d'une heure à usage unique, CSRF, cookie HttpOnly et SameSite=Lax (Secure en production) | fait, testé |
| Export JSON, changement d'e-mail et de mot de passe, suppression par cascade (les vues partagées restent) | fait, testé |
| Aucun cookie sans compte (test 9), site entier sans compte (test 10) | fait, testé, et vérifié sur la base France |
| Échecs de connexion : empreinte SHA-256 de l'e-mail, ni adresse ni IP | fait (`echec_connexion`) |
| Purge des comptes inactifs depuis 2 ans | `flask --app "app:create_app()" comptes-inactifs`, à planifier |
| E-mail de réinitialisation et de prévenance avant purge | non branché (pas de serveur d'envoi) |
| Alternative en tableau à la carte (accessibilité) | fait : la page département liste les communes et leurs verdicts dans un tableau |
| Responsables de traitement et contact | fait le 18/12 : Simon Jamain, Ethan Scelles et Manoah Gille, magensia.enterprise@gmail.com |
| Journaux de l'hébergeur | à compléter (voir §3) ; hébergeur : AlwaysData (E1 rectifiée le 10/12) |

