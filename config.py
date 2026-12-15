# =========================================================
#  KendeSafe - Configuration
#  Modifiez ces valeurs selon votre installation MySQL.
# =========================================================
import os

# --- Connexion MySQL (XAMPP / WAMP : utilisateur "root", mot de passe vide) ---
DB_HOST = os.environ.get("KS_DB_HOST", "localhost")
DB_PORT = int(os.environ.get("KS_DB_PORT", 3306))
DB_USER = os.environ.get("KS_DB_USER", "root")
DB_PASSWORD = os.environ.get("KS_DB_PASSWORD", "")
DB_NAME = os.environ.get("KS_DB_NAME", "kendesafe")

# --- Clé secrète : sert à signer les sessions ET les QR codes ---
# Changez-la avant de mettre l'application en ligne !
SECRET_KEY = os.environ.get("KS_SECRET_KEY", "change-moi-kendesafe-2026")

# --- Adresse publique de l'application (mise dans les QR codes) ---
APP_URL = os.environ.get("KS_APP_URL", "http://localhost:5000")

# --- Version : à augmenter à chaque mise à jour du CSS ou du JS
#     (le navigateur recharge alors les nouveaux fichiers au lieu de garder les anciens)
VERSION = "2.3"

# --- Règles de sécurité ---
MAX_CONTACTS = 3                # contacts de confiance par client
POSITION_INTERVAL_S = 15        # envoi de la position toutes les 15 s
ARRET_MAX_MIN = 5               # arrêt prolongé -> "Tout va bien ?"
DEVIATION_METRES = 400          # écart avec l'itinéraire prévu (routes) -> alerte
REPONSE_ALERTE_S = 30           # temps pour répondre avant l'alerte
