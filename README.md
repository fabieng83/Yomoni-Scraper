# Yomoni Scraper

Ce script Python permet de récupérer les données de patrimoine d'un compte Yomoni en s'authentifiant via AWS Cognito et en interrogeant l'API privée de Yomoni.

## Prérequis

- Python 3.x
- Bibliothèque `requests` : `pip install requests`

## Installation

1. Clonez ou téléchargez le script `yomoni_scraper.py`.
2. Installez les dépendances :
   ```
   pip install requests
   ```

## Utilisation

Exécutez le script en ligne de commande avec votre email et mot de passe Yomoni :

```
python yomoni_scraper.py votre_email@example.com 'votre_mot_de_passe'
```

Le script effectuera les étapes suivantes :
1. Authentification auprès de Yomoni via AWS Cognito.
2. Récupération des données de patrimoine.
3. Affichage des données au format JSON.
4. Sauvegarde des données dans un fichier `patrimoine_{user_id}.json`.

## Exemple de sortie

```
1. Authentification en cours...
   -> Authentification réussie.
2. Récupération des données du patrimoine pour l'utilisateur 12345...
   -> Données récupérées avec succès.

--- Données du Patrimoine ---
{
  "total": 100000.0,
  "details": [...]
}

Données sauvegardées dans le fichier: patrimoine_12345.json
```

## Avertissement

Ce script interagit avec l'API privée de Yomoni. Utilisez-le à vos propres risques. Assurez-vous de respecter les termes de service de Yomoni et les lois applicables. L'utilisation non autorisée peut entraîner la suspension de votre compte.