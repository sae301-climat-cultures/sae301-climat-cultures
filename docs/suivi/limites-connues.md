# Limites connues et vérifications restantes

Ce qui n'est pas encore vérifié ou pas encore couvert à la fin de la conception. Chaque ligne dit ce qu'on fait en attendant.

## Données et licences

| Sujet | État | En attendant |
|---|---|---|
| Licence de la réserve utile (Román Dobarco et al., doi 10.15454/9IRARJ) | Pas lue : l'entrepôt bloque les accès automatiques | Source citée sur la page Sources |
| Licence des fichiers de paramètres STICS | Pas lue : la forge INRAE demande un compte | Logiciel sous CeCILL-C vérifié ; « Paramètres : STICS, INRAE » cité |
| Durée de conservation des journaux d'AlwaysData | Pas relevée dans les conditions de l'hébergeur | Écrite « fixée par l'hébergeur » dans `rgpd.md` |
| Seuils de gel « sous abri » | La page ARVALIS du blé ne le précise pas | Seuil gardé, à confirmer source par source |

## Calcul et référentiel

| Sujet | État | En attendant |
|---|---|---|
| Calibration du score du blé | Non concluante (AUC 0,45 à 0,62) | Score présenté comme indicatif, seuils de la littérature |
| Paramètres de `param_calcul` | Non calibrés | Affichés comme provisoires |
| Règle de vernalisation du blé | Décrite, pas encore dans le référentiel | À ajouter avec le MVP |
| Seuils d'eau du blé et du maïs | Aucun trouvé | Avertissement « Moins précis » |
| Dates de stades comparées à Climadiag | Pas encore faites | Contrôle R8 (Melun) passé |
| Règles sans relecteur | GEL du tournesol au stade 2, GEL_AUTOMNE du maïs | Lignes marquées `est_test`, hors MVP (blé seul) |
| Jeu de tests du moteur | Attendus écrits par le même auteur que l'oracle ; ni `MIN_MAX` sur un cycle complet, ni `max_consecutifs`, ni `evaluer()` | Trois attendus indépendants à écrire par un autre membre |
| Open-Meteo : une série par point | Deux communes d'un même point peuvent différer selon l'altitude | Le 77 a peu de relief ; distance affichée au-delà de 7 km |

## Application

| Sujet | État | En attendant |
|---|---|---|
| Envoi d'e-mails (réinitialisation, prévenance avant purge) | Pas branché, pas de serveur d'envoi | Lien de réinitialisation remis par la configuration |
| Purge des comptes inactifs | Commande prête, pas planifiée | Lancée à la main |
| Scripts SQL B-7 et B-8 | Lancés à la main | À ajouter à la CI |
| Client de l'API | Colonnes du CSV de `/faits` non vérifiées ; réponse d'une autre source non refusée | Vérification du nombre de lignes ; le chargement refuse deux sources dans un fichier |
