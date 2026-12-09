# Jadon – intégration Home Assistant

Intégration personnalisée Home Assistant qui récupère les statistiques de Jadon via une petite API PHP en lecture seule. Elle n'ouvre pas MySQL à Home Assistant.

## Entités créées

- `sensor.jadon_joueurs_en_ligne` : nombre de joueurs actifs et liste des pseudos en attributs.
- `sensor.jadon_joueurs_inscrits` : nombre de comptes.
- `sensor.jadon_jeux_disponibles` : nombre de jeux visibles, avec la liste en attributs.
- `sensor.jadon_scores_enregistres` : nombre total de scores, avec les 10 derniers en attributs.
- `sensor.jadon_dernier_score` : valeur du dernier score, avec joueur, jeu et date en attributs.

Actualisation automatique toutes les 30 secondes. La présence suit la règle actuelle de Jadon : activité au cours des 5 dernières minutes.

## 1. Installer l'API sur jadon.fr

1. Copier `server/api/homeassistant.php` sur le serveur Jadon dans le dossier `/api/`.
2. Configurer une variable d'environnement PHP `JADON_HA_API_TOKEN` avec un jeton aléatoire long (au moins 32 octets aléatoires). Ne jamais mettre ce jeton dans GitHub.
3. Vérifier que `https://jadon.fr/api/homeassistant.php` répond `401` sans authentification. C'est normal.
4. Le serveur doit transmettre l'en-tête HTTP `Authorization` à PHP. Si l'hébergement le retire, configurer son transfert dans le serveur web avant utilisation.

Exemple de génération locale : `python3 -c 'import secrets; print(secrets.token_urlsafe(48))'`.

L'API n'accepte que GET, exige un Bearer token, ne permet aucune écriture et ne renvoie ni e-mail, ni mot de passe, ni donnée de profil sensible.

## 2. Installer l'intégration dans Home Assistant

Copier `custom_components/jadon` dans le dossier de configuration de Home Assistant :

```text
/config/custom_components/jadon/
```

Redémarrer Home Assistant, puis aller dans **Paramètres → Appareils et services → Ajouter une intégration** et rechercher **Jadon**.

Saisir :
- URL : `https://jadon.fr/api/homeassistant.php`
- Jeton : la valeur `JADON_HA_API_TOKEN` configurée sur le serveur.

## Dépannage

- `401` : le jeton ne correspond pas ou l'en-tête Authorization n'arrive pas jusqu'à PHP.
- `500` : consulter le journal PHP de l'hébergement ; l'API masque volontairement les détails SQL côté public.
- Indisponibilité réseau : l'intégration conserve la dernière valeur connue et réessaie au cycle suivant.

## Sécurité

Ne jamais ajouter au dépôt : `config.php`, `sftp-config.json`, sauvegardes de base de données, mots de passe, clés VAPID ou jeton API réel.
