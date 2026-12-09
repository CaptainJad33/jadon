# Jadon — intégration Home Assistant

Intégration personnalisée pour lire les statistiques du site jadon.fr directement dans sa base MariaDB Infomaniak.

**Aucune API PHP, aucun fichier à installer sur le site Jadon et aucune écriture dans la base.** L'intégration exécute uniquement des requêtes SELECT.

## Données remontées

| Entité Home Assistant | Contenu |
|---|---|
| sensor.jadon_joueurs_en_ligne | Nombre de joueurs actifs ; la liste des pseudos est dans les attributs |
| sensor.jadon_joueurs_inscrits | Nombre de comptes enregistrés |
| sensor.jadon_jeux_disponibles | Nombre de jeux visibles ; la liste des jeux est dans les attributs |
| sensor.jadon_parties_jouees | Total des parties comptabilisées dans user_stats |
| sensor.jadon_scores_enregistres | Nombre de scores enregistrés ; les 10 derniers sont dans les attributs |
| sensor.jadon_succes_debloques | Nombre de succès débloqués |
| sensor.jadon_dernier_score | Valeur du dernier score, avec le joueur, le jeu et la date dans les attributs |

Les données sont actualisées toutes les **30 secondes**. La présence reprend la règle du site : un compte est considéré en ligne lorsque user_presence.last_seen_at date de moins de **5 minutes**.

## Installation manuelle

Le dépôt étant privé, la méthode la plus simple est de télécharger le ZIP du projet, puis de copier le dossier custom_components/jadon dans la configuration Home Assistant.

1. Dans Home Assistant, ouvre le dossier /config/custom_components/ (crée custom_components s'il n'existe pas).
2. Copie le dossier jadon à cet emplacement. Le chemin final doit être /config/custom_components/jadon/manifest.json.
3. Redémarre Home Assistant.
4. Va dans **Paramètres → Appareils et services → Ajouter une intégration**.
5. Recherche **Jadon**.
6. Renseigne les paramètres de la base :
   - Serveur : 13771.myd.infomaniak.com
   - Port : 3306
   - Base : 13771_jad
   - Utilisateur et mot de passe : ceux de l'utilisateur MariaDB Jadon
   - Exiger TLS/SSL : laisse décoché au premier essai ; coche cette option pour imposer TLS et vérifier le certificat et le nom du serveur. Sans cette option, PyMySQL utilise TLS si le serveur le propose.

Le serveur et le nom de base sont ceux indiqués par le dump SQL fourni. L'utilisateur et son mot de passe ne figurent pas dans les fichiers fournis : ils doivent être saisis dans Home Assistant.

## Condition indispensable : accès MySQL depuis Home Assistant

Le fait que le site PHP puisse lire sa base ne signifie pas automatiquement que Home Assistant peut s'y connecter depuis l'extérieur. Le serveur MariaDB doit accepter les connexions provenant de l'adresse IP publique de la connexion Internet où se trouve Home Assistant. Certains hébergements mutualisés Infomaniak limitent les connexions aux environnements Infomaniak ; dans ce cas, le code de l'intégration ne peut pas contourner cette restriction.

L'intégration ne crée pas de règle réseau chez Infomaniak et ne modifie aucun paramètre du compte d'hébergement. Si Home Assistant affiche « Connexion impossible », vérifie d'abord auprès d'Infomaniak que la base 13771_jad accepte les connexions TCP entrantes depuis l'extérieur sur le port 3306.

Pour limiter les droits, l'utilisateur MariaDB saisi dans Home Assistant devrait disposer uniquement de SELECT sur les tables utilisées : users, games, game_scores, game_best_scores, user_presence, user_stats, user_achievements et achievements.

## Dépannage

- **Connexion impossible** : serveur inaccessible, port 3306 filtré, accès externe non autorisé ou identifiants incorrects.
- **Droits insuffisants** : accorde seulement les droits SELECT sur les tables listées ci-dessus.
- **Table manquante** : vérifie que la version de la base correspond bien au site fourni dans les fichiers.
- **Aucun joueur en ligne** : le site ne considère que les présences des cinq dernières minutes.

## Vie privée

Les fichiers du site et le dump SQL ne doivent pas être copiés dans ce dépôt. Ils contiennent des informations privées. Ne publie jamais de mot de passe de base de données dans GitHub.
