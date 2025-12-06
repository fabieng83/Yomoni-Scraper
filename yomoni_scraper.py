import requests
import json
import base64
import argparse
import sqlite3
from datetime import datetime

# --- Configuration ---
# Trouvé dans la requête curl vers cognito-idp.eu-central-1.amazonaws.com
CLIENT_ID = "3j13mdv6j1hilb53thbf2bbk58"
COGNITO_URL = "https://cognito-idp.eu-central-1.amazonaws.com/"
PATRIMONINE_API_URL_TEMPLATE = "https://yomoni.fr/private/users/{user_id}/patrimoine"

def decode_jwt_payload(token):
    """Décode la partie payload d'un JWT pour en extraire des informations."""
    try:
        _, payload_b64, _ = token.split('.')
        # Ajoute le padding nécessaire pour un base64 valide
        payload_b64 += '=' * (-len(payload_b64) % 4)
        decoded_payload = base64.b64decode(payload_b64).decode('utf-8')
        return json.loads(decoded_payload)
    except Exception as e:
        print(f"Erreur lors du décodage du token JWT: {e}")
        return None

def authenticate(email, password):
    """S'authentifie auprès de Yomoni via AWS Cognito et retourne le IdToken et le userId."""
    headers = {
        'Content-Type': 'application/x-amz-json-1.1',
        'X-Amz-Target': 'AWSCognitoIdentityProviderService.InitiateAuth',
        'X-Amz-User-Agent': 'aws-amplify/6.15.0 auth/4 framework/202'
    }
    payload = {
        "AuthFlow": "USER_PASSWORD_AUTH",
        "AuthParameters": {
            "USERNAME": email,
            "PASSWORD": password
        },
        "ClientId": CLIENT_ID
    }

    print("1. Authentification en cours...")
    try:
        response = requests.post(COGNITO_URL, headers=headers, json=payload)
        response.raise_for_status()  # Lève une exception si le statut est une erreur (4xx ou 5xx)
        
        auth_data = response.json()
        id_token = auth_data.get("AuthenticationResult", {}).get("IdToken")

        if not id_token:
            print("Erreur: IdToken non trouvé dans la réponse d'authentification.")
            print("Réponse reçue:", auth_data)
            return None, None

        # Le userId de Yomoni est stocké dans le token JWT lui-même
        token_payload = decode_jwt_payload(id_token)
        user_id = token_payload.get("custom:yomoni_id") if token_payload else None

        if not user_id:
            print("Erreur: custom:yomoni_id non trouvé dans le payload du token.")
            return None, None
            
        print("   -> Authentification réussie.")
        return id_token, user_id

    except requests.exceptions.RequestException as e:
        print(f"Erreur lors de la requête d'authentification: {e}")
        if e.response:
            print("Détails de l'erreur:", e.response.text)
        return None, None

def get_patrimoine(id_token, user_id):
    """Récupère les données du patrimoine de l'utilisateur."""
    headers = {
        'Authorization': f'Bearer {id_token}'
    }
    url = PATRIMONINE_API_URL_TEMPLATE.format(user_id=user_id)
    
    print(f"2. Récupération des données du patrimoine pour l'utilisateur {user_id}...")
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        print("   -> Données récupérées avec succès.")
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Erreur lors de la récupération du patrimoine: {e}")
        return None

def init_db(db_name="yomoni_data.db"):
    """Initialise la base de données et crée la table si elle n'existe pas."""
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patrimoine_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        total_value REAL NOT NULL,
        raw_data TEXT NOT NULL
    )
    """)
    conn.commit()
    conn.close()
    print("Base de données initialisée.")

def save_patrimoine_to_db(user_id, patrimoine_data, db_name="yomoni_data.db"):
    """Sauvegarde les données du patrimoine dans la base de données SQLite."""
    try:
        total_value = patrimoine_data.get("montantTotal")
        if total_value is None:
            print("Erreur: Impossible d'extraire la valeur totale du patrimoine ('montantTotal').")
            return

        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

        timestamp = datetime.now().isoformat()
        raw_data_json = json.dumps(patrimoine_data)

        cursor.execute("""
        INSERT INTO patrimoine_history (user_id, timestamp, total_value, raw_data)
        VALUES (?, ?, ?, ?)
        """, (user_id, timestamp, total_value, raw_data_json))

        conn.commit()
        conn.close()
        print(f"\nDonnées sauvegardées dans la base de données: {db_name}")

    except sqlite3.Error as e:
        print(f"Erreur lors de la sauvegarde en base de données: {e}")
    except (IndexError, TypeError, KeyError) as e:
        print(f"Erreur lors de l'extraction des données du patrimoine: {e}")

def main():
    """Fonction principale du scraper."""
    parser = argparse.ArgumentParser(
        description="Scraper pour récupérer les données de patrimoine d'un compte Yomoni et les stocker dans une base de données SQLite.",
        epilog="Exemple: python3 yomoni_scraper.py mon_email@example.com 'mon_mot_de_passe'"
    )
    parser.add_argument("email", help="L'email du compte Yomoni.")
    parser.add_argument("password", help="Le mot de passe du compte Yomoni.")
    args = parser.parse_args()
    
    init_db()  # S'assure que la DB et la table existent

    id_token, user_id = authenticate(args.email, args.password)
    
    if id_token and user_id:
        patrimoine_data = get_patrimoine(id_token, user_id)
        if patrimoine_data:
            # Affiche le JSON du patrimoine de manière lisible
            print("\n--- Données du Patrimoine ---")
            print(json.dumps(patrimoine_data, indent=2, ensure_ascii=False))
            
            # Sauvegarde dans la base de données
            save_patrimoine_to_db(user_id, patrimoine_data)

if __name__ == "__main__":
    main()